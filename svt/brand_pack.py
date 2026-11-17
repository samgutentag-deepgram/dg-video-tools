"""The brand pack: the official Voice Textures and props the motion templates draw on, Mac's
launch-event intro bumper, and the music library (Pixabay, no attribution required).

They are too big for git (about 800 MB), so they travel as one zip attached to a
GitHub release on this repo. Only people who can read the repo can download it.

  svt brand status     what is here, and what is missing
  svt brand fetch      download the pack from the repo's release and unpack it into brand/
  svt brand fetch --file pack.zip   unpack a pack you downloaded yourself
  svt brand publish    zip this machine's brand files and upload them as the release (maintainers)
"""
import datetime
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
BRAND = ROOT / 'brand'
# the folders the templates and svt read (motion/templates/assets/textures, official and music link
# here). On the maintainer's Mac, brand/music and the file in brand/intro may be links to the
# originals; publish follows them.
FOLDERS = ('textures', 'official', 'intro', 'music')
MANIFEST = BRAND / 'pack.json'
TAG = 'brand-pack'
NAME = 'svt-brand-pack.zip'
# a file each folder must have for the pack to count as there
PROBES = {'textures': 'd-pink-wide.png', 'official': 'shapes', 'intro': 'Deepgram_IntroBumper_Clean.mov',
          'music': 'music.toml'}


def status():
  """{folder: True/False} and the installed pack's manifest ({} when none)."""
  have = {f: (BRAND / f / PROBES[f]).exists() for f in FOLDERS}
  manifest = json.loads(MANIFEST.read_text()) if MANIFEST.is_file() else {}
  return have, manifest


def motion_ready():
  """The motion packages (gsap for the builder's preview, hyperframes for renders) are installed."""
  return (ROOT / 'motion' / 'node_modules' / 'gsap' / 'dist' / 'gsap.min.js').is_file()


def repo_slug():
  """owner/name of this checkout's GitHub remote."""
  url = subprocess.run(['git', '-C', str(ROOT), 'remote', 'get-url', 'origin'],
                       capture_output=True, text=True).stdout.strip()
  match = re.search(r'github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$', url)
  if not match:
    raise SystemExit(f'origin is not a GitHub repo ({url or "no origin"}); pass --repo owner/name')
  return match.group(1)


def _files():
  for folder in FOLDERS:
    base = BRAND / folder
    if not base.is_dir():
      raise SystemExit(f'no {base} on this machine: publish from the machine that has the brand files')
    for dirpath, _, names in os.walk(base, followlinks=True):
      for name in sorted(names):
        if name == '.DS_Store':
          continue
        path = pathlib.Path(dirpath) / name
        yield path, path.relative_to(BRAND)


def pack(out):
  """Zip the brand folders, with a manifest, into out. Returns the manifest."""
  files = list(_files())
  manifest = {'version': datetime.date.today().isoformat(), 'files': len(files),
              'bytes': sum(p.stat().st_size for p, _ in files), 'folders': list(FOLDERS)}
  with zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED) as z:   # PNGs are compressed already
    for path, arc in files:
      z.write(path, f'brand/{arc}')
    z.writestr('brand/pack.json', json.dumps(manifest, indent=2) + '\n')
  return manifest


def unpack(zip_path):
  """Unpack a brand pack zip into brand/. Returns its manifest."""
  with zipfile.ZipFile(zip_path) as z:
    names = z.namelist()
    if 'brand/pack.json' not in names:
      raise SystemExit(f'{zip_path} is not an svt brand pack (no brand/pack.json)')
    bad = [n for n in names if not n.startswith('brand/') or '..' in pathlib.PurePosixPath(n).parts]
    if bad:
      raise SystemExit(f'{zip_path} has files outside brand/: {bad[:3]}')
    manifest = json.loads(z.read('brand/pack.json'))
    for folder in manifest.get('folders', FOLDERS):
      target = BRAND / folder
      if target.is_symlink():
        raise SystemExit(f'{target} is a link to another folder; remove the link to unpack here')
    z.extractall(ROOT)
  return manifest


def _gh(*args):
  if not shutil.which('gh'):
    raise SystemExit('needs the GitHub CLI: brew install gh, then gh auth login '
                     '(or download the pack from the release page and use --file)')
  result = subprocess.run(['gh', *args], capture_output=True, text=True)
  if result.returncode != 0:
    raise SystemExit(f'gh {args[0]} {args[1]}: {(result.stderr or result.stdout).strip()}')
  return result.stdout


def fetch(repo=None, file=None):
  """Download the pack from the repo's brand-pack release (or use a local zip) and unpack it."""
  if file:
    return unpack(pathlib.Path(file).expanduser())
  repo = repo or repo_slug()
  with tempfile.TemporaryDirectory() as tmp:
    print(f'downloading the brand pack from {repo} (about 800 MB)...', flush=True)
    _gh('release', 'download', TAG, '--repo', repo, '--pattern', NAME, '--dir', tmp)
    return unpack(pathlib.Path(tmp) / NAME)


def publish(repo=None):
  """Zip this machine's brand files and attach them to the repo's brand-pack release."""
  repo = repo or repo_slug()
  with tempfile.TemporaryDirectory() as tmp:
    out = pathlib.Path(tmp) / NAME
    manifest = pack(out)
    size = out.stat().st_size / 1e6
    print(f'packed {manifest["files"]} files, {size:.0f} MB; uploading to {repo}...', flush=True)
    notes = (f'The official Voice Textures and props, the intro bumper and the music library, {manifest["version"]}. '
             f'Install with: python3 -m svt brand fetch')
    exists = subprocess.run(['gh', 'release', 'view', TAG, '--repo', repo], capture_output=True).returncode == 0
    if exists:
      _gh('release', 'upload', TAG, str(out), '--repo', repo, '--clobber')
      _gh('release', 'edit', TAG, '--repo', repo, '--notes', notes)
    else:
      _gh('release', 'create', TAG, str(out), '--repo', repo, '--title', 'Brand pack', '--notes', notes, '--latest=false')
  return manifest
