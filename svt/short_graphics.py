"""Graphics for a 9:16 short, added after shorts.build_short has laid the picture, headline and
captions: the script's cue graphics in their vertical versions, the progress bar, the follow
nudge and the [PLAY] clips.

Every short gets the progress bar and the follow nudge, each on its own track so it can be
switched off before the final render. In 9:16 there is no room beside the face, so a card sits
in the middle of the frame, one at a time.
"""
import pathlib
import subprocess

from . import graphics
from .graphics import TEMPLATES, render_one, spec

# vertical positions, clear of the captions (y about 1150) and the app buttons at the bottom
# the bar runs above the headline pill: the pill sits at y 240 over a face and drops to 330
# over a screen or a card, so anywhere below it the two would cross
PROGRESS_Y = 180
NUDGE = {'right': 96, 'bottom': 330}
# cues build_short draws itself, or that only steer it
DRAWN_BY_SHORTS = ('headline', 'progress bar', 'captions', 'layout', 'code card', 'follow nudge')
# a card's top edge: just under the chin, on the chest, so it never covers the face. Below
# y 1250 it runs into the area Instagram covers; a card over the face is worse
CARD_TOP = 1010
# a card left up this long at most, so the face comes back between them
CARD_SECONDS = 3.2
# cues already told their side is ignored, so a cue used by several shorts warns once per run
_side_noted = set()


def _vertical(template):
  """The template's 9:16 composition, or None when it has none."""
  if template.startswith('file:'):
    return None
  if (TEMPLATES / template / 'vertical.html').is_file():
    return f'{template}/vertical.html'
  return None


def piece_spans(short, plan, transcripts, fps, resolve_piece):
  """[(beat, first frame in the beat, last frame, frame in the short)] for each piece."""
  beats = {b['id']: b for b in plan['beats']}
  spans, cursor = [], 0
  for piece in short['piece']:
    beat = beats[piece['section']]
    start, end, _ = resolve_piece(beat, piece, transcripts, fps, tail=float(piece.get('tail', 0.35)))
    spans.append((beat, start, end, cursor))
    cursor += end - start
  return spans, cursor


def _at(spans, beat_id, seconds, fps):
  """The short's frame for a moment `seconds` into a section, if a piece shows it."""
  frame = round(seconds * fps)
  mine = [s for s in spans if s[0]['id'] == beat_id]
  for beat, start, end, cursor in mine:
    if start <= frame < end:
      return cursor + frame - start
  # a cue before the section's first word (a chapter card) opens the section's first piece
  if mine and frame < mine[0][1]:
    return mine[0][3]
  return None


def plan_graphics(short, plan, spans, length, video, fps, plays, source_at):
  """[(template, variables, frame, kind)] and [(clip path, frame)] for the short, plus the cues
  it skipped and notes about cues it drew differently from the 16:9 cut."""
  out, sounds, skipped, notes = [], [], [], []
  for beat in plan['beats']:
    cues = beat.get('cues', [])
    for index, cue in enumerate(cues):
      if cue['type'] == 'play':
        frame = _at(spans, beat['id'], cue['offset'] + 0.3, fps)
        if frame is not None and cue['text'] in plays:
          sounds.append((str(plays[cue['text']]), frame))
        continue
      if cue['type'] != 'cue' or cue['text'].lower().startswith(DRAWN_BY_SHORTS):
        continue
      place = graphics.placement(cue)
      frame = _at(spans, beat['id'], max(0.0, cue['offset'] + place['at']), fps)
      if frame is None:
        continue
      # "lower third, vertical: name" reads the same as "lower third: name" here
      template, variables = spec(dict(cue, text=cue['text'].replace(', vertical', '')), video, 0)
      if template is None:
        skipped.append((beat['id'], cue['text'], variables))
        continue
      vertical = _vertical(template)
      if vertical is None:
        skipped.append((beat['id'], cue['text'], f'{template} has no 9:16 version'))
        continue
      if place['side'] in ('left', 'right') and (beat['id'], cue['text']) not in _side_noted:
        _side_noted.add((beat['id'], cue['text']))
        notes.append((beat['id'], cue['text'], f'side {place["side"]} is ignored: cards in a short are centered'))
      # the 16:9 placement keys mean nothing in 9:16
      variables = {k: v for k, v in variables.items() if k not in ('x', 'y', 'width', 'scale')}
      if template == 'extra/chapter-card' and video.get('texture'):
        variables['texture'] = video['texture']
      # the voice pill is the voice card now, so it sits where every other card does
      if template.startswith('popover/') or template == 'extra/voice-pill':
        variables['top_y'] = CARD_TOP
      if template.startswith('extra/waveform'):
        clip = next((plays.get(c['text']) for c in cues[index + 1:] if c['type'] == 'play'), None)
        if not clip:
          skipped.append((beat['id'], cue['text'], 'a waveform needs a [PLAY] with a clip after it'))
          continue
        data, _ = graphics._voice_files(clip)
        from .media import probe
        vertical = 'extra/waveform/vertical.html'
        # vertical.html places the card itself, centered low in the frame
        variables = dict(data=str(data), audio='', lead_seconds=graphics.WAVEFORM_LEAD,
                         seconds=round(probe(clip)['duration'] + 0.8, 2))
        play = next(c for c in cues[index + 1:] if c['type'] == 'play')
        frame = _at(spans, beat['id'], play['offset'] + 0.3 - graphics.WAVEFORM_LEAD, fps) or frame
      if template == 'extra/showcase' and source_at:
        backdrop = source_at(beat, cue['offset'])
        if backdrop:
          variables.update(backdrop=backdrop[0], backdrop_start=round(backdrop[1], 3))
      kind = 'band' if template.startswith('lower-third/') else 'pill' if template == 'extra/voice-pill' else 'card'
      out.append([vertical, variables, frame, kind])
  _space_cards(out, length, fps)
  return out, sounds, skipped, notes


