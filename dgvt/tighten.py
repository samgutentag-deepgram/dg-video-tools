"""Tighten: shorten the long pauses inside each section of a drafted takes.toml.

Reading a script with graphics in mind leaves long pauses: Sam waits where a card or a played
clip will go. This cuts each pause down to what the moment needs, in the silence, so the cut
never lands on a word:

  a plain pause          0.7 s, or [video] pause in the shot list for this video (RULES 12)
  a [PLAY] clip          the clip's length plus a little air
  a full-screen insert   its own hold (graphics.hold_seconds)

A pause shorter than its hold is kept whole and padded with a freeze of the frame where it is
padded, so the clip or insert never runs over the next line. A freeze, not a replay of the quiet
frames: a replay jumps the head back to where it was a second ago, which shows around a card's
fades. The freezes are short clips in ingest/holds/, each its own clip in takes.toml. Each section
becomes several [[take]] blocks, the jump cuts dgvt already plays in order.
"""
import json
import pathlib
import re
import subprocess
import tomllib

from . import paths
from .config import load_brand
from .graphics import hold_seconds, time_cues

PLAIN = float(load_brand()['cuts']['pause'])   # brand.toml [cuts] pause, unless the shot list's [video] pause says otherwise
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
  """(in, out) pieces for one section, and ('hold', at, seconds) for a freeze of the frame at
  `at`. cues_at: [(seconds in the clip, hold)]. after_last and before_first: where the next and
  previous spoken words are, the silence a section may use."""
  inside = [w for w in words if start <= w['start'] and w['end'] <= end + 0.05]
  if not inside:
    return [(start, end)]
  gaps = [(inside[i]['end'], inside[i + 1]['start']) for i in range(len(inside) - 1)]

  def hold_in(a, b, last=False):
    # cues in the same pause play one after another (two [PLAY] clips back to back), so their holds add up
    return sum(h for t, h in cues_at if a - 0.05 <= t <= (b if not last else a) + 0.05)

  first, last = inside[0], inside[-1]
  out, cursor = [], max(before_first + 0.05, first['start'] - LEAD, start - 0.2)
  for a, b in gaps:
    need = hold_in(a, b)
    want = need + 0.4 if need else plain
    raw = b - a
    # a held pause can run a little long rather than add a cut; a plain one can't, RULES 12
    if raw <= want + (0.3 if need else 0.05):
      if need and raw < want - 0.1:
        middle = (a + b) / 2
        out.append((cursor, middle))
        out.append(('hold', middle, want - raw))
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
    out.append(('hold', stop, want - room))
  pieces = []
  for piece in out:
    if piece[0] == 'hold':
      if piece[2] > 0.05:
        pieces.append(('hold', round(piece[1], 3), round(piece[2], 3)))
    elif piece[1] - piece[0] > 0.05:
      pieces.append((round(piece[0], 3), round(piece[1], 3)))
  return pieces


def freeze(source, at, seconds, out_dir):
  """A clip of `source`'s frame at `at` seconds, held for `seconds`, with a silent mono track.
  The source's size, rate and color tags, so it cuts in without a shift; H.264, since a still
  frame compresses to almost nothing and ProRes would spend 100 MB a second on it."""
  out_dir.mkdir(parents=True, exist_ok=True)
  out = out_dir / f'{pathlib.Path(source).stem}-{at:.3f}-{seconds:.3f}.mov'
  if out.is_file():
    return out
  info = json.loads(subprocess.run(
    ['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
     'stream=r_frame_rate,color_space,color_primaries,color_transfer,color_range', '-of', 'json', str(source)],
    capture_output=True, text=True, check=True).stdout)['streams'][0]
  tags = []
  for flag, key in (('-colorspace', 'color_space'), ('-color_primaries', 'color_primaries'),
                    ('-color_trc', 'color_transfer'), ('-color_range', 'color_range')):
    if info.get(key) and info[key] != 'unknown':
      tags += [flag, info[key]]
  partial = out.with_suffix('.partial.mov')
  subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-ss', f'{at:.3f}', '-i', str(source),
                  '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono', '-map', '0:v:0', '-map', '1:a',
                  '-vf', f'trim=end_frame=1,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={seconds + 1:.3f}',
                  '-r', info['r_frame_rate'], '-t', f'{seconds:.3f}', '-c:v', 'libx264', '-crf', '12',
                  '-tune', 'stillimage', '-pix_fmt', 'yuv420p', *tags, '-c:a', 'pcm_s16le', str(partial)], check=True)
  partial.rename(out)
  return out


