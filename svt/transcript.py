"""Read the edit back as text: what the cut actually says, section by section.

Works offline from the shot list, takes.toml and ingest's transcripts, so a cut can be
checked for flow before Resolve is touched. ` / ` marks a jump cut inside a section.
"""
import json
import pathlib

from . import paths
from . import shorts as sh


def _words_by_path(data):
  path = paths.of(data).ingest / 'clips.json'
  if not path.is_file():
    return {}
  return {c['path']: c['words'] for c in json.loads(path.read_text())}


def _audio_angle(data, beat, takes):
  recorded = [a for (b, a) in takes if b == beat['id']]
  voiced = [a for a, v in data['angles'].items() if v.get('audio')]
  if beat['primary'] in voiced and beat['primary'] in recorded:
    return beat['primary']
  return next((a for a in voiced if a in recorded), None)


def section_words(data, beat, takes, words_by_path):
  """Words heard in a section's cut, timed from its start, with jump-cut markers."""
  angle = _audio_angle(data, beat, takes)
  if angle is None:
    return None, []
  out, offset = [], 0.0
  for index, seg in enumerate(takes[(beat['id'], angle)]):
    start, end = seg['in'], seg['out']
    if start is None:
      return angle, [{'w': '[whole take, trimmed at assembly]', 'start': 0, 'end': 0}]
    heard = [w for w in words_by_path.get(seg['file'], []) if start <= w['start'] and w['end'] <= end + 0.05]
    for n, word in enumerate(heard):
      out.append({'w': word['w'], 'start': offset + word['start'] - start, 'end': offset + word['end'] - start,
                  'cut': index > 0 and n == 0})
    offset += end - start
  return angle, out


def _join(words, fixes=None):
  if fixes:
    words = sh.apply_fixes(words, fixes)
  return ' '.join(('/ ' if w.get('cut') else '') + w['w'] for w in words)


def long_form(data, takes):
  words_by_path = _words_by_path(data)
  lines, total = [], 0.0
  from .shotlist import long_video
  beats = long_video(data, data['beat'])   # short-only sections never play in the long video
  ids = [b['id'] for b in beats]
  after = data['bumpers'].get('opener_after') if data['bumpers'].get('opener_after') in ids else ids[0]
  for beat in beats:
    if lines and lines[-1] == '' and data['bumpers'].get('opener') and lines[-3].startswith(f'## {after} '):
      lines += ['## [title card: opener bumper, AI voice]', '']
    angle, words = section_words(data, beat, takes, words_by_path)
    if angle is None:
      lines.append(f'## {beat["id"]} {beat["title"]}  [no take: placeholder and scratch read, ~{beat["est"]:.0f}s]')
      total += beat['est']
      continue
    length = words[-1]['end'] if words else 0.0
    total += length
    lines += [f'## {beat["id"]} {beat["title"]}  [{angle}, {length:.1f}s]',
              _join(words, data['video'].get('caption_fixes')), '']
  lines.append(f'about {total:.0f}s')
  return '\n'.join(lines)


def shorts_text(data, takes, shorts_list):
  words_by_path = _words_by_path(data)
  beats = {b['id']: b for b in data['beat']}
  lines = []
  for short in shorts_list:
    pieces, seconds = [], 0.0
    for spec in short['piece']:
      beat = beats[spec['section']]
      _, words = section_words(data, beat, takes, words_by_path)
      if not words:
        pieces.append(f'[{spec["section"]}: no real narration]')
        continue
      first = sh._find(words, spec['from']) if spec.get('from') else words[0]
      last = sh._find(words, spec['to'], after=first['start'] if first else 0, last=True) if spec.get('to') else words[-1]
      if not first or not last:
        pieces.append(f'[{spec["section"]}: phrase not found: {spec.get("from") or spec.get("to")}]')
        continue
      chosen = [w for w in words if first['start'] - 0.01 <= w['start'] and w['end'] <= last['end'] + 0.01]
      seconds += last['end'] - first['start'] + 0.47
      pieces.append(f'[{spec["section"]}] ' + _join(chosen, data['video'].get('caption_fixes')))
    lines += [f'## short {short["id"]}  ~{seconds:.1f}s  {short.get("headline", "")}',
              f'why: {short.get("why", "")}', *pieces, '']
  return '\n'.join(lines)
