"""dgvt migrate: move the projects made before the storage layout plan into it.

Each old project becomes <yyyy-mm>-<name>/ with source/, build/ and export/ (and logs/ when it has stray logs), its full
paths become paths relative to the project, its linked recordings move in from wherever they
were recorded, and the stray logs at the top of the projects folder go into the project they
belong to. Without --apply it only prints what it would do.
"""
import datetime
import os
import pathlib
import re
import shutil
import subprocess
import tomllib

from . import paths
from .new import GITIGNORE

# old name at the top of a project -> where it goes in the new layout
MOVES = {
  'brain-dump.md': 'source/00-brain-dump.md',
  'script.md': 'source/01-script.md',
  'shotlist.toml': 'source/02-shotlist.toml',
  'shorts.toml': 'source/03-shorts.toml',
  'ingest/takes.toml': 'source/04-takes.toml',
  'ingest/takes.untightened.toml': 'source/04-takes.untightened.toml',
  'ingest/takes.draft.toml': 'source/04-takes.draft.toml',
  'music-used.json': 'source/music-used.json',
  'sheet-notes.md': 'source/sheet-notes.md',
  'photo.png': 'source/photo.png',
  'takes': 'source/takes',
  'screen': 'source/screen',
  'broll': 'source/broll',
  'voices': 'source/voices',
  'ingest': 'build/ingest',
  'graphics': 'build/graphics',
  'placeholders': 'build/placeholders',
  'music': 'build/music',
  'shorts': 'build/shorts',
  'shoot-sheet.html': 'build/shoot-sheet.html',
  'export': 'export',
}
KEEP = {'.git', '.gitignore', 'project.toml', '.DS_Store'}
# project files that may hold paths, rewritten to the new places
SOURCE_TEXT = ('source/02-shotlist.toml', 'source/03-shorts.toml', 'source/04-takes.toml',
               'source/04-takes.untightened.toml', 'source/04-takes.draft.toml', 'source/music-used.json')
BUILD_TEXT_SUFFIXES = ('.json', '.toml', '.md')


def _created(folder):
  toml = folder / 'project.toml'
  if toml.is_file():
    created = tomllib.loads(toml.read_text()).get('project', {}).get('created')
    if isinstance(created, datetime.date):
      return created
  return datetime.date.fromtimestamp(os.stat(folder).st_birthtime)


def _shotlist(folder):
  path = folder / 'shotlist.toml'
  return tomllib.loads(path.read_text()) if path.is_file() else {}


def plan_project(folder, root):
  """What migrating one old project means: its new name and every move, as a dict."""
  created = _created(folder)
  video = _shotlist(folder).get('video', {})
  name = f'{created:%Y-%m}-{folder.name}'
  moves = []
  script = pathlib.Path(video.get('script', '')).name
  if script and script != 'script.md' and (folder / script).is_file():
    moves.append((script, 'source/01-script.md'))
  for old, new in MOVES.items():
    if (folder / old).exists() and old not in {m[0] for m in moves}:
      moves.append((old, new))
  moved_tops = {m[0].split('/')[0] for m in moves}
  logs = [p.name for p in folder.glob('*.log')]
  moves += [(log, f'logs/{log}') for log in logs]
  left = sorted(p.name for p in folder.iterdir()
                if p.name not in moved_tops and p.name not in KEEP and p.name not in logs)
  links = [(p.name, p.resolve()) for p in (folder / 'takes').iterdir()
           if p.is_symlink()] if (folder / 'takes').is_dir() else []
  return {
    'folder': folder, 'name': name, 'target': root / name, 'created': created,
    'title': video.get('title', folder.name), 'resolve_old': f'dgvt {video.get("id")} {video.get("slug")}' if video else None,
    'moves': moves, 'left': left, 'links': links, 'logs_in': [],
    'project_toml': (folder / 'project.toml').is_file(), 'git': (folder / '.git').is_dir(),
  }


def _log_owner(log, plans):
  """A stray log at the top belongs to the project whose folder name or shot list id starts it."""
  stem = re.sub(r'-(ingest|render)$', '', log.stem)
  for plan in plans:
    ids = {plan['folder'].name, _shotlist(plan['folder']).get('video', {}).get('id')}
    if stem in ids:
      return plan
  return None


