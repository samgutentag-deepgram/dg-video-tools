"""dgvt new: start a video project folder (pipeline step 3, decisions D8, D16, D38).

A new project is <yyyy-mm>-<id>/ with source/, build/ and export/ (storage layout plan,
docs/superpowers/plans/2026-11-16-storage-layout.md). The month is the one it was created in,
and the name never changes after that."""
import datetime
import pathlib
import re
import subprocess
import sys

from . import paths, settings


NORTH_STARS = {
  'NS1': 'developers trust Deepgram because we earn standing in their communities',
  'NS2': 'developers reach working code, and the accounts we touch expand',
  'NS3': 'developers ship to production without friction',
  'NS4': 'each customer costs less to reach than the last',
}
ARCHETYPES = ('Curious dev', 'Explorer', 'Builder', 'Scaler', 'Champion', 'Partner dev')

# Suggestions per project type. Claude passes better ones when it knows the topic (D38).
SUGGESTED = {
  'demo': {'north_star': 'NS2', 'archetype_long': 'Builder', 'archetype_shorts': 'Curious dev'},
  'think': {'north_star': 'NS1', 'archetype_long': 'Explorer', 'archetype_shorts': 'Curious dev'},
}

GITIGNORE = """\
# Media stays out of git (D16). The script, shot list, shorts and takes files and notes are
# tracked. build/ is made again by dgvt, export/ holds the finals, logs/ (from dgvt migrate) is chatter.
build/
export/
logs/
*.mov
*.mp4
*.m4v
*.mkv
*.wav
*.mp3
*.m4a
*.aac
*.flac
*.png
*.jpg
*.jpeg
*.gif
*.webp
*.srt
*.drp
.DS_Store
"""

BRAIN_DUMP = """\
# {title}: brain dump

Everything about the idea, in any order. Claude drafts the script from this file.

## The one point

## Why now

## Who it is for

## What I would show on screen

## Numbers or facts to check

## Loose thoughts
"""

ID_PATTERN = re.compile(r'^[a-z0-9][a-z0-9-]*$')
DATED = re.compile(r'^\d{4}-\d{2}-')
LAYOUT_DIRS = ('source/takes', 'build', 'export')


def _check_choice(value, allowed, what):
  match = next((a for a in allowed if a.lower() == value.lower()), None)
  if match is None:
    raise SystemExit(f'Unknown {what} "{value}". Pick one of: {", ".join(allowed)}.')
  return match


def _toml_str(value):
  return '"' + str(value).replace('\\', '\\\\').replace('"', '\\"') + '"'


def project_toml(project_id, title, kind, source, north_star, archetype_long, archetype_shorts,
                 asana_task, today):
  ns_lines = '\n'.join(f'#   {key}  {text}' for key, text in NORTH_STARS.items())
  source_line = f'source = {_toml_str(source)}' if source else '# source: none, a think piece starts from brain-dump.md'
  return f"""\
# Written by `dgvt new` on {today.isoformat()}. Claude suggested the North Star and
# archetypes; change them any time, most often after the MVP build or the brain dump (D38).

[project]
id = {_toml_str(project_id)}
title = {_toml_str(title)}
type = {_toml_str(kind)}  # demo (from a repo) or think (think piece)
{source_line}
created = {today.isoformat()}
asana_task = {_toml_str(asana_task)}  # the advocacy parent task URL
parent = ""  # for a <name>-vertical project that reuses footage: the parent folder name

[audience]
# North Stars:
{ns_lines}
north_star = {_toml_str(north_star)}
# Archetypes: {', '.join(ARCHETYPES)}
archetype_long = {_toml_str(archetype_long)}
archetype_shorts = {_toml_str(archetype_shorts)}

[status]
state = "active"  # active, published or archived (dgvt publish and dgvt archive change it)
published = ""  # the date it went out
urls = []  # where it was published
archived_to = ""  # the folder on the archive drive
"""


def _ask_source():
  print('From a repo or not? Paste the lab repo path, or press Enter for a think piece.')
  answer = input('repo path: ').strip()
  return answer or None


def _git(folder, *args):
  return subprocess.run(['git', '-C', str(folder), *args], capture_output=True, text=True)


