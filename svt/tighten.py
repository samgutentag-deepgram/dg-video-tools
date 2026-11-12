"""Tighten: shorten the long pauses inside each section of a drafted takes.toml.

Reading a script with graphics in mind leaves long pauses: Sam waits where a card or a played
clip will go. This cuts each pause down to what the moment needs, in the silence, so the cut
never lands on a word:

  a plain pause          0.8 s
  a [PLAY] clip          the clip's length plus a little air
  a full-screen insert   its own hold (graphics.hold_seconds)

A pause shorter than its hold is kept whole and padded with a repeat of its own quiet frames,
so the clip or insert never runs over the next line. Each section becomes several [[take]]
blocks, the jump cuts svt already plays in order.
"""
import json
import pathlib
import re
import tomllib

from .graphics import hold_seconds, time_cues

PLAIN = 0.8      # a pause with nothing in it
AIR = 0.35       # silence kept on each side of a cut
LEAD = 0.5       # before a section's first word
TAIL = 0.5       # after its last word, when nothing is held there


def plays_of(data, project_dir):
  """[plays] in the shot list: {[PLAY] text: clip path}, paths relative to the project."""
  out = {}
  for text, path in data.get('plays', {}).items():
    clip = pathlib.Path(path).expanduser()
    out[text] = clip if clip.is_absolute() else pathlib.Path(project_dir) / clip
  return out


def segments(words, start, end, cues_at, after_last, before_first, plain=PLAIN):
  """(in, out) pieces for one section. cues_at: [(seconds in the clip, hold)]. after_last and
  before_first: where the next and previous spoken words are, the silence a section may use."""
  inside = [w for w in words if start <= w['start'] and w['end'] <= end + 0.05]
  if not inside:
    return [(start, end)]
  gaps = [(inside[i]['end'], inside[i + 1]['start']) for i in range(len(inside) - 1)]

  def hold_in(a, b, last=False):
    return max([h for t, h in cues_at if a - 0.05 <= t <= (b if not last else a) + 0.05] + [0.0])

  first, last = inside[0], inside[-1]
  out, cursor = [], max(before_first + 0.05, first['start'] - LEAD, start - 0.2)
  for a, b in gaps:
    need = hold_in(a, b)
    want = need + 0.4 if need else plain
    raw = b - a
    if raw <= want + 0.3:
      if need and raw < want - 0.1:
        middle, quiet = (a + b) / 2, (a + 0.15, b - 0.15)
        out.append((cursor, middle))
        out += _filler(quiet, want - raw)
        cursor = middle
      continue
    out.append((cursor, a + want - AIR))
    cursor = b - AIR
  need = hold_in(last['end'], last['end'], last=True)
  want = need + 0.4 if need else TAIL
  room = after_last - 0.1 - last['end']
  if room >= want:
    out.append((cursor, last['end'] + want))
  else:
    stop = last['end'] + max(room, 0.1)
    out.append((cursor, stop))
    out += _filler((last['end'] + 0.1, stop), want - room)
  return [(round(a, 3), round(b, 3)) for a, b in out if b - a > 0.05]


def _filler(quiet, seconds):
  """Repeats of a quiet stretch, enough to cover `seconds`."""
  a, b = quiet
  if b - a < 0.3:
    return []
  out, left = [], seconds
  while left > 0.05:
    piece = min(b - a, left)
    out.append((a, a + piece))
    left -= piece
  return out


def tighten(data, takes_path, vertical=False):
  """Rewrite takes.toml with each section's pauses cut down. Returns [(beat, before s, after s)]."""
  takes_path = pathlib.Path(takes_path)
  project_dir = pathlib.Path(data['video']['out']).parent
  raw = tomllib.loads(takes_path.read_text())
  clips = raw.get('clips', {})
  heard = {c['path']: c['words'] for c in json.loads((takes_path.parent / 'clips.json').read_text())}
  plays = plays_of(data, project_dir)
  parts = {b['id']: b.get('part', []) for b in data['beat']}
  report, blocks = [], []
  for take in raw.get('take', []):
    clip = clips[take['clip']]
    words = heard.get(clip['file'], [])
    start, end = float(take['in']), float(take['out'])
    inside = [w for w in words if start <= w['start'] and w['end'] <= end + 0.05]
    if not inside or take.get('keep'):
      blocks.append((take, [(start, end)]))
      continue
    after = next((w['start'] for w in words if w['start'] > inside[-1]['end'] + 0.01), inside[-1]['end'] + 30)
    before = max([w['end'] for w in words if w['end'] < inside[0]['start'] - 0.01] + [0.0])
    cues = time_cues(parts[take['beat']], [(start, end)], words)
    cues_at = [(start + c['offset'], hold_seconds(c, plays, vertical)) for c in cues]
    pieces = segments(words, start, end, [c for c in cues_at if c[1] > 0], after, before)
    blocks.append((take, pieces))
    report.append((take['beat'], end - start, sum(b - a for a, b in pieces)))
  takes_path.with_suffix('.untightened.toml').write_text(takes_path.read_text())
  takes_path.write_text(_write(raw, blocks))
  return report


def _write(raw, blocks):
  lines = ['# Takes: drafted by `svt ingest`, pauses shortened by `svt tighten`.',
           '# The original is beside this file as takes.untightened.toml. Set keep = true on a',
           '# take to leave it as one piece the next time tighten runs.', '', '[clips]']
  for name, clip in raw.get('clips', {}).items():
    fields = ', '.join(f'{k} = {json.dumps(v)}' for k, v in clip.items())
    lines.append(f'{name} = {{ {fields} }}')
  for take, pieces in blocks:
    for n, (a, b) in enumerate(pieces):
      lines += ['', '[[take]]', f'beat = "{take["beat"]}"', f'clip = "{take["clip"]}"', f'in = {a:.3f}', f'out = {b:.3f}']
      for key in ('focus_x', 'focus_y', 'zoom', 'shrink'):
        if key in take:
          lines.append(f'{key} = {take[key]}')
      note = take.get('note', '') if n == 0 else f'pause cut {n}'
      if note:
        lines.append(f'note = {json.dumps(re.sub(r"\s+", " ", note))}')
  return '\n'.join(lines) + '\n'
