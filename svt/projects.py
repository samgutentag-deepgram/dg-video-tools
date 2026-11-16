"""Housekeeping across projects: svt clean, svt index, svt publish and svt archive
(storage layout plan, docs/superpowers/plans/2026-11-16-storage-layout.md).

The projects folder is $SVT_PROJECTS (default ~/VideoContent/projects) and the archive is
$SVT_ARCHIVE (default /Volumes/VideoArchive/svt-archive). Archived projects are listed in
<projects>/archived.toml, so the index still shows them when the drive is unplugged.
"""
import datetime
import hashlib
import html
import json
import os
import pathlib
import re
import shutil
import tomllib

from . import paths
from .new import DEFAULT_ROOT

ARCHIVE_ROOT = pathlib.Path(os.environ.get('SVT_ARCHIVE', '/Volumes/VideoArchive/svt-archive')).expanduser()
TEMPLATE = pathlib.Path(__file__).parent / 'templates' / 'page.html'

# what svt clean deletes: renders the next assemble, shorts or render makes again on its own.
# build/ingest (transcripts, holds the takes file names) and build/placeholders (scratch reads)
# stay, because making them again costs a Deepgram call; --all deletes them too.
CLEAN = ('graphics', 'shorts_build', 'music', 'sheet')
# what an archive keeps: the work, the finals and the edit, not what svt can make again
ARCHIVED = ('project.toml', 'source', 'export')


def _yes(ask, question):
  """True when the answer is yes. Closed input (a script, a pipe that ran out) counts as no."""
  try:
    return ask(question).strip().lower() in ('y', 'yes')
  except EOFError:
    return False


def root_dir(root=None):
  return pathlib.Path(root or DEFAULT_ROOT).expanduser().resolve()


def size_of(path):
  path = pathlib.Path(path)
  if path.is_symlink() or not path.exists():
    return 0
  if path.is_file():
    return path.stat().st_size
  total = 0
  for folder, _, files in os.walk(path):
    for name in files:
      file = pathlib.Path(folder) / name
      if not file.is_symlink():
        total += file.stat().st_size
  return total


def gb(n):
  return f'{n / 1e9:.1f} GB' if n >= 1e8 else f'{n / 1e6:.0f} MB'


def find(project_id, root=None):
  """A project folder by its full name, or by the name without the date when that is unique."""
  root = root_dir(root)
  exact = root / project_id
  if (exact / 'project.toml').is_file():
    return paths.Project(exact)
  matches = [p for p in root.iterdir() if p.is_dir() and re.sub(r'^\d{4}-\d{2}-', '', p.name) == project_id]
  if len(matches) == 1:
    return paths.Project(matches[0])
  if matches:
    raise SystemExit(f'"{project_id}" matches {", ".join(p.name for p in matches)}. Use the full name.')
  raise SystemExit(f'No project "{project_id}" in {root}.')


def info(project):
  """project.toml as a dict, with [project] and [status] always present."""
  path = project.root / 'project.toml'
  data = tomllib.loads(path.read_text()) if path.is_file() else {}
  data.setdefault('project', {})
  data.setdefault('status', {'state': 'active', 'published': '', 'urls': [], 'archived_to': ''})
  return data


def set_status(project, **values):
  """Change keys in [status] of project.toml, keeping every comment and the rest of the file."""
  path = project.root / 'project.toml'
  text = path.read_text()
  if '[status]' not in text:
    text = text.rstrip('\n') + '\n\n[status]\nstate = "active"\npublished = ""\nurls = []\narchived_to = ""\n'
  head, _, status = text.partition('[status]')
  for key, value in values.items():
    rendered = json.dumps(value) if not isinstance(value, datetime.date) else value.isoformat()
    line = f'{key} = {rendered}'
    status, n = re.subn(rf'^{key} = [^#\n]*?(\s*#.*)?$', lambda m: line + (m.group(1) or ''), status, count=1, flags=re.M)
    if not n:
      status = status.rstrip('\n') + f'\n{line}\n'
  path.write_text(head + '[status]' + status)


# --- svt clean ---------------------------------------------------------------------------

def clean_targets(project, everything=False):
  keys = CLEAN + (('ingest', 'placeholders') if everything else ())
  return [getattr(project, key) for key in keys if getattr(project, key).exists()]


def clean(project, everything=False, ask=input):
  if not project.new:
    raise SystemExit(f'{project.name} is in the old layout. Run svt migrate first.')
  targets = clean_targets(project, everything)
  total = sum(size_of(t) for t in targets)
  if not targets:
    print(f'{project.name}: nothing to clean')
    return 0
  print(f'{project.name}: {gb(total)} that svt makes again')
  for target in targets:
    print(f'  {project.rel(target):28} {gb(size_of(target))}')
  if ask and not _yes(ask, 'Delete these? y/n '):
    print('  kept')
    return 0
  for target in targets:
    shutil.rmtree(target) if target.is_dir() else target.unlink()
  print(f'  freed {gb(total)}')
  return total


