"""Parse a tts-video-series style script.md into beats.

A beat is one `## [P]` or `## [B]` section. [P] sections read the Prompter blockquote
verbatim; [B] sections read the Spoken blockquote. Inside either, `[PLAY · ...]` marks
something that runs on screen and `[CUE · ...]` marks a change of direction. A ```cue section
block with `short-only: yes` marks a section that is recorded but only ever cut into shorts.
"""
import re

from . import cueblock

HEADING = re.compile(r'^##\s*\[(?P<kind>[PB])\]\s*(?P<title>[^·]+?)\s*(?:·\s*(?P<start>\d+:\d{2})\s*(?:-|to)\s*(?P<end>\d+:\d{2}))?\s*(?:·.*)?$')
# jev-lab style: `## CAMERA &middot; cold open`, `## SCREEN · the loud room`, `## BROLL · ...`
ROLE_HEADING = re.compile(r'^##\s*(?P<role>CAMERA|SCREEN|B-?ROLL)\s*(?:·|&middot;)\s*(?P<title>.+?)\s*$', re.I)
ROLE_KIND = {'CAMERA': ('C', 'face'), 'SCREEN': ('S', 'screen'), 'BROLL': ('R', 'broll'), 'B-ROLL': ('R', 'broll')}
# blockquote paragraphs that are production notes, not lines to say
NOTE = re.compile(r'^(NOTE|DECIDED|OPTION|TODO)\b', re.I)
INLINE = re.compile(r'^\[(?P<what>PLAY|CUE)\s*·\s*(?P<body>.*)\]$')
WORDS_PER_SECOND = 2.6

# cue phrase -> angle name. First match in the cue line is the primary angle.
CUE_ANGLES = [
  (re.compile(r'to camera|face|talking head', re.I), 'face'),
  (re.compile(r'terminal', re.I), 'terminal'),
  (re.compile(r'code|editor|\.py\b|\.ts\b|\.js\b', re.I), 'editor'),
  (re.compile(r'browser|website|docs page', re.I), 'browser'),
  (re.compile(r'screen|demo', re.I), 'screen'),
  (re.compile(r'wide', re.I), 'wide'),
  (re.compile(r'b-?roll|cutaway', re.I), 'broll'),
]


def _seconds(stamp):
  minutes, seconds = stamp.split(':')
  return int(minutes) * 60 + int(seconds)


def _primary_angle(cue, default='face'):
  hits = []
  for pattern, letter in CUE_ANGLES:
    match = pattern.search(cue or '')
    if match:
      hits.append((match.start(), letter))
  return min(hits)[1] if hits else default


def parse_title(text):
  for line in text.splitlines():
    if line.startswith('# '):
      title = line[2:].strip()
      return title.split(':', 1)[1].strip() if ':' in title else title
  return 'Untitled'


