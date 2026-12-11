import pathlib
import tempfile
import unittest

from dgvt import paths, shotlist
from dgvt.assemble import load_takes_file

SCRIPT = """\
# A tiny video

## [P] Hello
**Prompter:**
> Say hello.

## [B] The point
**Spoken:**
> Make the point.
"""


def project(root, new):
  root = pathlib.Path(root)
  (root / 'project.toml').write_text('[project]\ntitle = "tiny"\n')
  if new:
    (root / 'source').mkdir()
  p = paths.Project(root)
  p.script.write_text(SCRIPT)
  return p


class LayoutTest(unittest.TestCase):
  def test_new_layout_puts_files_in_source_and_build(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = project(tmp, new=True)
      self.assertTrue(p.new)
      self.assertEqual(p.script, p.root / 'source' / '01-script.md')
      self.assertEqual(p.takes_file, p.root / 'source' / '04-takes.toml')
      self.assertEqual(p.graphics, p.root / 'build' / 'graphics')
      self.assertEqual(p.ingest, p.root / 'build' / 'ingest')
      self.assertEqual(p.export, p.root / 'export')

  def test_old_layout_keeps_files_at_the_top(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = project(tmp, new=False)
      self.assertFalse(p.new)
      self.assertEqual(p.script, p.root / 'script.md')
      self.assertEqual(p.takes_file, p.root / 'ingest' / 'takes.toml')
      self.assertEqual(p.graphics, p.root / 'graphics')

  def test_paths_inside_the_project_are_written_relative(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = project(tmp, new=True)
      self.assertEqual(p.rel(p.takes / 'take 1.mov'), 'source/takes/take 1.mov')
      self.assertEqual(p.resolve('source/takes/take 1.mov'), p.root / 'source' / 'takes' / 'take 1.mov')
      self.assertEqual(p.rel('/elsewhere/x.mov'), '/elsewhere/x.mov')

  def test_unknown_name_is_an_error(self):
    with tempfile.TemporaryDirectory() as tmp:
      with self.assertRaises(AttributeError):
        project(tmp, new=True).nonsense


class MovedScriptTest(unittest.TestCase):
  def test_files_table_moves_the_script_out_of_the_project(self):
    with tempfile.TemporaryDirectory() as tmp:
      root, repo = pathlib.Path(tmp) / '2026-11-moved', pathlib.Path(tmp) / 'repo'
      root.mkdir()
      repo.mkdir()
      (root / 'source').mkdir()
      (repo / 'script.md').write_text(SCRIPT)
      (root / 'project.toml').write_text(f'[project]\ntitle = "moved"\n\n[files]\nscript = "{repo / "script.md"}"\n')
      p = paths.Project(root)
      self.assertEqual(p.script.resolve(), (repo / 'script.md').resolve())
      self.assertEqual(p.shotlist, p.root / 'source' / '02-shotlist.toml')
      text = shotlist.plan(root)
      self.assertIn('id = "2026-11-moved"', text)
      self.assertIn('out = "build/placeholders"', text)
      self.assertIn(f'script = "{p.script}"', text)


class ShotListTest(unittest.TestCase):
  def test_plan_and_load_in_the_new_layout(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = project(tmp, new=True)
      text = shotlist.plan(p.script)
      self.assertIn('script = "source/01-script.md"', text)
      self.assertIn('out = "build/placeholders"', text)
      p.shotlist.write_text(text)
      data = shotlist.load(p.shotlist)
      self.assertEqual(paths.of(data).root, p.root)
      self.assertEqual(data['video']['out'], str(p.placeholders))

  def test_plan_id_defaults_to_the_project_folder_name(self):
    with tempfile.TemporaryDirectory() as tmp:
      folder = pathlib.Path(tmp) / '2026-11-kit-sampler'
      folder.mkdir()
      p = project(folder, new=True)
      text = shotlist.plan(p.script)
      self.assertIn('id = "2026-11-kit-sampler"', text)
      p.shotlist.write_text(text)
      data = shotlist.load(p.shotlist)
      beat = data['beat'][0]
      self.assertEqual(shotlist.stem(data, beat, 'face'), f'2026-11-kit-sampler_{beat["id"]}_face')

  def test_an_explicit_plan_id_wins(self):
    with tempfile.TemporaryDirectory() as tmp:
      folder = pathlib.Path(tmp) / '2026-11-kit-sampler'
      folder.mkdir()
      p = project(folder, new=True)
      self.assertIn('id = "kit"', shotlist.plan(p.script, video_id='kit'))

  def test_plan_outside_a_project_keeps_the_nn_prefix(self):
    with tempfile.TemporaryDirectory() as tmp:
      folder = pathlib.Path(tmp) / '07-loose-script'
      folder.mkdir()
      (folder / 'script.md').write_text(SCRIPT)
      self.assertIn('id = "07"', shotlist.plan(folder / 'script.md'))
      other = pathlib.Path(tmp) / 'loose'
      other.mkdir()
      (other / 'script.md').write_text(SCRIPT)
      self.assertIn('id = "00"', shotlist.plan(other / 'script.md'))

  def test_relative_take_files_resolve_inside_the_project(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = project(tmp, new=True)
      p.shotlist.write_text(shotlist.plan(p.script))
      data = shotlist.load(p.shotlist)
      beat = data['beat'][0]['id']
      angle = data['beat'][0]['primary']
      p.takes_file.write_text(f'[clips]\nc01 = {{ angle = "{angle}", file = "source/takes/take 1.mov" }}\n\n'
                              f'[[take]]\nbeat = "{beat}"\nclip = "c01"\nin = 1.0\nout = 2.0\n')
      takes = load_takes_file(p.takes_file, data)
      self.assertEqual(takes[(beat, angle)][0]['file'], str(p.root / 'source' / 'takes' / 'take 1.mov'))


class BringInTest(unittest.TestCase):
  def test_a_linked_recording_is_copied_into_the_project(self):
    from dgvt.ingest import bring_in_recordings
    with tempfile.TemporaryDirectory() as tmp:
      elgato = pathlib.Path(tmp) / 'Elgato Studio'
      elgato.mkdir()
      (elgato / 'rec.mov').write_bytes(b'video')
      takes = pathlib.Path(tmp) / 'project' / 'source' / 'takes'
      takes.mkdir(parents=True)
      (takes / 'take 1.mov').symlink_to(elgato / 'rec.mov')
      copied = bring_in_recordings(takes)
      self.assertEqual(len(copied), 1)
      self.assertFalse((takes / 'take 1.mov').is_symlink())
      self.assertEqual((takes / 'take 1.mov').read_bytes(), b'video')
      self.assertTrue((elgato / 'rec.mov').exists())  # the original stays where it was


class RepoLayoutTest(unittest.TestCase):
  def test_project_in_a_content_repo_takes_its_name_from_the_id(self):
    with tempfile.TemporaryDirectory() as tmp:
      root = pathlib.Path(tmp) / 'posts' / '2026-11-30-turn-taking' / '2-video'
      root.mkdir(parents=True)
      (root / 'script.md').write_text(SCRIPT)
      (root / 'project.toml').write_text('[project]\nid = "2026-11-30-turn-taking"\n\n[files]\n'
                                         'script = "script.md"\nshotlist = "plan/02-shotlist.toml"\n'
                                         'takes = "footage/takes"\n')
      p = paths.Project(root)
      self.assertTrue(p.new)
      self.assertEqual(p.name, '2026-11-30-turn-taking')
      self.assertEqual(p.drp, root.resolve() / '2026-11-30-turn-taking.drp')
      self.assertEqual(p.shotlist, root.resolve() / 'plan' / '02-shotlist.toml')
      self.assertEqual(p.takes, root.resolve() / 'footage' / 'takes')
      self.assertEqual(p.export, root.resolve() / 'export')
      self.assertIn('id = "2026-11-30-turn-taking"', shotlist.plan(root))

  def test_without_an_id_the_folder_name_is_the_name(self):
    with tempfile.TemporaryDirectory() as tmp:
      folder = pathlib.Path(tmp) / '2026-11-kit-sampler'
      folder.mkdir()
      self.assertEqual(project(folder, new=True).name, '2026-11-kit-sampler')


if __name__ == '__main__':
  unittest.main()