# --- svt index ---------------------------------------------------------------------------

def archived_list(root=None):
  path = root_dir(root) / 'archived.toml'
  return tomllib.loads(path.read_text()).get('project', []) if path.is_file() else []


def _link(path, label):
  return f'<a href="{html.escape(pathlib.Path(path).as_uri())}">{html.escape(label)}</a>'


def _row(project, data, child=False):
  p, s = data['project'], data['status']
  links = []
  for label, path in (('folder', project.root), ('script', project.script), ('shot list', project.shotlist),
                      ('exports', project.export), ('logs', project.logs)):
    if path.exists():
      links.append(_link(path, label))
  links += [f'<a href="{html.escape(u)}">{html.escape(u)}</a>' for u in s.get('urls', [])]
  title = html.escape(p.get('title') or project.name)
  meta = [html.escape(project.name), str(p.get('created', '')), gb(size_of(project.root)),
          f'Resolve: {html.escape(project.name)}']
  if s.get('published'):
    meta.append(f'published {s["published"]}')
  return (f'<li class="{"child" if child else ""}"><strong>{title}</strong>'
          f'<span class="meta">{" · ".join(meta)}</span><span class="links">{" · ".join(links)}</span></li>')


def build_index(root=None):
  root = root_dir(root)
  projects = []
  for folder in sorted(root.iterdir(), reverse=True):
    if (folder / 'project.toml').is_file():
      project = paths.Project(folder)
      projects.append((project, info(project)))
  names = {p.name for p, _ in projects}
  children = {}
  for project, data in projects:
    parent = data['project'].get('parent', '')
    if parent and parent in names:
      children.setdefault(parent, []).append((project, data))
  sections = []
  for state, heading in (('active', 'Active'), ('published', 'Published')):
    rows = []
    for project, data in projects:
      if data['status'].get('state', 'active') != state or data['project'].get('parent', '') in names:
        continue
      rows.append(_row(project, data))
      rows += [_row(c, d, child=True) for c, d in children.get(project.name, [])]
    sections.append(f'<h2>{heading} ({len(rows)})</h2>' + (f'<ul class="projects">{"".join(rows)}</ul>' if rows else '<p class="meta">None.</p>'))
  archived = archived_list(root)
  rows = []
  for entry in sorted(archived, key=lambda e: e['id'], reverse=True):
    where = pathlib.Path(entry['path'])
    online = where.is_dir()
    place = _link(where, 'open on the drive') if online else f'drive offline: {html.escape(str(where))}'
    rows.append(f'<li><strong>{html.escape(entry.get("title", entry["id"]))}</strong>'
                f'<span class="meta">{html.escape(entry["id"])} · archived {entry.get("archived", "")} · '
                f'{gb(entry.get("size", 0))}</span><span class="links">{place}</span></li>')
  sections.append(f'<h2>Archived ({len(rows)})</h2>' + (f'<ul class="projects">{"".join(rows)}</ul>' if rows else '<p class="meta">None yet.</p>'))
  total = sum(size_of(p.root) for p, _ in projects)
  body = (f'<h1>Video projects</h1><p class="meta">{html.escape(str(root))} · {len(projects)} on this Mac, '
          f'{gb(total)} · rebuilt {datetime.datetime.now():%Y-%m-%d %H:%M} by <code>svt index</code></p>'
          + ''.join(sections))
  page = TEMPLATE.read_text()
  page = page.replace('<title>DOCUMENT TITLE</title>', '<title>Video projects</title>')
  page = re.sub(r'(<!-- ===== CONTENT START ===== -->\n).*?(\n<!-- ===== CONTENT END ===== -->)',
                lambda m: m.group(1) + body + m.group(2), page, flags=re.S)
  page = page.replace('/* ===== Document-specific styles may be ADDED below this line ===== */',
                      '/* ===== Document-specific styles may be ADDED below this line ===== */\n'
                      '  ul.projects { list-style: none; padding: 0; }\n'
                      '  ul.projects li { padding: 0.6rem 0; border-bottom: 1px solid var(--rule); }\n'
                      '  ul.projects li.child { padding-left: 1.5rem; }\n'
                      '  ul.projects li strong { display: block; font-family: system-ui, sans-serif; }\n'
                      '  .meta, .links { display: block; font-family: system-ui, sans-serif; font-size: 0.85rem; color: var(--muted); }\n'
                      '  .links { margin-top: 0.15rem; }')
  out = root / 'index.html'
  out.write_text(page)
  return out


# --- svt publish -------------------------------------------------------------------------

def save_drp(project, resolve_name=None):
  """Export the Resolve project into the folder. Returns the path, or None when Resolve is closed."""
  try:
    from . import resolve_build as rb
    manager = rb.connect().GetProjectManager()
  except (SystemExit, ImportError, OSError):
    return None
  name = resolve_name or project.name
  if not manager.ExportProject(name, str(project.drp), True):
    return None
  return project.drp


