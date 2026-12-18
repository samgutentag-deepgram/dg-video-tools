"""Assemble: placeholders plus whatever real takes exist, into new 16x9 and 9x16 timelines.

Real takes come from two places, and both can be used at once:
  takes.toml   explicit: this clip, this section, this angle, from in to out (dgvt ingest drafts it)
  --takes DIR  by name: 01_B03_S.mov is section B03, angle S, trimmed to its own speech

Rules, per section:
  picture  the primary angle's real take; else any real take; else the primary placeholder
  audio    the primary's take if that angle carries audio; else the audio angle's real take
           (the face cam reading the narration over a screen pass); else the scratch read
  length   the audio take's length when there is one, so the narration is never cut
  inserts  [[insert]] blocks: a screen clip that plays over the picture from the spoken words in
           `at`, for its own length, then cuts back. The section keeps its face picture.
"""
import pathlib
import re
import tomllib

from . import paths, shotlist
from .media import VIDEO_EXTS, probe, speech_bounds


def placeholder_plan(rb, project, data, manifest):
  media_pool = project.GetMediaPool()
  root = media_pool.GetRootFolder()
  holder = rb.folder(media_pool, root, 'Placeholders')
  clips = {}
  for letter in data['angles']:
    paths = [b['clips'][letter] for b in manifest['beats'] if letter in b['clips']]
    if paths:
      bin_ = rb.folder(media_pool, holder, data['angles'][letter]['name'])
      clips.update(rb.import_into(media_pool, bin_, paths))
  opener = closer = None
  bumpers = [p for p in (data['bumpers']['opener'], data['bumpers']['closer']) if p]
  if bumpers:
    imported = rb.import_into(media_pool, rb.folder(media_pool, root, 'Bumpers'), bumpers)
    if data['bumpers']['opener']:
      opener = (imported[data['bumpers']['opener']], rb.clip_frames(imported[data['bumpers']['opener']]))
    if data['bumpers']['closer']:
      closer = (imported[data['bumpers']['closer']], rb.clip_frames(imported[data['bumpers']['closer']]))
  beats = []
  for entry in manifest['beats']:
    beat_clips = {l: [(clips[p], 0, rb.clip_frames(clips[p]))] for l, p in entry['clips'].items()}
    beats.append(dict(entry, frames=rb.clip_frames(clips[entry['clips'][entry['primary']]]),
                      clips=beat_clips, missing=[],
                      vertical_angle=rb.vertical_angle(data, entry, list(entry['clips']))))
  return {'opener': opener, 'closer': closer, 'beats': beats,
          'opener_after': data['bumpers'].get('opener_after') or None}


def opening_issue(data, beats):
  """RULES 1d: a video opens on the talking head, in Sam's own voice. Returns what is wrong
  with the first section of `beats`, or None. Placeholder sections are judged too: a
  template that opens on the scratch read is fine to look at, but not to publish."""
  if not beats:
    return None
  beat = beats[0]
  angle = data['angles'].get(beat['primary'], {})
  on_camera = angle.get('role') == 'face' or beat['primary'] == 'composite'
  if not on_camera:
    return f'{beat["id"]} opens on {beat["primary"]}, not on camera. Open on a face section.'
  if 'recorded' in beat and beat['audio_angle'] not in beat['recorded']:
    return f'{beat["id"]} has no real take yet, so the video opens on the AI scratch read.'
  if 'recorded' not in beat:
    return f'{beat["id"]} is a placeholder: the scratch read opens this template until your take replaces it.'
  return None


