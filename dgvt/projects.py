"""Housekeeping across projects: dgvt clean, dgvt index, dgvt publish and dgvt archive
(storage layout plan, docs/superpowers/plans/2026-11-16-storage-layout.md).

The projects folder and the archive come from dgvt init's settings ($DGVT_PROJECTS and
$DGVT_ARCHIVE win over them). Archived projects are listed in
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
from . import settings

TEMPLATE = pathlib.Path(__file__).parent / 'templates' / 'page.html'

# what dgvt clean deletes: renders the next assemble, shorts or render makes again on its own.
# build/ingest (transcripts, holds the takes file names) and build/placeholders (scratch reads)
# stay, because making them again costs a Deepgram call; --all deletes them too.
CLEAN = ('graphics', 'shorts_build', 'music', 'sheet')
# what an archive keeps: the work, the finals and the edit, not what dgvt can make again
ARCHIVED = ('project.toml', 'source', 'export')


def _yes(ask, question):
  """True when the answer is yes. Closed input (a script, a pipe that ran out) counts as no."""
  try:
    return ask(question).strip().lower() in ('y', 'yes')
  except EOFError:
    return False


def root_dir(root=None):
  return pathlib.Path(root or settings.projects_root()).expanduser().resolve()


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


# --- dgvt clean ---------------------------------------------------------------------------

def clean_targets(project, everything=False):
  keys = CLEAN + (('ingest', 'placeholders') if everything else ())
  return [getattr(project, key) for key in keys if getattr(project, key).exists()]


def costly_warning(project, targets):
  """What deleting ingest/ or placeholders/ breaks until they are made again (Deepgram calls)."""
  lines = []
  if project.ingest in targets:
    lines.append(f'  warning: {project.rel(project.ingest)}/ holds the transcripts and the frozen-frame holds your '
                 f'takes file names. Until `dgvt ingest` runs again, tighten stops and assemble cannot import the holds.')
  if project.placeholders in targets:
    lines.append(f'  warning: {project.rel(project.placeholders)}/ holds the cards and scratch reads. Until `dgvt render` '
                 f'runs again, they show Media Offline in Resolve.')
  if lines:
    lines.append('  Making them again costs Deepgram calls. Only do this for a finished video.')
  return lines


def clean(project, everything=False, ask=input):
  if not project.new:
    raise SystemExit(f'{project.name} is in the old layout. Run dgvt migrate first.')
  targets = clean_targets(project, everything)
  total = sum(size_of(t) for t in targets)
  if not targets:
    print(f'{project.name}: nothing to clean')
    return 0
  print(f'{project.name}: {gb(total)} that dgvt makes again')
  for target in targets:
    print(f'  {project.rel(target):28} {gb(size_of(target))}')
  for line in costly_warning(project, targets):
    print(line)
  if ask and not _yes(ask, 'Delete these? y/n '):
    print('  kept')
    return 0
  for target in targets:
    shutil.rmtree(target) if target.is_dir() else target.unlink()
  print(f'  freed {gb(total)}')
  return total


# --- dgvt index ---------------------------------------------------------------------------

def archived_list(root=None):
  path = root_dir(root) / 'archived.toml'
  return tomllib.loads(path.read_text()).get('project', []) if path.is_file() else []


VIDEO = ('.mp4', '.mov', '.m4v', '.mkv')


def thumb_source(project):
  """The video a project's tile shows a frame of: a final, else a recording, else a scratch read."""
  finals = sorted(f for f in project.export.glob('*') if f.suffix.lower() in VIDEO) if project.export.is_dir() else []
  finals.sort(key=lambda f: ('master' in f.name, '1080p' in f.name))
  if finals:
    return finals[0]
  if project.takes_file.is_file():
    clips = tomllib.loads(project.takes_file.read_text()).get('clips', {}).values()
    for clip in sorted(clips, key=lambda c: c.get('angle') != 'face'):
      path = project.resolve(clip.get('file', ''))
      if path.suffix.lower() in VIDEO and path.is_file() and '/holds/' not in str(path):
        return path
  for folder in (project.takes, project.placeholders):
    if folder.is_dir():
      found = sorted(f for f in folder.rglob('*') if f.suffix.lower() in VIDEO)
      if found:
        return found[0]
  return None