BAND_SECONDS = 3.5


def _space_cards(entries, length, fps):
  """One card at a time: each ends before the next one starts, and none runs past the short.
  Lower thirds take turns instead: a second one waits for the first to be read."""
  bands = sorted([e for e in entries if e[3] == 'band'], key=lambda e: e[2])
  for before, entry in zip(bands, bands[1:]):
    entry[2] = max(entry[2], before[2] + round((BAND_SECONDS + 0.2) * fps))
    before[1] = dict(before[1], seconds=BAND_SECONDS)
  for kind in ('card', 'band', 'pill'):
    mine = sorted([e for e in entries if e[3] == kind], key=lambda e: e[2])
    for entry, after in zip(mine, mine[1:] + [None]):
      planned = graphics.planned_seconds(entry[0], entry[1])
      if kind == 'card' and not entry[0].startswith(('extra/showcase', 'extra/waveform', 'extra/chapter-card')):
        planned = min(planned, CARD_SECONDS)
      stop = (after[2] / fps - 0.15) if after else length / fps
      seconds = max(1.5, min(planned, stop - entry[2] / fps))
      entry[1] = dict(entry[1], seconds=round(float(seconds), 2))


def progress(short, spans, length, fps):
  """The progress bar for the whole short, with a break where each labeled part starts."""
  labels = short.get('progress', [])
  breaks, seen = [], []
  for beat, start, end, cursor in spans:
    if beat['id'] not in seen:
      seen.append(beat['id'])
  # labels name groups of sections in order: the first label covers the opening sections,
  # each later one starts at the next section whose title matches it, else in order
  titles = {b['id']: b['title'].lower() for b, *_ in spans}
  for label in labels[1:]:
    match = next((c for b, s, e, c in spans if titles[b['id']] == label.lower()), None)
    if match is not None:
      breaks.append(round(float(match / fps), 2))
  return 'extra/shorts-progress', {'seconds': round(float(length / fps), 2), 'chapters': ','.join(map(str, breaks)),
                                   'labels': '|'.join(labels), 'y': PROGRESS_Y}


def follow_nudge(short, spans, fps, out_dir):
  """The follow nudge is drawn at 16:9: render it, then cut its corner into a 9:16 frame."""
  follow = short.get('follow')
  if not follow:
    return None, None
  beat, start, end, cursor = spans[-1]
  seconds = float(max(3.0, min(5.0, (end - start) / fps)))
  variables = {'handle': follow.get('handle', ''), 'line': follow.get('line', ''),
               'initials': follow.get('initials', ''), 'look': 'pill', 'seconds': round(seconds, 2), **NUDGE}
  wide, _ = render_one('extra/follow-nudge', variables, out_dir)
  tall = wide.with_name(wide.stem + '-9x16.mov')
  if not tall.is_file():
    # the right 1080 px of the 16:9 frame, at the bottom of a 1080 x 1920 transparent frame
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-i', str(wide), '-vf',
                    'crop=1080:1080:840:0,pad=1080:1920:0:840:black@0', '-c:v', 'prores_ks', '-profile:v', '4444',
                    '-pix_fmt', 'yuva444p10le', '-an', str(tall)], check=True)
  return tall, cursor + (end - start) - round(seconds * fps)


