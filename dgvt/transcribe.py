"""dgvt transcribe: one recording to a readable transcript, for a ramble before there is a script.

Uses ingest's transcriber (the mic track picked by loudness, Nova-3, cached), so a ramble
transcribed here is not paid for again when ingest reads the same file later.
"""
import pathlib

from . import ingest, paths
from .config import deepgram_key


def _time(seconds):
  seconds = int(seconds)
  return f'{seconds // 60}:{seconds % 60:02d}'


def sentences(words):
  """Group words into sentences on . ? or !, each with the time its first word starts."""
  out, current, start = [], [], None
  for word in words:
    if start is None:
      start = word['start']
    current.append(word['w'])
    if word['w'].endswith(('.', '?', '!')):
      out.append((start, ' '.join(current)))
      current, start = [], None
  if current:
    out.append((start, ' '.join(current)))
  return out


def markdown(name, words):
  lines = [f'# Transcript: {name}', '', 'Deepgram Nova-3, as heard, nothing corrected. Times are into the recording.', '']
  lines += [f'**{_time(start)}** {text}  ' for start, text in sentences(words)]
  return '\n'.join(lines) + '\n'


def default_output(recording):
  """source/00-transcript.md inside a project, else <recording>.transcript.md beside it."""
  root = paths.find_root(recording.parent)
  if root and paths.Project(root).new:
    return root / 'source' / '00-transcript.md'
  return recording.with_suffix('.transcript.md')


def cache_dir(recording):
  root = paths.find_root(recording.parent)
  if root and paths.Project(root).new:
    return paths.Project(root).ingest / '.cache' / 'listen'
  return recording.parent / '.dgvt-cache'


def transcribe(recording, out=None, keyterms=(), env_files=()):
  recording = pathlib.Path(recording).expanduser().resolve()
  if not recording.is_file():
    raise SystemExit(f'No recording at {recording}')
  tracks = ingest.audio_tracks(recording)
  if not tracks:
    raise SystemExit(f'{recording.name} has no audio track')
  track, _ = ingest.loudest_track(recording, tracks)
  result = ingest.transcribe(recording, track, deepgram_key(env_files), cache_dir(recording), keyterms)
  out = pathlib.Path(out) if out else default_output(recording)
  if out.exists():
    raise SystemExit(f'{out} exists. Pass -o to write somewhere else, or delete it first.')
  out.parent.mkdir(parents=True, exist_ok=True)
  out.write_text(markdown(recording.name, result['words']))
  return out, len(result['words'])
