"""dgvt init (who presents, where the folders are) and dgvt doctor (is this machine ready).

The doctor checks run in the order a new machine gets set up, and every miss says how to fix it,
so a person, or the dgvt Claude skill, can work down the list one line at a time.
"""
import pathlib
import shutil
import subprocess
import sys

from . import brand_pack, settings

ROOT = brand_pack.ROOT


def check(name, ok, detail='', fix='', optional=False):
  return {'name': name, 'ok': bool(ok), 'detail': detail, 'fix': fix, 'optional': optional}


def _python():
  version = sys.version.split()[0]
  return check('Python 3.11 or newer', sys.version_info >= (3, 11), version,
               'install a newer Python: brew install python, then run dgvt from it')


def _settings():
  file = settings.path()
  if not file.is_file():
    return check('settings (dgvt init)', False, f'no {file}',
                 'python3 -m dgvt init  (asks your name, title and folders)')
  who = settings.load()['presenter']
  if not who['name']:
    return check('settings (dgvt init)', False, f'{file} has no presenter name',
                 'python3 -m dgvt init  (your name goes on the lower third and the outro)')
  return check('settings (dgvt init)', True, f'{who["name"]}, {file}')


def _tool(name, fix, optional=False):
  found = shutil.which(name)
  return check(name, found, found or 'not found', fix, optional)


def _pillow():
  try:
    import PIL
    return check('Pillow', True, PIL.__version__)
  except ImportError:
    return check('Pillow', False, 'not installed', 'python3 -m pip install pillow')


def _motion():
  return check('motion packages', brand_pack.motion_ready(), 'motion/node_modules',
               'python3 -m dgvt setup  (runs npm ci in motion/)')


def _gh():
  if not shutil.which('gh'):
    return check('GitHub CLI signed in', False, 'gh not found',
                 'brew install gh, then gh auth login (the brand pack downloads with it)')
  signed_in = subprocess.run(['gh', 'auth', 'status'], capture_output=True).returncode == 0
  return check('GitHub CLI signed in', signed_in, 'gh auth status',
               'gh auth login  (pick GitHub.com, then sign in with the account that can see the team repo)')


def _kit():
  if brand_pack.kit_ready():
    return check('brand kit', True, 'brand-kit/ (samgutentag-deepgram/devrel-brand-kit)')
  return check('brand kit', False, 'brand-kit/ is empty',
               'python3 -m dgvt setup  (or git submodule update --init brand-kit; needs read access to '
               'samgutentag-deepgram/devrel-brand-kit)')


def _brand():
  have, manifest = brand_pack.status()
  missing = [f for f, ok in have.items() if not ok]
  if missing:
    return check('brand pack', False, 'missing brand/' + ', brand/'.join(missing),
                 'python3 -m dgvt setup  (or python3 -m dgvt brand fetch; about 800 MB)')
  return check('brand pack', True, manifest.get('release', 'installed by hand'))


def _deepgram(env_files):
  from .config import deepgram_key
  try:
    deepgram_key(env_files)
    return check('Deepgram API key', True, 'DEEPGRAM_API_KEY')
  except SystemExit:
    return check('Deepgram API key', False, 'no DEEPGRAM_API_KEY',
                 f'make a key at console.deepgram.com, then add the line DEEPGRAM_API_KEY=... to {ROOT / ".env"}')


def _projects():
  root = settings.projects_root()
  if root.is_dir():
    return check('projects folder', True, str(root))
  return check('projects folder', False, f'{root} does not exist',
               f'mkdir -p "{root}", or pick another folder with python3 -m dgvt init')


def _chrome():
  from . import cdp
  found = cdp.find_chrome()
  return check('Google Chrome (dgvt capture)', found, found or 'not found',
               'install Google Chrome, or set DGVT_CHROME to a Chrome or Chromium binary. '
               'Only needed for dgvt capture', optional=True)


def _resolve():
  probe = subprocess.run([sys.executable, '-c', 'from dgvt import resolve_build as rb; r = rb.connect(); '
                          'print(r.GetProductName(), r.GetVersionString())'],
                         capture_output=True, text=True, timeout=20, cwd=ROOT)
  if probe.returncode == 0:
    return check('DaVinci Resolve', True, probe.stdout.strip())
  return check('DaVinci Resolve', False, 'not reachable',
               'install DaVinci Resolve Studio 21.1 or newer, open it, and set Preferences > System > '
               'General > External scripting using: Local. Only needed for build, assemble and shorts')


def run(env_files=(), resolve=True):
  checks = [_python(), _settings(), _pillow(),
            _tool('ffmpeg', 'brew install ffmpeg'), _tool('ffprobe', 'brew install ffmpeg'),
            _tool('node', 'brew install node  (the motion templates render with it)'),
            _motion(), _gh(), _kit(), _brand(), _deepgram(env_files), _projects(), _chrome()]
  if resolve:
    checks.append(_resolve())
  return checks


def report(checks):
  lines = []
  for c in checks:
    mark = 'ok  ' if c['ok'] else ('skip' if c['optional'] else 'MISS')
    lines.append(f'  {mark} {c["name"]}: {c["detail"]}' if c['detail'] else f'  {mark} {c["name"]}')
    if not c['ok'] and c['fix']:
      lines.append(f'       fix: {c["fix"]}')
  missing = [c for c in checks if not c['ok'] and not c['optional']]
  lines.append('\nready.' if not missing else f'\n{len(missing)} to fix, top to bottom.')
  return '\n'.join(lines)


PROMPTS = {
  'presenter': [('name', 'Your name, as it goes on the lower third'),
                ('title', 'Your title'),
                ('company', 'Company'),
                ('handle', 'Your social handle for the outro, like @you (blank for none)'),
                ('links', 'Link on the outro'),
                ('photo', 'Headshot for the end card, a portrait PNG (blank for none)')],
  'folders': [('projects', 'Projects folder'),
              ('archive', 'Archive folder (an external drive is fine)'),
              ('music', 'Music folder with music.toml (blank: the one in the brand pack)')],
}


def init(given, ask=True, force=False, read=input):
  """Write the settings file. `given` is {section: {key: value}} from flags; anything missing
  is asked for when `ask`, with the current value as the default."""
  file = settings.path()
  current = settings.load()
  if file.is_file() and not ask and not force and not any(given.values()):
    raise SystemExit(f'{file} exists. Pass values to change, or --force to rewrite it as is.')
  values = {section: dict(current[section]) for section in current}
  for section, keys in PROMPTS.items():
    for key, prompt in keys:
      if given.get(section, {}).get(key) is not None:
        values[section][key] = given[section][key]
      elif ask:
        answer = read(f'{prompt} [{values[section][key]}]: ').strip()
        if answer:
          values[section][key] = '' if answer == '-' else answer
  if not values['presenter']['name']:
    print('  note: no presenter name, so lower thirds and the outro will be blank. Run dgvt init again to add it.')
  return settings.write(values)