def plan_all(root):
  root = pathlib.Path(root).expanduser().resolve()
  old = sorted(p for p in root.iterdir()
               if p.is_dir() and not p.name.startswith('.') and not (p / 'source').is_dir()
               and not re.match(r'^\d{4}-\d{2}-', p.name))
  plans = [plan_project(p, root) for p in old]
  unmatched = []
  for log in sorted(root.glob('*.log')):
    owner = _log_owner(log, plans)
    if owner:
      owner['logs_in'].append(log)
    else:
      unmatched.append(log)
  names = {p['folder'].name: p['name'] for p in plans}
  for plan in plans:
    stem = plan['folder'].name.removesuffix('-vertical')
    if stem != plan['folder'].name and stem in names:
      plan['parent'] = names[stem]
  taken = [p for p in plans if p['target'].exists()]
  return plans, unmatched, taken


def _size(path):
  if path.is_symlink():
    return 0
  if path.is_file():
    return path.stat().st_size
  return sum(f.stat().st_size for f in path.rglob('*') if f.is_file() and not f.is_symlink())


def _gb(n):
  return f'{n / 1e9:.1f} GB'


def report(plans, unmatched, taken):
  lines = []
  for plan in plans:
    folder = plan['folder']
    build = sum(_size(folder / old) for old, new in plan['moves'] if new.startswith('build/'))
    lines += [f'{folder.name}  ->  {plan["name"]}   ({plan["title"]})']
    for old, new in plan['moves']:
      lines.append(f'    {old:34} -> {new}')
    for log in plan['logs_in']:
      lines.append(f'    ../{log.name:31} -> logs/{log.name}')
    for name, target in plan['links']:
      lines.append(f'    bring in {target}  (was linked as takes/{name})')
    if not plan['project_toml']:
      lines.append(f'    write project.toml: title "{plan["title"]}", created {plan["created"]}')
    else:
      lines.append(f'    project.toml: id becomes "{plan["name"]}", add [status] if missing')
    lines.append('    rewrite paths in the shot list, takes, shorts and music files to the new places')
    if plan['git']:
      lines.append('    new .gitignore, then one commit in the project repo')
    if plan['resolve_old']:
      lines.append(f'    Resolve project "{plan["resolve_old"]}" -> "{plan["name"]}" (dgvt migrate --rename-resolve)')
    if plan.get('parent'):
      lines.append(f'    parent = "{plan["parent"]}" (a vertical video that can reuse its footage)')
    for name in plan['left']:
      lines.append(f'    LEFT AT THE TOP, not a known file: {name}')
    lines.append(f'    build/ will hold {_gb(build)}, which dgvt clean can free')
    lines.append('')
  for log in unmatched:
    lines.append(f'NO OWNER, left where it is: {log.name}')
  for plan in taken:
    lines.append(f'BLOCKED: {plan["target"]} already exists, so {plan["folder"].name} cannot move there')
  return '\n'.join(lines)


def _rewrite(path, replacements, relative_to=None):
  if not path.is_file():
    return
  text = original = path.read_text()
  for old, new in replacements:
    text = text.replace(old, new)
  if relative_to:
    text = text.replace(f'"{relative_to}/', '"')
  if text != original:
    path.write_text(text)


def _project_toml(plan):
  path = plan['target'] / 'project.toml'
  status = ('\n[status]\nstate = "active"  # active, published or archived\npublished = ""\nurls = []\n'
            'archived_to = ""\n')
  if not path.is_file():
    title = plan['title'].replace('"', '\\"')
    path.write_text(f'# Written by `dgvt migrate` on {datetime.date.today()} for a project made before\n'
                    f'# project.toml existed. Fill in type and audience when you next work on it.\n\n'
                    f'[project]\nid = "{plan["name"]}"\ntitle = "{title}"\ntype = ""  # demo or think\n'
                    f'created = {plan["created"]}\nasana_task = ""\n' + status)
    return
  text = re.sub(r'^id = ".*"', f'id = "{plan["name"]}"', path.read_text(), count=1, flags=re.M)
  if plan.get('parent') and not re.search(r'^parent = ', text, flags=re.M):
    text = re.sub(r'^(id = ".*"\n)', lambda m: m.group(1) + f'parent = "{plan["parent"]}"\n', text, count=1, flags=re.M)
  if '[status]' not in text:
    text = text.rstrip('\n') + '\n' + status
  path.write_text(text)