def load_takes_file(path, data):
  """takes.toml -> {(beat, angle): [segment, ...]}. Several [[take]] blocks for the same
  section and angle are played in order: jump cuts that leave the flubs out."""
  with open(path, 'rb') as f:
    raw = tomllib.load(f)
  project = paths.of(data)
  clips = {name: {**clip, 'file': str(project.resolve(clip['file']))} if 'file' in clip else clip
           for name, clip in raw.get('clips', {}).items()}
  words = _clip_words(project.ingest)
  ordered = []
  beat_ids = {b['id'] for b in data['beat']}
  for take in raw.get('take', []):
    clip = clips.get(take['clip'])
    if not clip:
      raise SystemExit(f'takes.toml: take for {take["beat"]} names clip {take["clip"]}, which is not in [clips]')
    angle = take.get('angle') or clip.get('angle')
    if not angle or angle == '?':
      raise SystemExit(f'takes.toml: clip {take["clip"]} has no angle. Set angle in [clips] or on the take.')
    if angle not in data['angles']:
      raise SystemExit(f'takes.toml: angle {angle} is not in the shot list angles')
    if take['beat'] not in beat_ids:
      raise SystemExit(f'takes.toml: {take["beat"]} is not a section in the shot list')
    start, end = _bounds(take, clip, words)
    ordered.append({
      'beat': take['beat'], 'angle': angle,
      'file': clip['file'], 'in': start, 'out': end,
      # framing for vertical: where the subject is, how tight, and for a recording inset
      # on a desktop, the box that holds the picture. A clip-level value is the default.
      'framing': {
        'focus_x': float(take.get('focus_x', clip.get('focus_x', 0.5))),
        'zoom': float(take.get('zoom', clip.get('zoom', 1.0))),
        'content': tuple(take.get('content', clip.get('content', (0.0, 0.0, 1.0, 1.0)))),
        # a face shot too close for vertical: shrink the picture in a full-frame short so
        # the chin clears the captions, with a blurred copy filling the frame behind
        'shrink': float(take.get('shrink', clip.get('shrink', 1.0))),
        # where the camera sits inside a composite recording, for a face band in shorts
        'face_box': tuple(clip['face_box']) if clip.get('face_box') else None,
        # left out when not given, so a short's face band can aim at the head instead of the middle
        **({'focus_y': float(take.get('focus_y', clip.get('focus_y')))} if 'focus_y' in take or 'focus_y' in clip else {}),
      },
      'note': take.get('note', '')})
  for n, seconds in clamp_overlaps(ordered):
    entry = ordered[n]
    print(f'  {entry["beat"]}: take started {seconds:.2f}s inside the take before it, so it now starts where that one ends')
  takes = {}
  for entry in ordered:
    takes.setdefault((entry.pop('beat'), entry.pop('angle')), []).append(entry)
  for insert in raw.get('insert', []):
    clip = clips.get(insert.get('clip'))
    if not clip:
      raise SystemExit(f'takes.toml: insert for {insert.get("beat")} names clip {insert.get("clip")}, which is not in [clips]')
    angle = insert.get('angle') or clip.get('angle')
    if angle not in data['angles']:
      raise SystemExit(f'takes.toml: insert clip {insert["clip"]} has angle {angle}, which is not in the shot list angles')
    if insert.get('beat') not in beat_ids:
      raise SystemExit(f'takes.toml: insert names {insert.get("beat")}, which is not a section in the shot list')
    if not insert.get('at'):
      raise SystemExit(f'takes.toml: insert for {insert["beat"]} needs `at`, the spoken words it starts on')
    takes.setdefault((insert['beat'], INSERT + angle), []).append({
      'file': clip['file'], 'in': float(insert['in']), 'out': float(insert['out']),
      'at': insert['at'], 'lead': float(insert.get('lead', 0.0)),
      'framing': {'focus_x': 0.5, 'zoom': 1.0, 'content': (0.0, 0.0, 1.0, 1.0), 'shrink': 1.0, 'face_box': None},
      'note': insert.get('note', '')})
  return takes


INSERT = 'insert:'


def insert_offset(segments, words, phrase, lead=0.0):
  """Seconds into a section where `phrase` starts, in a real take laid back to back.

  segments: [(in, out, holds_words)] seconds of the narration take, in timeline order; a piece
  from another file (a freeze) has holds_words False. words: the take's transcript words.
  None when the phrase is not heard inside any segment."""
  from .shorts import _tokens
  want = _tokens(phrase)
  heard, offset = [], 0.0
  for src_in, src_out, has_words in segments:
    if has_words:
      for word in words:
        if src_in <= word['start'] < src_out:
          heard += [(t, offset + word['start'] - src_in) for t in _tokens(word['w'])]
    offset += src_out - src_in
  tokens = [t for t, _ in heard]
  for k in range(len(tokens) - len(want) + 1):
    if tokens[k:k + len(want)] == want:
      return max(0.0, heard[k][1] - lead)
  return None


