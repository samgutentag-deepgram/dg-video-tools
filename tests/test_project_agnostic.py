"""dgvt works on a project whose files live where the project says, not where dgvt expects:
a script in a content repo, media named relative to the project, popover code in a file."""
import argparse
import contextlib
import io
import json
import os
import pathlib
import tempfile
import tomllib
import unittest
from unittest import mock

from dgvt import cli, graphics, paths, shorts, shotlist

SCRIPT = """\
# A tiny video

Source: https://example.com/changelog
Code: https://github.com/example/repo

## [P] Hello
**Prompter:**
> Say hello.
"""


def plan(script, force=False, cwd=None):
  args = argparse.Namespace(script=str(script), id=None, out=None, opener=None, closer=None,
                            angles=None, output=None, force=force)
  with contextlib.chdir(cwd or os.getcwd()), contextlib.redirect_stdout(io.StringIO()):
    cli.cmd_plan(args)


def project_with_outside_script(tmp):
  """A project at proj/ whose [files] script lives in content/2026-12-15-roundup/."""
  tmp = pathlib.Path(tmp).resolve()
  script = tmp / 'content' / '2026-12-15-roundup' / 'script.md'
  script.parent.mkdir(parents=True)
  script.write_text(SCRIPT)
  root = tmp / 'proj'
  (root / 'source').mkdir(parents=True)
  (root / 'project.toml').write_text(f'[project]\nid = "2026-12-roundup"\n\n[files]\nscript = "{script}"\n')
  return root, script


class PlanOutsideScriptTest(unittest.TestCase):
  def test_script_path_from_inside_the_project(self):
    with tempfile.TemporaryDirectory() as tmp:
      root, script = project_with_outside_script(tmp)
      plan(script, cwd=root)
      video = tomllib.loads(paths.Project(root).shotlist.read_text())['video']
      self.assertEqual(video['id'], '2026-12-roundup')
      self.assertEqual(video['out'], 'build/placeholders')
      self.assertFalse((script.parent / 'shotlist.toml').exists())

  def test_project_folder_still_works(self):
    with tempfile.TemporaryDirectory() as tmp:
      root, _ = project_with_outside_script(tmp)
      plan(root)
      self.assertEqual(tomllib.loads(paths.Project(root).shotlist.read_text())['video']['id'], '2026-12-roundup')

  def test_script_outside_any_project_keeps_old_behavior(self):
    with tempfile.TemporaryDirectory() as tmp:
      script = pathlib.Path(tmp) / '07-loose' / 'script.md'
      script.parent.mkdir()
      script.write_text(SCRIPT)
      plan(script, cwd=tmp)
      self.assertEqual(tomllib.loads((script.parent / 'shotlist.toml').read_text())['video']['id'], '07')

  def test_extra_script_lines_are_ignored(self):
    with tempfile.TemporaryDirectory() as tmp:
      root, script = project_with_outside_script(tmp)
      plan(script, cwd=root)
      first = paths.Project(root).shotlist.read_text()
      script.write_text(SCRIPT.replace('Source: https://example.com/changelog\nCode: https://github.com/example/repo\n', ''))
      plan(script, force=True, cwd=root)
      self.assertEqual(paths.Project(root).shotlist.read_text(), first)


class ForceKeepsHandTablesTest(unittest.TestCase):
  def test_plays_and_bumpers_survive(self):
    with tempfile.TemporaryDirectory() as tmp:
      root, script = project_with_outside_script(tmp)
      plan(script, cwd=root)
      target = paths.Project(root).shotlist
      text = target.read_text().replace('opener = ""', 'opener = "brand/intro.mov"')
      target.write_text(text + '\n# one clip per [PLAY]\n[plays]\n"the call" = "source/voices/call.wav"\n')
      plan(script, force=True, cwd=root)
      after = target.read_text()
      data = tomllib.loads(after)
      self.assertEqual(data['plays'], {'the call': 'source/voices/call.wav'})
      self.assertEqual(data['bumpers']['opener'], 'brand/intro.mov')
      self.assertIn('# one clip per [PLAY]\n[plays]', after)
      self.assertEqual(after.count('[plays]'), 1)


