import contextlib
import io
import pathlib
import tempfile
import unittest

from dgvt import migrate, paths, shotlist


class MigrateTest(unittest.TestCase):
  def test_an_old_project_moves_into_the_new_layout(self):
    with tempfile.TemporaryDirectory() as tmp:
      tmp = pathlib.Path(tmp).resolve()
      root, elgato = tmp / 'projects', tmp / 'Elgato Studio'
      old = root / 'demo'
      for folder in (old / 'takes', old / 'ingest', old / 'graphics', old / 'voices', elgato):
        folder.mkdir(parents=True)
      (elgato / 'rec.mov').write_bytes(b'video')
      (old / 'takes' / 'take 1.mov').symlink_to(elgato / 'rec.mov')
      (old / 'graphics' / 'card.mov').write_bytes(b'render')
      (old / 'project.toml').write_text('[project]\nid = "demo"\ncreated = 2026-10-03\n')
      (old / 'script.md').write_text('# Demo\n\n## [P] Hello\nHi.\n')
      (old / 'shotlist.toml').write_text(
        f'[video]\nid = "demo"\nslug = "demo"\ntitle = "Demo"\nscript = "{old}/script.md"\n'
        f'out = "{old}/placeholders"\n\n[plays]\n"a line" = "voices/a.mp3"\n\n'
        '[angles.face]\nname = "Face cam"\naudio = true\n\n'
        '[[beat]]\nid = "P01"\nkind = "P"\ntitle = "Hello"\ncue = ""\nprimary = "face"\nangles = ["face"]\nest = 5\n')
      (old / 'ingest' / 'takes.toml').write_text(
        f'[clips]\nc01 = {{ angle = "face", file = "{old}/takes/take 1.mov" }}\n\n'
        '[[take]]\nbeat = "P01"\nclip = "c01"\nin = 0.0\nout = 1.0\n')
      (root / 'demo-render.log').write_text('log')

      plans, unmatched, taken = migrate.plan_all(root)
      self.assertEqual([p['name'] for p in plans], ['2026-10-demo'])
      self.assertEqual((unmatched, taken), ([], []))
      with contextlib.redirect_stdout(io.StringIO()):
        new = migrate.apply(plans[0])

      self.assertFalse(old.exists())
      p = paths.Project(new)
      self.assertTrue(p.new)
      self.assertEqual(p.script.read_text()[:6], '# Demo')
      self.assertTrue((p.graphics / 'card.mov').is_file())
      self.assertTrue((p.logs / 'demo-render.log').is_file())
      self.assertFalse((p.takes / 'take 1.mov').is_symlink())
      self.assertFalse((elgato / 'rec.mov').exists())
      text = p.shotlist.read_text()
      self.assertIn('script = "source/01-script.md"', text)
      self.assertIn('out = "build/placeholders"', text)
      self.assertIn('"a line" = "source/voices/a.mp3"', text)
      self.assertIn('file = "source/takes/take 1.mov"', p.takes_file.read_text())
      self.assertIn('id = "2026-10-demo"', (new / 'project.toml').read_text())
      self.assertIn('[status]', (new / 'project.toml').read_text())
      data = shotlist.load(p.shotlist)
      self.assertEqual(paths.of(data).root, new)


if __name__ == '__main__':
  unittest.main()
