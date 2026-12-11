"""Rewrite a script's one-line cues as fenced cue blocks.

    python3 -m dgvt.convert_cues script.md > script-blocks.md
    python3 -m dgvt.convert_cues --note script.md   # each block notes the one-line cue it replaced

Every `[CUE · ...]` line that dgvt renders becomes a block that renders the same template with the
same values; the converter checks that for each one and stops if any differ. Fields equal to the
template default, or to what dgvt fills on its own, stay out of the block. Cues dgvt doesn't render
as a template (shorts-only cues, angle notes) stay as they are.
"""
import pathlib
import re
import sys

from . import cueblock, graphics

LINE = re.compile(r'^(?P<quote>>\s?)?\[CUE\s*·\s*(?P<body>.*)\]\s*$')
# a stand-in video: its title marks values that came from the video, which dgvt fills
PROBE = {'id': 'convert', 'title': '⁣video title⁣', 'out': '/nonexistent/dgvt-convert/edit'}


def _official(template):
  return template == graphics.OFFICIAL_INTRO


def block_for(text, sequence=0):
  """(block text, None) for one cue's text, or (None, reason) when it stays a one-line cue."""
  cue = {'type': 'cue', 'text': text}
  template, variables = graphics.spec(cue, PROBE, sequence)
  if template is None:
    return None, variables
  low = text.lower()
  if _official(template):
    block = cueblock.write('intro/official')
  elif template in graphics.TRANSITIONS and low.startswith('transition'):
    # dgvt takes turns between the transition styles; a block with no type does the same
    block = cueblock.write('transition')
  else:
    declared = {v['id']: v.get('default') for v in cueblock.declared(template) or []}
    fills = graphics._block_fills(template, PROBE)
    side = ''
    values = dict(variables)
    if template.startswith(cueblock.SIDED) and values.get('x') == -1:
      side = 'centered'
      values.pop('x', None)
      values.pop('y', None)
      values.pop('bottom', None)
    keep = {}
    for key, value in values.items():
      if key in ('media', 'backdrop') and value:
        # keep the path as the script wrote it, so the block stays portable
        written = re.findall(r'"([^"]*)"', text)
        value = next((w for w in written if graphics._media_path(w) == pathlib.Path(value)), value)
      if key in fills:
        if value == fills[key]:
          continue
      elif key in declared and _same(value, declared[key]):
        continue
      keep[key] = value
    block = cueblock.write(template, keep, side)
  # the check: the block must render exactly what the one-line cue renders
  fields = cueblock.parse_body(block.split('\n')[0].split()[-1], block.split('\n')[1:-1])
  again = graphics.spec({'type': 'cue', 'text': cueblock.encode(fields)}, PROBE, sequence)
  if effective(*again) != effective(template, variables):
    raise SystemExit(f'cue "{text}": the block renders {again}, the one-line cue {(template, variables)}')
  return block, None


def effective(template, variables):
  """What a template renders with: its defaults under the values given, numbers as numbers."""
  if template is None or template.startswith('file:'):
    return template, variables
  out = {v['id']: v.get('default') for v in cueblock.declared(template) or []}
  out.update(variables)
  return template, {k: (float(v) if isinstance(v, (int, float)) else v) for k, v in out.items()}


def _same(a, b):
  try:
    return float(a) == float(b)
  except (TypeError, ValueError):
    return str(a) == str(b)


def convert(text, note=False):
  out, kept, transitions = [], [], 0
  for line in text.splitlines():
    match = LINE.match(line)
    if not match:
      out.append(line)
      continue
    body = match['body'].strip()
    block, why = block_for(body, transitions)
    if block is None:
      out.append(line)
      kept.append((body, why))
      continue
    if body.lower().startswith('transition'):
      transitions += 1
    lines = block.split('\n')
    if note:
      lines.insert(1, f'# was: [CUE · {body}]')
    out.extend(lines)
  return '\n'.join(out) + ('\n' if text.endswith('\n') else ''), kept


def main(argv=None):
  args = list(argv if argv is not None else sys.argv[1:])
  note = '--note' in args
  args = [a for a in args if a != '--note']
  if len(args) != 1:
    sys.exit('usage: python3 -m dgvt.convert_cues [--note] script.md > script-blocks.md')
  text, kept = convert(pathlib.Path(args[0]).read_text(), note)
  sys.stdout.write(text)
  for body, why in kept:
    print(f'kept as a one-line cue: [CUE · {body}] ({why})', file=sys.stderr)


if __name__ == '__main__':
  main()