def folder_for(project_id, root, today):
  """Where a new project goes: <root>/<yyyy-mm>-<id>, with -2, -3 ... when that is taken.
  An older undated folder named <id> without a project.toml is adopted where it is."""
  undated = root / project_id
  if undated.is_dir() and not (undated / 'project.toml').exists():
    return undated
  name = project_id if DATED.match(project_id) else f'{today:%Y-%m}-{project_id}'
  folder, n = root / name, 1
  while folder.exists():
    n += 1
    folder = root / f'{name}-{n}'
  return folder


def create(project_id, *, repo=None, think=False, title=None, north_star=None, archetype_long=None,
           archetype_shorts=None, asana_task='', root=None, today=None, ask=None):
  """Make <root>/<yyyy-mm>-<id>/ in the new layout with project.toml, .gitignore,
  source/00-brain-dump.md for a think piece, and a git repo with one commit. An older undated
  folder <id>/ without project.toml is adopted: nothing in it is touched or committed except
  the files this writes. Returns the folder."""
  if not ID_PATTERN.match(project_id):
    raise SystemExit(f'Project id "{project_id}" must be lowercase letters, digits and dashes, like tts03.')
  if repo and think:
    raise SystemExit('Pass --repo or --think, not both.')
  if not repo and not think:
    if ask is None:
      raise SystemExit('From a repo or not? Pass --repo PATH for a video that demos a code repo, or --think for '
                       'anything else (a script you already have, or an idea).')
    repo = ask()
    think = not repo

  kind = 'think' if think else 'demo'
  warnings = []
  source = None
  if repo:
    source_path = pathlib.Path(repo).expanduser().resolve()
    if not source_path.is_dir():
      raise SystemExit(f'No repo folder at {source_path}.')
    if not (source_path / 'advocacy' / 'advocacy.md').is_file():
      warnings.append(f'{source_path} has no advocacy/advocacy.md yet. Run advocacy-intake on it '
                      'before scripting (D9).')
    source = str(source_path)

  suggested = SUGGESTED[kind]
  north_star = _check_choice(north_star or suggested['north_star'], tuple(NORTH_STARS), 'North Star')
  archetype_long = _check_choice(archetype_long or suggested['archetype_long'], ARCHETYPES, 'archetype')
  archetype_shorts = _check_choice(archetype_shorts or suggested['archetype_shorts'], ARCHETYPES, 'archetype')
  title = title or project_id
  today = today or datetime.date.today()

  folder = folder_for(project_id, pathlib.Path(root or settings.projects_root()).expanduser(), today)
  adopting = folder.exists()
  if not adopting:
    for name in LAYOUT_DIRS:
      (folder / name).mkdir(parents=True, exist_ok=True)
  project_id = folder.name
  project = paths.Project(folder)

  written = ['project.toml']
  (folder / 'project.toml').write_text(project_toml(
    project_id, title, kind, source, north_star, archetype_long, archetype_shorts, asana_task, today))
  if not (folder / '.gitignore').exists():
    (folder / '.gitignore').write_text(GITIGNORE)
    written.append('.gitignore')
  if think and not project.brain_dump.exists():
    project.brain_dump.write_text(BRAIN_DUMP.format(title=title))
    written.append(project.rel(project.brain_dump))

  if not (folder / '.git').exists():
    result = _git(folder, 'init', '-q', '-b', 'main')
    if result.returncode != 0:
      raise RuntimeError(f'git init failed in {folder}: {result.stderr.strip()}')
  result = _git(folder, 'add', '--', *written)
  if result.returncode == 0:
    result = _git(folder, 'commit', '-q', '-m', f'chore: start video project {project_id}', '--', *written)
  if result.returncode != 0:
    warnings.append(f'Files are written but the first commit failed: {result.stderr.strip()}')

  print(f'{"adopted" if adopting else "made"} {folder} ({kind})')
  for name in written:
    print(f'  wrote {name}')
  print(f'  North Star {north_star}, long {archetype_long}, shorts {archetype_shorts} (suggested, edit project.toml)')
  if not asana_task:
    print('  asana_task is empty: paste the parent task URL into project.toml')
  for warning in warnings:
    print(f'  warning: {warning}', file=sys.stderr)
  return folder
