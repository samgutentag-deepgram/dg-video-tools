"""Build the Resolve project from a manifest: bins, a 16x9 timeline and a 9x16 timeline.

Runs against a live Resolve Studio through the scripting API, so Resolve must be open
with Preferences > System > General > External scripting using set to Local.
"""
import math
import os
import sys
from fractions import Fraction

from .config import angle_color
from .layout import frame_item

API = '/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting'
LIB = '/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so'


def connect():
  os.environ.setdefault('RESOLVE_SCRIPT_API', API)
  os.environ.setdefault('RESOLVE_SCRIPT_LIB', LIB)
  modules = os.path.join(os.environ['RESOLVE_SCRIPT_API'], 'Modules')
  if modules not in sys.path:
    sys.path.append(modules)
  import DaVinciResolveScript as dvr
  resolve = dvr.scriptapp('Resolve')
  if not resolve:
    raise SystemExit('Could not reach Resolve. Open it, and set Preferences > System > General > '
                     'External scripting using: Local.')
  return resolve


def fps_fraction(text):
  # the NTSC rates are fractions, not their rounded decimals: 23.976 is 24000/1001, not 2997/125
  ntsc = {'29.97': Fraction(30000, 1001), '23.976': Fraction(24000, 1001), '59.94': Fraction(60000, 1001)}
  return ntsc.get(str(text).strip(), None) or Fraction(text)


def to_frames(seconds, fps):
  return int(round(seconds * fps))


# ---------------------------------------------------------------- project and bins

def open_project(resolve, name, brand):
  manager = resolve.GetProjectManager()
  project = manager.LoadProject(name)
  if project:
    return project, False
  project = manager.CreateProject(name)
  if not project:
    raise SystemExit(f'Could not create project "{name}"')
  land = brand['formats']['landscape']
  ok = project.SetSettings({
    'timelineFrameRate': land['fps'],
    'timelineResolutionWidth': str(land['width']),
    'timelineResolutionHeight': str(land['height']),
    'timelineInputResMismatchBehavior': land['mismatch'],
  })
  if not ok:
    print('  warning: some project settings did not apply; check Project Settings > Master Settings')
  return project, True


def owns(name, folder=None):
  """dgvt made this Resolve project: the "svt <id> <slug>" name from before the tool was renamed, or named after its project folder."""
  return name.startswith('svt ') or (folder is not None and name == folder)


def delete_project(resolve, name, folder=None):
  """Remove a generated project so it can be rebuilt. Only ever called on dgvt's own projects."""
  if not owns(name, folder):
    raise SystemExit(f'Refusing to delete "{name}": --fresh only deletes the Resolve project named after '
                     f'this project folder{f" ({folder})" if folder else ""}, or an older one named "svt ..."')
  manager = resolve.GetProjectManager()
  current = manager.GetCurrentProject()
  if current and current.GetName() == name:
    manager.CloseProject(current)
  if manager.DeleteProject(name):
    print(f'deleted project "{name}"')


def folder(media_pool, parent, name):
  for sub in parent.GetSubFolderList() or []:
    if sub.GetName() == name:
      return sub
  return media_pool.AddSubFolder(parent, name)


def import_into(media_pool, target, paths):
  """Import files into a bin, reusing clips already there with the same file path."""
  existing = {}
  for clip in target.GetClipList() or []:
    existing[clip.GetClipProperty('File Path')] = clip
  missing = [p for p in paths if p not in existing]
  if missing:
    media_pool.SetCurrentFolder(target)
    for clip in media_pool.ImportMedia(missing) or []:
      existing[clip.GetClipProperty('File Path')] = clip
  lost = [p for p in paths if p not in existing]
  if lost:
    raise SystemExit('Resolve did not import:\n  ' + '\n  '.join(lost))
  return {p: existing[p] for p in paths}


def clip_frames(clip):
  frames = clip.GetClipProperty('Frames')
  if frames:
    return int(frames)
  # an audio-only clip has no frame count, only a duration in timecode at the project rate
  duration = clip.GetClipProperty('Duration') or ''
  parts = [int(x) for x in duration.replace(';', ':').split(':') if x.isdigit()]
  if len(parts) == 4:
    h, m, s, f = parts
    return round((h * 3600 + m * 60 + s) * float(TIMELINE_FPS)) + f + 1
  return 0


