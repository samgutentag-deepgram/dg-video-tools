import argparse
import pathlib
import tempfile
import unittest
from fractions import Fraction
from types import SimpleNamespace
from unittest import mock

from dgvt import cli, tape

TAPE = '''# a comment with Output fake.gif in it
Output build/demo.gif
Output "build/demo.mp4"   # the one dgvt wraps
Set Shell bash
Type "echo hi"
Enter
'''


class FakeRun:
  """Stands in for subprocess.run: records calls, makes the files vhs and ffmpeg would write."""

  def __init__(self, vhs_code=0, vhs_err='', ffmpeg_code=0, write_mp4=True):
    self.calls = []
    self.vhs_code, self.vhs_err, self.ffmpeg_code, self.write_mp4 = vhs_code, vhs_err, ffmpeg_code, write_mp4

  def __call__(self, cmd, **kw):
    self.calls.append((cmd, kw))
    if cmd[0] == 'vhs':
      if self.write_mp4 and self.vhs_code == 0:
        mp4 = pathlib.Path(kw['cwd']) / 'build' / 'demo.mp4'
        mp4.parent.mkdir(parents=True, exist_ok=True)
        mp4.write_bytes(b'mp4')
      return SimpleNamespace(returncode=self.vhs_code, stdout='', stderr=self.vhs_err)
    if cmd[0] == 'ffmpeg':
      if self.ffmpeg_code == 0:
        pathlib.Path(cmd[-1]).write_bytes(b'mov')
      return SimpleNamespace(returncode=self.ffmpeg_code, stdout='', stderr='ffmpeg broke')
    if cmd[0] == 'ffprobe':
      return SimpleNamespace(returncode=0, stdout='7.341\n', stderr='')
    raise AssertionError(f'unexpected command {cmd}')


def have(tool):
  return f'/opt/homebrew/bin/{tool}'


class TapeParseTest(unittest.TestCase):
  def test_dispatch_is_by_extension(self):
    self.assertTrue(tape.is_tape('x/demo.tape'))
    self.assertTrue(tape.is_tape('DEMO.TAPE'))
    self.assertFalse(tape.is_tape('plan.toml'))

  def test_output_line_picks_the_mp4(self):
    self.assertEqual(tape.output_line(TAPE), 'build/demo.mp4')

  def test_no_mp4_output_says_so(self):
    for text in ('Type "hi"\n', 'Output demo.gif\n', 'Output frames/\n'):
      with self.subTest(text=text):
        with self.assertRaises(tape.TapeError) as caught:
          tape.output_line(text)
        self.assertIn('Output <name>.mp4', str(caught.exception))


class CommandTest(unittest.TestCase):
  def test_wrap_matches_the_other_captures(self):
    cmd = tape.wrap_command('in.mp4', 'out.mov')
    self.assertEqual(cmd[:4], ['ffmpeg', '-v', 'error', '-n'])
    self.assertNotIn('-y', cmd)
    self.assertIn('scale=3840:2160:flags=lanczos,fps=24000/1001', cmd)
    for flag, value in (('-c:v', 'prores_ks'), ('-profile:v', '2'), ('-pix_fmt', 'yuv422p10le'),
                        ('-vendor', 'apl0')):
      self.assertEqual(cmd[cmd.index(flag) + 1], value)
    self.assertIn('-an', cmd)
    self.assertEqual(cmd[-1], 'out.mov')

  def test_wrap_takes_another_rate(self):
    cmd = tape.wrap_command('in.mp4', 'out.mov', fps=Fraction(30000, 1001), size=(1920, 1080))
    self.assertIn('scale=1920:1080:flags=lanczos,fps=30000/1001', cmd)

  def test_vhs_gets_an_absolute_tape(self):
    cmd = tape.vhs_command('demo.tape')
    self.assertEqual(cmd[0], 'vhs')
    self.assertTrue(pathlib.Path(cmd[1]).is_absolute())

  def test_clean_env_drops_agent_markers(self):
    env = tape.clean_env({'HOME': '/h', 'USER': 'sam', 'PATH': '/bin', 'CLAUDECODE': '1', 'AI_AGENT': 'x',
                          'SHELL': '/bin/zsh', 'DEEPGRAM_API_KEY': 'k'})
    self.assertEqual(env, {'HOME': '/h', 'USER': 'sam', 'PATH': '/bin', 'LANG': 'en_US.UTF-8',
                           'TERM': 'xterm-256color', 'DEEPGRAM_API_KEY': 'k'})

  def test_clean_env_leaves_out_an_unset_key(self):
    env = tape.clean_env({'HOME': '/h', 'PATH': '/bin', 'DEEPGRAM_API_KEY': ''})
    self.assertNotIn('DEEPGRAM_API_KEY', env)


