"""Build the Resolve project from a manifest: bins, a 16x9 timeline and a 9x16 timeline.

Runs against a live Resolve Studio through the scripting API, so Resolve must be open
with Preferences > System > General > External scripting using set to Local.
"""
import os
import sys
from fractions import Fraction

from .config import angle_color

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
  return Fraction(30000, 1001) if text == '29.97' else Fraction(text)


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


def delete_project(resolve, name):
  """Remove a generated project so it can be rebuilt. Only ever called on svt's own projects."""
  if not name.startswith('svt '):
    raise SystemExit(f'Refusing to delete "{name}": --fresh only deletes projects named "svt ..."')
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
  return int(clip.GetClipProperty('Frames') or 0)


# ---------------------------------------------------------------- timelines

def _find_timeline(project, name):
  for index in range(1, project.GetTimelineCount() + 1):
    timeline = project.GetTimelineByIndex(index)
    if timeline.GetName() == name:
      return timeline
  return None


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
    framing = segment[3] if len(segment) > 3 else (0.5, 1.0)
    src_out = min(src_out, src_in + (length - pos))
    if src_out <= src_in:
      break
    item = place(media_pool, clip, track, start + pos, src_in, src_out, media_type)
    items.append((item, framing))
    pos += item.GetDuration()
  return pos, items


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
    timeline.AddMarker(cursor, colors['bumper'], label, '', 1)
    cursor += placed

  bumper(plan['opener'], 'Opener')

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
      for item, (focus_x, zoom) in items:
        item.SetClipColor(angle_color(brand, letter)[1])
        if not vertical and letter != beat['primary']:
          item.SetClipEnabled(False)
        if vertical:
          frame_vertical(item, item.GetMediaPoolItem(), brand['formats']['vertical'], focus_x, zoom)
    audio = beat['clips'].get(beat['audio_angle'])
    if audio:
      lay_segments(audio, 1, base + cursor, length, 2)
    note = beat['cue'] or ''
    timeline.AddMarker(cursor, colors.get(beat['kind'], 'Blue'), f'{beat["id"]} {beat["title"]}', note, 1)
    if beat.get('missing'):
      # a second marker on the next frame, so it doesn't replace the section marker
      timeline.AddMarker(cursor + 1, 'Red', f'{beat["id"]} MISSING {" ".join(beat["missing"])}',
                         'No real take yet for: ' + ', '.join(beat['missing']), 1)
    for cue in beat.get('cues', []):
      frame = cursor + to_frames(cue['offset'], fps)
      if frame < cursor + length:
        label = 'PLAY' if cue['type'] == 'play' else 'CUE'
        timeline.AddMarker(frame, colors['demo' if cue['type'] == 'play' else 'cue'],
                           f'{beat["id"]} {label}', cue['text'], 1)
    cursor += length
  bumper(plan['closer'], 'Closer')
  return cursor


def build_timelines(resolve, project, brand, data, plan, version, replace, full_vertical=False):
  media_pool = project.GetMediaPool()
  video = data['video']
  fps = fps_fraction(brand['formats']['landscape']['fps'])
  letters = list(data['angles'])
  tracks = {letter: index for index, letter in enumerate(letters, start=1)}
  made = []

  land = brand['formats']['landscape']
  name = f'{video["id"]} {video["slug"]} {land["label"]} {version}'
  timeline = landscape = new_timeline(project, media_pool, name, land, replace)
  ensure_tracks(timeline, 'video', len(letters) + 1,
                [f'{l} {data["angles"][l]["name"]}' for l in letters] + ['GFX titles'])
  ensure_tracks(timeline, 'audio', 2, ['Dialog', 'Music'])
  length = lay_out(timeline, media_pool, brand, plan, fps, tracks, vertical=False)
  made.append((name, length))

  if full_vertical:
    # the whole video at 9:16, for checking the crop. The vertical deliverables are shorts.
    vert = brand['formats']['vertical']
    name = f'{video["id"]} {video["slug"]} {vert["label"]} {version}'
    timeline = new_timeline(project, media_pool, name, vert, replace)
    ensure_tracks(timeline, 'video', 2, ['Picture', 'GFX captions'])
    ensure_tracks(timeline, 'audio', 1, ['Dialog'])
    vertical_plan = dict(plan, opener=None, closer=None)
    length = lay_out(timeline, media_pool, brand, vertical_plan, fps, tracks, vertical=True)
    made.append((name, length))

  project.SetCurrentTimeline(landscape)
  resolve.GetProjectManager().SaveProject()
  return made, fps


def frame_vertical(item, clip, fmt, focus_x=0.5, zoom=1.0):
  """Slide a scaleToCrop clip sideways so `focus_x` (0 left .. 1 right of the source)
  sits in the middle of the 9:16 frame, then zoom in if asked."""
  if focus_x == 0.5 and zoom == 1.0:
    return
  try:
    width, height = (int(v) for v in clip.GetClipProperty('Resolution').split('x'))
  except (ValueError, AttributeError):
    return
  scale = max(fmt['width'] / width, fmt['height'] / height) * zoom
  scaled = width * scale
  room = max(0.0, (scaled - fmt['width']) / 2)
  shift = max(-room, min(room, (0.5 - focus_x) * scaled))
  # Pan is not in timeline pixels. Measured in 21.1 on a 1080x1920 scaleToCrop timeline,
  # with 1080p and with 4K sources: 1 unit of Pan moves the picture 3.16 px, which is
  # scaled width / timeline width. So convert the pixel shift into those units.
  pan = shift * fmt['width'] / scaled
  if zoom != 1.0:
    item.SetProperty('ZoomX', zoom)
    item.SetProperty('ZoomY', zoom)
  item.SetProperty('Pan', pan)


def vertical_angle(data, beat, letters):
  if data['angles'][beat['primary']].get('vertical') == 'fill':
    return beat['primary']
  for letter in letters:
    if data['angles'][letter].get('vertical') == 'fill':
      return letter
  return None