class MediaPathTest(unittest.TestCase):
  def test_relative_media_resolves_in_project_then_script_folder(self):
    with tempfile.TemporaryDirectory() as tmp:
      root, script = project_with_outside_script(tmp)
      (root / 'source' / 'shot.png').write_bytes(b'png')
      (script.parent / 'next-to-script.png').write_bytes(b'png')
      video = {'out': str(root / 'build' / 'placeholders'), 'script': str(script)}
      self.assertEqual(graphics._media_path('source/shot.png', video), root / 'source' / 'shot.png')
      self.assertEqual(graphics._media_path('next-to-script.png', video), script.parent / 'next-to-script.png')
      self.assertEqual(graphics._media_path('missing.png', video), root / 'missing.png')
      self.assertEqual(graphics._media_path('/abs/x.png', video), pathlib.Path('/abs/x.png'))


class PopoverCodeFileTest(unittest.TestCase):
  def write_shorts(self, folder, popover):
    path = folder / 'shorts.toml'
    path.write_text('[[short]]\nid = "one"\ncard = "ignored extra key"\n\n[[short.piece]]\nsection = "P01"\n\n'
                    f'[short.piece.popover]\n{popover}\n')
    return path

  def test_code_file_with_slice(self):
    with tempfile.TemporaryDirectory() as tmp:
      folder = pathlib.Path(tmp)
      (folder / 'demo.py').write_text('a = 1\nb = 2\nc = 3\nd = 4\n')
      short = shorts.load(self.write_shorts(folder, 'code_file = "demo.py"\nlines = "2-3"'))[0]
      spec = short['piece'][0]['popover']
      self.assertEqual(spec['code'], 'b = 2\nc = 3')
      self.assertEqual(spec['filename'], 'demo.py')
      self.assertEqual(short['card'], 'ignored extra key')

  def test_inline_code_wins_and_missing_file_says_where(self):
    with tempfile.TemporaryDirectory() as tmp:
      folder = pathlib.Path(tmp)
      short = shorts.load(self.write_shorts(folder, "code = 'x = 1'\ncode_file = \"nope.py\""))[0]
      self.assertEqual(short['piece'][0]['popover']['code'], 'x = 1')
      with self.assertRaises(SystemExit):
        shorts.load(self.write_shorts(folder, 'code_file = "nope.py"'))


class GraphicsCommandTest(unittest.TestCase):
  def test_renders_without_resolve(self):
    with tempfile.TemporaryDirectory() as tmp:
      root, script = project_with_outside_script(tmp)
      plan(script, cwd=root)
      out = root / 'build' / 'placeholders'
      out.mkdir(parents=True)
      clip = out / 'P01-A.mov'
      clip.write_bytes(b'')
      manifest = {'beats': [{'id': 'P01', 'primary': 'A', 'clips': {'A': str(clip)},
                             'cues': [{'offset': 1.0, 'type': 'cue', 'text': 'transition'}]}]}
      (out / 'manifest.json').write_text(json.dumps(manifest))

      def fake_render(template, variables, out_dir):
        path = pathlib.Path(out_dir) / f'{template.replace("/", "-")}.mov'
        path.write_bytes(b'')
        return path, True

      args = argparse.Namespace(shotlist=str(paths.Project(root).shotlist), sections=None)
      with mock.patch.object(graphics, 'render_one', fake_render), \
           mock.patch.object(graphics, 'probe', return_value={'duration': 4.0}), \
           contextlib.redirect_stdout(io.StringIO()) as printed:
        cli.cmd_graphics(args)
      self.assertIn('graphics: 1 placed', printed.getvalue())
      self.assertTrue(any(paths.Project(root).graphics.iterdir()))


if __name__ == '__main__':
  unittest.main()
