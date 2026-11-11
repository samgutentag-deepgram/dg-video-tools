import contextlib
import datetime
import io
import pathlib
import subprocess
import tempfile
import tomllib
import unittest

from svt.new import create

TODAY = datetime.date(2026, 11, 10)


def quiet(fn, *args, **kwargs):
  with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as err:
    result = fn(*args, **kwargs)
  return result, err.getvalue()


class NewProjectTest(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.root = pathlib.Path(self.tmp.name)

  def tearDown(self):
    self.tmp.cleanup()

  def load(self, folder):
    return tomllib.loads((folder / 'project.toml').read_text())

  def commits(self, folder):
    out = subprocess.run(['git', '-C', str(folder), 'log', '--format=%s'], capture_output=True, text=True)
    return out.stdout.split('\n')[:-1]

  def test_think_piece(self):
    folder, _ = quiet(create, 'idea1', think=True, root=self.root, today=TODAY)
    data = self.load(folder)
    self.assertEqual(data['project']['type'], 'think')
    self.assertNotIn('source', data['project'])
    self.assertEqual(data['project']['created'], TODAY)
    self.assertEqual(data['audience'], {'north_star': 'NS1', 'archetype_long': 'Explorer',
                                        'archetype_shorts': 'Curious dev'})
    self.assertTrue((folder / 'brain-dump.md').is_file())
    self.assertEqual(self.commits(folder), ['chore: start video project idea1'])

  def test_demo_from_repo_warns_without_advocacy(self):
    repo = self.root / 'thing-lab'
    repo.mkdir()
    folder, err = quiet(create, 'tts03', repo=str(repo), north_star='ns3', archetype_long='scaler',
                        asana_task='https://app.asana.com/x', root=self.root, today=TODAY)
    data = self.load(folder)
    self.assertEqual(data['project']['source'], str(repo.resolve()))
    self.assertEqual(data['project']['asana_task'], 'https://app.asana.com/x')
    self.assertEqual(data['audience']['north_star'], 'NS3')
    self.assertEqual(data['audience']['archetype_long'], 'Scaler')
    self.assertFalse((folder / 'brain-dump.md').exists())
    self.assertIn('advocacy.md', err)

  def test_media_is_ignored(self):
    folder, _ = quiet(create, 'idea2', think=True, root=self.root, today=TODAY)
    (folder / 'placeholders').mkdir()
    (folder / 'placeholders' / 'a.mov').write_text('x')
    (folder / 'take.mp4').write_text('x')
    (folder / 'script.md').write_text('# s')
    out = subprocess.run(['git', '-C', str(folder), 'status', '--porcelain'], capture_output=True, text=True)
    self.assertEqual(out.stdout.strip(), '?? script.md')

  def test_adopts_existing_folder_without_committing_its_files(self):
    folder = self.root / 'tts01'
    folder.mkdir()
    (folder / 'shotlist.toml').write_text('[video]\n')
    quiet(create, 'tts01', think=True, root=self.root, today=TODAY)
    tracked = subprocess.run(['git', '-C', str(folder), 'ls-files'], capture_output=True, text=True).stdout.split()
    self.assertNotIn('shotlist.toml', tracked)
    self.assertIn('project.toml', tracked)

  def test_refusals(self):
    quiet(create, 'idea3', think=True, root=self.root, today=TODAY)
    cases = [
      dict(project_id='idea3', think=True),  # project.toml exists
      dict(project_id='Bad Id', think=True),
      dict(project_id='x1'),  # neither repo nor think, no prompt
      dict(project_id='x2', repo=str(self.root), think=True),
      dict(project_id='x3', repo=str(self.root / 'missing')),
      dict(project_id='x4', think=True, north_star='NS9'),
      dict(project_id='x5', think=True, archetype_shorts='Lurker'),
    ]
    for case in cases:
      with self.subTest(case=case), self.assertRaises(SystemExit):
        quiet(create, root=self.root, today=TODAY, **case)

  def test_prompt_answer_picks_type(self):
    folder, _ = quiet(create, 'idea4', root=self.root, today=TODAY, ask=lambda: None)
    self.assertEqual(self.load(folder)['project']['type'], 'think')


if __name__ == '__main__':
  unittest.main()
