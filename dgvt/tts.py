"""Scratch read: Flux TTS speaks each beat so the placeholder runs at real pace."""
import hashlib
import json
import pathlib
import urllib.error
import urllib.request

from .media import run, probe

ENDPOINT = 'https://api.deepgram.com/v2/speak'


def speak(text, voice, key, cache_dir):
  """One batch request per line of text, cached by voice and text."""
  cache_dir = pathlib.Path(cache_dir)
  cache_dir.mkdir(parents=True, exist_ok=True)
  digest = hashlib.sha1(f'{voice}\n{text}'.encode()).hexdigest()[:16]
  path = cache_dir / f'{voice}-{digest}.mp3'
  if path.is_file() and path.stat().st_size > 0:
    return path
  request = urllib.request.Request(
    f'{ENDPOINT}?model={voice}',
    data=json.dumps({'text': text}).encode(),
    headers={'Authorization': f'Token {key}', 'Content-Type': 'application/json'},
    method='POST')
  try:
    with urllib.request.urlopen(request, timeout=60) as response:
      audio = response.read()
  except urllib.error.HTTPError as error:
    detail = error.read().decode(errors='replace')[:300]
    raise RuntimeError(f'Flux TTS {error.code} for "{text[:40]}...": {detail}') from error
  if not audio:
    raise RuntimeError(f'Flux TTS returned no audio for "{text[:40]}..."')
  path.write_bytes(audio)
  return path


def beat_read(beat, voice, key, cache_dir, out_path, demo_gap, sample_rate):
  """Concatenate the beat's spoken parts, with silence where each [PLAY] runs.

  Returns (wav path, duration, list of (offset seconds, part)) so markers can land
  where each cue happens inside the beat.
  """
  pieces, timeline, offset = [], [], 0.25
  lead = ('silence', 0.25)
  pieces.append(lead)
  for part in beat['part']:
    if part['type'] == 'say':
      clip = speak(part['text'], voice, key, cache_dir)
      length = probe(clip)['duration']
      pieces += [('file', clip), ('silence', 0.35)]
      timeline.append((offset, part))
      offset += length + 0.35
    elif part['type'] == 'play':
      gap = float(beat.get('demo_seconds', demo_gap))
      pieces.append(('silence', gap))
      timeline.append((offset, part))
      offset += gap
    else:
      timeline.append((offset, part))
  if offset < 1.0:
    pieces.append(('silence', max(beat.get('est', 3.0), 3.0)))

  cmd = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error']
  labels = []
  for index, (kind, value) in enumerate(pieces):
    if kind == 'file':
      cmd += ['-i', str(value)]
    else:
      cmd += ['-f', 'lavfi', '-t', f'{value:.3f}', '-i', f'anullsrc=r={sample_rate}:cl=mono']
    labels.append(f'[{index}:a]aresample={sample_rate},aformat=channel_layouts=mono[a{index}]')
  joined = ''.join(f'[a{i}]' for i in range(len(pieces)))
  graph = ';'.join(labels) + f';{joined}concat=n={len(pieces)}:v=0:a=1[out]'
  cmd += ['-filter_complex', graph, '-map', '[out]', '-c:a', 'pcm_s24le', str(out_path)]
  run(cmd)
  return out_path, probe(out_path)['duration'], timeline