TIMELINE_FPS = Fraction(30000, 1001)
_FPS = {}


def clip_fps(clip):
  """A clip's own frame rate. Source in and out points are in the clip's frames, so a
  30 fps take on a 29.97 timeline drifts 0.1% if they're treated as timeline frames."""
  key = clip.GetMediaId()
  if key not in _FPS:
    try:
      value = float(clip.GetClipProperty('FPS') or 0)
    except (TypeError, ValueError):
      value = 0.0
    _FPS[key] = Fraction(30000, 1001) if abs(value - 29.97) < 0.01 else (
      Fraction(24000, 1001) if abs(value - 23.976) < 0.01 else Fraction(value).limit_denominator(1001) if value else TIMELINE_FPS)
  return _FPS[key]


def to_timeline(clip, source_frames):
  """Timeline frames Resolve gives N source frames: measured on 21.1, it floors."""
  return math.floor(source_frames * TIMELINE_FPS / clip_fps(clip) + Fraction(1, 10**6))


def to_source(clip, timeline_frames):
  """The fewest source frames that place as exactly `timeline_frames`."""
  return math.ceil(timeline_frames * clip_fps(clip) / TIMELINE_FPS - Fraction(1, 10**6))


# ---------------------------------------------------------------- timelines

def _find_timeline(project, name):
  for index in range(1, project.GetTimelineCount() + 1):
    timeline = project.GetTimelineByIndex(index)
    if timeline.GetName() == name:
      return timeline
  return None


def version_of(name):
  """The NN of a name ending in _vNN, else 0."""
  import re
  m = re.search(r'_v(\d+)$', name)
  return int(m.group(1)) if m else 0


def next_versioned(project, base):
  """('<base>_vNN' one past the highest in the project, the newest existing one or None). Old
  versions stay, so every rebuild is kept (Sam, 2026-12-19)."""
  import re
  names = [project.GetTimelineByIndex(i).GetName() for i in range(1, project.GetTimelineCount() + 1)]
  ours = [n for n in names if re.fullmatch(re.escape(base) + r'_v\d+', n)]
  latest = max(ours, key=version_of) if ours else (base if base in names else None)
  top = max((version_of(n) for n in ours), default=0)
  return f'{base}_v{top + 1:02d}', latest


def new_timeline(project, media_pool, name, fmt, replace):
  old = _find_timeline(project, name)
  if old:
    if not replace:
      raise SystemExit(f'Timeline "{name}" already exists. Pass --replace or a new --version.')
    media_pool.DeleteTimelines([old])
  # new timelines land in whatever bin is current, so pick ours first
  media_pool.SetCurrentFolder(folder(media_pool, media_pool.GetRootFolder(), 'Timelines'))
  timeline = media_pool.CreateEmptyTimeline(name)
  if not timeline:
    raise SystemExit(f'Could not create timeline "{name}"')
  ok = timeline.SetSettings({
    'useCustomSettings': '1',
    'timelineResolutionWidth': str(fmt['width']),
    'timelineResolutionHeight': str(fmt['height']),
    'timelineInputResMismatchBehavior': fmt['mismatch'],
  })
  if not ok:
    print(f'  warning: "{name}" settings did not all apply')
  project.SetCurrentTimeline(timeline)
  return timeline


def ensure_tracks(timeline, kind, count, names):
  while timeline.GetTrackCount(kind) < count:
    if kind == 'audio':
      timeline.AddTrack(kind, 'stereo')
    else:
      timeline.AddTrack(kind)
  for index, name in enumerate(names, start=1):
    timeline.SetTrackName(kind, index, name)


def duration_of(item, fallback):
  """An item's length on the timeline. Resolve sometimes answers None right after placing."""
  value = item.GetDuration()
  if value is None:
    try:
      value = item.GetEnd() - item.GetStart()
    except TypeError:
      value = None
  return value if value is not None else fallback


def place(media_pool, clip, track, record, start, end, media_type):
  # endFrame is exclusive in practice (21.1): 0..453 places 453 frames
  info = {'mediaPoolItem': clip, 'startFrame': start, 'endFrame': end,
          'trackIndex': track, 'recordFrame': record, 'mediaType': media_type}
  items = media_pool.AppendToTimeline([info]) or []
  if not items:
    raise SystemExit(f'Could not place {clip.GetName()} on track {track} at frame {record}')
  return items[0]