def parse(text):
  beats = []
  current = None
  block = None
  skipping = False
  in_cue = False
  fence = None   # (category, body lines, line number) while inside a ```cue block
  for number, raw in enumerate(text.splitlines(), start=1):
    line = raw.rstrip()
    inner = line[1:].strip() if line.startswith('>') else line.strip()
    if fence is not None:
      if inner.startswith('```') and fence[0].lower() == cueblock.SECTION:
        if current is None:
          raise SystemExit(f'script line {fence[2]}: cue section goes inside a section, under its heading')
        try:
          found = cueblock.parse_section(fence[1])
          for angle, shots in found.pop('shots', {}).items():
            current.setdefault('shots', {}).setdefault(angle, []).extend(shots)
          current.update(found)
        except cueblock.BlockError as error:
          raise SystemExit(f'script line {fence[2]}: {error}')
        fence = None
      elif inner.startswith('```'):
        try:
          fields = cueblock.parse_body(fence[0], fence[1])
          cueblock.resolve(fields)
        except cueblock.BlockError as error:
          raise SystemExit(f'script line {fence[2]}: {error}')
        if current is not None and block in ('any', 'prompter' if current['kind'] == 'P' else 'spoken'):
          current['parts'].append({'type': 'cue', 'text': cueblock.encode(fields)})
        fence = None
      else:
        fence[1].append(inner)
      continue
    if line.startswith('>') and inner.startswith('>'):
      continue   # review notes beside the spoken text (`>> TODO:`), never read or pasted
    opened = cueblock.FENCE.match(inner)
    if opened:
      fence = (opened['category'], [], number)
      in_cue = False
      continue
    heading = HEADING.match(line)
    role = ROLE_HEADING.match(line)
    if heading:
      current = {
        'kind': heading['kind'],
        'title': heading['title'].strip(),
        'cue': '',
        'parts': [],
        'est': None,
        'angle': None,
      }
      if heading['start'] and heading['end']:
        current['est'] = float(_seconds(heading['end']) - _seconds(heading['start']))
      beats.append(current)
      block = None
      continue
    if role:
      kind, angle = ROLE_KIND[role['role'].upper()]
      current = {'kind': kind, 'title': role['title'].strip(), 'cue': '', 'parts': [],
                 'est': None, 'angle': angle}
      beats.append(current)
      block = 'any'
      skipping = False
      continue
    if line.startswith('## ') or line.startswith('# '):
      current = None
      continue
    if current is None:
      continue
    if block == 'any':
      # role-style sections: every blockquote line is spoken, except NOTE/DECIDED paragraphs
      # and a bold direction line, which becomes the cue
      if line.startswith('**') and not current['cue']:
        current['cue'] = line.replace('**', '').strip()
        in_cue = True
        continue
      if in_cue and line.strip() and not line.startswith('>'):
        current['cue'] += ' ' + line.replace('**', '').strip()
        continue
      in_cue = False
      if not line.startswith('>'):
        skipping = False
        continue
      content = line[1:].strip()
      if not content:
        skipping = False
        continue
      if NOTE.match(content):
        skipping = True
      if skipping:
        continue
      if current['parts'] and current['parts'][-1]['type'] == 'say':
        current['parts'][-1]['text'] += ' ' + content
      else:
        current['parts'].append({'type': 'say', 'text': content})
      continue
    if line.strip() == '---':
      current = None
      continue
    if line.startswith('**Cue:**'):
      current['cue'] = line.split('**Cue:**', 1)[1].strip()
      continue
    if line.startswith('**Prompter:**'):
      block = 'prompter'
      continue
    if line.startswith('**Spoken'):   # "**Spoken:**" or an older "**Spoken draft (96 words):**"
      block = 'spoken'
      current['parts'] = []
      continue
    if not line.startswith('>'):
      continue
    wanted = 'prompter' if current['kind'] == 'P' else 'spoken'
    if block != wanted:
      continue
    content = line[1:].strip()
    if not content:
      continue
    inline = INLINE.match(content)
    if inline:
      current['parts'].append({'type': inline['what'].lower(), 'text': inline['body'].strip()})
    elif current['parts'] and current['parts'][-1]['type'] == 'say':
      current['parts'][-1]['text'] += ' ' + content
    else:
      current['parts'].append({'type': 'say', 'text': content})

  if fence is not None:
    raise SystemExit(f'script line {fence[2]}: cue {fence[0]} has no closing ```')
  out = []
  for number, beat in enumerate(beats, start=1):
    words = sum(len(p['text'].split()) for p in beat['parts'] if p['type'] == 'say')
    est = beat['est'] or round(words / WORDS_PER_SECOND, 1)
    out.append({
      'id': f"{beat['kind']}{number:02d}",
      'kind': beat['kind'],
      'title': beat['title'],
      'cue': beat['cue'],
      'primary': beat['angle'] or _primary_angle(beat['cue']),
      'est': est,
      'parts': beat['parts'],
      'short_only': beat.get('short_only', False),
      'shots': beat.get('shots', {}),
    })
  return out
