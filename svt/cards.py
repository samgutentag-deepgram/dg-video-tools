"""Placeholder cards: one still per beat per angle, drawn to the rules in brand.toml.

Everything a viewer must read sits inside the center 9:16 column, so the same card
works in the landscape and the vertical timeline. The dashed lines show that column.
"""
import pathlib
import random

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from . import look

from .config import angle_color, color

SITE_FONTS = pathlib.Path(__file__).resolve().parent.parent / 'brand' / 'site' / 'fonts'


def _font(brand, key, size):
  return ImageFont.truetype(brand['font_path'](key), size)


def _wrap(draw, text, font, width, max_lines):
  words, lines, line = text.split(), [], ''
  for word in words:
    trial = f'{line} {word}'.strip()
    if draw.textlength(trial, font=font) <= width:
      line = trial
      continue
    if line:
      lines.append(line)
    line = word
    if len(lines) == max_lines:
      break
  if line and len(lines) < max_lines:
    lines.append(line)
  if len(lines) == max_lines and ' '.join(lines) != ' '.join(words):
    while draw.textlength(lines[-1] + ' ...', font=font) > width and ' ' in lines[-1]:
      lines[-1] = lines[-1].rsplit(' ', 1)[0]
    lines[-1] += ' ...'
  return lines


def _background(brand, size, glow_rgb, strength):
  width, height = size
  base = Image.new('RGB', size, color(brand, 'off_black'))
  glow = Image.new('RGB', (width // 8, height // 8), color(brand, 'off_black'))
  draw = ImageDraw.Draw(glow)
  gw, gh = glow.size
  draw.ellipse([gw * 0.55, gh * 0.35, gw * 1.25, gh * 1.35], fill=glow_rgb)
  glow = glow.filter(ImageFilter.GaussianBlur(gw * 0.12)).resize(size, Image.BILINEAR)
  base = Image.blend(base, glow, strength)
  rng = random.Random(7)
  grain = Image.effect_noise((width // 2, height // 2), 40).resize(size).convert('RGB')
  return Image.blend(base, grain, 0.035 + rng.random() * 0.001)


def _textured(brand, size, letter, primary):
  """A kit felt texture for the angle, darkened, with fresh grain at full size."""
  cfg = brand['cards']
  name = cfg['textures'].get(letter, cfg['textures']['default'])
  look.texture_path(name)
  image = Image.open(look.TEXTURE_DIR / f'{name}-wide.png').convert('RGB').resize(size, Image.LANCZOS)
  keep = 1 - (cfg['dim'] if primary else cfg['alt_dim'])
  image = Image.eval(image, lambda v: round(v * keep))
  return look.add_grain(image, brand['shorts']['look']['grain'] * 1.5, seed=len(letter)).convert('RGB')


def _glass(image, box, radius, unit):
  """Glass as deepgram.com draws it: the picture under it blurred and a touch more saturated,
  white at 18% over that, a rim bright at the top-left and bottom-right corners, a soft shadow."""
  x0, y0, x1, y1 = [int(v) for v in box]
  w, h = x1 - x0, y1 - y0
  mask = look.rounded_mask((w, h), int(radius))
  # blur from the clean picture, with a margin so the edges do not smear, before the shadow lands
  pad = int(60 * unit)
  region = image.crop((x0 - pad, y0 - pad, x1 + pad, y1 + pad)).filter(ImageFilter.GaussianBlur(28 * unit))
  region = ImageEnhance.Color(region.crop((pad, pad, pad + w, pad + h))).enhance(1.35)
  shadow = Image.new('L', (w + int(240 * unit), h + int(240 * unit)), 0)
  shadow.paste(mask, (int(120 * unit), int(176 * unit)))
  shadow = shadow.filter(ImageFilter.GaussianBlur(45 * unit)).point(lambda v: round(v * 0.2))
  image.paste((20, 16, 14), (x0 - int(120 * unit), y0 - int(120 * unit)), shadow)
  a = np.asarray(region).astype(np.float32)
  a = a * 0.82 + 255 * 0.18
  image.paste(Image.fromarray(a.clip(0, 255).astype(np.uint8)), (x0, y0), mask)
  # the rim: a 135 degree gradient, bright at both ends, clear through the middle
  yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
  t = (xx / max(w - 1, 1) + yy / max(h - 1, 1)) / 2
  stops = [(0, 0.98), (0.18, 0.34), (0.38, 0), (0.62, 0), (0.82, 0.3), (1, 0.9)]
  alpha = np.interp(t, [s0 for s0, _ in stops], [v for _, v in stops])
  ring = np.asarray(mask, np.float32) / 255 - np.asarray(
    look.rounded_mask((w, h), int(radius)).filter(ImageFilter.MinFilter(2 * max(1, int(2 * unit)) + 1)), np.float32) / 255
  rim = Image.fromarray((alpha * ring.clip(0, 1) * 255).astype(np.uint8))
  image.paste((255, 255, 255), (x0, y0), rim)


def _paper(image, box, fill, grain, seed, unit):
  x0, y0, x1, y1 = [int(v) for v in box]
  chip = look.paper_chip((x1 - x0, y1 - y0), grain, fill, seed)
  shadow = Image.new('L', (x1 - x0 + int(80 * unit), y1 - y0 + int(80 * unit)), 0)
  shadow.paste(chip.getchannel('A'), (int(40 * unit), int(52 * unit)))
  shadow = shadow.filter(ImageFilter.GaussianBlur(16 * unit)).point(lambda v: round(v * 0.45))
  image.paste((0, 0, 0), (x0 - int(40 * unit), y0 - int(40 * unit)), shadow)
  image.paste(chip.convert('RGB'), (x0, y0), chip.getchannel('A'))


def _dashed_vertical(draw, x, top, bottom, fill, width, dash=28, gap=20):
  y = top
  while y < bottom:
    draw.line([(x, y), (x, min(y + dash, bottom))], fill=fill, width=width)
    y += dash + gap


def render(brand, out_path, *, video, beat, angle_letter, angle, primary, start_seconds, stem, length=None, size=(3840, 2160)):
  width, height = size
  unit = height / 2160
  glow_rgb, _ = angle_color(brand, angle_letter)
  off_white = color(brand, 'off_white')
  gray = color(brand, 'light_gray')
  off_black = color(brand, 'off_black')

  textured = brand.get('cards', {}).get('style') == 'texture'
  grain = brand['shorts']['look']['grain']
  if textured:
    image = _textured(brand, size, angle_letter, primary)
  else:
    image = _background(brand, size, glow_rgb, 0.22 if primary else 0.08)
  margin = int(height * brand['safe']['action'])

  column = int(height * 9 / 16)
  left = (width - column) // 2
  right = left + column
  if textured:
    _glass(image, (left + 30 * unit, height * 0.2, right - 30 * unit, height * 0.61), 40 * unit, unit)
  draw = ImageDraw.Draw(image)
  if angle.get('vertical') == 'fill':
    guide = (*gray, )
    _dashed_vertical(draw, left, margin, height - margin, guide, max(2, int(3 * unit)))
    _dashed_vertical(draw, right, margin, height - margin, guide, max(2, int(3 * unit)))
    label_font = _font(brand, 'mono', int(30 * unit))
    draw.text((right + 16 * unit, margin), '9:16 CROP', font=label_font, fill=gray)

  # angle pill, top left
  pill_font = _font(brand, 'mono_bold', int(54 * unit))
  pill_text = angle['name'].upper()
  pad = 26 * unit
  text_w = draw.textlength(pill_text, font=pill_font)
  pill_h = 54 * unit + pad * 2
  if textured:
    _paper(image, (margin, margin, margin + text_w + pad * 2, margin + pill_h), glow_rgb, grain, 3, unit)
    draw = ImageDraw.Draw(image)
  else:
    draw.rounded_rectangle([margin, margin, margin + text_w + pad * 2, margin + pill_h],
                           radius=pill_h / 2, fill=glow_rgb)
  draw.text((margin + pad, margin + pill_h / 2), pill_text, font=pill_font, fill=off_black, anchor='lm')
  role_font = _font(brand, 'mono', int(40 * unit))
  role = 'PRIMARY ANGLE' if primary else 'ALT ANGLE  (disabled on the timeline)'
  draw.text((margin, margin + pill_h + 22 * unit), role, font=role_font, fill=gray)

  # logo, top right, on its own with clear space (kit p9: never locked up)
  logo = Image.open(brand['logo_path']('on_dark')).convert('RGBA')
  logo_w = int(380 * unit)
  logo = logo.resize((logo_w, int(logo.height * logo_w / logo.width)), Image.LANCZOS)
  image.paste(logo, (width - margin - logo_w, margin + int(10 * unit)), logo)

  # center column content
  inner = column - int(120 * unit)
  y = height * 0.25
  minutes, seconds = divmod(int(start_seconds), 60)
  meta_font = _font(brand, 'mono', int(46 * unit))
  meta = f'{beat["id"]}  ·  {minutes}:{seconds:02d}  ·  {length or beat["est"]:.0f}s'
  draw.text((width / 2, y), meta, font=meta_font, fill=glow_rgb, anchor='ma')
  y += 100 * unit

  display = SITE_FONTS / 'Perfektta-SemiBold.woff2'
  if textured and display.is_file():
    title_font = ImageFont.truetype(str(display), int(150 * unit))
  else:
    title_font = _font(brand, 'headline', int(132 * unit))
  for line in _wrap(draw, beat['title'], title_font, inner, 3):
    draw.text((width / 2, y), line, font=title_font, fill=off_white, anchor='ma')
    y += 150 * unit
  y += 30 * unit

  if beat.get('cue'):
    cue_font = _font(brand, 'mono', int(40 * unit))
    for line in _wrap(draw, beat['cue'], cue_font, inner, 2):
      draw.text((width / 2, y), line, font=cue_font, fill=gray, anchor='ma')
      y += 56 * unit
    y += 40 * unit

  said = ' '.join(p['text'] for p in beat['part'] if p['type'] == 'say')
  if said:
    body_font = _font(brand, 'body', int(54 * unit))
    for line in _wrap(draw, said, body_font, inner, 4):
      draw.text((width / 2, y), line, font=body_font, fill=off_white if textured else gray, anchor='ma')
      y += 74 * unit

  # the swap contract: name the real take this exact stem
  stem_font = _font(brand, 'mono_bold', int(66 * unit))
  record_font = _font(brand, 'mono', int(34 * unit))
  stem_y = height - margin - 230 * unit
  draw.text((width / 2, stem_y), 'RECORD AS', font=record_font, fill=off_white if textured else gray, anchor='ma')
  stem_w = draw.textlength(stem, font=stem_font)
  box_top = stem_y + 56 * unit
  box = [width / 2 - stem_w / 2 - 36 * unit, box_top, width / 2 + stem_w / 2 + 36 * unit, box_top + 110 * unit]
  if textured:
    # the take name on paper: the one thing on the card to copy exactly
    _paper(image, box, off_white, grain, 5, unit)
    draw = ImageDraw.Draw(image)
    draw.text((width / 2, box_top + 55 * unit), stem, font=stem_font, fill=off_black, anchor='mm')
  else:
    draw.rounded_rectangle(box, radius=18 * unit, outline=off_white, width=max(2, int(4 * unit)))
    draw.text((width / 2, box_top + 55 * unit), stem, font=stem_font, fill=off_white, anchor='mm')

  # footer
  foot_font = _font(brand, 'mono', int(38 * unit))
  draw.text((margin, height - margin), f'{video["id"]}  ·  {video["title"].upper()}',
            font=foot_font, fill=gray, anchor='ls')
  draw.text((width - margin, height - margin), 'PLACEHOLDER', font=foot_font, fill=glow_rgb, anchor='rs')

  image.save(out_path)
  return out_path
