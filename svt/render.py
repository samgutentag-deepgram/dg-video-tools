"""Render placeholders: a card and a scratch read per beat, one .mov per beat per angle."""
import json
import pathlib
from concurrent.futures import ThreadPoolExecutor

from . import cards, shotlist, tts
from .config import deepgram_key
from .media import probe, run


CARD_SIZE = (1920, 1080)


def _encode(card_png, audio_wav, duration, fps, out_path):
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
      list(pool.map(lambda job: _encode(*job), jobs))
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
  return manifest
