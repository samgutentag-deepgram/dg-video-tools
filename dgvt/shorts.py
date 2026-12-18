"""Shorts: standalone 9:16 clips, about 30 seconds, cut from the assembled video.

A short is a list of pieces, each a stretch of one section between two spoken phrases.
The pieces play in the order listed, so the hook can come first. Every short gets
burned-in captions from the real transcript and an optional headline.

shorts.toml:

  [[short]]
  id = "crosstalk"
  headline = "Voice input breaks when someone else talks"   # optional, top of frame
  texture = "green"             # optional: this short's backdrop, else brand.toml [shorts.look] rotation
  why = "the problem in one breath, ends on the twist"       # for the review, not on screen
  shape = "problem/fix"         # problem/fix, claim/proof, before/after, myth/reality or
                                # question/answer: the one move the short makes (D26)

  [[short.piece]]
  section = "C02"
  from = "Voice input works"      # first words of the piece, as spoken
  to = "the wrong speaker."       # last words, as spoken. Either can be left out
  layout = "stacked_face_top"     # optional; see [shorts.layouts] in brand.toml
  punch = ["the wrong speaker"]   # optional: phrases, as spoken, where a full-frame face punches
                                  # in to land the point, and back out after

  [short.piece.popover]           # optional: a code card over the picture (dgvt/popover.py)
  filename = "first_stream.py"
  code = '''...'''                # or code_file = "src/first_stream.py" (lines = "12-30" for a slice)
  highlight = "2-3"
  from = "three speak messages"   # optional, when it pops in; `to` when it leaves

Layout, when not set: face and screen both recorded -> stacked_face_top; only the
screen -> screen_full; only the face -> face_full. A face_full piece punches in only where
`punch` says: a punch-in makes a point, it is never a timer.
"""
import hashlib
import json
import math
import pathlib
import re
import tomllib

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .config import BRAND_DIR, color
from .layout import frame_item
from . import look, paths, popover
from .media import run

TARGET = (20.0, 45.0)   # overridden by brand.toml [shorts]


def _tokens(text):
  return re.findall(r"[a-z0-9']+", text.lower().replace('’', "'"))


SHAPES = ('problem/fix', 'claim/proof', 'before/after', 'myth/reality', 'question/answer')


def shape_of(short):
  """The short's shape, written the canonical way, or None when it has none.
  "Problem / Fix", "problem-fix" and "problem fix" all read as problem/fix."""
  wanted = short.get('shape')
  if wanted is None:
    return None
  key = '/'.join(re.split(r'\s*[/\- ]\s*', str(wanted).strip().lower()))
  if key not in SHAPES:
    raise SystemExit(f'shorts.toml: short "{short.get("id")}" has shape "{wanted}". '
                     f'Use one of: {", ".join(SHAPES)}.')
  return key


def load(path):
  with open(path, 'rb') as f:
    raw = tomllib.load(f)
  shorts = raw.get('short', [])
  for short in shorts:
    if not short.get('piece'):
      raise SystemExit(f'shorts.toml: short "{short.get("id")}" has no [[short.piece]]')
    if not re.fullmatch(r'[a-z0-9-]+', short.get('id', '')):
      raise SystemExit(f'shorts.toml: id "{short.get("id")}" must be lowercase words joined by dashes')
    short['shape'] = shape_of(short)
    for piece in short['piece']:
      if piece.get('popover'):
        piece['popover'] = _popover_code(piece['popover'], path)
  return shorts


def _popover_code(spec, shorts_path):
  """A popover can name its code with `code_file` (and `lines = "12-30"` for a slice) instead of
  pasting it: a relative path is looked for next to shorts.toml, then in the project folder."""
  if spec.get('code') or not spec.get('code_file'):
    return spec
  here = pathlib.Path(shorts_path).resolve().parent
  given = pathlib.Path(spec['code_file']).expanduser()
  bases = [here] + [r for r in [paths.find_root(here)] if r]
  found = given if given.is_absolute() else next((b / given for b in bases if (b / given).is_file()), None)
  if not found or not found.is_file():
    raise SystemExit(f'popover: code_file {spec["code_file"]} not found next to {shorts_path} or in the project')
  lines = found.read_text().split('\n')
  if spec.get('lines'):
    match = re.fullmatch(r'\s*(\d+)\s*-\s*(\d+)\s*', str(spec['lines']))
    if not match:
      raise SystemExit(f'popover: lines = "{spec["lines"]}" should look like "12-30"')
    lines = lines[int(match.group(1)) - 1:int(match.group(2))]
  return dict(spec, code='\n'.join(lines), filename=spec.get('filename') or found.name)