def place_segments(media_pool, segments, track, start, length, media_type):
  """Place segments back to back from `start`, stopping at `length` frames.
  Several segments are jump cuts: the flubs between them are left out.
  A segment is (clip, in, out) or (clip, in, out, (focus_x, zoom))."""
  pos, items = 0, []
  for segment in segments:
    clip, src_in, src_out = segment[:3]
    framing = segment[3] if len(segment) > 3 else {}
    src_out = min(src_out, src_in + to_source(clip, length - pos))
    if src_out <= src_in:
      break
    item = place(media_pool, clip, track, start + pos, src_in, src_out, media_type)
    items.append((item, framing))
    pos += duration_of(item, to_timeline(clip, src_out - src_in))
  return pos, items


def place_graphics(media_pool, beat, base, cursor, fps, first_track, ends, logo_spans=None):
  """Rendered cue graphics over the picture, each on the lowest graphics track free at its
  frame. ends holds where each graphics track is busy until. A graphic with a logo of its own
  adds its frames to logo_spans, where the logo bug track leaves a gap."""
  from .graphics import own_logo
  for entry in beat.get('graphics', []):
    clip = entry.get('clip')
    if clip is None:
      continue
    start = max(0, cursor + to_frames(entry['offset'], fps))
    length = clip_frames(clip)
    lane = next((i for i, end in enumerate(ends) if end <= start), None)
    if lane is None:
      ends.append(0)
      lane = len(ends) - 1
    item = place(media_pool, clip, first_track + lane, base + start, 0, length, 1)
    ends[lane] = start + duration_of(item, length)
    if logo_spans is not None and own_logo(entry['template']):
      logo_spans.append((start, ends[lane]))