def clamp_overlaps(entries, key=lambda e: (e['file'], e.get('angle'))):
  """Back-to-back takes cut from one long recording can overlap in source time, so the end of
  take A plays again at the start of take B. Where B starts inside the previous take of the same
  clip and angle, B starts where A ends. A B that would be left under 0.1 s, or that starts before
  A does (a deliberate reuse), is left alone. Edits entries in place; returns (index, seconds cut)."""
  last, fixed = {}, []
  for n, entry in enumerate(entries):
    k = key(entry)
    prev = last.get(k)
    if prev is not None and prev['in'] <= entry['in'] < prev['out'] and entry['out'] - prev['out'] >= 0.1:
      fixed.append((n, round(prev['out'] - entry['in'], 3)))
      entry['in'] = prev['out']
    last[k] = entry
  return fixed


def _clip_words(folder):
  import json
  path = pathlib.Path(folder) / 'clips.json'
  return {c['path']: c['words'] for c in json.loads(path.read_text())} if path.is_file() else {}


def _bounds(take, clip, words):
  """in/out in seconds, or `from`/`to` phrases as spoken (optionally `after` seconds),
  resolved against the clip's transcript with 0.25 s of air before and 0.35 s after."""
  from .shorts import _find
  if 'from' not in take and 'to' not in take:
    return float(take['in']), float(take['out'])
  heard = words.get(clip['file'])
  if not heard:
    raise SystemExit(f'takes.toml: {take["beat"]} uses phrases, but {take["clip"]} has no transcript')
  after = float(take.get('after', 0.0))
  first = _find(heard, take['from'], after=after) if 'from' in take else None
  if 'from' in take and first is None:
    raise SystemExit(f'takes.toml: {take["beat"]}: "{take["from"]}" not found in {take["clip"]} after {after}s')
  start = first['start'] - 0.25 if first else float(take['in'])
  last = _find(heard, take['to'], after=start, last=True) if 'to' in take else None
  if 'to' in take and last is None:
    raise SystemExit(f'takes.toml: {take["beat"]}: "{take["to"]}" not found in {take["clip"]} after "{take.get("from")}"')
  end = last['end'] + 0.35 if last else float(take['out'])
  return max(0.0, start), end


def jump_cuts(segs, holds_dir=None):
  """Seconds into a section where its picture jumps: a seam between two takes of one angle
  that don't continue each other. A freeze from tighten (in holds_dir) continues the frame
  it was taken from, so a seam next to one is not a jump."""
  holds = str(holds_dir) if holds_dir else None
  out, at = [], 0.0
  for prev, seg in zip(segs, segs[1:]):
    at += prev['out'] - prev['in']
    frozen = holds and (prev['file'].startswith(holds) or seg['file'].startswith(holds))
    continues = prev['file'] == seg['file'] and abs(seg['in'] - prev['out']) < 0.02
    if not frozen and not continues:
      out.append(round(at, 3))
  return out


def uncovered(cuts, covers, margin=0.5):
  """The cuts no cover hides, RULES 12: a cover starts `margin` s before the cut and ends
  `margin` s after it. covers: [(start, end)] seconds into the section."""
  return [t for t in cuts if not any(a <= t - margin and t + margin <= b for a, b in covers)]


def find_named_takes(data, folder):
  """Files named <stem>[anything].ext, newest wins. Trimmed later, each on its own audio."""
  wanted = {shotlist.stem(data, b, l): (b['id'], l) for b in data['beat'] for l in data['angles']}
  found = {}
  for path in sorted(pathlib.Path(folder).expanduser().rglob('*')):
    if path.suffix.lower() not in VIDEO_EXTS or path.name.startswith('.'):
      continue
    for stem, key in wanted.items():
      if re.match(rf'{re.escape(stem)}(?![A-Za-z0-9])', path.stem, re.I):
        if key not in found or path.stat().st_mtime > pathlib.Path(found[key][0]['file']).stat().st_mtime:
          found[key] = [{'file': str(path), 'in': None, 'out': None, 'framing': {}, 'note': 'by name'}]
  return found


def _mic_tracks(data):
  """The mic track ingest found for each clip, by path."""
  import json
  path = paths.of(data).ingest / 'clips.json'
  if not path.is_file():
    return {}
  return {c['path']: c['mic_track'] for c in json.loads(path.read_text()) if c.get('mic_track') is not None}


