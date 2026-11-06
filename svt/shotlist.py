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

# Angles are named with words. The name is in every file name, track, bin and card.
KNOWN_ANGLES = {
  'face': {'name': 'Face cam', 'source': 'Camera pass, reading the whole script', 'vertical': 'fill', 'audio': True},
  'screen': {'name': 'Screen', 'source': 'Screen pass', 'vertical': 'fill', 'audio': False},
  'terminal': {'name': 'Terminal', 'source': 'Screen pass, terminal', 'vertical': 'fill', 'audio': False},
  'editor': {'name': 'Editor', 'source': 'Screen pass, code editor', 'vertical': 'fill', 'audio': False},
  'browser': {'name': 'Browser', 'source': 'Screen pass, browser', 'vertical': 'fill', 'audio': False},
  'wide': {'name': 'Wide', 'source': 'Second camera, loose framing', 'vertical': 'skip', 'audio': False},
  'broll': {'name': 'B-roll', 'source': 'Short cutaway shots', 'vertical': 'fill', 'audio': False},
}
DEFAULT_ANGLES = ['face', 'screen', 'wide']
SCREEN_ANGLES = ('terminal', 'editor', 'browser', 'screen')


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
  unknown = [a for a in letters if a not in KNOWN_ANGLES]
  if unknown:
    raise SystemExit(f'Unknown angle(s) {", ".join(unknown)}. Known: {", ".join(KNOWN_ANGLES)}')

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
    angle = KNOWN_ANGLES[letter]
    lines += [
      f'[angles.{letter}]',
      f'name = {_q(angle["name"])}',
      f'source = {_q(angle["source"])}',
      f'vertical = {_q(angle["vertical"])}   # fill | skip: how the 9:16 cut uses this angle',
      f'audio = {"true" if angle["audio"] else "false"}   # carries the scratch read, and the real mic later',
      '',
    ]
  for beat in beats:
    primary = beat['primary']
    if primary not in letters:
      # a screen-type cue ("terminal", "code") falls to whichever screen angle this video has
      screens = [a for a in letters if a in SCREEN_ANGLES]
      primary = screens[0] if primary in SCREEN_ANGLES and screens else letters[0]
    lines += [
      '[[beat]]',
      f'id = {_q(beat["id"])}',
      f'kind = {_q(beat["kind"])}',
      f'title = {_q(beat["title"])}',
      f'cue = {_q(beat["cue"])}',
      f'primary = {_q(primary)}',
      f'angles = {_q(_beat_angles(primary, letters))}',
      f'est = {beat["est"]}',
    ]
    for part in beat['parts']:
      lines += ['[[beat.part]]', f'type = {_q(part["type"])}', f'text = {_q(part["text"])}']
    lines.append('')
  return '\n'.join(lines)


def _beat_angles(primary, letters):
  """What a section needs recorded: its primary angle, the narration angle (the face cam
  reads every section, on camera or as voice-over), and the wide shot for face sections."""
  voice = next((a for a in letters if KNOWN_ANGLES[a]['audio']), None)
  wanted = [primary]
  if voice and voice not in wanted:
    wanted.append(voice)
  if 'wide' in letters and primary == voice:
    wanted.append('wide')
  return [a for a in letters if a in wanted]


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
