import os
import pathlib
import tempfile
import unittest
from unittest import mock

from dgvt import doctor, graphics, settings


class SettingsTest(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.dir = pathlib.Path(self.tmp.name)
    self.env = mock.patch.dict(os.environ, {'DGVT_CONFIG': str(self.dir / 'config.toml')})
    self.env.start()
    for key in ('DGVT_PROJECTS', 'DGVT_ARCHIVE'):
      os.environ.pop(key, None)

  def tearDown(self):
    self.env.stop()
    self.tmp.cleanup()

  def init(self, **presenter):
    return doctor.init({'presenter': presenter, 'folders': {}}, ask=False, force=True)

  def test_no_file_gives_neutral_defaults(self):
    who = settings.presenter()
    self.assertEqual(who['name'], '')
    self.assertEqual(who['company'], 'Deepgram')
    self.assertEqual(settings.music_library(), settings.ROOT / 'brand' / 'music' / 'music.toml')

  def test_init_writes_a_file_load_reads_back(self):
    self.init(name='Ada "the first" Lovelace', handle='@ada')
    who = settings.presenter()
    self.assertEqual(who['name'], 'Ada "the first" Lovelace')
    self.assertEqual(settings.outro(who)['links'], 'developers.deepgram.com\n@ada')

  def test_outro_leaves_out_empty_parts(self):
    out = settings.outro({'name': 'Ada', 'title': '', 'company': 'Deepgram', 'handle': '', 'links': ''})
    self.assertEqual(out['role'], 'Deepgram')
    self.assertEqual(out['links'], '')

  def test_outro_matches_the_end_card_mock(self):
    out = settings.outro({'name': 'Ada', 'title': 'Senior Developer Advocate', 'company': 'Deepgram',
                          'handle': '@ada', 'links': 'developers.deepgram.com', 'photo': '~/ada.png'})
    self.assertEqual(out['role'], 'Senior Developer Advocate | Deepgram')
    self.assertEqual(out['photo'], str(pathlib.Path('~/ada.png').expanduser()))
    self.assertEqual(out['next_label'], '')

  def test_project_presenter_wins(self):
    self.init(name='Ada', title='Developer Advocate')
    project = self.dir / 'project'
    project.mkdir()
    (project / 'project.toml').write_text('[presenter]\nname = "Grace Hopper"\ntitle = "Guest"\n')
    self.assertEqual(settings.band(settings.presenter(project)),
                     {'name': 'Grace Hopper', 'title': 'Guest', 'company': 'Deepgram'})

  def test_graphics_fill_the_presenter_from_settings(self):
    self.init(name='Ada')
    template, variables = graphics.spec({'text': 'lower third: name'}, {'title': 'T'}, 0)
    self.assertEqual(template, 'lower-third/lower-third')
    self.assertEqual(variables['name'], 'Ada')

  def test_environment_wins_over_the_file(self):
    doctor.init({'presenter': {}, 'folders': {'projects': str(self.dir / 'a')}}, ask=False, force=True)
    self.assertEqual(settings.projects_root(), self.dir / 'a')
    with mock.patch.dict(os.environ, {'DGVT_PROJECTS': str(self.dir / 'b')}):
      self.assertEqual(settings.projects_root(), self.dir / 'b')

  def test_init_asks_with_current_values_as_defaults(self):
    self.init(name='Ada', title='Developer Advocate')
    answers = iter(['', 'Staff Advocate', '', '-', '', '', '', '', ''])
    doctor.init({'presenter': {}, 'folders': {}}, ask=True, read=lambda prompt: next(answers))
    who = settings.presenter()
    self.assertEqual((who['name'], who['title'], who['handle']), ('Ada', 'Staff Advocate', ''))

  def test_init_without_values_will_not_rewrite(self):
    self.init(name='Ada')
    with self.assertRaises(SystemExit):
      doctor.init({'presenter': {}, 'folders': {}}, ask=False)

  def test_doctor_says_how_to_fix_a_miss(self):
    text = doctor.report([doctor._settings()])
    self.assertIn('MISS settings', text)
    self.assertIn('fix: python3 -m dgvt init', text)
    self.assertIn('1 to fix', text)


if __name__ == '__main__':
  unittest.main()
