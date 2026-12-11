import pathlib
import tempfile
import unittest

from dgvt.tighten import TIGHTENED, back_up


class BackupTest(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.takes = pathlib.Path(self.tmp.name) / '04-takes.toml'

  def tearDown(self):
    self.tmp.cleanup()

  def test_first_run_keeps_the_original(self):
    self.takes.write_text('# drafted by ingest\n')
    backup = back_up(self.takes)
    self.assertEqual(backup.name, '04-takes.untightened.toml')
    self.assertEqual(backup.read_text(), '# drafted by ingest\n')

  def test_second_run_does_not_overwrite_the_original(self):
    self.takes.write_text('# drafted by ingest\n')
    back_up(self.takes)
    self.takes.write_text(f'# Takes: {TIGHTENED}.\n')
    backup = back_up(self.takes)
    self.assertEqual(backup.read_text(), '# drafted by ingest\n')

  def test_a_fresh_untightened_file_replaces_an_old_backup(self):
    self.takes.write_text('# first draft\n')
    back_up(self.takes)
    self.takes.write_text('# re-reviewed, not tightened yet\n')
    self.assertEqual(back_up(self.takes).read_text(), '# re-reviewed, not tightened yet\n')


if __name__ == '__main__':
  unittest.main()