def thumbnail(project, root):
  """<projects>/.index/<name>.jpg: one frame a quarter of the way in, made again when the video
  changes. It lives outside the project so it survives dgvt clean and shows for archived ones."""
  from .media import probe, run
  source = thumb_source(project)
  out = root / '.index' / f'{project.name}.jpg'
  if not source:
    return out if out.is_file() else None
  if out.is_file() and out.stat().st_mtime >= source.stat().st_mtime:
    return out
  out.parent.mkdir(exist_ok=True)
  try:
    at = max(0.5, probe(source)['duration'] * 0.25)
    run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-ss', f'{at:.2f}', '-i', str(source),
         '-frames:v', '1', '-vf', 'scale=640:-2', '-q:v', '4', str(out)])
  except (OSError, RuntimeError, ValueError, KeyError, SystemExit) as error:  # a broken video should not stop the page
    print(f'  no thumbnail for {project.name}: {error}')
    return out if out.is_file() else None
  return out if out.is_file() else None


def _link(path, label):
  return f'<a href="{html.escape(pathlib.Path(path).as_uri())}">{html.escape(label)}</a>'


STAGES = ('Idea', 'Script written', 'Shot list ready, not recorded', 'Recorded, not exported', 'Exported')


def stage(project):
  """How far a project has got, from the files in it, so a tile shows where work has not started."""
  if project.export.is_dir() and any(f.suffix.lower() in VIDEO for f in project.export.iterdir()):
    return 'Exported'
  if project.takes_file.is_file():
    return 'Recorded, not exported'
  if project.shotlist.is_file():
    return 'Shot list ready, not recorded'
  if project.script.is_file():
    return 'Script written'
  return 'Idea'


def _tall(thumb):
  """A 9:16 frame shows whole on a dark tile instead of cropped to its middle."""
  from PIL import Image
  try:
    with Image.open(thumb) as image:
      return ' class="tall"' if image.height > image.width else ''
  except OSError:
    return ''


def _tile(project, data, root, parent_title=None):
  p, s = data['project'], data['status']
  links = []
  for label, path in (('folder', project.root), ('script', project.script), ('shot list', project.shotlist),
                      ('exports', project.export), ('logs', project.logs)):
    if path.exists():
      links.append(_link(path, label))
  links += [f'<a href="{html.escape(u)}">watch</a>' for u in s.get('urls', [])]
  thumb = thumbnail(project, root)
  picture = (f'<img src=".index/{html.escape(thumb.name)}" alt=""{_tall(thumb)}>' if thumb
             else f'<span class="none">{html.escape(p.get("title") or project.name)}</span>')
  meta = [html.escape(project.name), f'{p.get("created", "")} · {gb(size_of(project.root))}']
  if s.get('published'):
    meta.append(f'published {s["published"]}')
  where = stage(project)
  early = ' early' if STAGES.index(where) < 3 else ''
  badge = f'<span class="badge stage{early}">{where}</span>'
  if parent_title:
    badge += f' <span class="badge">9:16 of {html.escape(parent_title)}</span>'
  return (f'<li class="tile"><a class="pic" href="{html.escape(project.root.as_uri())}">{picture}</a>'
          f'<strong>{html.escape(p.get("title") or project.name)}</strong>{badge}'
          + ''.join(f'<span class="meta">{m}</span>' for m in meta)
          + f'<span class="links">{" · ".join(links)}</span></li>')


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
      rows.append(_tile(project, data, root))
      title = data['project'].get('title') or project.name
      rows += [_tile(c, d, root, parent_title=title) for c, d in children.get(project.name, [])]
    sections.append(f'<h2>{heading} ({len(rows)})</h2>' + (f'<ul class="grid">{"".join(rows)}</ul>' if rows else '<p class="meta">None.</p>'))
  archived = archived_list(root)
  rows = []
  for entry in sorted(archived, key=lambda e: e['id'], reverse=True):
    where = pathlib.Path(entry['path'])
    online = where.is_dir()
    place = _link(where, 'open on the drive') if online else f'drive offline: {html.escape(str(where))}'
    thumb = root / '.index' / f'{entry["id"]}.jpg'
    picture = f'<img src=".index/{html.escape(thumb.name)}" alt=""{_tall(thumb)}>' if thumb.is_file() else f'<span class="none">{html.escape(entry.get("title", entry["id"]))}</span>'
    rows.append(f'<li class="tile"><span class="pic">{picture}</span><strong>{html.escape(entry.get("title", entry["id"]))}</strong>'
                f'<span class="meta">{html.escape(entry["id"])} · archived {entry.get("archived", "")} · '
                f'{gb(entry.get("size", 0))}</span><span class="links">{place}</span></li>')
  sections.append(f'<h2>Archived ({len(rows)})</h2>' + (f'<ul class="grid">{"".join(rows)}</ul>' if rows else '<p class="meta">None yet.</p>'))
  total = sum(size_of(p.root) for p, _ in projects)
  body = (f'<h1>Video projects</h1><p class="meta">{html.escape(str(root))} · {len(projects)} on this Mac, '
          f'{gb(total)} · rebuilt {datetime.datetime.now():%Y-%m-%d %H:%M} by <code>dgvt index</code></p>'
          + ''.join(sections))
  page = TEMPLATE.read_text()
  page = page.replace('<title>DOCUMENT TITLE</title>', '<title>Video projects</title>')
  page = re.sub(r'(<!-- ===== CONTENT START ===== -->\n).*?(\n<!-- ===== CONTENT END ===== -->)',
                lambda m: m.group(1) + body + m.group(2), page, flags=re.S)
  page = page.replace('/* ===== Document-specific styles may be ADDED below this line ===== */',
                      '/* ===== Document-specific styles may be ADDED below this line ===== */\n'
                      '  body { max-width: 64rem; }\n'
                      '  ul.grid { list-style: none; padding: 0; display: grid; gap: 1.5rem 1.25rem;\n'
                      '    grid-template-columns: repeat(3, minmax(0, 1fr)); }\n'
                      '  @media (max-width: 800px) { ul.grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }\n'
                      '  @media (max-width: 520px) { ul.grid { grid-template-columns: 1fr; } }\n'
                      '  .tile { min-width: 0; page-break-inside: avoid; }\n'
                      '  .tile .pic { display: block; aspect-ratio: 16 / 9; border-radius: 6px; overflow: hidden;\n'
                      '    background: var(--code-bg); border: 1px solid var(--rule); margin-bottom: 0.5rem; }\n'
                      '  .tile img { width: 100%; height: 100%; object-fit: cover; display: block; }\n'
                      '  .tile img.tall { object-fit: contain; background: #111; }\n'
                      '  .tile a.pic { text-decoration: none; }\n'
                      '  .tile .none { display: flex; height: 100%; align-items: center; justify-content: center;\n'
                      '    padding: 1rem; text-align: center; color: var(--faint); font-family: system-ui, sans-serif; }\n'
                      '  .tile strong { display: block; font-family: system-ui, sans-serif; line-height: 1.3; }\n'
                      '  .badge { display: inline-block; margin: 0.2rem 0; font-family: system-ui, sans-serif; font-size: 0.75rem;\n'
                      '    padding: 0.05rem 0.45rem; border-radius: 999px; background: var(--setup-bg); border: 1px solid var(--rule); }\n'
                      '  .badge.early { background: var(--watch-bg); border-color: var(--watch-border); }\n'
                      '  .meta, .links { display: block; margin-top: 0.15rem; font-family: system-ui, sans-serif; font-size: 0.82rem; color: var(--muted);\n'
                      '    overflow-wrap: anywhere; }\n'
                      '  .links { margin-top: 0.15rem; }')
  out = root / 'index.html'
  out.write_text(page)
  return out