def caption_pieces(windows, length, min_frames=0):
  """The stretches of a short where the captions show: all of it except while a card is up.
  A gap shorter than `min_frames` between two cards stays empty, so captions never flash."""
  pieces, at = [], 0
  for start, end in sorted(windows):
    start, end = max(0, start), min(length, end)
    if start > at:
      pieces.append((at, start))
    at = max(at, end)
  if at < length:
    pieces.append((at, length))
  return [(a, b) for a, b in pieces if b - a >= min_frames]


def _hide_captions(rb, media_pool, timeline, base, length, windows, fps):
  """In 9:16 a card covers the captions (about y 1100), so the captions step out while one is
  up: the one captions clip build_short laid is cut into the stretches between cards."""
  if not windows:
    return
  track = next((n for n in range(1, timeline.GetTrackCount('video') + 1)
                if timeline.GetTrackName('video', n) == 'Captions'), None)
  items = (timeline.GetItemListInTrack('video', track) or []) if track else []
  if not items:
    print('      no Captions track to cut around the cards; captions stay up under them')
    return
  clip = items[0].GetMediaPoolItem()
  if not timeline.DeleteClips(items, False):
    print('      could not cut the captions around the cards; captions stay up under them')
    return
  for start, end in caption_pieces(windows, min(length, rb.clip_frames(clip)), round(0.5 * fps)):
    rb.place(media_pool, clip, track, base + start, start, end, 1)


def add_to_short(rb, project, timeline, short, plan, spans, length, video, fps, plays, source_at, out_dir, stereo):
  """Render and place everything on `timeline`, built by shorts.build_short."""
  out_dir = pathlib.Path(out_dir)
  entries, sounds, skipped, notes = plan_graphics(short, plan, spans, length, video, fps, plays, source_at)
  bar = progress(short, spans, length, fps)
  jobs = [(e[0], e[1]) for e in entries] + [bar]
  from concurrent.futures import ThreadPoolExecutor
  with ThreadPoolExecutor(max_workers=3) as pool:
    files = list(pool.map(lambda job: render_one(job[0], job[1], out_dir)[0], jobs))
  nudge, nudge_at = follow_nudge(short, spans, fps, out_dir)
  media_pool = project.GetMediaPool()
  bin_ = rb.folder(media_pool, rb.folder(media_pool, media_pool.GetRootFolder(), 'Shorts'), 'Graphics')
  paths = sorted({str(f) for f in files} | ({str(nudge)} if nudge else set()))
  clips = rb.import_into(media_pool, bin_, paths)
  first = timeline.GetTrackCount('video') + 1
  names = ['Cards', 'Cards 2', 'Lower third', 'Voice pill', 'Progress bar', 'Follow nudge']
  rb.ensure_tracks(timeline, 'video', first + len(names) - 1,
                   [timeline.GetTrackName('video', n) for n in range(1, first)] + names)
  lane = {'card': first, 'band': first + 2, 'pill': first + 3}
  base = timeline.GetStartFrame()
  ends = {first: 0, first + 1: 0}
  card_windows = []
  for (template, variables, frame, kind), path in zip(entries, files[:len(entries)]):
    clip = clips[str(path)]
    track = lane[kind]
    frames = min(rb.clip_frames(clip), length - frame)
    if kind == 'card':
      # a card that overlaps the one before it (a voice card under its waveform) takes the second lane
      track = first if ends[first] <= frame else first + 1
      ends[track] = frame + rb.clip_frames(clip)
      card_windows.append((frame, frame + frames))
    rb.place(media_pool, clip, track, base + frame, 0, frames, 1)
  _hide_captions(rb, media_pool, timeline, base, length, card_windows, fps)
  bar_clip = clips[str(files[-1])]
  rb.place(media_pool, bar_clip, first + 4, base, 0, min(rb.clip_frames(bar_clip), length), 1)
  if nudge:
    nudge_clip = clips[str(nudge)]
    rb.place(media_pool, nudge_clip, first + 5, base + nudge_at, 0, min(rb.clip_frames(nudge_clip), length - nudge_at), 1)
  if sounds:
    rb.ensure_tracks(timeline, 'audio', 3, ['Dialog', 'Music', 'Voices'])
    wavs = {path: stereo(path) for path, _ in sounds}
    heard = rb.import_into(media_pool, bin_, sorted(set(wavs.values())))
    for path, frame in sounds:
      clip = heard[wavs[path]]
      rb.place(media_pool, clip, 3, base + frame, 0, rb.clip_frames(clip), 2)
  return len(entries), len(sounds), skipped, notes
