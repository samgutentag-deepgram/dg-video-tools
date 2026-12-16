"""Where every file in a video project lives. The folder layout is written down here and
nowhere else (storage layout plan, docs/superpowers/plans/2026-11-16-storage-layout.md).

A project in the new layout has a source/ folder:

  <yyyy-mm>-<name>/
    project.toml
    source/   what Sam made or chose. Keep it, back it up.
    build/    what dgvt can make again. `dgvt clean` deletes it.
    export/   finals
    logs/     only in a migrated project: the logs that sat next to it

Older projects keep everything at the top of the folder. Both work, so commands keep running
on a project that `dgvt migrate` has not moved yet.

Paths written into project files (shot list, takes, music record) are relative to the project
folder, so a project still works after it moves to the archive drive or another Mac.

A project can keep a source file somewhere else, like a script whose home is a content repo, with
a [files] table in project.toml:

  [files]
  script = "~/LABS/_process/demo-blogs/posts/2026-11-24-names-wrong/2-video/script.md"
"""
import pathlib
import tomllib

NEW = {
  'brain_dump': 'source/00-brain-dump.md',
  'script': 'source/01-script.md',
  'shotlist': 'source/02-shotlist.toml',
  'shorts_file': 'source/03-shorts.toml',
  'takes_file': 'source/04-takes.toml',
  'music_used': 'source/music-used.json',
  'sheet_notes': 'source/sheet-notes.md',
  'takes': 'source/takes',
  'screen': 'source/screen',
  'broll': 'source/broll',
  'voices': 'source/voices',
  'source': 'source',
  'build': 'build',
  'graphics': 'build/graphics',
  'ingest': 'build/ingest',
  'placeholders': 'build/placeholders',
  'music': 'build/music',
  'shorts_build': 'build/shorts',
  'sheet': 'build/shoot-sheet.html',
  'prompter': 'build/prompter.md',
  'export': 'export',
  'logs': 'logs',
}

OLD = {
  'brain_dump': 'brain-dump.md',
  'script': 'script.md',
  'shotlist': 'shotlist.toml',
  'shorts_file': 'shorts.toml',
  'takes_file': 'ingest/takes.toml',
  'music_used': 'music-used.json',
  'sheet_notes': 'sheet-notes.md',
  'takes': 'takes',
  'screen': 'screen',
  'broll': 'broll',
  'voices': 'voices',
  'source': '.',
  'build': '.',
  'graphics': 'graphics',
  'ingest': 'ingest',
  'placeholders': 'placeholders',
  'music': 'music',
  'shorts_build': 'shorts',
  'sheet': 'shoot-sheet.html',
  'prompter': 'prompter.md',
  'export': 'export',
  'logs': 'logs',
}


class Project:
  """One project folder. `project.graphics`, `project.takes_file` and so on are paths in it."""

  def __init__(self, root):
    self.root = pathlib.Path(root).expanduser().resolve()
    self.moved = _moved(self.root)
    # a [files] table means the new layout even without source/, since it can rename every folder
    self.new = (self.root / 'source').is_dir() or bool(self.moved)
    self._id = _project_id(self.root)

  def __getattr__(self, key):
    table = NEW if self.new else OLD
    if key.startswith('_') or key not in table:
      raise AttributeError(f'no project path named {key}')
    if key in self.moved:
      return self.resolve(self.moved[key])
    return self.root / table[key]

  @property
  def name(self):
    # project.toml's id wins, so a project kept in a content repo (folder "2-video") keeps its own name
    return self._id or self.root.name

  @property
  def drp(self):
    return self.root / f'{self.name}.drp'

  def resolve(self, value):
    """A path as written in a project file: relative ones are inside the project."""
    path = pathlib.Path(value).expanduser()
    return path if path.is_absolute() else self.root / path

  def rel(self, path):
    """How to write a path into a project file: relative when it is inside the project."""
    path = pathlib.Path(path)
    try:
      return path.resolve().relative_to(self.root).as_posix()
    except ValueError:
      return str(path)


def _moved(root):
  """project.toml's [files] table: source files kept outside the project folder."""
  try:
    with open(root / 'project.toml', 'rb') as f:
      files = tomllib.load(f).get('files', {})
  except (OSError, tomllib.TOMLDecodeError):
    return {}
  return {k: v for k, v in files.items() if k in NEW and isinstance(v, str) and v}


def _project_id(root):
  """project.toml's [project] id, or '' when it has none."""
  try:
    with open(root / 'project.toml', 'rb') as f:
      value = tomllib.load(f).get('project', {}).get('id', '')
  except (OSError, tomllib.TOMLDecodeError):
    return ''
  return value if isinstance(value, str) else ''


def find_root(start):
  """The nearest folder at or above `start` that holds project.toml, or None."""
  start = pathlib.Path(start).expanduser().resolve()
  for folder in (start, *start.parents):
    if (folder / 'project.toml').is_file():
      return folder
  return None


def root_for(given, cwd=None):
  """The project a script (or project folder) given to `dgvt plan` belongs to, or None.

  A project that names this script in its [files] table owns it, even when the script sits in a
  content repo far from the project: the project you are standing in is checked first, then the
  nearest project.toml above the script."""
  given = pathlib.Path(given).expanduser().resolve()
  if given.is_dir():
    return given
  near = find_root(given.parent)
  for root in (find_root(cwd or pathlib.Path.cwd()), near):
    if root and 'script' in _moved(root) and Project(root).script.resolve() == given:
      return root
  return near


def of(data):
  """The project a loaded shot list belongs to."""
  if '_project' in data:
    return data['_project']
  root = find_root(data['_path'].parent) if '_path' in data else None
  return Project(root or pathlib.Path(data['video']['out']).parent)