def publish(project, url, today=None):
  data = info(project)
  urls = list(data['status'].get('urls', []))
  if url and url not in urls:
    urls.append(url)
  set_status(project, state='published', published=(today or datetime.date.today()).isoformat(), urls=urls)
  drp = save_drp(project)
  print(f'{project.name}: published' + (f', {url}' if url else ''))
  print(f'  saved {project.rel(drp)}' if drp else '  Resolve is closed, so no .drp was saved. Run svt publish again with it open.')


# --- svt archive -------------------------------------------------------------------------

def _digest(path):
  h = hashlib.sha256()
  with open(path, 'rb') as f:
    for chunk in iter(lambda: f.read(1 << 20), b''):
      h.update(chunk)
  return h.hexdigest()


def _files(folder):
  for path in sorted(pathlib.Path(folder).rglob('*')):
    if path.is_file() and not path.is_symlink() and path.name != '.DS_Store':
      yield path


def family(project, root=None):
  """The project plus the ones archived with it: its parent and the vertical projects that
  name it (or its parent), since they share footage."""
  root = root_dir(root)
  top = info(project)['project'].get('parent') or project.name
  members = [paths.Project(root / top)] if (root / top / 'project.toml').is_file() else [project]
  for folder in sorted(root.iterdir()):
    if folder.name != top and (folder / 'project.toml').is_file():
      if info(paths.Project(folder))['project'].get('parent') == top:
        members.append(paths.Project(folder))
  return members


def copy_and_check(project, dest):
  """Copy what an archive keeps, then read every copy back against the original."""
  pairs = []
  for name in ARCHIVED + ((project.drp.name,) if project.drp.is_file() else ()):
    source = project.root / name
    if not source.exists():
      continue
    files = [source] if source.is_file() else list(_files(source))
    for file in files:
      target = dest / file.relative_to(project.root)
      target.parent.mkdir(parents=True, exist_ok=True)
      shutil.copy2(file, target)
      pairs.append((file, target))
  # recordings may still be links (an older project); the archive gets the real file
  for link in project.root.rglob('*'):
    if link.is_symlink() and link.is_relative_to(project.source) and link.resolve().is_file():
      target = dest / link.relative_to(project.root)
      target.parent.mkdir(parents=True, exist_ok=True)
      shutil.copy2(link.resolve(), target)
      pairs.append((link.resolve(), target))
  bad = [str(a) for a, b in pairs if a.stat().st_size != b.stat().st_size or _digest(a) != _digest(b)]
  return pairs, bad


def archive(project, root=None, archive_root=None, ask=input, today=None):
  root, archive_root = root_dir(root), pathlib.Path(archive_root or ARCHIVE_ROOT)
  if not archive_root.parent.is_dir():
    raise SystemExit(f'The archive drive is not plugged in ({archive_root.parent} is missing).')
  members = family(project, root)
  if len(members) > 1:
    print(f'{", ".join(m.name for m in members)} share footage, so they are archived together.')
  copied = []
  for member in members:
    dest = archive_root / member.name
    if dest.exists():
      raise SystemExit(f'{dest} already exists. Nothing was copied for {member.name}.')
    if not save_drp(member):
      print(f'  {member.name}: Resolve is closed, so the archive has no .drp. The edit stays in Resolve.')
    pairs, bad = copy_and_check(member, dest)
    if bad:
      raise SystemExit(f'{member.name}: {len(bad)} copied file(s) did not match, first {bad[0]}. '
                       'Nothing was deleted. The partial copy is at ' + str(dest))
    size = sum(b.stat().st_size for _, b in pairs)
    print(f'  {member.name}: {len(pairs)} files, {gb(size)} copied to {dest} and checked')
    copied.append((member, dest, size))
  print('  The archive drive is now the only copy of these projects once the Mac copy goes. '
        'Back it up when you add a second drive or a cloud backup.')
  today = today or datetime.date.today()
  with open(root / 'archived.toml', 'a') as f:
    for member, dest, size in copied:
      data = info(member)
      title = data['project'].get('title', member.name).replace('"', '\\"')
      f.write(f'\n[[project]]\nid = "{member.name}"\ntitle = "{title}"\narchived = {today.isoformat()}\n'
              f'path = "{dest}"\nsize = {size}\nparent = "{data["project"].get("parent", "")}"\n')
      set_status(member, state='archived', archived_to=str(dest))
      (dest / 'project.toml').write_text((member.root / 'project.toml').read_text())
  if ask and _yes(ask, 'Delete the Mac copies? y/n '):
    for member, _, _ in copied:
      shutil.rmtree(member.root)
      print(f'  deleted {member.root}')
  else:
    print('  kept the Mac copies; delete them yourself when you are ready')
  return [dest for _, dest, _ in copied]
