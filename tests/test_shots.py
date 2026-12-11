import contextlib
import io
import pathlib
import tempfile
import tomllib
import unittest

from dgvt import cueblock, script, sheet, shotlist

SCRIPT = '''# Script: shots test

## [B] The setup broke · 0:00-0:10

```cue section
broll: must Zoom PodTrak P4next, close-up, levels moving while you talk
broll: nice the SD card going in
screen: must Elgato Studio crashing, then OBS recording fine
```

**Cue:** to camera

**Spoken:**

> the setup keeps breaking, so here is what changed.

## [B] Plain · 0:10-0:20

**Cue:** terminal

**Spoken:**

> nothing special asked for here.
'''


class ShotsTest(unittest.TestCase):
  def test_angle_fields_collect_shots_in_order(self):
    beats = script.parse(SCRIPT)
    self.assertEqual(beats[0]['shots']['broll'], ['must Zoom PodTrak P4next, close-up, levels moving while you talk',
                                                 'nice the SD card going in'])
    self.assertEqual(beats[1]['shots'], {})

  def test_an_empty_shot_is_an_error(self):
    with self.assertRaises(cueblock.BlockError):
      cueblock.parse_section(['broll:'])

  def test_short_only_still_cannot_be_set_twice(self):
    with self.assertRaises(cueblock.BlockError):
      cueblock.parse_section(['short-only: yes', 'short-only: no'])

  def plan(self, folder, angles):
    path = pathlib.Path(folder) / 'script.md'
    path.write_text(SCRIPT)
    out = pathlib.Path(folder) / 'shotlist.toml'
    with contextlib.redirect_stdout(io.StringIO()) as said:
      out.write_text(shotlist.plan(path, angles=angles))
    return shotlist.load(out), said.getvalue()

  def test_plan_writes_shots_and_adds_their_angles(self):
    with tempfile.TemporaryDirectory() as folder:
      data, _ = self.plan(folder, ['face', 'screen', 'broll'])
      first = data['beat'][0]
      self.assertIn('broll', first['angles'])
      self.assertIn('screen', first['angles'])
      self.assertEqual(len(first['shots']['broll']), 2)
      self.assertEqual(data['beat'][1]['shots'], {})

  def test_plan_says_when_the_video_lacks_a_shot_angle(self):
    with tempfile.TemporaryDirectory() as folder:
      _, said = self.plan(folder, ['face', 'screen'])
      self.assertIn('B01 wants a broll shot', said)

  def test_the_sheet_shows_shots_with_their_tag_and_falls_back_to_the_cue(self):
    with tempfile.TemporaryDirectory() as folder:
      data, _ = self.plan(folder, ['face', 'screen', 'broll'])
      page = sheet.build(data)
      self.assertIn('<strong>must</strong> Zoom PodTrak P4next', page)
      self.assertIn('<strong>nice</strong> the SD card going in', page)
      self.assertIn('terminal<div class="lines">', page)   # no shots: the cue, as before


if __name__ == '__main__':
  unittest.main()