class Transcripts:
  """Word times per source file: from ingest's clips.json, else transcribed now."""

  def __init__(self, ingest_dir, env_files=(), keyterms=()):
    self.ingest_dir = pathlib.Path(ingest_dir)
    self.env_files = env_files
    self.keyterms = keyterms
    self.by_path = {}
    clips = self.ingest_dir / 'clips.json'
    if clips.is_file():
      for clip in json.loads(clips.read_text()):
        self.by_path[clip['path']] = clip['words']

  def words(self, path):
    if path not in self.by_path:
      from .config import deepgram_key
      from .ingest import audio_tracks, loudest_track, transcribe
      file = pathlib.Path(path)
      track, _ = loudest_track(file, audio_tracks(file))
      result = transcribe(file, track, deepgram_key(self.env_files), self.ingest_dir / '.cache' / 'listen',
                          keyterms=self.keyterms)
      self.by_path[path] = result['words']
    return self.by_path[path]


def beat_words(beat, transcripts, fps):
  """The words heard in a section, timed from the section's first frame.
  Follows the audio angle's segments, so jump cuts are already accounted for."""
  out, offset = [], 0.0
  for segment in beat['clips'].get(beat['audio_angle'], []):
    from .resolve_build import clip_fps
    clip, src_in, src_out = segment[:3]
    path = clip.GetClipProperty('File Path')
    own = clip_fps(clip)
    start, end = float(src_in / own), float(src_out / own)
    if '/placeholders/' not in path and '/holds/' not in path:
      for word in transcripts.words(path):
        if start <= word['start'] and word['end'] <= end + 0.05:
          out.append({'w': word['w'], 'start': offset + word['start'] - start,
                      'end': offset + word['end'] - start})
    offset += end - start
  return out


def _find(words, phrase, after=0.0, last=False):
  target = _tokens(phrase)
  flat = [(i, t) for i, w in enumerate(words) if w['start'] >= after - 0.01 for t in _tokens(w['w'])]
  tokens = [t for _, t in flat]
  hits = [k for k in range(len(tokens) - len(target) + 1) if tokens[k:k + len(target)] == target]
  if not hits:
    return None
  k = hits[0]
  index = flat[k + len(target) - 1][0] if last else flat[k][0]
  return words[index]


def slice_segments(segments, start, end):
  """The part of a segment list between two frame offsets from its start."""
  from .resolve_build import TIMELINE_FPS, clip_fps, to_source, to_timeline
  out, pos = [], 0
  for segment in segments:
    clip, src_in, src_out = segment[:3]
    length = to_timeline(clip, src_out - src_in)
    lo, hi = max(start, pos), min(end, pos + length)
    if hi > lo:
      # the start rounds down and the length rounds up, so a slice that runs to the end of
      # its segment still places at full length
      new_in = src_in + math.floor((lo - pos) * clip_fps(clip) / TIMELINE_FPS)
      out.append((clip, new_in, min(src_out, new_in + to_source(clip, hi - lo)), *segment[3:]))
    pos += length
  return out


LEAD = 0.12   # seconds before a piece's first word; brand.toml [shorts] lead_seconds sets it


def resolve_piece(beat, piece, transcripts, fps, lead=None, tail=0.35):
  # a word's start in the transcript is where it is clearly heard, not where it begins:
  # cut that close and the first word of a short loses its attack
  lead = float(piece.get('lead', LEAD if lead is None else lead))
  words = beat_words(beat, transcripts, fps)
  total = float(beat['frames'] / fps)
  if not words:
    raise SystemExit(f'{beat["id"]}: no transcript under this section. Shorts need real narration.')
  first = _find(words, piece['from']) if piece.get('from') else words[0]
  if first is None:
    raise SystemExit(f'{beat["id"]}: could not find "{piece["from"]}" in what was said')
  last = _find(words, piece['to'], after=first['start'], last=True) if piece.get('to') else words[-1]
  if last is None:
    raise SystemExit(f'{beat["id"]}: could not find "{piece["to"]}" after "{piece.get("from", "the start")}"')
  start, end = max(0.0, first['start'] - lead), min(total, last['end'] + tail)
  heard = [dict(w, start=w['start'] - start, end=w['end'] - start)
           for w in words if w['start'] >= start - 0.01 and w['end'] <= end + 0.01]
  return round(start * fps), round(end * fps), heard


# ---------------------------------------------------------------- captions

def apply_fixes(words, fixes):
  """Correct transcript mistakes in captions: {"Flux says": "flush says"}. Matches whole
  words, case-insensitive, and keeps word timing."""
  if not fixes:
    return words
  out = [dict(w) for w in words]
  for wrong, right in fixes.items():
    target, replacement = _tokens(wrong), right.split()
    if not target:
      continue
    k = 0
    while k <= len(out) - len(target):
      if [t for w in out[k:k + len(target)] for t in _tokens(w['w'])] == target:
        trail = re.search(r'[.,?;:!]$', out[k + len(target) - 1]['w'])
        span = out[k:k + len(target)]
        new = [dict(span[min(i, len(span) - 1)], w=word) for i, word in enumerate(replacement)]
        if trail and new:
          new[-1]['w'] += trail.group(0)
        out[k:k + len(target)] = new
        k += len(new)
      else:
        k += 1
  return out


