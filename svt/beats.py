"""The beat grid of a music loop, so cuts can land on the beat.

Library tracks are loops at a steady tempo, so one period and one phase describe every
beat. Measured with ffmpeg alone (no new dependency): the loudness of each 10 ms frame,
its rises as an onset curve, the period from that curve's autocorrelation between 70 and
170 BPM, and the phase that puts the most onset on the grid. Cached next to the track.
"""
import json
import pathlib
import re
import subprocess

HOP = 0.01  # seconds per frame


def _envelope(path, seconds=60.0):
  rate = 44100
  cmd = ['ffmpeg', '-hide_banner', '-nostats', '-t', f'{seconds}', '-i', str(path), '-ac', '1', '-ar', str(rate),
         '-af', f'highpass=f=60,asetnsamples=n={int(rate * HOP)}:p=0,astats=metadata=1:reset=1,'
                'ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-',
         '-f', 'null', '-']
  out = subprocess.run(cmd, capture_output=True, text=True).stdout
  levels = []
  for value in re.findall(r'RMS_level=(-?[\d.]+|-inf)', out):
    levels.append(-100.0 if value == '-inf' else float(value))
  return levels


def _onsets(levels):
  rises = [max(0.0, b - a) for a, b in zip(levels, levels[1:])]
  mean = sum(rises) / len(rises) if rises else 0.0
  return [r - mean for r in rises]


def grid(path):
  """(period s, phase s, bpm) of a track, cached in <track>.beats.json."""
  path = pathlib.Path(path)
  cache = path.with_suffix(path.suffix + '.beats.json')
  if cache.is_file():
    return tuple(json.loads(cache.read_text()))
  onset = _onsets(_envelope(path))
  if len(onset) < 500:
    raise SystemExit(f'{path.name}: too short to find a beat')
  best = (0.0, None)
  for lag in range(int(60 / 170 / HOP), int(60 / 70 / HOP) + 1):
    score = sum(a * b for a, b in zip(onset, onset[lag:])) / (len(onset) - lag)
    if score > best[0]:
      best = (score, lag)
  lag = best[1]

  def on_grid(period, phase):
    total, t = 0.0, phase
    while t / HOP < len(onset) - 1:
      total += onset[int(round(t / HOP))]
      t += period
    return total

  # a 10 ms lag drifts a quarter second over a 30 s short, so refine the period to 0.5 ms
  # and the phase to 5 ms, by how much onset each candidate grid collects
  candidates = [lag * HOP + step * 0.0005 for step in range(-20, 21)]
  period, phase = max(((pd, ph * 0.005) for pd in candidates for ph in range(int(pd / 0.005))),
                      key=lambda c: on_grid(*c))
  result = (round(period, 4), round(phase + HOP, 3), round(60 / period, 2))
  cache.write_text(json.dumps(result))
  return result


def times(period, phase, offset, length):
  """Beat times within a bed that starts `offset` seconds into the track."""
  first = (phase - offset) % period
  out, t = [], first
  while t < length:
    out.append(t)
    t += period
  return out


def best_offset(period, phase, cuts, steps=100):
  """The track start offset that puts the hard cuts nearest to beats."""
  def miss(offset):
    total = 0.0
    for cut in cuts:
      d = (cut - (phase - offset)) % period
      total += min(d, period - d)
    return total
  return min((period * i / steps for i in range(steps)), key=miss)


def nearest(t, beat_times):
  return min((abs(t - b) for b in beat_times), default=99.0)
