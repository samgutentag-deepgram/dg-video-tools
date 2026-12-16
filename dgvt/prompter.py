"""The Elgato Prompter paste (Camera Hub, Text Mode) from a script, in the format validated on
a practice run 2026-09-11. It replaces the standalone to-prompter.py.

One Camera Hub chapter per spoken stretch. Chapters are separated by one blank line, which is
what Camera Hub splits on. Each chapter is a bracketed line with the time and what is on screen,
then the words on one line:

    [0:36 · lower third: terminal tag]
    or as a little terminal with what it prints.

    [0:52 · PLAY · Kai reads one line]

The bracketed line is not read aloud. A chapter with no words is a place to stop and stay
quiet while something plays. A `[CUE · ...]` line or a cue block changes the bracketed line for
the words after it; a cue block shows its short name, not its settings.

`by_section` joins every spoken stretch of a section into one chapter, for a presenter who reads a
section through rather than graphic by graphic. A playback still splits it: the words before, a
stop chapter that says how long to stay quiet, then the words after.

The words come from the same parser `dgvt plan` uses, so only spoken text reaches the glass:
the Prompter blockquote of a prompter piece, the Spoken blockquote of a beat, the blockquote of
a role section. Backticks, bold, italics and links are stripped, because they would land on the
glass as literal characters. Lines starting `>>` are review notes and never reach it.
"""
import re

from . import cueblock
from . import script as script_mod

WPM = 200
PLAY_SECONDS = 4.0
# the block field that says most about what is on screen, first match wins
WORD_FIELDS = ('name', 'title', 'message', 'quote', 'heading', 'command', 'label', 'descriptor', 'caption')
SKIP_FIELDS = {'category', 'type', 'url', 'site', 'breadcrumb', 'number', 'seconds', 'window_title'}


def clean(text):
  """Strip markdown that would otherwise land on the glass as literal characters."""
  text = re.sub(r'`([^`]*)`', r'\1', text)
  text = re.sub(r'\*\*([^*]*)\*\*', r'\1', text)
  text = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'\1', text)
  text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)
  text = text.replace('—', ',').replace('–', '-')
  return re.sub(r'\s+', ' ', text).strip()


def cue_label(text):
  """What a cue shows in the bracketed line: a block's short name and its first words, or the
  one-line cue as written."""
  fields = cueblock.decode(text)
  if fields is None:
    return clean(text)
  head = text.partition(cueblock.MARK)[0]
  keys = [k for k in WORD_FIELDS if k in fields] + [k for k in fields if k not in cueblock.NOT_TEXT]
  words = [str(fields[k]).strip() for k in keys
           if k not in SKIP_FIELDS and isinstance(fields[k], str) and fields[k].strip()]
  return clean(f'{head}: "{words[0]}"' if words else head)


def fmt_time(seconds):
  seconds = max(0, int(round(seconds)))
  return f'{seconds // 60}:{seconds % 60:02d}'


def chapters(beats, wpm=WPM, play_seconds=PLAY_SECONDS):
  """[{time, cue, text, section}] for every spoken stretch and every playback."""
  out = []
  clock = 0.0
  for beat in beats:
    start = clock
    cue = clean(beat['cue']) or 'to camera'
    pending_play = None
    parts = list(beat['parts'])
    # a playback at the very top of a section rides on its first bracketed line
    if parts and parts[0]['type'] == 'play':
      pending_play = clean(parts.pop(0)['text'])
    for part in parts:
      if part['type'] == 'cue':
        cue = cue_label(part['text']) or cue
        continue
      if part['type'] == 'play':
        what = clean(part['text'])
        out.append({'time': clock, 'cue': f'PLAY · {what}' if what else 'PLAY', 'text': '',
                    'section': beat['title']})
        clock += play_seconds
        continue
      text = clean(part['text'])
      if not text:
        continue
      label = ' · '.join(p for p in (f'PLAY · {pending_play}' if pending_play else None, cue) if p)
      pending_play = None
      out.append({'time': clock, 'cue': label, 'text': text, 'section': beat['title']})
      clock += len(text.split()) * 60.0 / wpm
    # the section heading's length, when it has one, sets where the next section starts
    clock = max(clock, start + (beat['est'] or 0))
  return out


def by_section(chs, play_seconds=PLAY_SECONDS):
  """One chapter per section, split only where something plays."""
  out = []
  for c in chs:
    if not c['text']:
      out.append({**c, 'cue': f"STOP · {c['cue']} · stay quiet {play_seconds:g} s",
                  'text': '(pause while it plays)'})
      continue
    prev = out[-1] if out else None
    if prev and prev['section'] == c['section'] and not prev['cue'].startswith('STOP'):
      prev['text'] += ' ' + c['text']
    else:
      out.append({**c, 'cue': c['section']})
  return out


def render(chs, plain=False):
  """The paste. `plain` leaves out the bracketed lines and the playbacks: words only."""
  blocks = []
  for c in chs:
    if plain:
      if c['text'] and not c['cue'].startswith('STOP'):
        blocks.append(c['text'])
      continue
    head = f"[{fmt_time(c['time'])} · {c['cue']}]"
    blocks.append(f"{head}\n{c['text']}" if c['text'] else head)
  return '\n\n'.join(blocks) + '\n'


def problems(chs, beats):
  found = []
  spoken = {c['section'] for c in chs if c['text']}
  for beat in beats:
    if beat['title'] not in spoken:
      found.append(f'{beat["title"]}: nothing to say. A beat reads its **Spoken:** blockquote, '
                   'a prompter piece its **Prompter:** one.')
  for c in chs:
    if re.search(r'[`*#\[\]]', c['text']):   # underscores are fine: speech_id reads off the glass
      found.append(f'decorative characters survived in: {c["text"][:50]}')
  return found


def report(chs, beats, wpm=WPM):
  lines = []
  total = 0
  for i, c in enumerate(chs, 1):
    n = 0 if c['cue'].startswith('STOP') else len(c['text'].split())
    total += n
    kind = 'stop here' if not c['text'] or c['cue'].startswith('STOP') else f'{n:3d} words'
    lines.append(f"  {i:2d}  [{fmt_time(c['time'])}]  {kind}  {c['cue'][:60]}")
  end = chs[-1]['time'] + len(chs[-1]['text'].split()) * 60.0 / wpm if chs else 0
  lines.append(f'\n  {len(chs)} chapters, {total} spoken words, about {fmt_time(end)} at {wpm} words a minute')
  lines += [f'  !! {p}' for p in problems(chs, beats)]
  return '\n'.join(lines)


def build(text, wpm=WPM, play_seconds=PLAY_SECONDS, by='stretch'):
  """(chapters, beats) for a script's text. `by` is 'stretch' (a chapter per graphic) or 'section'."""
  beats = script_mod.parse(text)
  if not beats:
    raise SystemExit('no sections found. Headings look like `## [P] Title · 0:00-0:06` or `## CAMERA · Title`.')
  chs = chapters(beats, wpm=wpm, play_seconds=play_seconds)
  return (by_section(chs, play_seconds) if by == 'section' else chs), beats