def chunk_words(words, rules):
  """Caption chunks of 2-4 words, broken at punctuation and at the line length."""
  low, high = rules['words_per_chunk']
  limit = rules['max_chars_per_line']
  chunks, current = [], []
  for word in words:
    current.append(dict(word, w=word['w'].replace('!', '.')))
    text = ' '.join(w['w'] for w in current)
    if len(current) >= high or len(text) >= limit or re.search(r'[.,?;:]$', word['w']):
      chunks.append(current)
      current = []
  if current:
    if chunks and len(current) < low and len(' '.join(w['w'] for w in chunks[-1] + current)) <= limit * 1.5:
      chunks[-1] += current
    else:
      chunks.append(current)
  return chunks


# Perfektta, the display face, is not in the brand kit's fonts: `dgvt site` saves it into brand/site/fonts.
# Pillow reads its WOFF2 as is. Without it, headlines fall back to Work Sans SemiBold.
FONT_FALLBACK = 'WorkSans-SemiBold.ttf'


def _font(name, size):
  for folder in (BRAND_DIR / 'fonts', BRAND_DIR / 'site' / 'fonts'):
    if (folder / name).is_file():
      return ImageFont.truetype(str(folder / name), size)
  return ImageFont.truetype(str(BRAND_DIR / 'fonts' / FONT_FALLBACK), size)


# caption treatments, by the names the script and the caption-styles template use
CAPTION_STYLES = {'outline': 'stroke', 'stroke': 'stroke', 'glass': 'box', 'box': 'box',
                  'pill': 'pill', 'pop': 'pill', 'paper': 'pill'}
# the official name-pill glass (kit.css .pill-glass) flattened to one color, and its hairline
PILL_FILL, PILL_EDGE = (113, 113, 113, 137), (255, 255, 255, 46)


def caption_style(spec, parts):
  """The caption treatment a piece asks for: `captions = "pill"` on the piece in shorts.toml,
  else a `[CUE · captions: pill]` in its section of the script, else None (the layout picks)."""
  wanted = spec.get('captions')
  if not wanted:
    cue = next((p['text'] for p in parts if p['type'] == 'cue' and p['text'].lower().startswith('captions:')), None)
    wanted = cue.split(':', 1)[1] if cue else None
  if not wanted:
    return None
  key = wanted.strip().lower().split()[0]
  if key not in CAPTION_STYLES:
    raise SystemExit(f'captions: "{wanted.strip()}" is not a caption style. Use outline, glass or pill.')
  return CAPTION_STYLES[key]


def _caption(draw, brand, rules, words, active, treatment, width):
  font = _font(rules['font'], rules['size'])
  # pill: a little more room between words, so the pill behind the said word clears its neighbors
  space = draw.textlength(' ', font=font) + (0.14 * rules['size'] if treatment == 'pill' else 0)
  lines, line, line_w = [], [], 0
  for index, word in enumerate(words):
    w = draw.textlength(word['w'], font=font)
    if line and line_w + space + w > width - 200:
      lines.append((line, line_w))
      line, line_w = [], 0
    line_w = line_w + (space if line else 0) + w
    line.append((index, word['w'], w))
  if line:
    lines.append((line, line_w))
  lines = lines[:rules['max_lines']]
  base, active_rgb = color(brand, rules['color']), color(brand, rules['active_color'])
  stroke = color(brand, rules['stroke_color'])
  height = rules['size'] + 28
  # under a code pop-over the captions hang from the card's bottom edge instead
  y = rules['top_y'] if rules.get('top_y') else rules['center_y'] - (len(lines) * height) / 2
  for words_in_line, line_w in lines:
    x = (width - line_w) / 2
    if treatment == 'box':
      alpha = int(255 * rules['box_opacity'])
      draw.rounded_rectangle([x - 30, y - 10, x + line_w + 30, y + height - 4], radius=18, fill=(*stroke, alpha))
    for index, text, w in words_in_line:
      fill = active_rgb if index == active else base
      kwargs = {'stroke_width': rules['stroke'], 'stroke_fill': (*stroke, 255)} if treatment == 'stroke' else {}
      if treatment == 'pill':
        # every word off-white with a dark outline; the said word sits on the glass pill, no outline
        fill = base
        if index == active:
          draw.rounded_rectangle([x - 20, y - 4, x + w + 20, y + height - 8], radius=(height - 4) / 2,
                                 fill=PILL_FILL, outline=PILL_EDGE, width=1)
        else:
          kwargs = {'stroke_width': rules['stroke'], 'stroke_fill': (*stroke, 230)}
      draw.text((x, y + height / 2 - 6), text, font=font, fill=(*fill, 255), anchor='lm', **kwargs)
      x += w + space
    y += height


