"""Shorts: standalone 9:16 clips, about 30 seconds, cut from the assembled video.

A short is a list of pieces, each a stretch of one section between two spoken phrases.
The pieces play in the order listed, so the hook can come first. Every short gets
burned-in captions from the real transcript and an optional headline.

shorts.toml:

  [[short]]
  id = "crosstalk"
  headline = "Voice input breaks when someone else talks"   # optional, top of frame
  why = "the problem in one breath, ends on the twist"       # for the review, not on screen

  [[short.piece]]
  section = "C02"
  from = "Voice input works"      # first words of the piece, as spoken
  to = "the wrong speaker."       # last words, as spoken. Either can be left out
"""
import json
import pathlib
import re
import tomllib

from PIL import Image, ImageDraw, ImageFont

from .config import BRAND_DIR, color
from .media import run

TARGET = (20.0, 45.0)


def _tokens(text):
  return re.findall(r"[a-z0-9']+", text.lower().replace('’', "'"))


def load(path):
  with open(path, 'rb') as f:
    raw = tomllib.load(f)
  shorts = raw.get('short', [])
  for short in shorts:
    if not short.get('piece'):
      raise SystemExit(f'shorts.toml: short "{short.get("id")}" has no [[short.piece]]')
    if not re.fullmatch(r'[a-z0-9-]+', short.get('id', '')):
      raise SystemExit(f'shorts.toml: id "{short.get("id")}" must be lowercase words joined by dashes')
  return shorts


class Transcripts:
  """Word times per source file: from ingest's clips.json, else transcribed now."""

  def __init__(self, ingest_dir, env_files=()):
    self.ingest_dir = pathlib.Path(ingest_dir)
    self.env_files = env_files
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
      result = transcribe(file, track, deepgram_key(self.env_files), self.ingest_dir / '.cache' / 'listen')
      self.by_path[path] = result['words']
    return self.by_path[path]


def beat_words(beat, transcripts, fps):
  """The words heard in a section, timed from the section's first frame.
  Follows the audio angle's segments, so jump cuts are already accounted for."""
  out, offset = [], 0.0
  for segment in beat['clips'].get(beat['audio_angle'], []):
    clip, src_in, src_out = segment[:3]
    path = clip.GetClipProperty('File Path')
    start, end = float(src_in / fps), float(src_out / fps)
    if '/placeholders/' not in path:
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
  out, pos = [], 0
  for segment in segments:
    clip, src_in, src_out = segment[:3]
    length = src_out - src_in
    lo, hi = max(start, pos), min(end, pos + length)
    if hi > lo:
      out.append((clip, src_in + (lo - pos), src_in + (hi - pos), *segment[3:]))
    pos += length
  return out


def resolve_piece(beat, piece, transcripts, fps, lead=0.12, tail=0.35):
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

def chunk_words(words, max_words=3, max_chars=18):
  """Short caption chunks, broken at punctuation, shown until the next chunk starts."""
  chunks, current = [], []
  for word in words:
    current.append(word)
    text = ' '.join(w['w'] for w in current)
    if len(current) >= max_words or len(text) >= max_chars or re.search(r'[.,?;:]$', word['w']):
      chunks.append(current)
      current = []
  if current:
    chunks.append(current)
  out = []
  for index, chunk in enumerate(chunks):
    start = chunk[0]['start']
    end = chunks[index + 1][0]['start'] if index + 1 < len(chunks) else chunk[-1]['end'] + 0.3
    end = min(end, chunk[-1]['end'] + 0.6)
    out.append({'text': ' '.join(w['w'] for w in chunk).replace('!', '.'), 'start': start, 'end': end})
  return out


def _wrap(draw, text, font, width):
  lines, line = [], ''
  for word in text.split():
    trial = f'{line} {word}'.strip()
    if line and draw.textlength(trial, font=font) > width:
      lines.append(line)
      line = word
    else:
      line = trial
  if line:
    lines.append(line)
  return lines


def _frame(brand, size, headline, caption):
  width, height = size
  image = Image.new('RGBA', size, (0, 0, 0, 0))
  draw = ImageDraw.Draw(image)
  off_white, off_black, fuchsia = (color(brand, k) for k in ('off_white', 'off_black', 'fuchsia'))
  fonts = BRAND_DIR / 'fonts'
  if headline:
    # top band, below the platform's own header; the frame's one fuchsia moment
    font = ImageFont.truetype(str(fonts / 'WorkSans-SemiBold.ttf'), 58)
    lines = _wrap(draw, headline, font, width - 220)
    y = int(height * 0.13)
    for line in lines:
      w = draw.textlength(line, font=font)
      draw.rounded_rectangle([width / 2 - w / 2 - 26, y - 12, width / 2 + w / 2 + 26, y + 74],
                             radius=16, fill=(*fuchsia, 255))
      draw.text((width / 2, y + 31), line, font=font, fill=(*off_black, 255), anchor='mm')
      y += 92
  if caption:
    # middle band: clear of the bottom fifth and the right edge, where the apps draw their UI
    font = ImageFont.truetype(str(fonts / 'WorkSans-SemiBold.ttf'), 78)
    lines = _wrap(draw, caption, font, width - 260)
    y = int(height * 0.60)
    for line in lines:
      w = draw.textlength(line, font=font)
      draw.rounded_rectangle([width / 2 - w / 2 - 28, y - 14, width / 2 + w / 2 + 28, y + 94],
                             radius=18, fill=(*off_black, 205))
      draw.text((width / 2, y + 40), line, font=font, fill=(*off_white, 255), anchor='mm')
      y += 116
  return image


