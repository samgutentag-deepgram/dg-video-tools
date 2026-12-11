"""Background music: a bed under the narration, from the team's hand-picked library.

The library is music.toml in the folder `dgvt init` names, else brand/music/ from the brand pack: one [[track]] per file, with a `use` list
("default", "montage", "fast") and the Pixabay page URL as the license record. Tracks are
downloaded by hand: Pixabay's terms forbid scripted downloads.

A bed is rendered per timeline: the track looped to length, faded in and out, and
leveled `offset_db` under the measured loudness of the narration (docs/research/
2026-11-06-music.md: 15-20 dB under the voice). It gets a content-hashed name, so a
rebuild never overwrites a file Resolve already has open.
"""
import hashlib
import json
import pathlib
import re
import subprocess
import tomllib

from . import paths
from . import settings
from .media import run

def load_library(path=None):
  path = pathlib.Path(path or settings.music_library())
  if not path.is_file():
    raise SystemExit(f'No music library at {path}: run dgvt brand fetch, or set [folders] music with dgvt init')
  with open(path, 'rb') as f:
    tracks = tomllib.load(f).get('track', [])
  for track in tracks:
    track['path'] = str(path.parent / track['file'])
  return tracks


def pick(tracks, wanted='default'):
  """A track by `use` tag, file name, or title."""
  for track in tracks:
    if wanted in track.get('use', []) or wanted in (track['file'], track.get('title')):
      if not pathlib.Path(track['path']).is_file():
        raise SystemExit(f'Music file missing: {track["path"]}')
      return track
  raise SystemExit(f'No music track tagged or named "{wanted}" in the library')


def loudness(path, start=0.0, duration=None):
  """Integrated loudness in LUFS of a file, or of a stretch of it."""
  cmd = ['ffmpeg', '-hide_banner', '-nostats', '-ss', f'{start:.3f}']
  if duration:
    cmd += ['-t', f'{duration:.3f}']
  cmd += ['-i', str(path), '-map', '0:a:0', '-af', 'ebur128', '-f', 'null', '-']
  result = subprocess.run(cmd, capture_output=True, text=True)
  found = re.findall(r'I:\s+(-?[\d.]+) LUFS', result.stderr)
  return float(found[-1]) if found else None


def voice_level(stretches, fallback=-18.0):
  """Typical loudness of the narration, from (file, start, seconds) stretches: the median,
  so a quiet demo playback or a long pause doesn't drag the music down with it."""
  values = sorted(v for v in (loudness(f, s, d) for f, s, d in stretches[:8] if d > 2) if v is not None and v > -45)
  return values[len(values) // 2] if values else fallback


def render_bed(track, seconds, target_lufs, out_dir, fade_in=1.0, fade_out=2.5):
  out_dir = pathlib.Path(out_dir)
  out_dir.mkdir(parents=True, exist_ok=True)
  key = f'{track["path"]}|{seconds:.2f}|{target_lufs:.1f}|{fade_in}|{fade_out}'
  out = out_dir / f'bed-{pathlib.Path(track["file"]).stem[:40]}-{hashlib.sha1(key.encode()).hexdigest()[:8]}.wav'
  if out.is_file():
    return out
  fade_start = max(0.0, seconds - fade_out)
  run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-stream_loop', '-1', '-i', track['path'],
       '-t', f'{seconds:.3f}',
       '-af', f'loudnorm=I={target_lufs:.1f}:LRA=7:TP=-6,afade=t=in:d={fade_in},'
              f'afade=t=out:st={fade_start:.3f}:d={fade_out},aresample=48000',
       '-ac', '2', '-c:a', 'pcm_s24le', str(out)])
  return out


def record_use(project_dir, timeline, track, bed, voice_lufs, target_lufs):
  """music-used.json in the project: which track went where, with its license record."""
  project = paths.Project(project_dir)
  path = project.music_used
  used = json.loads(path.read_text()) if path.is_file() else {}
  used[timeline] = {
    'file': track['file'], 'title': track.get('title', ''), 'artist': track.get('artist', ''),
    'source': 'Pixabay', 'license': 'Pixabay Content License, no attribution required',
    'url': track.get('url', ''), 'bed': project.rel(bed),
    'voice_lufs': round(voice_lufs, 1), 'music_lufs': round(target_lufs, 1),
  }
  path.write_text(json.dumps(used, indent=2))
  return used[timeline]


def stretches_from(segments_lists, fps):
  """(file, start s, seconds) for each real audio segment, for measuring the voice."""
  out = []
  for segments in segments_lists:
    for segment in segments:
      if len(segment) > 3:
        from .resolve_build import clip_fps
        clip, src_in, src_out = segment[:3]
        own = clip_fps(clip)
        out.append((clip.GetClipProperty('File Path'), float(src_in / own), float((src_out - src_in) / own)))
  return out


def add_bed(rb, project, timeline, start, frames, fps, wanted, stretches, project_dir, brand):
  """Render a bed for `frames` and put it on the Music track (A2) at `start`."""
  if not wanted or wanted == 'none':
    return None
  track = pick(load_library(), wanted)
  voice = voice_level(stretches)
  target = voice - float(brand['audio'].get('music_offset_db', 18))
  bed = render_bed(track, float(frames / fps), target, paths.Project(project_dir).music,
                   float(brand['audio']['music_fade_in_seconds']), float(brand['audio']['music_fade_out_seconds']))
  media_pool = project.GetMediaPool()
  clip = rb.import_into(media_pool, rb.folder(media_pool, media_pool.GetRootFolder(), 'Music'), [str(bed)])[str(bed)]
  rb.ensure_tracks(timeline, 'audio', 2, [timeline.GetTrackName('audio', 1) or 'Dialog', 'Music'])
  # AppendToTimeline works on the current timeline, and an audio-only clip reports no
  # frame count, so select the timeline and use the length the bed was rendered to
  project.SetCurrentTimeline(timeline)
  rb.place(media_pool, clip, 2, timeline.GetStartFrame() + start, 0, frames - 1, 2)
  return record_use(project_dir, timeline.GetName(), track, bed, voice, target)