def _headline(image, brand, rules, text, center_y, width, style='flat', grain=0):
  draw = ImageDraw.Draw(image)
  font = _font(rules['font'], rules['size'])
  words, lines, line = text.split(), [], ''
  for word in words:
    trial = f'{line} {word}'.strip()
    if line and draw.textlength(trial, font=font) > width - 260:
      lines.append(line)
      line = word
    else:
      line = trial
  if line:
    lines.append(line)
  height = rules['size'] + 30
  y = center_y - (len(lines) * height) / 2
  fill, ink = color(brand, rules['fill']), color(brand, rules['text'])
  for n, line in enumerate(lines):
    w = draw.textlength(line, font=font)
    box = (round(width / 2 - w / 2 - 28), round(y), round(width / 2 + w / 2 + 28), round(y + height - 8))
    if style == 'paper':
      size = (box[2] - box[0], box[3] - box[1])
      chip = look.paper_chip(size, grain, fill, seed=n + len(line))
      shadow = Image.new('L', (size[0] + 60, size[1] + 60), 0)
      shadow.paste(chip.getchannel('A'), (30, 38))
      shadow = shadow.filter(ImageFilter.GaussianBlur(9)).point(lambda v: round(v * 0.4))
      image.alpha_composite(Image.merge('RGBA', (*[Image.new('L', shadow.size, 0)] * 3, shadow)),
                            (box[0] - 30, box[1] - 30))
      image.alpha_composite(chip, box[:2])
    elif style == 'glass':
      # the Figma voice-name pill (kit.css .pill-glass): white 20% over a smoked off-black 42%, which
      # flattens to one gray at 54%, a white 18% hairline, fully rounded, a soft drop shadow
      size = (box[2] - box[0], box[3] - box[1])
      radius = size[1] // 2
      shadow = Image.new('L', (size[0] + 90, size[1] + 90), 0)
      ImageDraw.Draw(shadow).rounded_rectangle((45, 55, 45 + size[0], 55 + size[1]), radius=radius, fill=255)
      shadow = shadow.filter(ImageFilter.GaussianBlur(15)).point(lambda v: round(v * 0.28))
      image.alpha_composite(Image.merge('RGBA', (Image.new('L', shadow.size, 20), Image.new('L', shadow.size, 16),
                                                 Image.new('L', shadow.size, 14), shadow)), (box[0] - 45, box[1] - 45))
      pill = Image.new('RGBA', size, (0, 0, 0, 0))
      ImageDraw.Draw(pill).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius,
                                             fill=(113, 113, 113, 137), outline=(255, 255, 255, 46), width=1)
      image.alpha_composite(pill, box[:2])
      ink = color(brand, 'off_white')
    else:
      draw.rounded_rectangle(box, radius=16, fill=(*fill, 245))
    draw.text((width / 2, y + (height - 8) / 2), line, font=font, fill=(*ink, 255), anchor='mm')
    y += height


