"""dgvt capture on a .tape: a terminal demo replayed by charmbracelet VHS, wrapped to ProRes.

The tape is a VHS script (https://github.com/charmbracelet/vhs): typed commands, holds and waits.
VHS renders it headless to the mp4 named on its `Output` line, then ffmpeg wraps that mp4 into the
same ProRes the browser captures and the camera takes use, at source/screen/<tape name>.mov.

VHS runs from a scratch folder, so a relative `Output build/x.mp4` never lands in the project, and
under a clean environment: the Deepgram CLI prints agent-mode JSON when it sees AI_AGENT or
CLAUDECODE, so those (and everything else from this shell) stay out. DEEPGRAM_API_KEY passes
through when it is set; it is never printed.

Notes from the prototype (vhs 2.0.1): a bare `Wait` matches `>`, so a tape with a `$` prompt needs
`Wait /\\$$/`; `Output dir/` (PNG frames) writes nothing, so use mp4; `Set Framerate 24` is ignored
(25 fps comes out), which is why ffmpeg resamples to the capture rate here.
"""
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import tempfile
from fractions import Fraction

# the rate every capture lands at (the camera's 23.976), unless --fps says otherwise
DEFAULT_FPS = Fraction(24000, 1001)
# environment VHS sees: only what a terminal needs, nothing that marks this as an agent session
CLEAN_ENV = ('HOME', 'USER', 'PATH')
PASS_THROUGH = ('DEEPGRAM_API_KEY',)
TAIL_LINES = 15


class TapeError(ValueError):
  pass


def is_tape(path):
  return pathlib.Path(path).suffix.lower() == '.tape'


def output_line(text):
  """The mp4 a tape writes, from its `Output` lines. VHS allows several (gif, mp4, webm, a frames
  folder); dgvt wraps the mp4, so a tape without one is an error."""
  outputs = []
  for line in text.splitlines():
    stripped = line.strip()
    if not stripped.startswith('Output'):
      continue
    parts = shlex.split(stripped, comments=True)
    if len(parts) >= 2 and parts[0] == 'Output':
      outputs.append(parts[1])
  mp4 = [o for o in outputs if o.lower().endswith('.mp4')]
  if not mp4:
    found = ', '.join(outputs) if outputs else 'no Output line'
    raise TapeError(f'the tape needs an `Output <name>.mp4` line for dgvt to wrap (found: {found})')
  return mp4[0]


def clean_env(environ=None):
  environ = os.environ if environ is None else environ
  env = {k: environ[k] for k in CLEAN_ENV if environ.get(k)}
  env['LANG'] = 'en_US.UTF-8'
  env['TERM'] = 'xterm-256color'
  for key in PASS_THROUGH:
    if environ.get(key):
      env[key] = environ[key]
  return env


def vhs_command(tape):
  return ['vhs', str(pathlib.Path(tape).resolve())]


def wrap_command(mp4, out, fps=DEFAULT_FPS, size=(3840, 2160)):
  """ffmpeg: the VHS mp4 to ProRes 422 Standard, 10-bit 4:2:2, at `size` and `fps`, no audio.
  `-n` so an existing capture is never overwritten."""
  width, height = size
  rate = f'{fps.numerator}/{fps.denominator}'
  return ['ffmpeg', '-v', 'error', '-n', '-i', str(mp4),
          '-vf', f'scale={width}:{height}:flags=lanczos,fps={rate}',
          '-c:v', 'prores_ks', '-profile:v', '2', '-pix_fmt', 'yuv422p10le', '-vendor', 'apl0', '-an',
          str(out)]


def _tail(text, lines=TAIL_LINES):
  rows = [r for r in (text or '').splitlines() if r.strip()]
  return '\n'.join('  ' + r for r in rows[-lines:])


def _seconds(path, run):
  probe = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
              capture_output=True, text=True)
  try:
    return float(probe.stdout.strip())
  except (ValueError, AttributeError):
    return 0.0


def render(tape, out, fps=DEFAULT_FPS, size=(3840, 2160), log=print, run=subprocess.run,
           which=shutil.which, environ=None, scratch=None):
  """Replay `tape` with VHS and wrap its mp4 to `out`. Returns the clip's length in seconds."""
  tape = pathlib.Path(tape)
  out = pathlib.Path(out)
  if out.exists():
    raise SystemExit(f'{out} already exists; dgvt never overwrites a capture. Move it aside or pass another -o.')
  for tool, fix in (('vhs', 'brew install vhs'), ('ffmpeg', 'brew install ffmpeg')):
    if not which(tool):
      raise SystemExit(f'{tool} is not installed. Install it with `{fix}`, then run this again.')
  try:
    mp4_name = output_line(tape.read_text())
  except OSError as error:
    raise SystemExit(f'capture tape: {error}')
  except TapeError as error:
    raise SystemExit(f'capture tape {tape.name}: {error}')

  own_scratch = scratch is None
  work = pathlib.Path(scratch or tempfile.mkdtemp(prefix='dgvt-tape-'))
  try:
    env = clean_env(environ)
    log(f'  vhs {tape.name} (in {work}, clean env{", key passed through" if "DEEPGRAM_API_KEY" in env else ""})')
    done = run(vhs_command(tape), cwd=str(work), env=env, capture_output=True, text=True)
    if done.returncode != 0:
      tail = _tail((done.stdout or '') + '\n' + (done.stderr or ''))
      raise SystemExit(f'vhs failed on {tape.name} (exit {done.returncode}). Its last lines:\n{tail}')
    mp4 = work / mp4_name
    if not mp4.exists():
      raise SystemExit(f'vhs finished but wrote no {mp4_name} (looked in {work}).')
    out.parent.mkdir(parents=True, exist_ok=True)
    partial = out.with_name(out.stem + '.partial' + out.suffix)
    partial.unlink(missing_ok=True)
    wrapped = run(wrap_command(mp4, partial, fps, size), capture_output=True, text=True)
    if wrapped.returncode != 0:
      partial.unlink(missing_ok=True)
      raise SystemExit(f'ffmpeg could not wrap {mp4.name} to ProRes:\n{_tail(wrapped.stderr)}')
    if out.exists():
      partial.unlink(missing_ok=True)
      raise SystemExit(f'{out} appeared while vhs ran; dgvt never overwrites a capture.')
    partial.rename(out)
    return _seconds(out, run)
  finally:
    if own_scratch:
      shutil.rmtree(work, ignore_errors=True)
