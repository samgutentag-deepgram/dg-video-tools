"""Render placeholders: a card and a scratch read per beat, one .mov per beat per angle."""
import hashlib
import json
import pathlib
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


def _encode(card_png, audio_wav, duration, fps, out_path):
  """Encode one placeholder, unless the same inputs already made the file on disk.

  Rewriting a file Resolve has already imported leaves its decoder stale, and every
  frame of that clip shows Media Offline until the project is rebuilt. So an unchanged
  placeholder is never rewritten, and a changed one is reported back.
  """
  out_path = pathlib.Path(out_path)
  stamp = out_path.with_suffix('.sha')
  fingerprint = _fingerprint(card_png, audio_wav, duration, fps)
  if out_path.is_file() and stamp.is_file() and stamp.read_text() == fingerprint:
    return 'same'
  existed = out_path.is_file()
  cmd = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error',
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
  cmd.append(str(out_path))
  run(cmd)
  stamp.write_text(fingerprint)
  return 'changed' if existed else 'new'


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
  changed = 0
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
      jobs.append((card, wav if letter == audio_letter else None, duration, fps, mov))
      clips[letter] = str(mov)
    with ThreadPoolExecutor(max_workers=3) as pool:
      outcomes = list(pool.map(lambda job: _encode(*job), jobs))
    changed += sum(1 for o in outcomes if o == 'changed')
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
    print(f'  {changed} placeholder(s) changed on disk. If this video is already built in Resolve,\n'
          f'  run `svt build SHOTLIST --fresh`, or those clips will show Media Offline.')
  return manifest
