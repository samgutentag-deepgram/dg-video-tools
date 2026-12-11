"""The upload master: the whole mix of a rendered video at YouTube's loudness.

dgvt levels the dialog alone to -16 LUFS inside Resolve, which leaves room for the music bed
and the played clips. This step measures the finished render as a whole and brings the full
mix to -14 LUFS integrated with true peaks at or under -1 dBTP: the level YouTube plays at
(it turns louder uploads down), with headroom for its lossy re-encode. The picture is copied
untouched. ffmpeg's loudnorm in two passes: measure, then apply with those measurements.
"""
import json
import pathlib
import re

from .config import load_brand
from .media import run

TARGET_LUFS = float(load_brand()['audio']['master_lufs'])
TRUE_PEAK = float(load_brand()['audio']['master_true_peak'])
# loudness range loudnorm keeps before it starts compressing; wide, so speech with pauses
# and a played clip or two stays a straight gain change wherever the peaks allow it
RANGE = 20.0


def measure(path):
  """{'input_i', 'input_tp', 'input_lra', 'input_thresh', 'target_offset'} for one file."""
  result = run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-vn',
                '-af', f'loudnorm=I={TARGET_LUFS}:TP={TRUE_PEAK}:LRA={RANGE}:print_format=json',
                '-f', 'null', '-'])
  found = re.search(r'\{[^{}]*"input_i"[^{}]*\}', result.stderr)
  if not found:
    raise RuntimeError(f'could not read the loudness of {path}')
  return {k: float(v) for k, v in json.loads(found.group(0)).items() if k != 'normalization_type'}


def master(path, out=None):
  """Write <name>-master.mp4 beside the render. Returns (out, before, after)."""
  path = pathlib.Path(path)
  if not path.is_file():
    raise RuntimeError(f'no file at {path}')
  out = pathlib.Path(out) if out else path.with_name(f'{path.stem}-master.mp4')
  before = measure(path)
  apply = (f'loudnorm=I={TARGET_LUFS}:TP={TRUE_PEAK}:LRA={RANGE}'
           f':measured_I={before["input_i"]}:measured_TP={before["input_tp"]}'
           f':measured_LRA={before["input_lra"]}:measured_thresh={before["input_thresh"]}'
           f':offset={before["target_offset"]}:linear=true')
  # loudnorm works at 192 kHz inside; resample back to 48 kHz for delivery
  run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-i', str(path), '-map', '0:v:0?', '-map', '0:a:0',
       '-c:v', 'copy', '-af', apply, '-ar', '48000', '-c:a', 'aac', '-b:a', '320k',
       '-movflags', '+faststart', str(out)])
  return out, before, measure(out)
