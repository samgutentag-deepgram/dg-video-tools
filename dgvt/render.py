"""Render placeholders: a card and a scratch read per beat, one .mov per beat per angle."""
import hashlib
import json
import pathlib
import re
from concurrent.futures import ThreadPoolExecutor

from . import cards, shotlist, tts
from .config import deepgram_key
from .media import probe, run


CARD_SIZE = (1920, 1080)


def _fingerprint(card_png, audio_wav, duration, fps):
  digest = hashlib.sha1(pathlib.Path(card_png).read_bytes())
  if audio_wav:
    digest.update(pathlib.Path(audio_wav).read_bytes())
  digest.update(f'{duration:.3f} {fps}'.encode())
  return digest.hexdigest()[:16]


def _revisions(base):
  """Every file already rendered for this placeholder, oldest first: STEM.mov, STEM.r2.mov, ..."""
  base = pathlib.Path(base)
  pattern = re.compile(re.escape(base.stem) + r'\.r(\d+)' + re.escape(base.suffix) + '$')
  found = [(1, base)] if base.is_file() else []
  if base.parent.is_dir():
    for path in base.parent.iterdir():
      match = pattern.match(path.name)
      if match:
        found.append((int(match[1]), path))
  return [path for _, path in sorted(found)], max([n for n, _ in found], default=0)


def _stamp(path):
  return pathlib.Path(path).with_suffix('.sha')


def _encode(card_png, audio_wav, duration, fps, out_path):
  """Encode one placeholder and return (status, path it lives at).

  A file Resolve has already imported is never rewritten: Resolve keeps a stale decoder
  and shows Media Offline, or hangs. So the same inputs reuse the file already on disk,
  and changed inputs go to a new name (STEM.r2.mov, STEM.r3.mov, ...). The manifest
  points at the new name, so the next `dgvt build` imports it as a new clip.
  """
  out_path = pathlib.Path(out_path)
  fingerprint = _fingerprint(card_png, audio_wav, duration, fps)
  existing, newest = _revisions(out_path)
  for path in reversed(existing):
    stamp = _stamp(path)
    if stamp.is_file() and stamp.read_text() == fingerprint:
      return 'same', path
  if newest:
    target = out_path.with_name(f'{out_path.stem}.r{newest + 1}{out_path.suffix}')
  else:
    target = out_path
  cmd = ['ffmpeg', '-n', '-hide_banner', '-loglevel', 'error',
         '-loop', '1', '-framerate', fps, '-i', str(card_png)]
  if audio_wav:
    cmd += ['-i', str(audio_wav)]
  # hardware H.264 at 1080p: placeholders only need to be legible, and a 4K still costs
  # 4x the encode time for nothing. Resolve scales them to the UHD timeline.
  cmd += ['-t', f'{duration:.3f}', '-c:v', 'h264_videotoolbox', '-b:v', '3M',
          '-pix_fmt', 'yuv420p', '-r', fps]
  # pad, never -shortest: every angle of a beat must have the same frame count or the
  # timeline gets one-frame gaps where the audio angle is not the primary
  cmd += ['-af', 'apad', '-c:a', 'pcm_s24le'] if audio_wav else ['-an']
  cmd.append(str(target))
  run(cmd)
  _stamp(target).write_text(fingerprint)
  return ('changed' if newest else 'new'), target


def render_all(data, brand, use_tts=True, env_files=()):
  video = data['video']
  out = pathlib.Path(video['out'])
  (out / 'cards').mkdir(parents=True, exist_ok=True)
  (out / 'scratch').mkdir(parents=True, exist_ok=True)
  fps_text = brand['formats']['landscape']['fps']
  fps = '30000/1001' if fps_text == '29.97' else fps_text
  voice = video.get('voice', brand['audio']['scratch_voice'])
  key = deepgram_key(env_files) if use_tts else None

  manifest = {'video': video, 'fps': fps_text, 'beats': []}
  start = 0.0
  changed = []
  for beat in data['beat']:
    if use_tts:
      wav, duration, timeline = tts.beat_read(
        beat, voice, key, out / '.cache' / 'tts', out / 'scratch' / f'{video["id"]}_{beat["id"]}.wav',
        brand['audio']['demo_gap_seconds'], brand['audio']['sample_rate'])
    else:
      wav, duration, timeline = None, float(beat['est']), []
    audio_letter = shotlist.audio_angle(data, beat)
    clips, jobs = {}, []
    for letter in beat['angles']:
      stem = shotlist.stem(data, beat, letter)
      card = cards.render(brand, out / 'cards' / f'{stem}.png', video=video, beat=beat,
                          angle_letter=letter, angle=data['angles'][letter],
                          primary=letter == beat['primary'], start_seconds=start, stem=stem,
                          length=duration, size=CARD_SIZE)
      mov = out / f'{stem}.mov'
      jobs.append((letter, (card, wav if letter == audio_letter else None, duration, fps, mov)))
    with ThreadPoolExecutor(max_workers=3) as pool:
      outcomes = list(pool.map(lambda job: _encode(*job[1]), jobs))
    for (letter, _), (status, path) in zip(jobs, outcomes):
      clips[letter] = str(path)
      if status == 'changed':
        changed.append(path.name)
    manifest['beats'].append({
      'id': beat['id'], 'kind': beat['kind'], 'title': beat['title'], 'cue': beat['cue'],
      'primary': beat['primary'], 'audio_angle': audio_letter, 'start': start,
      'duration': probe(clips[beat['primary']])['duration'], 'clips': clips,
      'cues': [{'offset': round(o, 3), 'type': p['type'], 'text': p['text']}
               for o, p in timeline if p['type'] != 'say'],
    })
    print(f'  {beat["id"]}  {duration:5.1f}s  {", ".join(beat["angles"])}  {beat["title"]}')
    start += duration
  (out / 'manifest.json').write_text(json.dumps(manifest, indent=2))
  print(f'  total {start:.1f}s  ->  {out}')
  if changed:
    print(f'  {len(changed)} placeholder(s) changed. Each went to a new file ({changed[0]}, ...) and the\n'
          f'  old one was left alone, so a Resolve project that has it open never sees it change.\n'
          f'  To use them, build a new timeline: `dgvt build SHOTLIST --version v2` (or --replace).')
  return manifest
