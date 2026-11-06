"""The shot list: the one file a video's template is built from.

`svt plan` writes a first draft from a script.md. Edit it by hand after that: change a
beat's primary angle, its estimated length, the angles, or the bumpers. Every other
command reads it.
"""
import json
import pathlib
import re
import tomllib

from . import script

DEFAULT_ANGLES = {
  'A': {'name': 'Face cam', 'source': 'OBS Branch Output, camera', 'vertical': 'fill', 'audio': True},
  'S': {'name': 'Screen', 'source': 'OBS Branch Output, display at 4K', 'vertical': 'fill', 'audio': False},
  'W': {'name': 'Wide', 'source': 'Second camera, loose framing', 'vertical': 'skip', 'audio': False},
}


def _q(value):
  return json.dumps(value, ensure_ascii=False)


def _slug(text):
  return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')


def plan(script_path, video_id=None, out_dir=None, opener=None, closer=None, angles=None):
  script_path = pathlib.Path(script_path).resolve()
  text = script_path.read_text()
  title = script.parse_title(text)
  beats = script.parse(text)
  if not beats:
    raise SystemExit(f'No ## [P] or ## [B] sections found in {script_path}')
  folder = script_path.parent.name
  video_id = video_id or (folder.split('-', 1)[0] if folder[:2].isdigit() else '00')
  slug = _slug(title)
  out_dir = out_dir or str(script_path.parent / 'placeholders')
  letters = angles or list(DEFAULT_ANGLES)

  lines = [
    '# Shot list. Written by `svt plan`, then yours to edit.',
    f'# Source: {script_path}',
    '',
    '[video]',
    f'id = {_q(video_id)}',
    f'slug = {_q(slug)}',
    f'title = {_q(title)}',
    f'script = {_q(str(script_path))}',
    f'out = {_q(out_dir)}',
    '# words the transcriber should spell exactly: product and people names',
    'keyterms = ["Deepgram"]',
    '',
    '[bumpers]',
    f'opener = {_q(opener or "")}',
    f'closer = {_q(closer or "")}',
    '',
  ]
  for letter in letters:
    angle = DEFAULT_ANGLES.get(letter, {'name': letter, 'source': '', 'vertical': 'skip', 'audio': False})
    lines += [
      f'[angles.{letter}]',
      f'name = {_q(angle["name"])}',
      f'source = {_q(angle["source"])}',
      f'vertical = {_q(angle["vertical"])}   # fill | skip: how the 9:16 cut uses this angle',
      f'audio = {"true" if angle["audio"] else "false"}   # carries the scratch read, and the real mic later',
      '',
    ]
  for beat in beats:
    primary = beat['primary'] if beat['primary'] in letters else letters[0]
    lines += [
      '[[beat]]',
      f'id = {_q(beat["id"])}',
      f'kind = {_q(beat["kind"])}',
      f'title = {_q(beat["title"])}',
      f'cue = {_q(beat["cue"])}',
      f'primary = {_q(primary)}',
      f'angles = {_q(letters)}',
      f'est = {beat["est"]}',
    ]
    for part in beat['parts']:
      lines += ['[[beat.part]]', f'type = {_q(part["type"])}', f'text = {_q(part["text"])}']
    lines.append('')
  return '\n'.join(lines)


def load(path):
  path = pathlib.Path(path).resolve()
  with open(path, 'rb') as f:
    data = tomllib.load(f)
  data['_path'] = path
  video = data['video']
  video['out'] = str((path.parent / video['out']).resolve())
  for key in ('opener', 'closer'):
    value = data.get('bumpers', {}).get(key) or ''
    data.setdefault('bumpers', {})[key] = str((path.parent / value).resolve()) if value else ''
  for beat in data.get('beat', []):
    beat.setdefault('part', [])
    beat['angles'] = [a for a in beat['angles'] if a in data['angles']]
    if beat['primary'] not in beat['angles']:
      raise SystemExit(f'Beat {beat["id"]}: primary angle {beat["primary"]} is not in its angles')
  return data


def stem(data, beat, angle):
  """The file name both the placeholder and the real take use. This is the swap contract."""
  return f'{data["video"]["id"]}_{beat["id"]}_{angle}'


def audio_angle(data, beat):
  for letter in beat['angles']:
    if data['angles'][letter].get('audio'):
      return letter
  return beat['primary']
