import unittest

from svt import cueblock, short_graphics as sg

VIDEO = {'id': 'kit', 'title': 'The whole kit in one take', 'out': '/tmp/svt-test/edit'}
FPS = 30


def tip(body, offset=1.0):
  fields = cueblock.parse_body('popover', f'type: tip-warning\nmessage: "Name your takes."\n{body}'.strip().splitlines())
  return {'type': 'cue', 'text': cueblock.encode(fields), 'offset': offset}


def plan_for(*cues):
  beat = {'id': 'hook', 'cues': list(cues)}
  # the whole section, frames 0 to 300, shown from the start of the short
  return {'beats': [beat]}, [(beat, 0, 300, 0)]


class ShortPlacementTest(unittest.TestCase):
  def setUp(self):
    sg._side_noted.clear()

  def run_plan(self, *cues):
    plan, spans = plan_for(*cues)
    return sg.plan_graphics({'id': 'one'}, plan, spans, 300, VIDEO, FPS, {}, None)

  def test_at_moves_the_card_in_a_short(self):
    entries, _, _, _ = self.run_plan(tip('at: +0.5'))
    self.assertEqual(entries[0][2], round(1.5 * FPS))

  def test_a_named_side_is_noted_once_per_run(self):
    _, _, _, first = self.run_plan(tip('side: my right'))
    _, _, _, again = self.run_plan(tip('side: my right'))
    self.assertEqual(len(first), 1)
    self.assertIn('centered', first[0][2])
    self.assertEqual(again, [])

  def test_centered_and_auto_say_nothing(self):
    _, _, _, notes = self.run_plan(tip('side: centered'), tip('', offset=4.0))
    self.assertEqual(notes, [])


if __name__ == '__main__':
  unittest.main()