def render_overlay(brand, out_dir, short_id, headline, chunks, duration, fps_text):
  """One ProRes 4444 clip with alpha: the headline throughout, captions as they are said."""
  fmt = brand['formats']['vertical']
  size = (fmt['width'], fmt['height'])
  frames_dir = pathlib.Path(out_dir) / f'{short_id}-frames'
  frames_dir.mkdir(parents=True, exist_ok=True)
  timeline, cursor = [], 0.0
  for index, chunk in enumerate(chunks):
    if chunk['start'] > cursor + 0.01:
      timeline.append((None, chunk['start'] - cursor))
    timeline.append((chunk['text'], chunk['end'] - max(chunk['start'], cursor)))
    cursor = chunk['end']
  if duration > cursor:
    timeline.append((None, duration - cursor))
  listing, cache = [], {}
  for index, (text, length) in enumerate(timeline):
    if length <= 0:
      continue
    key = text or ''
    if key not in cache:
      path = frames_dir / f'{len(cache):04d}.png'
      _frame(brand, size, headline, text).save(path)
      cache[key] = path
    listing.append(f"file '{cache[key]}'\nduration {length:.3f}")
  listing.append(f"file '{cache[key]}'")
  concat = frames_dir / 'concat.txt'
  concat.write_text('\n'.join(listing) + '\n')
  out = pathlib.Path(out_dir) / f'{short_id}-overlay.mov'
  fps = '30000/1001' if fps_text == '29.97' else fps_text
  run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(concat),
       '-vf', f'fps={fps}', '-t', f'{duration:.3f}', '-c:v', 'prores_ks', '-profile:v', '4444',
       '-pix_fmt', 'yuva444p10le', str(out)])
  return out


def write_srt(chunks, path):
  def stamp(t):
    ms = int(round(t * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
  lines = []
  for index, chunk in enumerate(chunks, start=1):
    lines += [str(index), f'{stamp(chunk["start"])} --> {stamp(chunk["end"])}', chunk['text'], '']
  pathlib.Path(path).write_text('\n'.join(lines))


# ---------------------------------------------------------------- timeline

def build_short(rb, project, brand, data, plan, short, transcripts, fps, out_dir, replace):
  beats = {b['id']: b for b in plan['beats']}
  pieces, words, cursor = [], [], 0
  for spec in short['piece']:
    beat = beats.get(spec['section'])
    if not beat:
      raise SystemExit(f'short "{short["id"]}": no section {spec["section"]}')
    angle = beat['vertical_angle']
    if angle is None:
      raise SystemExit(f'short "{short["id"]}": section {beat["id"]} has no angle that fills 9:16')
    start, end, heard = resolve_piece(beat, spec, transcripts, fps)
    pieces.append({'beat': beat, 'angle': angle, 'start': start, 'end': end,
                   'picture': slice_segments(beat['clips'][angle], start, end),
                   'audio': slice_segments(beat['clips'][beat['audio_angle']], start, end)})
    shift = float(cursor / fps)
    words += [dict(w, start=w['start'] + shift, end=w['end'] + shift) for w in heard]
    cursor += end - start
  duration = float(cursor / fps)

  out_dir = pathlib.Path(out_dir)
  out_dir.mkdir(parents=True, exist_ok=True)
  chunks = chunk_words(words)
  overlay = render_overlay(brand, out_dir, short['id'], short.get('headline', ''), chunks, duration,
                           brand['formats']['vertical']['fps'])
  write_srt(chunks, out_dir / f'{short["id"]}.srt')

  media_pool = project.GetMediaPool()
  overlay_bin = rb.folder(media_pool, rb.folder(media_pool, media_pool.GetRootFolder(), 'Shorts'), 'Overlays')
  overlay_clip = rb.import_into(media_pool, overlay_bin, [str(overlay)])[str(overlay)]

  video = data['video']
  name = f'{video["id"]} {video["slug"]} short {short["id"]}'
  timeline = rb.new_timeline(project, media_pool, name, brand['formats']['vertical'], replace)
  rb.ensure_tracks(timeline, 'video', 2, ['Picture', 'Captions'])
  rb.ensure_tracks(timeline, 'audio', 1, ['Dialog'])
  base, pos = timeline.GetStartFrame(), 0
  for piece in pieces:
    length = piece['end'] - piece['start']
    placed, items = rb.place_segments(media_pool, piece['picture'], 1, base + pos, length, 1)
    for item, (focus_x, zoom) in items:
      rb.frame_vertical(item, item.GetMediaPoolItem(), brand['formats']['vertical'], focus_x, zoom)
    rb.place_segments(media_pool, piece['audio'], 1, base + pos, length, 2)
    timeline.AddMarker(pos, brand['marker_colors'].get(piece['beat']['kind'], 'Blue'),
                       f'{piece["beat"]["id"]} {piece["beat"]["title"]}', '', 1)
    pos += length
  rb.place(media_pool, overlay_clip, 2, base, 0, min(pos, rb.clip_frames(overlay_clip)), 1)
  return name, duration, len(pieces)
