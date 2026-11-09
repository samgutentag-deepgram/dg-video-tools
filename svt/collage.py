"""Collage B-roll (W17): halftone paper cutouts on a kit felt texture, for sections with no
footage. Free and local: HyperFrames renders motion/collage, Pillow halftones your images.

Which sections: every beat with `broll` in its angles, or --sections. What goes on it:

  [[beat]]
  id = "B05"
  ...
  [beat.collage]                  # optional, all of it
  words = ["Speak", "Flush", "audio back"]   # up to 4 short phrases, 14 characters or fewer
  seconds = 12                    # default: the section's estimate plus 2
  texture = "teal"                # default: the [shorts.look] rotation, one step per collage
  seed = 3                        # another arrangement of the same pieces

Without words it uses the section title and any keyterms the section says. Images: put
screenshots or photos in <project>/broll/images/<section id>/ and up to three are halftoned
onto the sides. Everything that must be read stays in the center 9:16 column.

The render lands in <project>/broll/<stem>-<hash>.mp4, named like a take, so
`svt assemble SHOTLIST --takes <project>/broll` puts it on the section's broll angle.
"""
import hashlib
import json
import math
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from . import look, shotlist
from .popover import MOTION_DIR, hyperframes

IMAGE_TYPES = {'.png', '.jpg', '.jpeg', '.webp'}
MEDIA_DIR = MOTION_DIR / 'collage' / 'media'


def words_for(data, beat):
  spec = beat.get('collage', {})
  if spec.get('words'):
    words = list(spec['words'])
  else:
    said = ' '.join(p['text'] for p in beat.get('part', []) if p.get('type') == 'say').lower()
    terms = [k for k in data['video'].get('keyterms', []) if k.lower() in said]
    # "Flux" adds nothing next to "Flux TTS"
    terms = [k for k in terms if not any(k != other and k.lower() in other.lower() for other in terms)]
    words = [beat['title']] + terms
  words = [w for w in words if len(w) <= 14][:4]
  if not words:
    raise SystemExit(f'{beat["id"]}: no collage words of 14 characters or fewer. Set [beat.collage] words.')
  return words


def halftone(src, cell=8, angle=45, width=900, ink=(29, 29, 29), paper=(252, 250, 248)):
  """A newspaper dot screen of an image: dots sized by darkness, on off-white paper."""
  image = ImageOps.autocontrast(Image.open(src).convert('L'), cutoff=1)
  if np.asarray(image).mean() < 110:
    # a dark screenshot (an editor, a terminal) would print as a black slab: print its light parts
    image = ImageOps.invert(image)
  image = image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)
  turned = image.rotate(angle, expand=True, fillcolor=255)
  a = np.asarray(turned).astype(np.float32) / 255
  out = Image.new('L', turned.size, 255)
  draw = ImageDraw.Draw(out)
  for y in range(0, turned.height, cell):
    for x in range(0, turned.width, cell):
      dark = 1 - a[y:y + cell, x:x + cell].mean()
      r = cell * 0.62 * math.sqrt(dark)
      if r > 0.4:
        cx, cy = x + cell / 2, y + cell / 2
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=0)
  out = out.rotate(-angle, expand=False, fillcolor=255)
  left, top = (out.width - image.width) // 2, (out.height - image.height) // 2
  mask = out.crop((left, top, left + image.width, top + image.height))
  return Image.composite(Image.new('RGB', mask.size, paper), Image.new('RGB', mask.size, ink), mask)


def images_for(project_dir, beat):
  folder = pathlib.Path(project_dir) / 'broll' / 'images' / beat['id']
  if not folder.is_dir():
    return []
  paths = sorted(p for p in folder.iterdir() if p.suffix.lower() in IMAGE_TYPES)[:3]
  MEDIA_DIR.mkdir(parents=True, exist_ok=True)
  done = []
  for path in paths:
    key = hashlib.sha1(f'{path}:{path.stat().st_mtime}'.encode()).hexdigest()[:10]
    out = MEDIA_DIR / f'{key}.png'
    if not out.is_file():
      halftone(path).save(out)
    done.append(f'media/{out.name}')
  return done


def render(data, beat, brand, index, project_dir):
  spec = beat.get('collage', {})
  cfg = brand['shorts']['look']
  name = look.texture_name(cfg, {'id': beat['id'], 'texture': spec.get('texture')}, index)
  look.texture_path(name)   # fails early with the hint when textures were never cut
  variables = {'words': '\n'.join(words_for(data, beat)), 'images': '\n'.join(images_for(project_dir, beat)),
               'texture': f'assets/textures/{name}-wide.png',
               'seconds': float(spec.get('seconds', beat.get('est', 8) + 2)),
               'seed': int(spec.get('seed', sum(map(ord, beat['id']))))}
  source = (MOTION_DIR / 'collage' / 'index.html').read_text()
  key = hashlib.sha1(json.dumps([variables, source], sort_keys=True).encode()).hexdigest()[:8]
  out_dir = pathlib.Path(project_dir) / 'broll'
  out_dir.mkdir(parents=True, exist_ok=True)
  out = out_dir / f'{shotlist.stem(data, beat, "broll")}-{key}.mp4'
  if out.is_file():
    return out, variables, False
  hyperframes('collage', out, variables, ['--format', 'mp4', '--quality', 'delivery', '--resolution', 'landscape-4k'])
  return out, variables, True