def lay_out(timeline, media_pool, brand, plan, fps, tracks, vertical):
  """Put every beat of `plan` on `timeline`.

  plan: list of beats, each {id, title, kind, cue, cues, primary, audio_angle, frames,
  clips: {letter: (clip, in, out)}}. tracks: {letter: video track index}.
  """
  base = timeline.GetStartFrame()
  cursor = 0
  colors = brand['marker_colors']

  def bumper(entry, label):
    nonlocal cursor
    if not entry:
      return
    clip, length = entry
    # a bumper at another frame rate lands shorter or longer than its own frame count,
    # so the cursor follows what Resolve actually placed
    item = place(media_pool, clip, 1, base + cursor, 0, length, 1)
    placed = item.GetDuration()
    place(media_pool, clip, 1, base + cursor, 0, length, 2)
    timeline.AddMarker(cursor, colors['bumper'], label, '', 1, 'dgvt')
    # the title card and the end card show the logo themselves
    plan.setdefault('logo_spans', []).append((cursor, cursor + placed))
    cursor += placed

  # RULES 1d: the video opens on the talking head, and the title card (the opener bumper,
  # an AI voice) comes after the intro section, never first
  ids = [b['id'] for b in plan['beats']]
  opener_after = plan.get('opener_after') if plan.get('opener_after') in ids else (ids[0] if ids else None)
  if opener_after is None:
    bumper(plan['opener'], 'Opener')
  plan['span'] = [cursor, cursor]
  if plan.get('opening_issue'):
    timeline.AddMarker(cursor + 2, 'Red', 'OPENS WITHOUT YOUR FACE', plan['opening_issue'], 1, 'dgvt')

  def lay_segments(segments, track, start, length, media_type):
    return place_segments(media_pool, segments, track, start, length, media_type)

  for beat in plan['beats']:
    length = beat['frames']
    letters = [beat['vertical_angle']] if vertical else list(beat['clips'])
    # primary first: its placed length is the beat length every other angle is cut to
    letters.sort(key=lambda l: l != beat['primary'])
    for letter in letters:
      if letter is None:
        continue
      track = 1 if vertical else tracks[letter]
      placed, items = lay_segments(beat['clips'][letter], track, base + cursor, length, 1)
      if letter == letters[0] and beat.get('length_from', 'primary') == 'primary':
        length = placed
      for item, framing in items:
        item.SetClipColor(angle_color(brand, letter)[1])
        if not vertical and letter != beat['primary']:
          item.SetClipEnabled(False)
        if vertical:
          fmt = brand['formats']['vertical']
          frame_item(item, (0, 0, fmt['width'], fmt['height']), fmt, framing)
    if not vertical:
      # screen inserts: over the picture from their words, for their own length, then back
      for ins in beat.get('inserts', []):
        at = to_frames(ins['offset'], fps)
        room = min(length, to_frames(ins['until'], fps) if 'until' in ins else length) - at
        if room <= 0:
          continue
        end = min(ins['out'], ins['in'] + to_source(ins['clip'], room))
        if end > ins['in']:
          item = place(media_pool, ins['clip'], tracks[ins['angle']], base + cursor + at, ins['in'], end, 1)
          item.SetClipColor(angle_color(brand, ins['angle'])[1])
          timeline.AddMarker(cursor + at, colors.get('cue', 'Blue'), f'{beat["id"]} INSERT {ins["angle"]}', '', 1, 'dgvt')
    audio = beat['clips'].get(beat['audio_angle'])
    if audio:
      lay_segments(audio, 1, base + cursor, length, 2)
    note = beat['cue'] or ''
    timeline.AddMarker(cursor, colors.get(beat['kind'], 'Blue'), f'{beat["id"]} {beat["title"]}', note, 1, 'dgvt')
    if beat.get('missing'):
      # a second marker on the next frame, so it doesn't replace the section marker
      timeline.AddMarker(cursor + 1, 'Red', f'{beat["id"]} MISSING {" ".join(beat["missing"])}',
                         'No real take yet for: ' + ', '.join(beat['missing']), 1, 'dgvt')
    if not vertical:
      for t in beat.get('uncovered', []):
        # RULES 12: a jump cut with no B-roll or transition over it. At least 2 frames in, so
        # it never replaces the section or MISSING marker
        timeline.AddMarker(cursor + max(2, to_frames(t, fps)), colors.get('jump', 'Cocoa'), f'{beat["id"]} UNCOVERED JUMP CUT',
                           'RULES 12: cover this cut with B-roll or a transition, 0.5 s past each side', 1, 'dgvt')
    for cue in beat.get('cues', []):
      frame = cursor + to_frames(cue['offset'], fps)
      if frame < cursor + length:
        label = 'PLAY' if cue['type'] == 'play' else 'CUE'
        timeline.AddMarker(frame, colors['demo' if cue['type'] == 'play' else 'cue'],
                           f'{beat["id"]} {label}', cue['text'], 1, 'dgvt')
    if not vertical:
      place_graphics(media_pool, beat, base, cursor, fps, len(tracks) + 1, plan.setdefault('gfx_ends', []),
                     plan.setdefault('logo_spans', []))
      for sound in beat.get('sounds', []):
        if sound.get('clip') is not None:
          place(media_pool, sound['clip'], 3, base + cursor + to_frames(sound['offset'], fps), 0,
                clip_frames(sound['clip']), 2)
    cursor += length
    if beat['id'] == opener_after:
      bumper(plan['opener'], 'Opener (title card)')
  plan['span'][1] = cursor
  bumper(plan['closer'], 'Closer')
  if plan.get('music_into_closer'):
    # the bed fades out over the first moment of the outro, under the outro's own music
    plan['span'][1] = min(cursor, plan['span'][1] + to_frames(plan['music_into_closer'], fps))
  return cursor


def bug_spans(length, logo_spans, min_frames=2):
  """The stretches of a `length`-frame timeline the logo bug covers: all of it, except where a
  logo is already on screen. Gaps shorter than min_frames are dropped."""
  spans, at = [], 0
  for start, end in sorted((max(0, s), min(length, e)) for s, e in logo_spans):
    if start - at >= min_frames:
      spans.append((at, start))
    at = max(at, end)
  if length - at >= min_frames:
    spans.append((at, length))
  return spans


