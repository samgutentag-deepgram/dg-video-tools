"""Notes: the editor's markers on a cut, read back so each one can be fixed.

Review a cut in Resolve, and wherever something is off, park the playhead and press M, then type
what's wrong in the marker's name or note ("lower third too early", "wrong card", "clipped word").
`dgvt notes SHOTLIST` lists every marker you added, with its timecode, the section it falls in,
and what sits under it on each video track, so the fix can be made in the script, the shot list,
the takes or the graphics. `--done FRAME` removes a marker once its fix is in.

dgvt's own markers (sections, cues, jump cuts, MISSING) carry custom data "dgvt" and are left out.
Older timelines built before that tag are filtered by their names.
"""
import re

DGVT_NAME = re.compile(r'^(P\d+\w* |B\d+\w* )|JUMP CUT|^OPENS WITHOUT|^(PLAY|CUE|Opener|Closer)$')


def _timecode(frame, fps, start_tc_frames):
  total = int(frame + start_tc_frames)
  rate = round(fps)
  f = total % rate
  s = total // rate
  return f'{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}:{f:02d}'


def is_ours(frame, marker, timeline):
  if timeline.GetMarkerCustomData(frame) == 'dgvt':
    return True
  return bool(DGVT_NAME.search(marker.get('name', '')))


def sections(markers):
  """[(frame, 'P03 Voice Agent')] from dgvt's section markers, in order."""
  out = []
  for frame, m in sorted(markers.items()):
    name = m.get('name', '')
    if re.match(r'^P\d+ ', name) and not re.search(r'MISSING|JUMP CUT|PLAY$|CUE$', name):
      out.append((frame, name))
  return out


def under(timeline, frame):
  """What each video track shows at `frame` (frames from the timeline start)."""
  start = timeline.GetStartFrame()
  found = []
  for track in range(1, timeline.GetTrackCount('video') + 1):
    if not timeline.GetIsTrackEnabled('video', track):
      continue
    for item in timeline.GetItemListInTrack('video', track) or []:
      if item.GetStart() - start <= frame < item.GetEnd() - start:
        found.append((timeline.GetTrackName('video', track), item.GetName()))
  return found


def read(timeline):
  """The editor's markers: [{frame, timecode, section, name, note, color, under}]."""
  fps = float(timeline.GetSetting('timelineFrameRate'))
  start = timeline.GetStartFrame()
  markers = timeline.GetMarkers() or {}
  secs = sections(markers)
  out = []
  for frame, m in sorted(markers.items()):
    if is_ours(frame, m, timeline):
      continue
    section = next((name for f, name in reversed(secs) if f <= frame), '')
    out.append({'frame': int(frame), 'timecode': _timecode(frame, fps, start), 'section': section,
                'name': m.get('name', ''), 'note': m.get('note', ''), 'color': m.get('color', ''),
                'under': under(timeline, frame)})
  return out


def done(timeline, frames):
  """Remove the editor's markers at these frames. Returns how many went."""
  gone = 0
  for frame in frames:
    m = (timeline.GetMarkers() or {}).get(frame)
    if m and not is_ours(frame, m, timeline) and timeline.DeleteMarkerAtFrame(frame):
      gone += 1
  return gone
