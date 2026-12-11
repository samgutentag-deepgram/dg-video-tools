import pathlib
import tempfile
import unittest

from dgvt import script, shotlist

HOUSE = '''# Your agent hung up on you

## CAMERA · The ask
**Spoken:** A developer posted about a phone agent that hung up early.

## SCREEN · turn-detection
**Shows:** the turn-detection demo. Run Nova-3, then Flux.
**On screen:** `/v2/listen?model=flux-general-en`
**Spoken:** Nova-3 waits for silence. Flux decides from the words.
**Hold:** both result cards side by side.

## CAMERA · Label then lines
**Cue:** to camera · wide
**Spoken:**
First plain line under the label.
Second plain line.
NOTE: this paragraph is for the edit, never read.

## Description

Links go here.
'''

QUOTED = '''# Quoted

## CAMERA · Cold open

**Cue:** to camera · cold open

**Hold:** 1 s after the last line.

> You order a Brisketeer Melt.
>> TODO: check the name
> And you drive off hungry.
'''


class HouseFormat(unittest.TestCase):
  def test_inline_spoken_is_read(self):
    beats = script.parse(HOUSE)
    self.assertEqual([b['id'] for b in beats], ['C01', 'S02', 'C03'])
    self.assertEqual(beats[0]['parts'], [{'type': 'say', 'text': 'A developer posted about a phone agent that hung up early.'}])
    self.assertEqual(beats[1]['parts'][0]['text'], 'Nova-3 waits for silence. Flux decides from the words.')
    self.assertGreater(beats[1]['est'], 0)

  def test_direction_lines_stay_out_of_the_spoken_text(self):
    beat = script.parse(HOUSE)[1]
    said = ' '.join(p['text'] for p in beat['parts'])
    self.assertNotIn('Hold', said)
    self.assertNotIn('both result cards', said)
    self.assertTrue(beat['cue'].startswith('Shows: the turn-detection demo'))
    self.assertNotIn('Spoken', beat['cue'])

  def test_spoken_label_then_plain_lines(self):
    beat = script.parse(HOUSE)[2]
    self.assertEqual(beat['parts'], [{'type': 'say', 'text': 'First plain line under the label. Second plain line.'}])
    self.assertEqual(beat['cue'], 'to camera · wide')

  def test_blockquotes_still_work_and_review_notes_are_skipped(self):
    beat = script.parse(QUOTED)[0]
    self.assertEqual(beat['parts'][0]['text'], 'You order a Brisketeer Melt. And you drive off hungry.')
    self.assertEqual(beat['words'], 10)

  def test_cue_label_is_stripped(self):
    self.assertEqual(script.parse(QUOTED)[0]['cue'], 'to camera · cold open')
    old_style = '# T\n\n## CAMERA · Hi\n**Cue: to camera**\n> Hello there.\n'
    self.assertEqual(script.parse(old_style)[0]['cue'], 'to camera')

  def test_sections_carry_their_script_line(self):
    self.assertEqual([b['line'] for b in script.parse(HOUSE)], [3, 6, 12])


class SilentSections(unittest.TestCase):
  def _plan(self, text):
    with tempfile.TemporaryDirectory() as tmp:
      path = pathlib.Path(tmp) / 'script.md'
      path.write_text(text)
      return shotlist.plan(path)

  def test_plan_stops_on_a_section_with_no_words(self):
    text = '# T\n\n## CAMERA · Hi\n**Cue:** to camera\n> Hello there.\n\n## SCREEN · Demo\n**Shows:** the demo\n'
    with self.assertRaises(SystemExit) as caught:
      self._plan(text)
    self.assertIn('script line 7: S02 Demo', str(caught.exception))

  def test_plan_reads_the_house_format(self):
    self.assertIn('[[beat]]', self._plan(HOUSE))


if __name__ == '__main__':
  unittest.main()
