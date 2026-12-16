"""The shot list: the one file a video's template is built from.

`dgvt plan` writes a first draft from a script.md. Edit it by hand after that: change a
beat's primary angle, its estimated length, the angles, or the bumpers. Every other
command reads it.
"""
import json
import pathlib
import re
import tomllib

from . import paths, script

# Angles are named with words. The name is in every file name, track, bin and card.
KNOWN_ANGLES = {
  'face': {'name': 'Face cam', 'source': 'Camera pass, reading the whole script', 'vertical': 'fill', 'audio': True},
  'screen': {'name': 'Screen', 'source': 'Screen pass', 'vertical': 'fill', 'audio': False},
  'terminal': {'name': 'Terminal', 'source': 'Screen pass, terminal', 'vertical': 'fill', 'audio': False},
  'editor': {'name': 'Editor', 'source': 'Screen pass, code editor', 'vertical': 'fill', 'audio': False},
  'browser': {'name': 'Browser', 'source': 'Screen pass, browser', 'vertical': 'fill', 'audio': False},
  'wide': {'name': 'Wide', 'source': 'Second camera, loose framing', 'vertical': 'skip', 'audio': False},
  'broll': {'name': 'B-roll', 'source': 'Short cutaway shots', 'vertical': 'fill', 'audio': False},
  # one OBS recording with the camera inset on the screen: older footage. Carries the voice.
  'composite': {'name': 'Screen + face', 'source': 'One recording, camera inset on the screen',
                'vertical': 'fill', 'audio': True},
}
# what an angle plays in a vertical short
ROLES = {'face': 'face', 'wide': None}
DEFAULT_ANGLES = ['face', 'screen', 'wide']
SCREEN_ANGLES = ('terminal', 'editor', 'browser', 'screen')


def _q(value):
  return json.dumps(value, ensure_ascii=False)


def _slug(text):
  return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')


def plan(script_path, video_id=None, out_dir=None, opener=None, closer=None, angles=None):
  given = pathlib.Path(script_path).expanduser().resolve()
  # a project folder means its script, which project.toml may keep outside the folder
  root = paths.root_for(given)
  script_path = paths.Project(given).script if given.is_dir() else given
  text = script_path.read_text()
  title = script.parse_title(text)
  beats = script.parse(text)
  if not beats:
    raise SystemExit(f'No ## [P], ## [B], ## CAMERA · or ## SCREEN · sections found in {script_path}')
  silent = [b for b in beats if not b['words'] and not b['short_only']]
  if silent:
    where = '\n'.join(f'  script line {b["line"]}: {b["id"]} {b["title"]}' for b in silent)
    raise SystemExit(
      f'{len(silent)} section(s) have no spoken words:\n{where}\n'
      'Put the words on a `**Spoken:**` line (or plain lines under it), or in `>` blockquote '
      'lines. A section that is only ever cut into shorts takes `short-only: yes` in its cue section.')
  slug = _slug(title)
  project = paths.Project(root) if root else None
  folder = script_path.parent.name
  video_id = video_id or (project.name if project else
                          folder.split('-', 1)[0] if folder[:2].isdigit() else '00')
  if project:
    # inside a project, paths are written relative to the project folder
    out_dir = project.rel(out_dir or project.placeholders)
    script_ref = project.rel(script_path)
  else:
    out_dir = out_dir or str(script_path.parent / 'placeholders')
    script_ref = str(script_path)
  letters = angles or list(DEFAULT_ANGLES)
  unknown = [a for a in letters if a not in KNOWN_ANGLES]
  if unknown:
    raise SystemExit(f'Unknown angle(s) {", ".join(unknown)}. Known: {", ".join(KNOWN_ANGLES)}')

  lines = [
    '# Shot list. Written by `dgvt plan`, then yours to edit.',
    f'# Source: {script_path}',
    '',
    '[video]',
    f'id = {_q(video_id)}',
    f'slug = {_q(slug)}',
    f'title = {_q(title)}',
    f'script = {_q(script_ref)}',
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
      f'role = {_q(ROLES.get(letter, "screen") or "none")}   # face | screen | none: its part in a vertical short',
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
      f'angles = {_q(_beat_angles(primary, letters, beat.get("shots", {})))}',
      f'est = {beat["est"]}',
    ]
    if beat.get('short_only'):
      lines.append('short_only = true   # recorded with the rest, cut into shorts, never in the long video')
    shots = beat.get('shots', {})
    if shots:
      lines.append('shots = { ' + ', '.join(f'{angle} = [{", ".join(_q(s) for s in texts)}]'
                                           for angle, texts in shots.items()) + ' }   # for the shoot sheet')
      missing = [a for a in shots if a not in letters]
      if missing:
        print(f'  note: {beat["id"]} wants a {", ".join(missing)} shot, but this video has no such angle. '
              f'Add it with --angles to put it on the shoot sheet.')
    for part in beat['parts']:
      lines += ['[[beat.part]]', f'type = {_q(part["type"])}', f'text = {_q(part["text"])}']
    lines.append('')
  return '\n'.join(lines)


# [video] keys that `dgvt plan` always derives from the script and its options
DERIVED_VIDEO_KEYS = ('id', 'slug', 'title', 'script', 'out')


