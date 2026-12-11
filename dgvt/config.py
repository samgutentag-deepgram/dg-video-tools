import os
import pathlib
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
BRAND_DIR = ROOT / 'brand'
KIT_TOKENS = ROOT / 'brand-kit' / 'tokens' / 'tokens.toml'


def kit_palette():
  """The brand kit's colors, {name: '#RRGGBB'}."""
  try:
    with open(KIT_TOKENS, 'rb') as f:
      return tomllib.load(f)['palette']
  except FileNotFoundError:
    raise SystemExit('no brand kit in brand-kit/: run python3 -m dgvt setup (or git submodule update --init brand-kit)')


def load_brand():
  """brand.toml (dgvt's video rules) with the palette from the shared brand kit's tokens."""
  with open(BRAND_DIR / 'brand.toml', 'rb') as f:
    brand = tomllib.load(f)
  brand['palette'] = kit_palette()
  brand['font_path'] = lambda key: str(BRAND_DIR / 'fonts' / brand['fonts'][key])
  brand['logo_path'] = lambda key: str(BRAND_DIR / 'logo' / brand['logo'][key])
  return brand


def hex_to_rgb(value):
  value = value.lstrip('#')
  return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def color(brand, name_or_hex):
  if name_or_hex.startswith('#'):
    return hex_to_rgb(name_or_hex)
  return hex_to_rgb(brand['palette'][name_or_hex])


def angle_color(brand, letter):
  entry = brand['angle_colors'].get(letter, brand['angle_colors']['default'])
  return color(brand, entry['hex']), entry['resolve']


def deepgram_key(extra_env_files=()):
  """DEEPGRAM_API_KEY from the environment, else the first .env that has it."""
  key = os.environ.get('DEEPGRAM_API_KEY')
  if key:
    return key.strip()
  for path in [ROOT / '.env', *map(pathlib.Path, extra_env_files)]:
    if not path.is_file():
      continue
    for line in path.read_text().splitlines():
      name, _, value = line.partition('=')
      if name.strip() == 'DEEPGRAM_API_KEY' and value.strip():
        return value.strip().strip('"\'')
  raise SystemExit(f'No DEEPGRAM_API_KEY: set it in the environment or in {ROOT / ".env"}')
