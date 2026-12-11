"""Word-board B-roll (W17): for sections with no footage. Mac's design (review 2026-12-04): a
purple or blue gradient into off-white with noise, one glass panel with the section's phrases
stacked in it, one of them highlighted, and official props of the highlighted phrase's material
(or your images, mounted on paper) blended in at the sides. Calm motion: the phrases sweep in
left to right, the props settle and drift a few pixels. Free and local: HyperFrames renders
motion/collage.

Which sections: every beat with `broll` in its angles, or --sections. What goes on it:

  [[beat]]
  id = "B05"
  ...
  [beat.collage]                  # everything but words is optional
  words = ["Speak", "Flush", "audio back"]   # required: 2 to 4 phrases, 14 characters or fewer
  hero = 3                        # which phrase is highlighted (default: the last; -1 for none).
                                  # A material in it picks the props: "Glass" gets the glass globe and
                                  # bowl, "Paper" the paper key, globe, sound bar and a rock (the default)
  caption = "B-roll from four words"  # a line under the phrases, in the panel
  label = "Word board"            # a mono caps line above the panel
  seconds = 12                    # default: the section's estimate plus 2
  texture = "teal"                # picks the gradient: teal, mint, green give blue, the rest purple;
                                  # default: the [shorts.look] rotation, one step per collage
  color = "blue"                  # the gradient color outright: purple, blue, a brand name or a hex
  shapes = ["rock-b1", "column-03"]  # official props for the sides by name, "auto", or one set name
                                  # like ["copper"] (stones, copper, glass, warm, objects, columns, mixed);
                                  # default: the highlighted material's props
  seed = 3                        # another arrangement of the same pieces

Words are required: the render stops and asks for them when they are missing. Images: put
screenshots or photos in <project>/broll/images/<section id>/ and up to three are mounted on
paper at the sides. The phrases stay in the center 9:16 column. The props
come from motion/templates/tools/official_assets.py (old site shape names still work).

The render lands in <project>/broll/<stem>-<hash>.mp4, named like a take, so
`dgvt assemble SHOTLIST --takes <project>/broll` puts it on the section's broll angle.
"""
import hashlib
import json
import pathlib

from PIL import Image

from . import look, paths, shotlist
from .popover import MOTION_DIR, hyperframes

IMAGE_TYPES = {'.png', '.jpg', '.jpeg', '.webp'}
MEDIA_DIR = MOTION_DIR / 'collage' / 'media'


def words_for(data, beat):
  words = [w for w in beat.get('collage', {}).get('words', []) if w.strip()]
  if not words:
    raise SystemExit(f'{beat["id"]}: no collage words. Add 2 to 4 short phrases (14 characters or fewer):\n'
                     f'  [beat.collage]\n  words = ["...", "..."]')
  long = [w for w in words if len(w) > 14]
  if long:
    raise SystemExit(f'{beat["id"]}: collage words over 14 characters: {", ".join(long)}')
  return words[:4]


def images_for(project_dir, beat):
  folder = paths.Project(project_dir).broll / 'images' / beat['id']
  if not folder.is_dir():
    return []
  found = sorted(p for p in folder.iterdir() if p.suffix.lower() in IMAGE_TYPES)[:3]
  MEDIA_DIR.mkdir(parents=True, exist_ok=True)
  done = []
  for path in found:
    key = hashlib.sha1(f'{path}:{path.stat().st_mtime}'.encode()).hexdigest()[:10]
    out = MEDIA_DIR / f'{key}.png'
    if not out.is_file():
      image = Image.open(path).convert('RGB')
      image.thumbnail((1000, 1000), Image.LANCZOS)
      image.save(out)
    done.append(f'media/{out.name}')
  return done


def render(data, beat, brand, index, project_dir):
  spec = beat.get('collage', {})
  cfg = brand['shorts']['look']
  # the texture name only picks the gradient color now, so the cut textures are not needed
  name = look.texture_name(cfg, {'id': beat['id'], 'texture': spec.get('texture')}, index)
  if not (MOTION_DIR / 'collage' / 'assets' / 'official' / 'shapes').is_dir():
    raise SystemExit('The official props are missing. Run: python3 motion/templates/tools/official_assets.py')
  variables = {'words': '\n'.join(words_for(data, beat)), 'images': '\n'.join(images_for(project_dir, beat)),
               'texture': name, 'color': str(spec.get('color', '')), 'caption': str(spec.get('caption', '')),
               'label': str(spec.get('label', '')),
               'hero': int(spec.get('hero', 0)), 'shapes': ','.join(spec.get('shapes', [])),
               'seconds': float(spec.get('seconds', beat.get('est', 8) + 2)),
               'seed': int(spec.get('seed', sum(map(ord, beat['id']))))}
  source = (MOTION_DIR / 'collage' / 'index.html').read_text()
  key = hashlib.sha1(json.dumps([variables, source], sort_keys=True).encode()).hexdigest()[:8]
  out_dir = paths.Project(project_dir).broll
  out_dir.mkdir(parents=True, exist_ok=True)
  out = out_dir / f'{shotlist.stem(data, beat, "broll")}-{key}.mp4'
  if out.is_file():
    return out, variables, False
  hyperframes('collage', out, variables, ['--format', 'mp4', '--quality', 'delivery', '--resolution', 'landscape-4k'])
  return out, variables, True