def _transcripts(data):
  """Each ingested clip's transcript words, by path."""
  import json
  path = paths.of(data).ingest / 'clips.json'
  if not path.is_file():
    return {}
  return {c['path']: c['words'] for c in json.loads(path.read_text()) if c.get('words')}


def keep_only_mic(clip, path, mics):
  """OBS writes several audio tracks (mic, desktop, ...). Map the clip to the mic alone,
  or Resolve spreads the others over the next audio tracks and buries the music."""
  import json
  try:
    mapping = json.loads(clip.GetAudioMapping() or '{}')
  except ValueError:
    return
  tracks = mapping.get('track_mapping', {})
  if len(tracks) <= 1:
    return
  track = mics.get(path)
  if track is None:
    from .ingest import audio_tracks, loudest_track
    track, _ = loudest_track(pathlib.Path(path), audio_tracks(pathlib.Path(path)))
  chosen = tracks.get(str(track + 1))
  if not chosen:
    return
  mapping['track_mapping'] = {'1': chosen}
  if not clip.SetAudioMapping(json.dumps(mapping)):
    print(f'  warning: could not map {pathlib.Path(path).name} to its mic track')


def apply_takes(rb, project, data, plan, takes, fps, trim=True, handle=0.25):
  media_pool = project.GetMediaPool()
  takes_bin = rb.folder(media_pool, media_pool.GetRootFolder(), 'Takes')
  inserts = {k: v for k, v in takes.items() if k[1].startswith(INSERT)}
  takes = {k: v for k, v in takes.items() if k not in inserts}
  real = rb.import_into(media_pool, takes_bin, sorted({seg['file'] for group in (takes, inserts)
                                                       for segs in group.values() for seg in segs}))
  mics = _mic_tracks(data)
  words = _transcripts(data)
  insert_files = {seg['file'] for segs in inserts.values() for seg in segs}
  for path, clip in real.items():
    clip.SetClipColor('Green')
    if path not in insert_files:
      keep_only_mic(clip, path, mics)
  audio_angles = [l for l, a in data['angles'].items() if a.get('audio')]
  report = []
  for beat in plan['beats']:
    mine = {angle: segs for (beat_id, angle), segs in takes.items() if beat_id == beat['id']}
    placeholder_frames = beat['frames']
    placeholders = {l: segs[0] for l, segs in beat['clips'].items()}
    for angle, segs in mine.items():
      placed = []
      for seg in segs:
        info = probe(seg['file'])
        if seg['in'] is None:
          start, end = speech_bounds(seg['file'], handle) if trim and info['audio'] else (0.0, info['duration'])
          seg['in'], seg['out'] = start, end
        clip = real[seg['file']]
        own = rb.clip_fps(clip)
        placed.append((clip, rb.to_frames(seg['in'], own), min(rb.to_frames(seg['out'], own), rb.clip_frames(clip)),
                       seg['framing']))
      beat['clips'][angle] = placed
    recorded = list(mine)
    beat['recorded'] = recorded
    if not recorded:
      beat['missing'] = [beat['primary']]
      report.append((beat['id'], beat['title'], 'placeholder only', ''))
      continue
    planned_primary = beat['primary']
    if beat['primary'] not in recorded:
      # prefer a picture-only pass (a screen take) over the narration angle as the stand-in
      silent = [l for l in recorded if l not in audio_angles]
      beat['primary'] = (silent or recorded)[0]
    if beat['primary'] in audio_angles and beat['primary'] in recorded:
      beat['audio_angle'] = beat['primary']
    else:
      voiced = [l for l in audio_angles if l in recorded]
      if voiced:
        beat['audio_angle'] = voiced[0]
    def frames_of(letter):
      return sum(rb.to_timeline(seg[0], seg[2] - seg[1]) for seg in beat['clips'][letter])
    if beat['audio_angle'] in recorded:
      beat['frames'], beat['length_from'] = frames_of(beat['audio_angle']), 'audio'
    elif beat['audio_angle'] in beat['clips']:
      # no real narration yet: keep the scratch read's length, real picture underneath
      beat['frames'], beat['length_from'] = placeholder_frames, 'audio'
    else:
      beat['frames'], beat['length_from'] = frames_of(beat['primary']), 'primary'
    # a real take shorter than the section runs out into its own placeholder, so the
    # gap shows as a card instead of black
    for letter, held in placeholders.items():
      if letter in recorded:
        short = beat['frames'] - frames_of(letter)
        clip, start, end = held
        short = rb.to_source(clip, short) if short > 0 else short
        if short > 0 and end - start > 0:
          beat['clips'][letter] = beat['clips'][letter] + [(clip, start, min(end, start + short))]
    # cue markers move to where the real take says the words before them; with no transcript
    # they are dropped, since the scratch read's timing no longer fits
    beat['cues'] = []
    voice = mine.get(beat['audio_angle'], [])
    # the take that holds the words: a section may open on a silent freeze (a lead under its
    # chapter card), which has no transcript of its own
    said = next((s['file'] for s in voice if words.get(s['file'])), voice[0]['file'] if voice else None)
    heard = words.get(said) if said else None
    parts = next((b.get('part', []) for b in data['beat'] if b['id'] == beat['id']), [])
    if heard:
      from .graphics import time_cues
      beat['cues'] = time_cues(parts, [(s['in'], s['out'], s['file'] == said) for s in voice], heard)
    # where the picture jumps, for the RULES 12 check once the graphics are placed
    beat['jump_cuts'] = jump_cuts(mine[beat['primary']], paths.of(data).ingest / 'holds')
    beat['inserts'], spans = [], [(s['in'], s['out'], s['file'] == said) for s in voice] if voice else []
    for (beat_id, key), segs in inserts.items():
      if beat_id != beat['id']:
        continue
      angle = key[len(INSERT):]
      for seg in segs:
        at = insert_offset(spans, heard or [], seg['at'], seg['lead']) if heard else None
        if at is None:
          print(f'  {beat["id"]}: insert "{seg["at"]}" was not heard in the take, so it is left out')
          continue
        clip = real[seg['file']]
        own = rb.clip_fps(clip)
        beat['inserts'].append({'angle': angle, 'clip': clip, 'offset': at, 'framing': seg['framing'],
                                'in': rb.to_frames(seg['in'], own),
                                'out': min(rb.to_frames(seg['out'], own), rb.clip_frames(clip))})
        # a jump cut under a screen insert is already covered by it
        end = at + seg['out'] - seg['in']
        beat['jump_cuts'] = [t for t in beat['jump_cuts'] if not at - 0.5 <= t <= end + 0.5]
      if beat['inserts'] and angle not in recorded:
        # the inserts are this angle's picture: no section-long placeholder under them
        beat['clips'].pop(angle, None)
    # two inserts on one track: the earlier one stops where the next one starts
    beat['inserts'].sort(key=lambda i: (i['angle'], i['offset']))
    for a, b in zip(beat['inserts'], beat['inserts'][1:]):
      if a['angle'] == b['angle']:
        a['until'] = b['offset']
    inserted = {i['angle'] for i in beat['inserts']}
    beat['missing'] = [planned_primary] if planned_primary not in recorded and planned_primary not in inserted else []
    if audio_angles and not any(l in recorded for l in audio_angles):
      beat['missing'].append(f'{audio_angles[0]}-voice')
    beat['vertical_angle'] = rb.vertical_angle(data, beat, [beat['primary']] + [l for l in beat['clips'] if l != beat['primary']])
    seconds = float(beat['frames'] / fps)
    detail = '; '.join(f'{a} ' + ' + '.join(f'{pathlib.Path(t["file"]).name} {t["in"]:.1f}-{t["out"]:.1f}s' for t in segs)
                       for a, segs in mine.items())
    gap = f'  MISSING {", ".join(beat["missing"])}' if beat['missing'] else ''
    report.append((beat['id'], beat['title'], f'picture {beat["primary"]}, audio {beat["audio_angle"]}, {seconds:.1f}s{gap}', detail))
  return report


def build_plan(rb, project, data, manifest, takes, fps, trim=True, handle=0.25):
  """Placeholders, then real takes over them. What assemble and shorts both start from."""
  plan = placeholder_plan(rb, project, data, manifest)
  report = apply_takes(rb, project, data, plan, takes, fps, trim=trim, handle=handle) if takes else []
  return plan, report