def render_overlay(brand, out_dir, short_id, headline, chunks, layouts_at, duration, part):
  """One ProRes 4444 clip with alpha. part 'headline': the headline for the hook (brand
  [shorts] headline_seconds, or throughout when 0); part 'captions':
  captions word by word with the word being said in the accent color. Each gets its own track,
  so either can be muted or swapped in Resolve. `layouts_at(t)` -> the layout's settings at t."""
  cfg = brand['shorts']
  fmt = brand['formats']['vertical']
  size = (fmt['width'], fmt['height'])
  frames_dir = pathlib.Path(out_dir) / f'{short_id}-{part}-frames'
  frames_dir.mkdir(parents=True, exist_ok=True)
  for old in frames_dir.glob('*.png'):
    old.unlink()

  # the headline is the hook: it shows for headline_seconds, and captions start after it, so
  # there is one layer of text at a time. 0 keeps the headline up the whole short.
  hook = float(cfg.get('headline_seconds', 0) or 0) if headline else 0.0
  hook = min(hook, duration)
  if hook and part == 'captions':
    chunks = [c for c in chunks if c[0]['start'] >= hook]
  events = []   # (start, words or None, active index)
  if hook and part == 'headline':
    events.append((hook, None, None))
  for chunk in chunks:
    for index, word in enumerate(chunk):
      events.append((chunk[0]['start'] if index == 0 else word['start'], chunk, index))
    events.append((chunk[-1]['end'] + 0.25, None, None))
  events.sort(key=lambda e: e[0])
  cleaned = []
  for start, chunk, active in events:
    if cleaned and chunk is None and any(c[0] > start - 0.001 and c[1] is not None for c in cleaned[-1:]):
      continue
    cleaned.append((max(0.0, start), chunk, active))
  if not cleaned or cleaned[0][0] > 0:
    cleaned.insert(0, (0.0, None, None))

  listing, cache = [], {}
  for index, (start, chunk, active) in enumerate(cleaned):
    end = cleaned[index + 1][0] if index + 1 < len(cleaned) else duration
    if end <= start:
      continue
    layout = layouts_at(start)
    if part == 'headline':
      key = (layout['headline_y'], bool(hook) and start >= hook)
    else:
      key = (id(chunk) if chunk else None, active, layout['name'], layout['caption'])
    if key not in cache:
      image = Image.new('RGBA', size, (0, 0, 0, 0))
      draw = ImageDraw.Draw(image)
      if part == 'headline' and headline and (not hook or start < hook):
        _headline(image, brand, cfg['headline'], headline, layout['headline_y'], size[0],
                  cfg['look']['headline'], cfg['look']['grain'])
      if part == 'captions' and chunk:
        rules = dict(cfg['captions'], center_y=layout.get('caption_y', cfg['captions']['center_y']),
                     top_y=layout.get('caption_top'))
        _caption(draw, brand, rules, chunk, active, layout['caption'], size[0])
      path = frames_dir / f'{len(cache):04d}.png'
      image.save(path)
      cache[key] = path
    listing.append(f"file '{cache[key]}'\nduration {end - start:.3f}")
  listing.append(f"file '{cache[key]}'")
  concat = frames_dir / 'concat.txt'
  concat.write_text('\n'.join(listing) + '\n')
  # a new name for every distinct overlay: overwriting a file Resolve already imported
  # leaves it showing Media Offline over the whole short
  # the frame rate is part of the name: a 29.97 overlay placed on a 23.976 timeline runs short
  digest = hashlib.sha1('\n'.join(listing + [str(fmt['fps'])]).encode())
  for path in sorted(set(cache.values())):
    digest.update(path.read_bytes())
  out = pathlib.Path(out_dir) / f'{short_id}-{part}-{digest.hexdigest()[:8]}.mov'
  if out.is_file():
    return out
  fps = '30000/1001' if fmt['fps'] == '29.97' else fmt['fps']
  run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(concat),
       '-vf', f'fps={fps}', '-t', f'{duration:.3f}', '-c:v', 'prores_ks', '-profile:v', '4444',
       '-pix_fmt', 'yuva444p10le', str(out)])
  return out


