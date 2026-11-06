import json
import re
import subprocess

VIDEO_EXTS = {'.mov', '.mp4', '.mkv', '.mxf', '.m4v'}
AUDIO_EXTS = {'.wav', '.flac', '.mp3', '.m4a', '.aac'}


def run(cmd):
  result = subprocess.run(cmd, capture_output=True, text=True)
  if result.returncode != 0:
    tail = '\n'.join(result.stderr.strip().splitlines()[-8:])
    raise RuntimeError(f'{cmd[0]} failed ({result.returncode}):\n{tail}')
  return result


def probe(path):
  out = run(['ffprobe', '-v', 'error', '-show_entries',
             'format=duration:stream=codec_type,width,height,r_frame_rate',
             '-of', 'json', str(path)]).stdout
  data = json.loads(out)
  info = {'duration': float(data['format'].get('duration', 0)), 'video': None, 'audio': False}
  for stream in data.get('streams', []):
    if stream['codec_type'] == 'video' and info['video'] is None:
      num, den = (stream.get('r_frame_rate') or '0/1').split('/')
      info['video'] = {'width': stream['width'], 'height': stream['height'],
                       'fps': float(num) / float(den or 1)}
    if stream['codec_type'] == 'audio':
      info['audio'] = True
  return info


def speech_bounds(path, handle=0.25, noise_db=-35, min_silence=0.6):
  """First and last moment of sound in a file, padded by `handle` seconds."""
  duration = probe(path)['duration']
  result = subprocess.run(
    ['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-map', '0:a:0',
     '-af', f'silencedetect=noise={noise_db}dB:d={min_silence}', '-f', 'null', '-'],
    capture_output=True, text=True)
  starts = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', result.stderr)]
  ends = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', result.stderr)]
  head, tail = 0.0, duration
  if starts and ends and starts[0] <= 0.05:
    head = ends[0]
  if starts and (not ends or starts[-1] > ends[-1]):
    tail = starts[-1]
  if tail <= head:
    return 0.0, duration
  return max(0.0, head - handle), min(duration, tail + handle)
