"""The brand-material look for shorts (2026 kit p14): felt textures behind a shrunk face,
paper headline chips, film grain. Every knob is in brand.toml [shorts.look]; a short in
shorts.toml can pick its own texture with `texture = "green"`.

The textures are page images from the brand kit PDF, cut to 9:16 into
brand/textures/ by motion/templates/tools/official_textures.py (kept out of git).
"""
import hashlib
import pathlib
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .config import BRAND_DIR

TEXTURE_DIR = BRAND_DIR / 'textures'


def texture_name(cfg, short, index):
  """The short's own `texture`, else the rotation (first entry for the first short), else the first."""
  rotation = cfg['textures']
  if short.get('texture'):
    if short['texture'] not in cfg['sources']:
      raise SystemExit(f'short "{short["id"]}": no texture "{short["texture"]}". '
                       f'Pick one of: {", ".join(k for k in cfg["sources"] if k != "kit")}')
    return short['texture']
  return rotation[index % len(rotation)] if cfg.get('rotate', True) else rotation[0]


def texture_path(name):
  path = TEXTURE_DIR / f'{name}.png'
  if not path.is_file():
    raise SystemExit(f'No texture {path.name}. Run: python3 motion/templates/tools/official_textures.py')
  return path


def extract(cfg, size):
  """Cut each kit page image named in [shorts.look.sources] to the vertical frame."""
  kit = pathlib.Path(cfg['sources']['kit']).expanduser()
  if not kit.is_file():
    raise SystemExit(f'Brand kit not found: {kit}. Set [shorts.look.sources] kit in brand.toml.')
  TEXTURE_DIR.mkdir(parents=True, exist_ok=True)
  done = []
  with tempfile.TemporaryDirectory() as tmp:
    # the whole kit at once: with -f/-l pdfimages restarts its image numbering at the first page
    subprocess.run(['pdfimages', '-j', '-p', str(kit), f'{tmp}/k'], check=True, capture_output=True)
    for name, ref in cfg['sources'].items():
      if name == 'kit':
        continue
      source = pathlib.Path(tmp) / f'k-{ref}.jpg'
      if not source.is_file():
        raise SystemExit(f'texture {name}: no image {ref} in the kit (pdfimages -list shows what is there)')
      original = Image.open(source).convert('RGB')
      # <name>.png fills the vertical frame; <name>-wide.png is the 16:9 original, for the collage
      for out, frame in ((TEXTURE_DIR / f'{name}.png', size), (TEXTURE_DIR / f'{name}-wide.png', (1920, 1080))):
        scale = max(frame[0] / original.width, frame[1] / original.height)
        image = original.resize((round(original.width * scale), round(original.height * scale)), Image.LANCZOS)
        left, top = (image.width - frame[0]) // 2, (image.height - frame[1]) // 2
        image.crop((left, top, left + frame[0], top + frame[1])).save(out)
        done.append(out)
  return done


def add_grain(image, amount, seed=0):
  """Monochrome film grain, the kit's surfaces all carry it. Keeps alpha."""
  if not amount:
    return image
  rgba = image.convert('RGBA')
  a = np.asarray(rgba).astype(np.int16)
  noise = np.random.default_rng(seed).normal(0, amount, a.shape[:2])[..., None]
  a[..., :3] = np.clip(a[..., :3] + noise, 0, 255)
  return Image.fromarray(a.astype(np.uint8), 'RGBA')


def rounded_mask(size, radius):
  mask = Image.new('L', size, 0)
  ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius, fill=255)
  return mask


def frame_still(cfg, texture, rect, size, out_dir):
  """The texture over the whole frame with a rounded hole where the shrunk face shows through,
  and the face's drop shadow painted on the texture. Sits on the track above the face, so a
  punch-in stays inside the hole."""
  x, y, w, h = rect
  shadow = cfg['shadow']
  key = hashlib.sha1(repr((str(texture), texture.stat().st_mtime, rect, size, cfg['grain'],
                           cfg['corner_radius'], sorted(shadow.items()))).encode()).hexdigest()[:8]
  out = pathlib.Path(out_dir) / f'frame-{texture.stem}-{key}.png'
  if out.is_file():
    return out
  image = Image.open(texture).convert('RGBA').resize(size, Image.LANCZOS)
  image = add_grain(image, cfg['grain'], seed=1)
  hole = Image.new('L', size, 0)
  hole.paste(rounded_mask((w, h), cfg['corner_radius']), (x, y))
  # the shadow: the hole's shape, offset down and blurred, darkening the texture around it
  dark = Image.new('L', size, 0)
  dark.paste(rounded_mask((w, h), cfg['corner_radius']), (x, y + shadow['offset_y']))
  dark = dark.filter(ImageFilter.GaussianBlur(shadow['blur'])).point(lambda v: round(v * shadow['opacity']))
  image = Image.composite(Image.new('RGBA', size, (0, 0, 0, 255)), image, dark)
  image.putalpha(Image.eval(hole, lambda v: 255 - v))
  image.save(out)
  return out


def paper_chip(size, grain, fill, seed):
  """An off-white paper chip with grain and slightly rough edges, and its alpha."""
  w, h = size
  rng = np.random.default_rng(seed)
  chip = add_grain(Image.new('RGBA', size, (*fill, 255)), grain, seed)
  jitter = lambda: int(rng.integers(0, 5))
  points = ([(i, jitter()) for i in range(0, w, 12)] + [(w - 1 - jitter(), j) for j in range(0, h, 12)] +
            [(i, h - 1 - jitter()) for i in range(w - 1, 0, -12)] + [(jitter(), j) for j in range(h - 1, 0, -12)])
  mask = Image.new('L', size, 0)
  ImageDraw.Draw(mask).polygon(points, fill=255)
  chip.putalpha(mask)
  return chip


def still_sequence(png, frames):
  """A PNG as an image sequence of `frames` symlinks to it. Resolve gives a still a fixed
  length and ignores the requested range, but a sequence trims like any clip."""
  png = pathlib.Path(png)
  folder = png.with_name(f'{png.stem}-seq')
  folder.mkdir(exist_ok=True)
  for i in range(frames):
    link = folder / f'{png.stem}.{i:05d}.png'
    if not link.exists():
      link.symlink_to(png)
  return folder, f'{png.stem}.%05d.png', frames