def keep_video(new_text, old_text):
  """Carry hand-set [video] keys (voice, keyterms, anything added after `dgvt plan`) from an
  existing shot list into a freshly planned one, so `dgvt plan --force` does not drop them."""
  try:
    old = tomllib.loads(old_text).get('video', {})
  except tomllib.TOMLDecodeError as error:
    raise SystemExit(f'The shot list being replaced is not valid TOML ({error}). '
                     'Fix it, or move it aside and plan again.')
  kept = {key: value for key, value in old.items() if key not in DERIVED_VIDEO_KEYS}
  odd = [key for key, value in kept.items() if not isinstance(value, (str, int, float, bool, list))]
  if odd:
    # a date or a [video.x] table has no one-line JSON form; better to stop than to drop it
    raise SystemExit(f'[video] has {", ".join(odd)}, which `dgvt plan --force` cannot carry over. '
                     'Move the shot list aside, plan again, and copy them back by hand.')
  if not kept:
    return new_text
  raw = _video_lines(old_text)
  lines = new_text.split('\n')
  start = lines.index('[video]') + 1
  end = next((i for i in range(start, len(lines)) if lines[i].startswith('[')), len(lines))
  # a replaced key keeps its slot; a new one goes after the last derived key
  for i in range(start, end):
    key = _key(lines[i])
    if key in kept:
      lines[i] = _line(key, kept.pop(key), raw)
  last = max(i for i in range(start, end) if _key(lines[i]) in DERIVED_VIDEO_KEYS)
  lines[last + 1:last + 1] = [_line(key, value, raw) for key, value in kept.items()]
  return '\n'.join(lines)


# top-level tables `dgvt plan` writes; any other table in a shot list was added by hand
PLANNED_TABLES = ('video', 'bumpers', 'angles', 'beat')


def keep_hand_tables(new_text, old_text):
  """Carry tables `dgvt plan` never writes ([plays] and the like) from an existing shot list
  into a freshly planned one, as written, comments and all. Hand-set bumper paths survive too
  when the new plan has none."""
  blocks, current, notes = [], None, []
  for line in old_text.split('\n'):
    header = re.match(r'\s*\[\[?\s*([A-Za-z0-9_-]+)', line)
    if header:
      # comment lines just above a header belong to that table
      current = None if header.group(1) in PLANNED_TABLES else list(notes)
      if current is not None:
        blocks.append(current)
    if current is not None:
      current.append(line)
    notes = notes + [line] if line.lstrip().startswith('#') else []
  kept = '\n'.join('\n'.join(b).rstrip() for b in blocks)
  old_bumpers = tomllib.loads(old_text).get('bumpers', {})
  lines = new_text.split('\n')
  for key in ('opener', 'closer'):
    if old_bumpers.get(key) and f'{key} = ""' in lines:
      lines[lines.index(f'{key} = ""')] = f'{key} = {_q(old_bumpers[key])}'
  text = '\n'.join(lines)
  return f'{text.rstrip()}\n\n{kept}\n' if kept else text


def _key(line):
  match = re.match(r'\s*([A-Za-z0-9_-]+)\s*=', line)
  return match.group(1) if match else None


def _video_lines(text):
  """Single-line `key = value` lines of a [video] table, as written, to keep their comments."""
  raw, inside = {}, False
  for line in text.split('\n'):
    if line.strip().startswith('['):
      inside = line.strip() == '[video]'
    elif inside and _key(line):
      raw[_key(line)] = line
  return raw


def _line(key, value, raw):
  line = raw.get(key)
  try:
    if line is not None and tomllib.loads(line).get(key) == value:
      return line
  except tomllib.TOMLDecodeError:
    pass  # the value spans lines in the old file; write it on one
  return f'{key} = {_q(value)}'


def _beat_angles(primary, letters, shots=None):
  """What a section needs recorded: its primary angle, the narration angle (the face cam
  reads every section, on camera or as voice-over), the wide shot for face sections, and any
  angle its cue section block names a shot for."""
  voice = next((a for a in letters if KNOWN_ANGLES[a]['audio']), None)
  wanted = [primary]
  if voice and voice not in wanted:
    wanted.append(voice)
  wanted += [a for a in (shots or {}) if a in letters and a not in wanted]
  if 'wide' in letters and primary == voice:
    wanted.append('wide')
  return [a for a in letters if a in wanted]


def load(path):
  path = pathlib.Path(path).resolve()
  with open(path, 'rb') as f:
    data = tomllib.load(f)
  data['_path'] = path
  # relative paths in the shot list are inside the project folder; a shot list outside any
  # project (no project.toml above it) keeps them relative to itself, as before
  root = paths.find_root(path.parent)
  base = root or path.parent
  video = data['video']
  video['out'] = str((base / video['out']).resolve())
  for key in ('opener', 'closer'):
    value = data.get('bumpers', {}).get(key) or ''
    data.setdefault('bumpers', {})[key] = str((base / value).resolve()) if value else ''
  data['_project'] = paths.Project(root or pathlib.Path(video['out']).parent)
  for name, angle in data['angles'].items():
    angle.setdefault('role', ROLES.get(name, 'screen') or 'none')
  for beat in data.get('beat', []):
    beat.setdefault('part', [])
    beat.setdefault('short_only', False)
    beat.setdefault('shots', {})
    beat['angles'] = [a for a in beat['angles'] if a in data['angles']]
    if beat['primary'] not in beat['angles']:
      raise SystemExit(f'Beat {beat["id"]}: primary angle {beat["primary"]} is not in its angles')
  return data


def short_only(data):
  """The ids of the sections that only ever go into shorts (D23)."""
  return {b['id'] for b in data.get('beat', []) if b.get('short_only')}


def long_video(data, beats):
  """`beats` without the short-only sections: what the 16:9 and full 9:16 timelines play."""
  skip = short_only(data)
  return [b for b in beats if b['id'] not in skip]


def stem(data, beat, angle):
  """The file name both the placeholder and the real take use. This is the swap contract."""
  return f'{data["video"]["id"]}_{beat["id"]}_{angle}'


def audio_angle(data, beat):
  for letter in beat['angles']:
    if data['angles'][letter].get('audio'):
      return letter
  return beat['primary']
