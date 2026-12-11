import unittest

from dgvt.assemble import clamp_overlaps, jump_cuts, uncovered
from dgvt.shorts import punch_windows
from dgvt.tighten import _clamp, segments


def words(text, start=0.0, step=0.5):
  return [{'w': w, 'start': start + i * step, 'end': start + i * step + 0.4} for i, w in enumerate(text.split())]


class JumpCutsTest(unittest.TestCase):
  def test_a_gap_in_one_take_is_a_jump(self):
    segs = [{'file': '/p/a.mov', 'in': 0.0, 'out': 2.0}, {'file': '/p/a.mov', 'in': 3.0, 'out': 5.0}]
    self.assertEqual(jump_cuts(segs), [2.0])

  def test_a_continuing_seam_is_not_a_jump(self):
    segs = [{'file': '/p/a.mov', 'in': 0.0, 'out': 2.0}, {'file': '/p/a.mov', 'in': 2.0, 'out': 5.0}]
    self.assertEqual(jump_cuts(segs), [])

  def test_two_takes_of_one_angle_jump(self):
    segs = [{'file': '/p/a.mov', 'in': 0.0, 'out': 2.0}, {'file': '/p/b.mov', 'in': 0.0, 'out': 1.0}]
    self.assertEqual(jump_cuts(segs), [2.0])

  def test_a_freeze_continues_its_frame(self):
    segs = [{'file': '/p/a.mov', 'in': 0.0, 'out': 2.0}, {'file': '/p/holds/a-2.mov', 'in': 0.0, 'out': 0.3},
            {'file': '/p/a.mov', 'in': 2.0, 'out': 4.0}]
    self.assertEqual(jump_cuts(segs, '/p/holds'), [])


class ClampOverlapsTest(unittest.TestCase):
  def test_a_take_starting_inside_the_one_before_starts_where_it_ends(self):
    # talk-first B09/B10: B10 began 0.53 s before B09 ended, and the words played twice
    takes = [{'file': 'a', 'angle': 'C', 'in': 360.0, 'out': 366.76},
             {'file': 'a', 'angle': 'C', 'in': 366.23, 'out': 372.0}]
    self.assertEqual(clamp_overlaps(takes), [(1, 0.53)])
    self.assertEqual(takes[1]['in'], 366.76)

  def test_other_clips_and_angles_are_not_compared(self):
    takes = [{'file': 'a', 'angle': 'C', 'in': 0.0, 'out': 5.0},
             {'file': 'b', 'angle': 'C', 'in': 4.0, 'out': 8.0},
             {'file': 'a', 'angle': 'S', 'in': 4.0, 'out': 8.0}]
    self.assertEqual(clamp_overlaps(takes), [])

  def test_the_previous_take_of_the_same_clip_counts_across_others(self):
    takes = [{'file': 'a', 'angle': 'C', 'in': 0.0, 'out': 5.0},
             {'file': 'b', 'angle': 'C', 'in': 0.0, 'out': 2.0},
             {'file': 'a', 'angle': 'C', 'in': 4.5, 'out': 9.0}]
    self.assertEqual(clamp_overlaps(takes), [(2, 0.5)])

  def test_a_reuse_or_a_take_inside_another_is_left_alone(self):
    takes = [{'file': 'a', 'angle': 'C', 'in': 10.0, 'out': 15.0},
             {'file': 'a', 'angle': 'C', 'in': 2.0, 'out': 12.0},
             {'file': 'a', 'angle': 'C', 'in': 3.0, 'out': 12.05}]
    self.assertEqual(clamp_overlaps(takes), [])

  def test_a_gap_or_a_continuing_seam_is_left_alone(self):
    takes = [{'file': 'a', 'angle': 'C', 'in': 0.0, 'out': 5.0},
             {'file': 'a', 'angle': 'C', 'in': 5.0, 'out': 8.0},
             {'file': 'a', 'angle': 'C', 'in': 9.0, 'out': 10.0}]
    self.assertEqual(clamp_overlaps(takes), [])

  def test_tighten_clamps_its_own_pieces_but_not_freezes(self):
    clips = {'c1': {'angle': 'C'}, 'c1h1': {'angle': 'C'}}
    blocks = [({'beat': 'B09', 'clip': 'c1'}, [(360.0, 366.76), (0.0, 0.4, 'c1h1')]),
              ({'beat': 'B10', 'clip': 'c1'}, [(366.23, 372.0)])]
    out, fixed = _clamp(blocks, clips)
    self.assertEqual(out[1][1], [(366.76, 372.0)])
    self.assertEqual(out[0][1][1], (0.0, 0.4, 'c1h1'))
    self.assertEqual(fixed, [('B10', 0.53)])


class UncoveredTest(unittest.TestCase):
  def test_cover_must_reach_half_a_second_past_each_side(self):
    self.assertEqual(uncovered([2.0], [(1.5, 2.5)]), [])
    self.assertEqual(uncovered([2.0], [(1.6, 3.0)]), [2.0])
    self.assertEqual(uncovered([2.0, 6.0], [(1.0, 3.0)]), [6.0])


class TightenPauseTest(unittest.TestCase):
  heard = [{'w': 'one', 'start': 1.0, 'end': 1.4}, {'w': 'two', 'start': 3.0, 'end': 3.4}]

  def kept(self, pieces):
    return (3.0 - 1.4) - (pieces[1][0] - pieces[0][1])

  def test_a_plain_pause_keeps_the_default(self):
    self.assertAlmostEqual(self.kept(segments(self.heard, 0.5, 4.0, [], 10.0, 0.0)), 0.7, places=2)

  def test_a_video_can_set_its_own_pause(self):
    self.assertAlmostEqual(self.kept(segments(self.heard, 0.5, 4.0, [], 10.0, 0.0, 0.5)), 0.5, places=2)

  def test_a_pause_just_over_is_cut_too(self):
    heard = [{'w': 'one', 'start': 1.0, 'end': 1.4}, {'w': 'two', 'start': 2.2, 'end': 2.6}]
    self.assertEqual(len(segments(heard, 0.5, 3.0, [], 10.0, 0.0)), 2)


class PunchWindowsTest(unittest.TestCase):
  heard = words('voice input works until someone else talks and then it hears the wrong speaker every time')

  def test_no_phrases_no_punch(self):
    self.assertEqual(punch_windows(self.heard, 9.0, []), [])

  def test_punches_on_the_phrase_and_back_out_after(self):
    (begin, out), = punch_windows(self.heard, 9.0, ['the wrong speaker'])
    self.assertEqual(begin, 5.5)
    self.assertEqual(out, 7.0)

  def test_a_short_phrase_holds_a_second(self):
    (begin, out), = punch_windows(self.heard, 9.0, ['talks'])
    self.assertGreaterEqual(out - begin, 1.0)

  def test_close_phrases_merge(self):
    self.assertEqual(len(punch_windows(self.heard, 9.0, ['someone else', 'and then'])), 1)

  def test_a_missing_phrase_stops(self):
    with self.assertRaises(SystemExit):
      punch_windows(self.heard, 9.0, ['not said'])


if __name__ == '__main__':
  unittest.main()