# --- dgvt publish -------------------------------------------------------------------------

def resolve_name(project):
  """The Resolve project's name: the folder's in the new layout, "dgvt <id> <slug>" before it."""
  if project.new or not project.shotlist.is_file():
    return project.name
  try:
    video = tomllib.loads(project.shotlist.read_text()).get('video', {})
  except tomllib.TOMLDecodeError:
    return project.name
  return f'dgvt {video["id"]} {video["slug"]}' if video.get('id') and video.get('slug') else project.name


def save_drp(project, name=None):
  """Export the Resolve project into the folder. Returns (path, None), or (None, why not)."""
  name = name or resolve_name(project)
  try:
    from . import resolve_build as rb
    manager = rb.connect().GetProjectManager()
  except (SystemExit, ImportError, OSError):
    return None, 'Resolve is closed'
  if not manager.ExportProject(name, str(project.drp), True):
    return None, f'Resolve has no project named "{name}"'
  return project.drp, None


def publish(project, url, today=None):
  data = info(project)
  urls = list(data['status'].get('urls', []))
  if url and url not in urls:
    urls.append(url)
  set_status(project, state='published', published=(today or datetime.date.today()).isoformat(), urls=urls)
  drp, why = save_drp(project)
  print(f'{project.name}: published' + (f', {url}' if url else ''))
  print(f'  saved {project.rel(drp)}' if drp else f'  {why}, so no .drp was saved. Run dgvt publish again once it is.')


# --- dgvt archive -------------------------------------------------------------------------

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
  root, archive_root = root_dir(root), pathlib.Path(archive_root or settings.archive_root())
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
    drp, why = save_drp(member)
    if not drp:
      print(f'  {member.name}: {why}, so the archive has no .drp. The edit stays in Resolve.')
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
