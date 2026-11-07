"""A recording guide for the face cam: a transparent 1920x1080 PNG to lay over the camera
in OBS (an image source shown in the preview, not recorded). It maps the full-frame short
back onto the camera, so the head lands between the headline and the captions. Computed
from brand.toml, so it follows any layout change.

  dashed white   the 9:16 column a full-frame short keeps
  gray bands     where the headline and the captions sit, in camera pixels
  fuchsia box    where the whole head goes, clear of both, even on a punch-in
  eye line       the middle of that box
"""
import pathlib

from PIL import Image, ImageDraw, ImageFont

from .config import BRAND_DIR, color
from .layout import choose_rect


def _dashed_rect(draw, box, fill, width=4, dash=24):
  x0, y0, x1, y1 = box
  for x in range(int(x0), int(x1), dash * 2):
    draw.line([(x, y0), (min(x + dash, x1), y0)], fill=fill, width=width)
    draw.line([(x, y1), (min(x + dash, x1), y1)], fill=fill, width=width)
  for y in range(int(y0), int(y1), dash * 2):
    draw.line([(x0, y), (x0, min(y + dash, y1))], fill=fill, width=width)
    draw.line([(x1, y), (x1, min(y + dash, y1))], fill=fill, width=width)


def zones(brand, height=1080):
  """Camera-pixel rows of the headline, the captions, and the head, for face_full."""
  cfg = brand['shorts']
  vert = brand['formats']['vertical']
  layout = cfg['layouts']['face_full']
  scale = vert['height'] / height
  caps, head = cfg['captions'], cfg['headline']
  cap_half = caps['max_lines'] * (caps['size'] + 28) / 2
  head_half = 2 * (head['size'] + 30) / 2
  cap_y = layout.get('caption_y', caps['center_y'])
  headline = ((layout['headline_y'] - head_half) / scale, (layout['headline_y'] + head_half) / scale)
  captions = ((cap_y - cap_half) / scale, (cap_y + cap_half) / scale)
  # a punch-in zooms about the middle, so in camera pixels both bands reach further in
  # toward the face: keep the head clear in both framings
  mid, tight = height / 2, cfg['punch_tight']
  top = max(headline[1], mid + (headline[1] - mid) / tight)
  bottom = min(captions[0], mid + (captions[0] - mid) / tight)
  return {'headline': headline, 'captions': captions, 'head': (top, bottom)}


def face_guide(brand, out_path, width=1920, height=1080):
  vert = brand['formats']['vertical']
  image = Image.new('RGBA', (width, height), (0, 0, 0, 0))
  draw = ImageDraw.Draw(image)
  font = ImageFont.truetype(str(BRAND_DIR / 'fonts' / 'WorkSans-Bold.ttf'), 26)
  white = (255, 255, 255, 220)
  fuchsia = tuple(color(brand, 'fuchsia')) + (255,)
  z = zones(brand, height)

  x, _, w, _ = choose_rect(width, height, vert['width'] / vert['height'])
  x0, x1 = x, x + w
  for name, label in (('headline', 'headline'), ('captions', 'captions')):
    a, b = z[name]
    draw.rectangle((x0, a, x1, b), fill=(255, 255, 255, 60))
    draw.text((x0 + 12, a + 6), label, font=font, fill=white)
  _dashed_rect(draw, (x0, 0, x1, height - 1), white)
  draw.text((x0 + 12, height - 40), '9:16 short', font=font, fill=white)

  top, bottom = z['head']
  draw.rectangle((x0 + 30, top, x1 - 30, bottom), outline=fuchsia, width=5)
  draw.text((x0 + 42, top + 8), 'whole head inside', font=font, fill=fuchsia)
  eyes = (top + bottom) / 2
  draw.line([(x0 + 30, eyes), (x1 - 30, eyes)], fill=fuchsia, width=2)
  draw.text((x1 + 14, eyes - 16), 'eyes', font=font, fill=fuchsia)
  draw.line([(width / 2, top - 40), (width / 2, bottom + 40)], fill=white, width=2)

  out_path = pathlib.Path(out_path)
  out_path.parent.mkdir(parents=True, exist_ok=True)
  image.save(out_path)
  return out_path
