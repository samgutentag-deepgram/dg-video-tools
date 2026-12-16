import json
import pathlib
import tempfile
import tomllib
import unittest

from dgvt import tighten
from dgvt.assemble import INSERT, insert_offset, load_takes_file


def w(word, start):
  return {'w': word, 'start': start, 'end': start + 0.3}


class InsertOffset(unittest.TestCase):
  words = [w('deepgram', 10.0), w('cli', 10.4), w('installs', 10.8), w('from', 11.2), w('npm', 11.5)]

  def test_offset_counts_from_the_section_start(self):
    self.assertAlmostEqual(insert_offset([(9.5, 12.0, True)], self.words, 'installs from npm'), 1.3)

  def test_earlier_pieces_and_freezes_push_it_later(self):
    spans = [(9.5, 10.3, True), (0.0, 2.0, False), (10.7, 12.0, True)]
    # 0.8 s of the first piece, a 2 s freeze, then 0.1 s into the third
    self.assertAlmostEqual(insert_offset(spans, self.words, 'installs from npm'), 2.9)

  def test_words_cut_out_of_the_take_are_not_heard(self):
    self.assertIsNone(insert_offset([(9.5, 10.6, True)], self.words, 'installs from npm'))

  def test_lead_starts_it_early_but_never_before_zero(self):
    self.assertAlmostEqual(insert_offset([(9.5, 12.0, True)], self.words, 'installs', lead=0.5), 0.8)
    self.assertEqual(insert_offset([(10.0, 12.0, True)], self.words, 'deepgram', lead=1.0), 0.0)


class LoadAndTighten(unittest.TestCase):
  def setUp(self):
    self.dir = pathlib.Path(tempfile.mkdtemp())
    (self.dir / 'source').mkdir()
    (self.dir / 'project.toml').write_text('')
    self.data = {'_path': self.dir / 'source' / '02-shotlist.toml', 'video': {'id': 'x'},
                 'angles': {'face': {'audio': True}, 'terminal': {}}, 'beat': [{'id': 'B01', 'part': []}]}
    self.takes = self.dir / 'source' / '04-takes.toml'
    self.takes.write_text('[clips]\nc01 = { angle = "face", file = "a.mov" }\n'
                          's1 = { angle = "terminal", file = "t.mov" }\n\n'
                          '[[take]]\nbeat = "B01"\nclip = "c01"\nin = 1.0\nout = 5.0\n\n'
                          '[[insert]]\nbeat = "B01"\nat = "installs from npm"\nclip = "s1"\nin = 11.0\nout = 19.0\n')

  def test_inserts_load_beside_the_takes(self):
    takes = load_takes_file(self.takes, self.data)
    self.assertEqual(takes[('B01', 'face')][0]['in'], 1.0)
    insert = takes[('B01', INSERT + 'terminal')][0]
    self.assertEqual((insert['at'], insert['in'], insert['out']), ('installs from npm', 11.0, 19.0))

  def test_insert_needs_its_words(self):
    self.takes.write_text(self.takes.read_text().replace('at = "installs from npm"\n', ''))
    with self.assertRaises(SystemExit):
      load_takes_file(self.takes, self.data)

  def test_tighten_keeps_inserts(self):
    raw = tomllib.loads(self.takes.read_text())
    text = tighten._write(raw, [])
    self.assertEqual(tomllib.loads(text)['insert'], raw['insert'])


if __name__ == '__main__':
  unittest.main()


class NoHoldTest(unittest.TestCase):
  def test_showcase_holds_unless_told_not_to(self):
    from dgvt import graphics, cueblock
    plain = {'type': 'cue', 'text': cueblock.encode({'category': 'extra', 'type': 'showcase', 'media': 'x.png'})}
    told = {'type': 'cue', 'text': cueblock.encode({'category': 'extra', 'type': 'showcase', 'media': 'x.png', 'hold': 'no'})}
    self.assertTrue(graphics.holds(plain))
    self.assertFalse(graphics.holds(told))
    self.assertEqual(graphics.hold_seconds(told, {}), 0.0)
    self.assertGreater(graphics.hold_seconds(plain, {}), 0.0)
