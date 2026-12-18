"""Per-person settings: who presents, and where the folders are. One file per person,
~/.config/dgvt/config.toml (or $DGVT_CONFIG), written by `dgvt init`:

  [presenter]
  name = "Ada Lovelace"
  title = "Developer Advocate"
  company = "Deepgram"
  handle = "@ada"
  links = "developers.deepgram.com"
  photo = "~/Pictures/ada.png"   # optional: the headshot on the end card's speaker card

  [folders]
  projects = "~/Movies/dgvt-projects"
  archive = "/Volumes/VideoArchive/dgvt-archive"
  music = ""          # a folder with music.toml; empty means brand/music from the brand pack

A project can name a guest presenter with a [presenter] table in its project.toml; its keys
win over the config's. $DGVT_PROJECTS and $DGVT_ARCHIVE still win over the config's folders.
"""
import os
import pathlib
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
PRESENTER_KEYS = ('name', 'title', 'company', 'handle', 'links', 'photo')
DEFAULTS = {
  'presenter': {'name': '', 'title': '', 'company': 'Deepgram', 'handle': '', 'links': 'developers.deepgram.com',
                'photo': ''},
  'folders': {'projects': '~/Movies/dgvt-projects', 'archive': '/Volumes/VideoArchive/dgvt-archive', 'music': ''},
}


def path():
  return pathlib.Path(os.environ.get('DGVT_CONFIG', '~/.config/dgvt/config.toml')).expanduser()


def load():
  """The config merged over the defaults. A missing file gives the defaults."""
  out = {section: dict(values) for section, values in DEFAULTS.items()}
  file = path()
  if file.is_file():
    try:
      data = tomllib.loads(file.read_text())
    except tomllib.TOMLDecodeError as error:
      raise SystemExit(f'{file} is not valid TOML: {error}. Fix it, or run dgvt init --force')
    for section in out:
      out[section].update({k: str(v) for k, v in data.get(section, {}).items()})
  return out


def projects_root():
  return pathlib.Path(os.environ.get('DGVT_PROJECTS') or load()['folders']['projects']).expanduser()


def archive_root():
  return pathlib.Path(os.environ.get('DGVT_ARCHIVE') or load()['folders']['archive']).expanduser()


def music_library():
  """music.toml: the config's music folder, else brand/music from the brand pack."""
  folder = load()['folders']['music']
  return (pathlib.Path(folder).expanduser() if folder else ROOT / 'brand' / 'music') / 'music.toml'


def presenter(project_dir=None):
  """The presenter for a project: the config, with the project's own [presenter] on top."""
  who = load()['presenter']
  if project_dir:
    toml = pathlib.Path(project_dir) / 'project.toml'
    if toml.is_file():
      try:
        own = tomllib.loads(toml.read_text()).get('presenter', {})
      except tomllib.TOMLDecodeError:
        own = {}
      who.update({k: str(v) for k, v in own.items() if k in PRESENTER_KEYS})
  return who


def band(who):
  """The name lower third's fields."""
  return {'name': who['name'], 'title': who['title'], 'company': who['company']}


def outro(who):
  """The outro card's fields, as Mac's end card mock sets them (brand review, 2026-12-17): the role
  and company on one mono line split by a bar, the links and handle under it, no next label."""
  role = ' | '.join(v for v in (who['title'], who['company']) if v)
  links = '\n'.join(v for v in (who['links'], who['handle']) if v)
  photo = str(pathlib.Path(who['photo']).expanduser()) if who.get('photo') else ''
  return {'headline': 'Thanks for watching', 'name': who['name'], 'role': role, 'links': links,
          'photo': photo, 'next_label': ''}


def _quote(value):
  return '"' + str(value).replace('\\', '\\\\').replace('"', '\\"') + '"'


def write(values):
  """Write the config file from {section: {key: value}}. Returns its path."""
  file = path()
  file.parent.mkdir(parents=True, exist_ok=True)
  lines = ['# dgvt settings, written by `dgvt init`. Edit by hand or run dgvt init again.', '']
  for section, keys in DEFAULTS.items():
    lines.append(f'[{section}]')
    for key in keys:
      lines.append(f'{key} = {_quote(values.get(section, {}).get(key, keys[key]))}')
    lines.append('')
  file.write_text('\n'.join(lines))
  return file
