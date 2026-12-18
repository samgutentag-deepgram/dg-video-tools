import tempfile
import unittest
from pathlib import Path

from dgvt.subtitles import blocks, write_srt


def w(text, start, end):
  return {'w': text, 'start': start, 'end': end}


class SubtitleTests(unittest.TestCase):
  def test_lines_fill_and_never_exceed_two(self):
    words = [w(f'word{i}', i * 0.3, i * 0.3 + 0.25) for i in range(30)]
    for block in blocks(words, line=20):
      self.assertLessEqual(len(block), 2)
      for line in block:
        self.assertLessEqual(len(' '.join(x['w'] for x in line)), 20)

  def test_pause_starts_a_new_caption(self):
    found = blocks([w('Hello', 0, 0.4), w('again', 2.0, 2.4)])
    self.assertEqual(len(found), 2)

  def test_captions_do_not_overlap(self):
    found = blocks([w('One.', 0, 0.5), w('Two', 0.55, 0.9), w('three.', 0.95, 1.2), w('Four.', 1.3, 1.6)])
    with tempfile.TemporaryDirectory() as d:
      out = Path(d) / 'x.srt'
      write_srt(found, out)
      times = [ln.split(' --> ') for ln in out.read_text().splitlines() if '-->' in ln]
    for (_, end), (start, _) in zip(times, times[1:]):
      self.assertLessEqual(end, start)



class InitialismTest(unittest.TestCase):
  def test_us_with_periods_does_not_end_a_caption(self):
    from dgvt.subtitles import ends_sentence
    self.assertFalse(ends_sentence('U.S.'))
    self.assertFalse(ends_sentence('e.g.'))
    self.assertTrue(ends_sentence('endpoint.'))
    self.assertTrue(ends_sentence('ready?'))
    words = [{'w': w, 'start': i * 0.3, 'end': i * 0.3 + 0.25}
             for i, w in enumerate("and there's a new U.S. endpoint with a deadline.".split())]
    self.assertEqual(len(blocks(words)), 1)



if __name__ == '__main__':
  unittest.main()