class RenderTest(unittest.TestCase):
  def setUp(self):
    self.dir = pathlib.Path(tempfile.mkdtemp())
    self.tape = self.dir / 'demo.tape'
    self.tape.write_text(TAPE)
    self.out = self.dir / 'screen' / 'demo.mov'
    self.logs = []

  def render(self, run, which=have, environ=None):
    return tape.render(self.tape, self.out, run=run, which=which, log=self.logs.append,
                       environ=environ or {'HOME': '/h', 'PATH': '/bin', 'CLAUDECODE': '1',
                                           'DEEPGRAM_API_KEY': 'secret-key'})

  def test_runs_vhs_clean_then_wraps(self):
    run = FakeRun()
    seconds = self.render(run)
    self.assertAlmostEqual(seconds, 7.341)
    self.assertTrue(self.out.exists())
    vhs, ffmpeg = run.calls[0], run.calls[1]
    self.assertEqual(vhs[0], ['vhs', str(self.tape.resolve())])
    self.assertNotIn('CLAUDECODE', vhs[1]['env'])
    self.assertEqual(vhs[1]['env']['DEEPGRAM_API_KEY'], 'secret-key')
    self.assertNotEqual(pathlib.Path(vhs[1]['cwd']), self.dir)
    self.assertEqual(pathlib.Path(ffmpeg[0][ffmpeg[0].index('-i') + 1]).name, 'demo.mp4')
    self.assertFalse(any('secret-key' in line for line in self.logs))
    self.assertFalse(pathlib.Path(vhs[1]['cwd']).exists(), 'the scratch folder is cleaned up')

  def test_never_overwrites(self):
    self.out.parent.mkdir(parents=True)
    self.out.write_bytes(b'keep')
    run = FakeRun()
    with self.assertRaises(SystemExit) as caught:
      self.render(run)
    self.assertIn('never overwrites', str(caught.exception))
    self.assertEqual(run.calls, [])
    self.assertEqual(self.out.read_bytes(), b'keep')

  def test_missing_vhs_points_at_brew(self):
    with self.assertRaises(SystemExit) as caught:
      self.render(FakeRun(), which=lambda tool: None if tool == 'vhs' else have(tool))
    self.assertIn('brew install vhs', str(caught.exception))

  def test_tape_without_mp4(self):
    self.tape.write_text('Output demo.gif\nType "hi"\n')
    run = FakeRun()
    with self.assertRaises(SystemExit) as caught:
      self.render(run)
    self.assertIn('Output <name>.mp4', str(caught.exception))
    self.assertEqual(run.calls, [])

  def test_vhs_failure_shows_its_last_lines(self):
    err = '\n'.join(f'line {n}' for n in range(40)) + '\nWait timed out'
    with self.assertRaises(SystemExit) as caught:
      self.render(FakeRun(vhs_code=1, vhs_err=err))
    message = str(caught.exception)
    self.assertIn('vhs failed', message)
    self.assertIn('Wait timed out', message)
    self.assertNotIn('line 3\n', message)
    self.assertFalse(self.out.exists())

  def test_vhs_ok_but_no_mp4(self):
    with self.assertRaises(SystemExit) as caught:
      self.render(FakeRun(write_mp4=False))
    self.assertIn('wrote no build/demo.mp4', str(caught.exception))

  def test_ffmpeg_failure_leaves_nothing(self):
    with self.assertRaises(SystemExit) as caught:
      self.render(FakeRun(ffmpeg_code=1))
    self.assertIn('ffmpeg broke', str(caught.exception))
    self.assertEqual(list(self.out.parent.glob('*')), [])


class DispatchTest(unittest.TestCase):
  def args(self, plan, **kw):
    base = dict(plan=plan, project=None, output=None, fps=None, frames=None)
    base.update(kw)
    return argparse.Namespace(**base)

  def test_tape_goes_to_vhs_not_the_browser(self):
    out = pathlib.Path(tempfile.mkdtemp()) / 'x.mov'
    with mock.patch.object(tape, 'render', return_value=3.0) as render, \
         mock.patch('dgvt.capture.load_plan') as load_plan:
      cli.cmd_capture(self.args('demo.tape', output=str(out)))
    load_plan.assert_not_called()
    args = render.call_args[0]
    self.assertEqual(args[0], 'demo.tape')
    self.assertEqual(args[1], out)
    self.assertEqual(args[2], tape.DEFAULT_FPS)

  def test_tape_honors_fps(self):
    with mock.patch.object(tape, 'render', return_value=3.0) as render:
      cli.cmd_capture(self.args('demo.tape', output='/tmp/x.mov', fps='29.97'))
    self.assertEqual(render.call_args[0][2], Fraction(30000, 1001))

  def test_tape_refuses_frames(self):
    with self.assertRaises(SystemExit):
      cli.cmd_capture(self.args('demo.tape', output='/tmp/x.mov', frames='f'))

  def test_toml_still_goes_to_the_browser(self):
    with mock.patch('dgvt.capture.load_plan', side_effect=OSError('nope')), \
         mock.patch.object(tape, 'render') as render:
      with self.assertRaises(SystemExit) as caught:
        cli.cmd_capture(self.args('plan.toml', output='/tmp/x.mov'))
    self.assertIn('capture plan', str(caught.exception))
    render.assert_not_called()


if __name__ == '__main__':
  unittest.main()