def lay_bug(timeline, media_pool, clip, track, length, logo_spans, fps=24):
  """The logo bug on its own top track for the whole 16:9 cut (Mac's note, Sam 2026-12-17), a
  still held over every stretch with no logo of its own on screen. A stretch under 1.5 s (between
  two code cards, say) is left empty, so the bug never flashes on for a moment."""
  base = timeline.GetStartFrame()
  spans = bug_spans(length, logo_spans, min_frames=round(1.5 * float(fps)))
  for start, end in spans:
    # a still lands at Resolve's standard still length whatever endFrame asks for (21.2), so it is
    # set to its stretch afterward, before the next one goes on the track
    item = place(media_pool, clip, track, base + start, 0, 1, 1)
    if not item.SetEnd(base + end):
      raise SystemExit(f'Could not stretch the logo bug to frame {end}')
  return spans


def build_timelines(resolve, project, brand, data, plan, version, replace, full_vertical=False, bump=False):
  media_pool = project.GetMediaPool()
  video = data['video']
  fps = fps_fraction(brand['formats']['landscape']['fps'])
  letters = list(data['angles'])
  tracks = {letter: index for index, letter in enumerate(letters, start=1)}
  made = []

  land = brand['formats']['landscape']
  name = f'{video["id"]} {video["slug"]} {land["label"]} {version}'
  # the editor's review markers (dgvt notes) survive a rebuild: read them off the old timeline
  kept = []
  if bump:
    # a new _vNN timeline next to the old ones; markers come from the newest
    name, latest = next_versioned(project, name)
    old = _find_timeline(project, latest) if latest else None
    replace = False
  else:
    old = _find_timeline(project, name) if replace else None
  if old:
    from . import notes
    for frame, m in sorted((old.GetMarkers() or {}).items()):
      if not notes.is_ours(frame, m, old):
        kept.append((frame, m))
  timeline = landscape = new_timeline(project, media_pool, name, land, replace)
  gfx_tracks = max(1, plan.get('graphics_tracks', 1))
  bug = plan.get('logo_bug')
  ensure_tracks(timeline, 'video', len(letters) + gfx_tracks + (1 if bug else 0),
                [data['angles'][l]['name'] for l in letters] + ['GFX titles']
                + [f'GFX {n}' for n in range(2, gfx_tracks + 1)] + (['Logo bug'] if bug else []))
  ensure_tracks(timeline, 'audio', 3, ['Dialog', 'Music', 'Voices'])
  plan['logo_spans'], plan['gfx_ends'] = [], []
  length = lay_out(timeline, media_pool, brand, plan, fps, tracks, vertical=False)
  if bug:
    spans = lay_bug(timeline, media_pool, bug, len(letters) + gfx_tracks + 1, length, plan['logo_spans'], fps)
    print(f'  logo bug: {len(spans)} stretch(es) on the Logo bug track, '
          f'{len(plan["logo_spans"])} gap(s) where a logo is already on screen')
  for frame, m in kept:
    note = (m.get('note') or '') + ' [kept from the last build; the cut may have moved under it]'
    timeline.AddMarker(min(frame, max(length - 1, 0)), m.get('color') or 'Blue', m.get('name') or 'Note',
                       note.strip(), m.get('duration') or 1, m.get('customData') or '')
  if kept:
    print(f'  kept {len(kept)} review marker(s) from "{old.GetName()}"')
  made.append((name, length))
  plan['landscape'] = timeline

  if full_vertical:
    # the whole video at 9:16, for checking the crop. The vertical deliverables are shorts.
    vert = brand['formats']['vertical']
    name = f'{video["id"]} {video["slug"]} {vert["label"]} {version}'
    if bump:
      name = next_versioned(project, name)[0]
    timeline = new_timeline(project, media_pool, name, vert, replace)
    ensure_tracks(timeline, 'video', 2, ['Picture', 'GFX captions'])
    ensure_tracks(timeline, 'audio', 1, ['Dialog'])
    vertical_plan = dict(plan, opener=None, closer=None)
    length = lay_out(timeline, media_pool, brand, vertical_plan, fps, tracks, vertical=True)
    made.append((name, length))

  project.SetCurrentTimeline(landscape)
  resolve.GetProjectManager().SaveProject()
  return made, fps


def vertical_angle(data, beat, letters):
  if data['angles'][beat['primary']].get('vertical') == 'fill':
    return beat['primary']
  for letter in letters:
    if data['angles'][letter].get('vertical') == 'fill':
      return letter
  return None