def write_srt(chunks, path):
  def stamp(t):
    ms = int(round(max(0.0, t) * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
  lines = []
  for index, chunk in enumerate(chunks, start=1):
    text = ' '.join(w['w'] for w in chunk)
    lines += [str(index), f'{stamp(chunk[0]["start"])} --> {stamp(chunk[-1]["end"] + 0.25)}', text, '']
  pathlib.Path(path).write_text('\n'.join(lines))


# ---------------------------------------------------------------- layout and timeline

def _is_real(segments):
  return any(len(seg) > 3 for seg in segments)


def roles(data, beat):
  """Which recorded angle plays the face and which the screen, in this section."""
  face = screen = None
  for letter, angle in data['angles'].items():
    segments = beat['clips'].get(letter, [])
    if not _is_real(segments) or angle.get('vertical') == 'skip':
      continue
    if angle.get('role') == 'face' and face is None:
      face = letter
    elif angle.get('role') == 'screen' and screen is None:
      screen = letter
  return face, screen


def composite_face(beat, screen):
  """A composite recording can play the face part too, from its camera inset, when a piece
  asks for a stacked layout. Not automatic: an inset blown up to a full-width band is soft."""
  return screen if screen and _face_box(beat['clips'][screen]) else None


def _face_box(segments):
  for segment in segments:
    if len(segment) > 3 and segment[3] and segment[3].get('face_box'):
      return segment[3]['face_box']
  return None


def pick_layout(spec, face, screen, beat_id):
  wanted = spec.get('layout')
  if not wanted:
    wanted = 'stacked_face_top' if face and screen else 'screen_full' if screen else 'face_full' if face else None
  if wanted is None:
    raise SystemExit(f'{beat_id}: no real face or screen take to put in a short')
  return wanted


def punch_windows(words, length, phrases, quiet=None, shortest=1.0):
  """(in, out) seconds where a full-frame face punches in: from the first word of each phrase
  to the first word after it, so both cuts land on a word boundary. Every shot, punched or
  not, runs at least `shortest` s (RULES 12), so a window grows, or merges with the next.
  A phrase inside `quiet` is left out: the pop-over already reframes there."""
  windows = []
  for phrase in phrases:
    first = _find(words, phrase)
    last = _find(words, phrase, after=first['start'], last=True) if first else None
    if last is None:
      raise SystemExit(f'punch: could not find "{phrase}" in what was said')
    if quiet and quiet[0] - 1.0 < first['start'] < quiet[1] + 1.0:
      continue
    begin = first['start']
    out = next((w['start'] for w in words if w['start'] >= max(last['end'], begin + shortest)), length)
    windows.append([begin, out])
  merged = []
  for begin, out in sorted(windows):
    if begin < shortest:
      begin = 0.0
    if merged and begin - merged[-1][1] < shortest:
      merged[-1][1] = max(merged[-1][1], out)
    else:
      merged.append([begin, out])
  if merged and length - merged[-1][1] < shortest:
    merged[-1][1] = length
  return [tuple(w) for w in merged]


def _frame(item, role, framing, shot, layout, fmt):
  framing = dict(framing or {})
  if role == 'face' and framing.get('face_box') and shot['parts'].get('screen') is not None:
    # composite: the face band shows the camera inset, already tight, not the screen
    # focus is in frame fractions: aim at the face, a little below the box's middle,
    # so a band wider than the inset keeps eyes and chin
    x0, y0, x1, y1 = framing['face_box']
    framing.update(content=framing['face_box'], focus_x=(x0 + x1) / 2,
                   focus_y=y0 + framing.get('face_focus_y', 0.45) * (y1 - y0), zoom=shot['tight'])
  else:
    framing['zoom'] = framing.get('zoom', 1.0) * shot['tight'] * layout.get(f'{role}_tight', 1.0)
    if role == 'face' and 'focus_y' not in framing and 'face_focus_y' in layout:
      # a face band is wider than the camera frame, so a centered crop takes the top of the head
      framing['focus_y'] = layout['face_focus_y']
    if _shrunk(role, framing, layout):
      # punch in from the bottom edge: the face grows upward and the chin stays clear of the captions
      framing['focus_y'] = 1.0
  frame_item(item, _target(role, framing, layout), fmt, framing)


def _target(role, framing, layout):
  """Where a part goes. A shrunk face in a full-frame layout keeps the frame's shape,
  centered, its top at shrink_top, so the chin lands above the captions."""
  x, y, w, h = layout[role]
  scale = framing.get('shrink', 1.0)
  if not _shrunk(role, framing, layout):
    return (x, y, w, h)
  return (round(x + w * (1 - scale) / 2), layout['shrink_top'], round(w * scale), round(h * scale))


def _shrunk(role, framing, layout):
  return role == 'face' and framing.get('shrink', 1.0) < 1.0 and 'shrink_top' in layout


def _import_still(media_pool, bin_, png, frames):
  """A still as a sequence clip at least `frames` long, reused from the bin when it is there."""
  folder, pattern, count = look.still_sequence(png, max(frames, 1800))
  name = f'{pattern.split(".%")[0]}.[00000-{count - 1:05d}].png'
  for clip in bin_.GetClipList() or []:
    if clip.GetName() == name:
      return clip
  media_pool.SetCurrentFolder(bin_)
  clips = media_pool.ImportMedia([{'FilePath': str(folder / pattern), 'StartIndex': 0, 'EndIndex': count - 1}])
  if not clips:
    raise SystemExit(f'Resolve did not import {folder}')
  return clips[0]


def _backdrop(rb, media_pool, bin_, segments, layout, fmt, at_start, fps, cfg, out_dir, short_id, texture):
  """Behind a shrunk face. "texture": the kit felt over the frame with a rounded hole the face
  shows through (track Backdrop, above the face). "blur": a blurred, darker copy of the same
  frames filling the frame (track Screen, under the face)."""
  from .resolve_build import clip_fps, to_timeline
  at = 0
  for segment in segments:
    clip, src_in, src_out = segment[:3]
    framing = dict(segment[3]) if len(segment) > 3 and segment[3] else {}
    if framing.get('shrink', 1.0) < 1.0 and cfg['look']['backdrop'] == 'texture':
      rect = _target('face', {'shrink': framing['shrink']}, layout)
      still = look.frame_still(cfg['look'], texture, rect, (fmt['width'], fmt['height']), out_dir)
      length = to_timeline(clip, src_out - src_in)
      rb.place(media_pool, _import_still(media_pool, bin_, still, length), 4, at_start + at, 0, length, 1)
    elif framing.get('shrink', 1.0) < 1.0:
      path = popover.render_blur(clip.GetClipProperty('File Path'), clip_fps(clip), src_in, src_out, 0, 0,
                                 cfg['shrink'], out_dir, short_id)
      blurred = rb.import_into(media_pool, bin_, [str(path)])[str(path)]
      item = rb.place(media_pool, blurred, 1, at_start + at, 0, min(src_out - src_in, rb.clip_frames(blurred)), 1)
      framing['shrink'] = 1.0
      frame_item(item, tuple(layout['face']), fmt, framing)
    at += to_timeline(clip, src_out - src_in)


def _blur_under(rb, media_pool, bin_, shot, layout, fmt, pop, lo, hi, pos, base, fps, cfg, out_dir, short_id):
  """Blurred copies of the shot's picture from frame lo to hi (from the shot's start),
  framed like the sharp clips under them, fading in and out at the pop-over's edges."""
  from .resolve_build import clip_fps, to_timeline
  rules = cfg['popover']
  for role, segments in shot['parts'].items():
    at = lo
    for segment in slice_segments(segments, lo, hi):
      clip, src_in, src_out = segment[:3]
      length = to_timeline(clip, src_out - src_in)
      fade_in = rules['fade_in'] if pos + at == pop['start'] else 0
      fade_out = rules['fade_out'] if pos + at + length >= pop['end'] else 0
      path = popover.render_blur(clip.GetClipProperty('File Path'), clip_fps(clip), src_in, src_out,
                                 fade_in, fade_out, rules, out_dir, short_id)
      blurred = rb.import_into(media_pool, bin_, [str(path)])[str(path)]
      item = rb.place(media_pool, blurred, 3, base + pos + at, 0, min(src_out - src_in, rb.clip_frames(blurred)), 1)
      _frame(item, role, segment[3] if len(segment) > 3 else {}, shot, layout, fmt)
      at += length


def build_short(rb, project, brand, data, plan, short, transcripts, fps, out_dir, replace):
  cfg = brand['shorts']
  fmt = brand['formats']['vertical']
  layouts = cfg['layouts']
  beats = {b['id']: b for b in plan['beats']}
  shots, words, spans, cursor, popovers = [], [], [], 0, []
  for spec in short['piece']:
    beat = beats.get(spec['section'])
    if not beat:
      raise SystemExit(f'short "{short["id"]}": no section {spec["section"]}')
    start, end, heard = resolve_piece(beat, spec, transcripts, fps, tail=float(spec.get('tail', 0.35)))
    if beat['audio_angle'] not in beat.get('recorded', []):
      raise SystemExit(f'short "{short["id"]}": {beat["id"]} has no real narration. Shorts never use the scratch read.')
    face, screen = roles(data, beat)
    opening = not spans
    if face is None and (opening or spec.get('layout', '').startswith('stacked')):
      face = composite_face(beat, screen)
    name = pick_layout(spec, face, screen, beat['id'])
    captions = caption_style(spec, next((b.get('part', []) for b in data['beat'] if b['id'] == beat['id']), []))
    if opening and 'face' not in layouts[name]:
      # RULES 1d: every video opens on the talking head
      if face is None:
        raise SystemExit(f'short "{short["id"]}": the first piece ({beat["id"]}) has no face take, and a short '
                         'must open on your face (RULES 1d). Start it on a section you recorded on camera.')
      name = 'stacked_face_top' if screen else 'face_full'
    layout = layouts[name]
    for role in ('face', 'screen'):
      if role in layout and not {'face': face, 'screen': screen}[role]:
        raise SystemExit(f'{beat["id"]}: layout {name} needs a real {role} take')
    length = end - start
    quiet = None
    if spec.get('popover'):
      a, b = popover.window(spec['popover'], heard, length, fps, _find)
      lines = popover.code_lines(spec['popover'])
      popovers.append({'spec': spec['popover'], 'start': cursor + a, 'end': cursor + b, 'lines': lines,
                       'geo': popover.geometry(lines, cfg['popover'], cfg['captions'])})
      quiet = (float(a / fps), float(b / fps))
    punches = (punch_windows(heard, float(length / fps), spec.get('punch', []), quiet, float(cfg['punch_min_seconds']))
               if name == 'face_full' else [])
    if spec.get('punch') and name != 'face_full':
      print(f'  short "{short["id"]}": {beat["id"]} is {name}, so its punch phrases are ignored (face_full only)')
    cuts, at = [], 0
    for begin, out in punches:
      a, b = round(begin * fps), round(out * fps)
      if a > at:
        cuts.append((at, a, False))
      cuts.append((a, b, True))
      at = b
    if at < length:
      cuts.append((at, length, False))
    for n, (a, b, punched) in enumerate(cuts):
      parts = {role: slice_segments(beat['clips'][{'face': face, 'screen': screen}[role]], start + a, start + b)
               for role in ('face', 'screen') if role in layout}
      shots.append({'beat': beat, 'layout': name, 'frames': b - a, 'parts': parts,
                    'tight': cfg['punch_tight'] if punched else 1.0, 'marker': n == 0})
    first = shots[-len(cuts)]
    first['audio'] = slice_segments(beat['clips'][beat['audio_angle']], start, end)
    first['audio_frames'] = length
    shift = float(cursor / fps)
    words += [dict(w, start=w['start'] + shift, end=w['end'] + shift) for w in heard]
    spans.append((shift, shift + float(length / fps), name, captions))
    cursor += length
  duration = float(cursor / fps)

  def layouts_at(t):
    name, captions = next(((n, c) for a, b, n, c in spans if a <= t < b), spans[-1][2:])
    layout = dict(layouts[name], caption=captions or layouts[name]['caption'])
    for index, pop in enumerate(popovers):
      if pop['start'] / fps <= t < pop['end'] / fps:
        return dict(layout, name=f'{name}+popover{index}', headline_y=cfg['popover']['headline_y'],
                    caption_top=pop['geo']['caption_top'])
    return dict(layout, name=name)

  out_dir = pathlib.Path(out_dir)
  out_dir.mkdir(parents=True, exist_ok=True)
  words = apply_fixes(words, data['video'].get('caption_fixes', {}))
  chunks = chunk_words(words, cfg['captions'])
  overlays = {part: render_overlay(brand, out_dir, short['id'], short.get('headline', ''), chunks, layouts_at,
                                   duration, part) for part in ('headline', 'captions')}
  texture = look.texture_path(look.texture_name(cfg['look'], short, short.get('_index', 0)))
  write_srt(chunks, out_dir / f'{short["id"]}.srt')

  media_pool = project.GetMediaPool()
  overlay_bin = rb.folder(media_pool, rb.folder(media_pool, media_pool.GetRootFolder(), 'Shorts'), 'Overlays')
  overlay_clips = rb.import_into(media_pool, overlay_bin, [str(p) for p in overlays.values()])

  video = data['video']
  name = f'{video["id"]} {video["slug"]} short {short["id"]}'
  timeline = rb.new_timeline(project, media_pool, name, fmt, replace)
  rb.ensure_tracks(timeline, 'video', 7, ['Screen', 'Face', 'Blur', 'Backdrop', 'Headline', 'Captions', 'Pop-over'])
  rb.ensure_tracks(timeline, 'audio', 2, ['Dialog', 'Music'])
  base, pos = timeline.GetStartFrame(), 0
  track = {'screen': 1, 'face': 2}
  for shot in shots:
    layout = layouts[shot['layout']]
    for role, segments in shot['parts'].items():
      _, items = rb.place_segments(media_pool, segments, track[role], base + pos, shot['frames'], 1)
      for item, framing in items:
        _frame(item, role, framing, shot, layout, fmt)
      if role == 'face' and 'shrink_top' in layout:
        _backdrop(rb, media_pool, overlay_bin, slice_segments(segments, 0, shot['frames']), layout, fmt,
                  base + pos, fps, cfg, out_dir, short['id'], texture)
    for pop in popovers:
      lo, hi = max(pos, pop['start']), min(pos + shot['frames'], pop['end'])
      if hi > lo:
        _blur_under(rb, media_pool, overlay_bin, shot, layout, fmt, pop, lo - pos, hi - pos, pos, base, fps, cfg,
                    out_dir, short['id'])
    if shot.get('audio'):
      rb.place_segments(media_pool, shot['audio'], 1, base + pos, shot['audio_frames'], 2)
    if shot['marker']:
      timeline.AddMarker(pos, brand['marker_colors'].get(shot['beat']['kind'], 'Blue'),
                         f'{shot["beat"]["id"]} {shot["beat"]["title"]}', shot['layout'], 1, 'dgvt')
    pos += shot['frames']
  for track_index, part in ((5, 'headline'), (6, 'captions')):
    clip = overlay_clips[str(overlays[part])]
    rb.place(media_pool, clip, track_index, base, 0, min(pos, rb.clip_frames(clip)), 1)
  for pop in popovers:
    card = popover.render_card(pop['spec'], pop['lines'], pop['geo'], float((pop['end'] - pop['start']) / fps),
                               out_dir, short['id'], cfg['look']['card'])
    card_clip = rb.import_into(media_pool, overlay_bin, [str(card)])[str(card)]
    rb.place(media_pool, card_clip, 7, base + pop['start'], 0,
             min(pop['end'] - pop['start'], rb.clip_frames(card_clip)), 1)
  from . import music
  stretches = music.stretches_from([s['audio'] for s in shots if s.get('audio')], fps)
  music.add_bed(rb, project, timeline, 0, pos, fps, short.get('music', 'default'), stretches,
                paths.find_root(out_dir) or out_dir.parent, brand)
  return name, duration, len(short['piece'])
