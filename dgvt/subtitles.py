"""Sidecar subtitles: a timed .srt beside a rendered video, transcribed with Deepgram.

Every upload master gets one (dgvt render-out), so the video ships with captions a platform
can show and a viewer can turn on. Words come from Nova-3 with the project's keyterms, then
the project's caption_fixes turn spoken forms into written ones ("Nova three" to "Nova-3").
"""
import re
from pathlib import Path

from . import ingest
from .config import deepgram_key
from .shorts import apply_fixes

PAUSE = 0.6
MAX_SECONDS = 6.0


def ends_sentence(word):
  """A word that closes a sentence. An initialism with periods ("U.S.", "e.g.") does not, or the
  caption would break between "U.S." and "endpoint"."""
  return bool(re.search(r'[.?!]$', word)) and not re.fullmatch(r'(?:[A-Za-z]\.){2,}', word)


def blocks(words, line=42):
  """Caption blocks as lists of lines, each a list of words: fill a line to `line` characters,
  then a second, then start a new block. A sentence end, a pause or 6 seconds ends one early."""
  out, lines = [], [[]]

  def close():
    nonlocal lines
    if lines[0]:
      out.append([ln for ln in lines if ln])
    lines = [[]]

  for w in words:
    first = lines[0][0] if lines[0] else None
    if first and (w['end'] - first['start'] > MAX_SECONDS or w['start'] - lines[-1][-1]['end'] > PAUSE):
      close()
    current = lines[-1]
    if current and len(' '.join(x['w'] for x in current + [w])) > line:
      if len(lines) == 2:
        close()
      else:
        lines.append([])
    lines[-1].append(w)
    if ends_sentence(w['w']) and sum(len(ln) for ln in lines) >= 3:
      close()
  close()
  return out


def write_srt(found, path):
  """Write caption blocks as SRT. A caption never runs into the next one."""
  def stamp(t):
    ms = int(round(max(0.0, t) * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
  rows = []
  for i, block in enumerate(found):
    start, end = block[0][0]['start'], block[-1][-1]['end'] + 0.25
    if i + 1 < len(found):
      end = min(end, found[i + 1][0][0]['start'] - 0.02)
    rows += [str(i + 1), f'{stamp(start)} --> {stamp(end)}',
             '\n'.join(' '.join(w['w'] for w in ln) for ln in block), '']
  Path(path).write_text('\n'.join(rows))


def sidecar(video, data, cache, vertical=False):
  """Transcribe `video` and write `<video>.srt` beside it. Returns (path, caption count)."""
  video = Path(video)
  result = ingest.transcribe(video, 0, deepgram_key(), Path(cache), data['video'].get('keyterms', []))
  words = apply_fixes(result['words'], data['video'].get('caption_fixes', {}))
  found = blocks(words, line=32 if vertical else 42)
  out = video.with_suffix('.srt')
  write_srt(found, out)
  return out, len(found)