def apply(plan):
  """Move one project. Same disk, so every move is a rename and nothing is copied."""
  from .ingest import bring_in_recordings
  folder, target = plan['folder'], plan['target']
  old_root, new_root = str(folder), str(target)
  folder.rename(target)
  replacements = []
  for old, new in plan['moves']:
    source, dest = target / old, target / new
    dest.parent.mkdir(parents=True, exist_ok=True)
    source.rename(dest)
    replacements.append((f'{old_root}/{old}', f'{new_root}/{new}'))
  if plan['logs_in']:
    (target / 'logs').mkdir(exist_ok=True)
  for log in plan['logs_in']:
    log.rename(target / 'logs' / log.name)
  # every absolute path that pointed into the old folder now points at the new place, and
  # relative ones written before the move gain their new folder
  # folders that did not exist yet (a project never rendered) still get their new place, so a
  # path to them in the shot list points where dgvt will write them
  done = {old for old, _ in plan['moves']}
  for old, new in MOVES.items():
    if old not in done and '.' not in old:
      replacements += [(f'{old_root}/{old}/', f'{new_root}/{new}/'), (f'{old_root}/{old}"', f'{new_root}/{new}"')]
  replacements.sort(key=lambda r: -len(r[0]))
  replacements.append((old_root + '/', new_root + '/'))
  relative = [(f'"{old}/', f'"{new}/') for old, new in MOVES.items() if '.' not in old and '/' not in old]
  for name in SOURCE_TEXT:
    _rewrite(target / name, replacements + relative, relative_to=new_root)
  for path in (target / 'build').rglob('*') if (target / 'build').is_dir() else []:
    if path.suffix in BUILD_TEXT_SUFFIXES and path.is_file() and 'frames' not in path.parts:
      _rewrite(path, replacements)
  if (target / 'source' / 'takes').is_dir():
    bring_in_recordings(target / 'source' / 'takes', move=True)
  _project_toml(plan)
  if plan['git']:
    (target / '.gitignore').write_text(GITIGNORE)
    subprocess.run(['git', '-C', new_root, 'add', '-A'], check=True, capture_output=True)
    subprocess.run(['git', '-C', new_root, 'commit', '-q', '-m', 'chore: move to the source/build/export layout'],
                   capture_output=True)
  return target


def new_place(path, old_root, new_root):
  """Where a file from an old project folder is now, by the same moves the migration made."""
  path = str(path)
  if not path.startswith(old_root + '/'):
    return None
  rest = path[len(old_root) + 1:]
  for old in sorted(MOVES, key=len, reverse=True):
    if rest == old or rest.startswith(old + '/'):
      return f'{new_root}/{MOVES[old]}{rest[len(old):]}'
  return f'{new_root}/{rest}'


def _clips(folder):
  for clip in folder.GetClipList() or []:
    yield clip
  for sub in folder.GetSubFolderList() or []:
    yield from _clips(sub)


def relink(project, old_root, new_root):
  """Point each media pool clip that lived in the old folder at its new place. Returns
  (relinked, missing)."""
  relinked, missing = 0, []
  for clip in _clips(project.GetMediaPool().GetRootFolder()):
    target = new_place(clip.GetClipProperty('File Path'), old_root, new_root)
    if not target:
      continue
    if pathlib.Path(target).is_file() and clip.ReplaceClip(target):
      relinked += 1
    else:
      missing.append(target)
  return relinked, missing


def rename_resolve(root):
  """Rename each migrated project's Resolve project from the old `dgvt <id> <slug>` name to its
  folder name, and relink its media to the new folders. Resolve must be open.
  Returns [(old, new, what happened)]."""
  from . import resolve_build as rb
  manager = rb.connect().GetProjectManager()
  root = pathlib.Path(root).expanduser().resolve()
  done = []
  for folder in sorted(root.iterdir()):
    shotlist = folder / 'source' / '02-shotlist.toml'
    if not shotlist.is_file():
      continue
    video = tomllib.loads(shotlist.read_text()).get('video', {})
    old, new = f'dgvt {video.get("id")} {video.get("slug")}', folder.name
    project = manager.LoadProject(old) or manager.LoadProject(new)
    if not project:
      done.append((old, new, 'not in Resolve, skipped'))
      continue
    old_root = str(root / re.sub(r'^\d{4}-\d{2}-', '', folder.name))
    relinked, missing = relink(project, old_root, str(folder))
    renamed = project.GetName() == new or project.SetName(new)
    manager.SaveProject()
    what = ('renamed' if renamed else 'Resolve refused the rename') + f', {relinked} clips relinked'
    if missing:
      what += f', {len(missing)} not found (first: {missing[0]})'
    done.append((old, new, what))
  return done
