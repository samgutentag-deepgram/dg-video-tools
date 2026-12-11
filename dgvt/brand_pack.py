"""The brand pack: the official Voice Textures and props the motion templates draw on, Mac's
launch-event intro bumper, and the music library (Pixabay, no attribution required).

They come from the shared brand kit (samgutentag-deepgram/devrel-brand-kit), checked out as the
brand-kit/ submodule. The big files are too large for git (about 800 MB), so they travel as one zip
on a release of the kit repo; the kit's media.toml names the release that goes with the pinned kit.
`fetch` unpacks it into brand-kit/media/ and links each folder into brand/, where dgvt and the
motion templates read it. Only people who can read the kit repo can download it.

  dgvt brand status     what is here, and what is missing
  dgvt brand fetch      download the kit's media release and unpack it
  dgvt brand fetch --file devrel-brand-media.zip   unpack a zip you downloaded yourself
  dgvt brand publish    upload the kit's media/ as its release (maintainers; runs the kit's script)
"""
import json
import pathlib
import subprocess
import sys
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
BRAND = ROOT / 'brand'
KIT = ROOT / 'brand-kit'
MEDIA = KIT / 'media'
MANIFEST = MEDIA / 'pack.json'
# The kit v1 layout, used until the submodule is checked out so status can still say what's missing.
DEFAULT_PROBES = {'textures': 'd-pink-wide.png', 'official': 'shapes',
                  'intro': 'Deepgram_IntroBumper_Clean.mov', 'music': 'music.toml'}


def _media_config():
  path = KIT / 'media.toml'
  if not path.is_file():
    raise SystemExit('no brand kit in brand-kit/: run python3 -m dgvt setup '
                     '(or git submodule update --init brand-kit)')
  try:
    return tomllib.loads(path.read_text())
  except tomllib.TOMLDecodeError as e:
    raise SystemExit(f'brand-kit/media.toml is not valid TOML: {e}')


def probes():
  """{folder: a file it must have}, from the kit's media.toml."""
  try:
    return dict(_media_config()['folders'])
  except SystemExit:
    return dict(DEFAULT_PROBES)


def kit_ready():
  """The brand-kit submodule is checked out (its tokens are there)."""
  return (KIT / 'tokens' / 'tokens.toml').is_file()


def status():
  """{folder: True/False} as dgvt reads them through brand/, and the installed media's manifest."""
  have = {f: (BRAND / f / probe).exists() for f, probe in probes().items()}
  manifest = json.loads(MANIFEST.read_text()) if MANIFEST.is_file() else {}
  return have, manifest


def motion_ready():
  """The motion packages (gsap for the builder's preview, hyperframes for renders) are installed."""
  return (ROOT / 'motion' / 'node_modules' / 'gsap' / 'dist' / 'gsap.min.js').is_file()


def init_kit():
  """Check out the brand-kit submodule if it isn't there yet."""
  if kit_ready():
    return
  result = subprocess.run(['git', '-C', str(ROOT), 'submodule', 'update', '--init', 'brand-kit'],
                          capture_output=True, text=True)
  if result.returncode != 0 or not kit_ready():
    raise SystemExit('could not check out the brand kit (git submodule update --init brand-kit): '
                     f'{(result.stderr or result.stdout).strip()}\n'
                     'Your GitHub account needs read access to samgutentag-deepgram/devrel-brand-kit.')


def link_media():
  """Point brand/<folder> at brand-kit/media/<folder> where brand/ has nothing yet. A folder that is
  already there (a real folder, or a link to your own originals) is left alone. Returns the new links."""
  linked = []
  for folder in probes():
    target = BRAND / folder
    if target.exists() or target.is_symlink():
      continue
    target.symlink_to(pathlib.Path('..') / 'brand-kit' / 'media' / folder)
    linked.append(folder)
  return linked


def _kit_media(*args):
  script = KIT / 'scripts' / 'media'
  if not script.is_file():
    raise SystemExit(f'no {script}: run git submodule update --init brand-kit')
  result = subprocess.run([sys.executable, str(script), *args])
  if result.returncode != 0:
    raise SystemExit(f'brand-kit/scripts/media {args[0]} failed (exit {result.returncode})')


def fetch(file=None):
  """Download the kit's media release (or unpack a local zip), then link it into brand/."""
  init_kit()
  _kit_media('fetch', *(['--file', str(pathlib.Path(file).expanduser())] if file else []))
  link_media()
  missing = [f for f, ok in status()[0].items() if not ok]
  if missing:
    raise SystemExit(f'fetched, but brand/{", brand/".join(missing)} still has no files: something else is '
                     'already there. Move it aside and run python3 -m dgvt brand fetch again')
  return status()[1]


def publish():
  """Upload brand-kit/media/ as the kit's media release. To ship new media, bump `release` in the
  kit's media.toml first; the kit refuses to overwrite a published release."""
  init_kit()
  _kit_media('publish')
  return status()[1] or {'release': _media_config()['release']}
