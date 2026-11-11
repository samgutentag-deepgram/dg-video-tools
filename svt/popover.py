"""Code pop-over for shorts (W14): a code card centered on the frame, the picture behind it
blurred while it is up, and the captions moved below it.

In shorts.toml, under a piece:

  [short.piece.popover]
  filename = "first_stream.py"
  code = '''
  for piece in pieces:
    conn.send_speak(...)
  '''
  highlight = "2"                    # optional, a line or a range like "2-3"
  from = "three speak messages"      # optional: pops in as these words start
  to = "a few characters at a time." # optional: leaves after these words end

Without from/to the card is up for the whole piece. Geometry and timing live in
brand.toml [shorts.popover]; the card itself is the HyperFrames composition in
motion/code-popover, rendered to ProRes 4444 with alpha.
"""
import hashlib
import json
import math
import os
import pathlib

from PIL import ImageFont

from .config import BRAND_DIR
from .media import probe, run

MOTION_DIR = pathlib.Path(__file__).resolve().parent.parent / 'motion'


def _digest(*parts):
  h = hashlib.sha1()
  for part in parts:
    h.update(json.dumps(part, sort_keys=True, default=str).encode())
  return h.hexdigest()[:8]


def code_lines(spec):
  code = spec.get('code', '').expandtabs(4).strip('\n')
  if not code.strip():
    raise SystemExit('popover: needs some code')
  return code.split('\n')


def fit_font(lines, cfg):
  """The largest code size, up to max_font, at which the longest line fits the card."""
  font = ImageFont.truetype(str(BRAND_DIR / 'fonts' / 'AzeretMono-Medium.ttf'), 100)
  advance = font.getlength('M') / 100
  # the code's real room: the card minus its side padding and its border on both sides
  room = cfg['width'] - 2 * cfg['pad_x'] - 2 * cfg.get('border', 0)
  longest = max(len(line) for line in lines)
  size = min(cfg['max_font'], math.floor(room / (advance * max(longest, 1))))
  if size < cfg['min_font']:
    most = math.floor(room / (advance * cfg['min_font']))
    raise SystemExit(f'popover: a {longest}-character line is too wide for a phone. '
                     f'Keep lines to {most} characters or fewer.')
  return size


def card_height(n_lines, size, cfg):
  # matches the fixed heights in motion/code-popover/index.html
  return cfg['bar'] + n_lines * round(size * 1.45) + cfg['pad_bottom'] + 2 * cfg['border']


def geometry(lines, cfg, captions):
  """Card top and bottom, and where the captions start under it. The card centers on
  the frame when the captions still fit above the safe bottom, else it rises."""
  size = fit_font(lines, cfg)
  height = card_height(len(lines), size, cfg)
  caption_block = captions['max_lines'] * (captions['size'] + 28)
  lowest_bottom = cfg['safe_bottom'] - caption_block - cfg['gap']
  top = min(cfg['center_y'] - height / 2, lowest_bottom - height)
  if top < cfg['min_top']:
    raise SystemExit(f'popover: {len(lines)} lines is too tall to leave room for the headline and '
                     f'the captions. Cut it to fewer lines.')
  top = round(top)
  return {'font_px': size, 'top': top, 'bottom': top + height, 'caption_top': top + height + cfg['gap']}


def window(spec, heard, length, fps, find):
  """The frames, from the piece's start, the card is up for."""
  start, end = 0, length
  if spec.get('from'):
    word = find(heard, spec['from'])
    if word is None:
      raise SystemExit(f'popover: could not find "{spec["from"]}" in the piece')
    start = max(0, round((word['start'] - 0.1) * fps))
  if spec.get('to'):
    word = find(heard, spec['to'], after=start / fps, last=True)
    if word is None:
      raise SystemExit(f'popover: could not find "{spec["to"]}" in the piece')
    end = min(length, round((word['end'] + 0.3) * fps))
  if end - start < round(1.5 * fps):
    raise SystemExit('popover: up for under 1.5 seconds, too short to read')
  return start, end


def render_card(spec, lines, geo, seconds, out_dir, name, style='dark'):
  """The card as ProRes 4444 with alpha, cached by its content."""
  variables = {'filename': spec.get('filename', ''), 'code': '\n'.join(lines),
               'highlight': str(spec.get('highlight', '')), 'seconds': round(seconds, 3),
               'top': geo['top'], 'font_px': geo['font_px'], 'style': style}
  source = (MOTION_DIR / 'code-popover' / 'index.html').read_bytes()
  out = pathlib.Path(out_dir) / f'{name}-popover-{_digest(variables, source.decode())}.mov'
  if out.is_file():
    return out
  return hyperframes('code-popover', out, variables, ['--format', 'mov'])


def hyperframes(composition, out, variables, extra=()):
  """Render a composition in motion/ with these variables. Returns the output path."""
  if not (MOTION_DIR / 'node_modules' / 'hyperframes').is_dir():
    raise SystemExit(f'HyperFrames is not installed. Run npm install in {MOTION_DIR}.')
  env = dict(os.environ, HYPERFRAMES_NO_TELEMETRY='1')
  import subprocess
  result = subprocess.run(['npx', 'hyperframes', 'render', composition, '--fps', '30000/1001', *extra,
                           '-o', str(out), '--variables', json.dumps(variables)],
                          cwd=MOTION_DIR, env=env, capture_output=True, text=True)
  if result.returncode != 0 or not pathlib.Path(out).is_file():
    tail = '\n'.join((result.stderr or result.stdout).strip().splitlines()[-8:])
    raise RuntimeError(f'hyperframes render of {composition} failed:\n{tail}')
  return out


def render_blur(path, fps, src_in, src_out, fade_in, fade_out, cfg, out_dir, name):
  """A blurred copy of source frames src_in..src_out, same size and rate as the source,
  with alpha that fades in and out, so it lays over the sharp clip with the same framing."""
  start, length = float(src_in / fps), float((src_out - src_in) / fps)
  key = _digest(str(path), str(fps), src_in, src_out, fade_in, fade_out, cfg['blur_sigma'], cfg['blur_dim'])
  out = pathlib.Path(out_dir) / f'{name}-blur-{key}.mov'
  if out.is_file():
    return out
  # blur at quarter size: the same look as a full-size blur, a fraction of the time
  video = probe(path)['video']
  chain = [f'scale=iw/4:-2', f'gblur=sigma={cfg["blur_sigma"] / 4}', f'scale={video["width"]}:{video["height"]}',
           f'colorchannelmixer=rr={1 - cfg["blur_dim"]}:gg={1 - cfg["blur_dim"]}:bb={1 - cfg["blur_dim"]}', 'format=yuva444p10le']
  if fade_in:
    chain.append(f'fade=t=in:st=0:d={fade_in}:alpha=1')
  if fade_out:
    chain.append(f'fade=t=out:st={max(0.0, length - fade_out):.3f}:d={fade_out}:alpha=1')
  run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-ss', f'{start:.4f}', '-i', str(path),
       '-t', f'{length:.4f}', '-an', '-vf', ','.join(chain), '-r', str(fps),
       '-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', str(out)])
  return out
