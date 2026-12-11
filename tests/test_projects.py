import contextlib
import datetime
import io
import pathlib
import tempfile
import tomllib
import unittest

from dgvt import paths, projects
from dgvt.new import create

TODAY = datetime.date(2026, 11, 16)


def quiet(fn, *args, **kwargs):
  with contextlib.redirect_stdout(io.StringIO()):
    return fn(*args, **kwargs)


class ProjectsTest(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.root = pathlib.Path(self.tmp.name).resolve() / 'projects'
    self.root.mkdir()
    self.project = paths.Project(quiet(create, 'demo', think=True, title='Demo', root=self.root, today=TODAY))
    self.project.graphics.mkdir(parents=True)
    (self.project.graphics / 'card.mov').write_bytes(b'x' * 1000)
    self.project.ingest.mkdir(parents=True)
    (self.project.ingest / 'clips.json').write_text('[]')
    (self.project.takes / 'take 1.mov').write_bytes(b'video')

  def tearDown(self):
    self.tmp.cleanup()

  def status(self, project):
    return tomllib.loads((project.root / 'project.toml').read_text())['status']

  def test_clean_deletes_renders_but_keeps_transcripts(self):
    freed = quiet(projects.clean, self.project, ask=None)
    self.assertEqual(freed, 1000)
    self.assertFalse(self.project.graphics.exists())
    self.assertTrue((self.project.ingest / 'clips.json').is_file())
    self.assertTrue((self.project.takes / 'take 1.mov').is_file())

  def test_clean_asks_and_no_keeps_everything(self):
    quiet(projects.clean, self.project, ask=lambda q: 'n')
    self.assertTrue(self.project.graphics.exists())

  def test_clean_all_warns_what_it_breaks_before_asking(self):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
      projects.clean(self.project, everything=True, ask=lambda q: 'n')
    self.assertIn('Until `dgvt ingest` runs again', out.getvalue())
    self.assertTrue((self.project.ingest / 'clips.json').is_file())

  def test_plain_clean_has_no_warning(self):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
      projects.clean(self.project, ask=lambda q: 'n')
    self.assertNotIn('warning', out.getvalue())

  def test_resolve_name_is_the_folder_in_the_new_layout(self):
    self.assertEqual(projects.resolve_name(self.project), self.project.name)

  def test_resolve_name_is_the_old_pattern_before_it(self):
    old = self.root / 'kit'
    old.mkdir()
    (old / 'shotlist.toml').write_text('[video]\nid = "07"\nslug = "kit-sampler"\n')
    self.assertEqual(projects.resolve_name(paths.Project(old)), 'dgvt 07 kit-sampler')

  def test_find_by_name_without_the_date(self):
    self.assertEqual(projects.find('demo', self.root).root, self.project.root)

  def test_publish_records_the_url_and_keeps_comments(self):
    quiet(projects.publish, self.project, 'https://youtu.be/x', today=TODAY)
    status = self.status(self.project)
    self.assertEqual((status['state'], status['published'], status['urls']), ('published', '2026-11-16', ['https://youtu.be/x']))
    self.assertIn('# active, published or archived', (self.project.root / 'project.toml').read_text())

  def test_index_lists_children_under_their_parent(self):
    child = paths.Project(quiet(create, 'demo-vertical', think=True, root=self.root, today=TODAY))
    text = (child.root / 'project.toml').read_text().replace('parent = ""', f'parent = "{self.project.name}"')
    (child.root / 'project.toml').write_text(text)
    page = projects.build_index(self.root).read_text()
    self.assertIn('Active (2)', page)
    self.assertLess(page.index('<span class="meta">2026-11-demo</span>'), page.index('9:16 of Demo'))
    self.assertIn('class="grid"', page)

  def test_archive_copies_checks_records_and_asks(self):
    drive = pathlib.Path(self.tmp.name) / 'VideoArchive'
    drive.mkdir()
    dests = quiet(projects.archive, self.project, self.root, drive / 'dgvt-archive', ask=lambda q: 'n', today=TODAY)
    dest = dests[0]
    self.assertTrue((dest / 'source' / 'takes' / 'take 1.mov').is_file())
    self.assertFalse((dest / 'build').exists())
    self.assertTrue(self.project.root.exists())
    self.assertEqual(self.status(self.project)['state'], 'archived')
    listed = projects.archived_list(self.root)
    self.assertEqual(listed[0]['id'], self.project.name)
    page = projects.build_index(self.root).read_text()
    self.assertIn('Archived (1)', page)

  def test_archive_needs_the_drive(self):
    with self.assertRaises(SystemExit):
      quiet(projects.archive, self.project, self.root, pathlib.Path('/Volumes/NoSuchDrive/dgvt-archive'), ask=None)

  def test_archive_yes_deletes_the_mac_copy(self):
    drive = pathlib.Path(self.tmp.name) / 'VideoArchive'
    drive.mkdir()
    quiet(projects.archive, self.project, self.root, drive / 'dgvt-archive', ask=lambda q: 'y', today=TODAY)
    self.assertFalse(self.project.root.exists())


if __name__ == '__main__':
  unittest.main()