def tighten(data, takes_path, vertical=False):
  """Rewrite takes.toml with each section's pauses cut down. Returns [(beat, before s, after s)]."""
  takes_path = pathlib.Path(takes_path)
  project = paths.of(data)
  project_dir = project.root
  raw = tomllib.loads(takes_path.read_text())
  clips = raw.get('clips', {})
  for clip in clips.values():
    if 'file' in clip:
      clip['file'] = str(project.resolve(clip['file']))
  heard = {c['path']: c['words'] for c in json.loads((project.ingest / 'clips.json').read_text())}
  plays = plays_of(data, project_dir)
  parts = {b['id']: b.get('part', []) for b in data['beat']}
  plain = float(data['video'].get('pause', PLAIN))
  # a short-only section (D23) only ever plays in a short, so its pauses are held for 9:16 cards
  short = {b['id'] for b in data['beat'] if b.get('short_only')}
  report, blocks, seen = [], [], set()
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
    # a section cut into several takes: each cue belongs to the take that said the line before
    # it, and a cue that opens the section to the section's first take only
    first = take['beat'] not in seen
    seen.add(take['beat'])
    cues = [c for c in cues if c.get('anchored', True) and (first or not c.get('opens'))]
    cues_at = [(start + c['offset'], hold_seconds(c, plays, vertical or take['beat'] in short)) for c in cues]
    pieces = []
    for piece in segments(words, start, end, [c for c in cues_at if c[1] > 0], after, before, plain):
      if piece[0] == 'hold':
        path = str(freeze(clip['file'], piece[1], piece[2], project.ingest / 'holds'))
        name = next((k for k, c in clips.items() if c['file'] == path), None)
        if name is None:
          name = f'{take["clip"]}h{sum(1 for k in clips if k.startswith(take["clip"] + "h")) + 1}'
          clips[name] = {'angle': take.get('angle') or clip.get('angle'), 'file': path}
        pieces.append((0.0, piece[2], name))
      else:
        pieces.append(piece)
    blocks.append((take, pieces))
    report.append((take['beat'], end - start, sum(p[1] - p[0] for p in pieces)))
  blocks, clamped = _clamp(blocks, clips)
  back_up(takes_path)
  for clip in clips.values():
    if 'file' in clip:
      clip['file'] = project.rel(clip['file'])
  takes_path.write_text(_write(raw, blocks))
  for beat, seconds in clamped:
    print(f'  {beat}: started {seconds:.2f}s inside the take before it, so it now starts where that one ends')
  return report


TIGHTENED = 'pauses shortened by `dgvt tighten`'


def back_up(takes_path):
  """Keep the untightened takes beside the file. A takes file tighten already wrote is never the
  original, so running tighten again keeps the first backup instead of overwriting it."""
  backup = takes_path.with_suffix('.untightened.toml')
  current = takes_path.read_text()
  if TIGHTENED not in current or not backup.exists():
    backup.write_text(current)
  return backup


def _clamp(blocks, clips):
  """Pieces of back-to-back sections from one recording, clamped so none replays the end of the
  one before it (assemble.clamp_overlaps). A freeze is its own clip, so it is never clamped."""
  from .assemble import clamp_overlaps
  entries = []
  for b, (take, pieces) in enumerate(blocks):
    for n, piece in enumerate(pieces):
      name = piece[2] if len(piece) > 2 else take['clip']
      entries.append({'file': name, 'angle': take.get('angle') or clips.get(name, {}).get('angle'),
                      'in': piece[0], 'out': piece[1], 'at': (b, n)})
  fixed = clamp_overlaps(entries)
  out = [(take, list(pieces)) for take, pieces in blocks]
  for n, _ in fixed:
    b, i = entries[n]['at']
    out[b][1][i] = (entries[n]['in'],) + tuple(out[b][1][i][1:])
  return out, [(blocks[entries[n]['at'][0]][0]['beat'], seconds) for n, seconds in fixed]


def _write(raw, blocks):
  lines = [f'# Takes: drafted by `dgvt ingest`, {TIGHTENED}.',
           '# The original is beside this file as 04-takes.untightened.toml. Set keep = true on a',
           '# take to leave it as one piece the next time tighten runs.', '', '[clips]']
  for name, clip in raw.get('clips', {}).items():
    fields = ', '.join(f'{k} = {json.dumps(v)}' for k, v in clip.items())
    lines.append(f'{name} = {{ {fields} }}')
  for take, pieces in blocks:
    for n, piece in enumerate(pieces):
      a, b = piece[:2]
      name = piece[2] if len(piece) > 2 else take['clip']
      lines += ['', '[[take]]', f'beat = "{take["beat"]}"', f'clip = "{name}"', f'in = {a:.3f}', f'out = {b:.3f}']
      for key in ('focus_x', 'focus_y', 'zoom', 'shrink'):
        if key in take:
          lines.append(f'{key} = {take[key]}')
      note = take.get('note', '') if n == 0 else 'freeze' if len(piece) > 2 else f'pause cut {n}'
      if note:
        lines.append(f'note = {json.dumps(re.sub(r"\s+", " ", note))}')
  # screen inserts play over the picture at their words: tighten leaves them as they are
  for insert in raw.get('insert', []):
    lines += ['', '[[insert]]'] + [f'{k} = {json.dumps(v)}' for k, v in insert.items()]
  return '\n'.join(lines) + '\n'
