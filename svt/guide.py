"""A recording guide for the face cam: a transparent 1920x1080 PNG to lay over the
camera in OBS (as an image source, hidden from the recording), showing what each
vertical layout keeps. Computed from brand.toml, so it follows any layout change.

  white dashed  the 9:16 column a full-frame short keeps (and its punch-in)
  fuchsia       the face band of the stacked layout: the whole head must fit inside
  eye line      where the eyes sit for headroom that survives every crop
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


def face_guide(brand, out_path, width=1920, height=1080):
  cfg = brand['shorts']
  fmt = brand['formats']['vertical']
  stacked = cfg['layouts']['stacked_face_top']
  band_w, band_h = stacked['face'][2], stacked['face'][3]
  image = Image.new('RGBA', (width, height), (0, 0, 0, 0))
  draw = ImageDraw.Draw(image)
  font = ImageFont.truetype(str(BRAND_DIR / 'fonts' / 'WorkSans-Bold.ttf'), 28)
  white = (255, 255, 255, 220)
  fuchsia = tuple(color(brand, 'fuchsia')) + (255,)

  column = choose_rect(width, height, fmt['width'] / fmt['height'])
  x, y, w, h = column
  _dashed_rect(draw, (x, y, x + w, y + h - 1), white)
  draw.text((x + 12, y + 10), '9:16 full-frame short', font=font, fill=white)
  x, y, w, h = choose_rect(width, height, fmt['width'] / fmt['height'], tight=cfg['punch_tight'])
  _dashed_rect(draw, (x, y, x + w, y + h), (255, 255, 255, 120), width=2, dash=12)
  draw.text((x + 12, y + h - 40), 'punch-in', font=font, fill=(255, 255, 255, 160))

  x, y, w, h = choose_rect(width, height, band_w / band_h, tight=stacked.get('face_tight', 1.0))
  draw.rectangle((x, y, x + w, y + h), outline=fuchsia, width=5)
  draw.text((x + 12, y + 10), 'stacked face band: whole head inside', font=font, fill=fuchsia)
  eyes = y + h * 0.4
  draw.line([(x, eyes), (x + w, eyes)], fill=fuchsia, width=2)
  draw.text((x + w - 170, eyes - 38), 'eyes here', font=font, fill=fuchsia)
  draw.line([(width / 2, eyes - 60), (width / 2, eyes + 60)], fill=white, width=2)

  out_path = pathlib.Path(out_path)
  out_path.parent.mkdir(parents=True, exist_ok=True)
  image.save(out_path)
  return out_path
