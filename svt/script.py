"""Parse a tts-video-series style script.md into beats.

A beat is one `## [P]` or `## [B]` section. [P] sections read the Prompter blockquote
verbatim; [B] sections read the Spoken blockquote. Inside either, `[PLAY · ...]` marks
something that runs on screen and `[CUE · ...]` marks a change of direction.
"""
import re

HEADING = re.compile(r'^##\s*\[(?P<kind>[PB])\]\s*(?P<title>[^·]+?)\s*(?:·\s*(?P<start>\d+:\d{2})\s*-\s*(?P<end>\d+:\d{2}))?\s*(?:·.*)?$')
INLINE = re.compile(r'^\[(?P<what>PLAY|CUE)\s*·\s*(?P<body>.*)\]$')
WORDS_PER_SECOND = 2.6

# cue phrase -> angle letter. First match in the cue line is the primary angle.
CUE_ANGLES = [
  (re.compile(r'to camera|face|talking head', re.I), 'A'),
  (re.compile(r'screen|terminal|code|editor|browser|demo', re.I), 'S'),
  (re.compile(r'wide', re.I), 'W'),
  (re.compile(r'b-?roll|cutaway', re.I), 'B'),
]


def _seconds(stamp):
  minutes, seconds = stamp.split(':')
  return int(minutes) * 60 + int(seconds)


def _primary_angle(cue, default='A'):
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
  for raw in text.splitlines():
    line = raw.rstrip()
    heading = HEADING.match(line)
    if heading:
      current = {
        'kind': heading['kind'],
        'title': heading['title'].strip(),
        'cue': '',
        'parts': [],
        'est': None,
      }
      if heading['start'] and heading['end']:
        current['est'] = float(_seconds(heading['end']) - _seconds(heading['start']))
      beats.append(current)
      block = None
      continue
    if current is None:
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
    if line.startswith('**Spoken:**'):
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

  counts = {'P': 0, 'B': 0}
  out = []
  for number, beat in enumerate(beats, start=1):
    counts[beat['kind']] += 1
    words = sum(len(p['text'].split()) for p in beat['parts'] if p['type'] == 'say')
    est = beat['est'] or round(words / WORDS_PER_SECOND, 1)
    out.append({
      'id': f"{beat['kind']}{number:02d}",
      'kind': beat['kind'],
      'title': beat['title'],
      'cue': beat['cue'],
      'primary': _primary_angle(beat['cue']),
      'est': est,
      'parts': beat['parts'],
    })
  return out
