import pathlib
import tempfile
import tomllib
import unittest

from dgvt import prompter, script, sheet, shotlist

SCRIPT = '''# Script: short-only test

## [B] Hook · 0:00-0:10

**Cue:** to camera

**Spoken:**

> the long video starts here.

## [B] Bonus take · 0:10-0:20

```cue section
short-only: yes
```

**Cue:** to camera

**Spoken:**

> this one is only for a short.

## [B] Inside the quote · 0:20-0:30

**Spoken:**

> said in a short only.
> ```cue section
> short-only: true
> ```
'''


class ParseTest(unittest.TestCase):
  def test_a_section_block_marks_the_section_short_only(self):
    beats = script.parse(SCRIPT)
    self.assertEqual([b['short_only'] for b in beats], [False, True, True])

  def test_the_block_is_not_a_cue(self):
    beats = script.parse(SCRIPT)
    self.assertFalse([p for b in beats for p in b['parts'] if p['type'] == 'cue'])
    self.assertEqual(beats[1]['parts'], [{'type': 'say', 'text': 'this one is only for a short.'}])

  def test_no_turns_it_off(self):
    beats = script.parse(SCRIPT.replace('short-only: yes', 'short-only: no'))
    self.assertFalse(beats[1]['short_only'])

  def test_mistakes_stop_with_the_line_number(self):
    for body, said in (('short-only: maybe', 'yes or no'), ('shorts: yes', 'no field "shorts"'),
                       ('short-only yes', 'not a "key: value"')):
      with self.assertRaises(SystemExit) as caught:
        script.parse(SCRIPT.replace('short-only: yes', body))
      self.assertIn('script line 13', str(caught.exception))
      self.assertIn(said, str(caught.exception))

  def test_a_block_before_any_section_is_an_error(self):
    with self.assertRaises(SystemExit) as caught:
      script.parse('# Script: x\n\n```cue section\nshort-only: yes\n```\n\n' + SCRIPT.split('\n', 1)[1])
    self.assertIn('inside a section', str(caught.exception))


class ShotListTest(unittest.TestCase):
  def plan(self):
    with tempfile.TemporaryDirectory() as folder:
      path = pathlib.Path(folder) / 'script.md'
      path.write_text(SCRIPT)
      text = shotlist.plan(path)
      out = pathlib.Path(folder) / 'shotlist.toml'
      out.write_text(text)
      return tomllib.loads(text), shotlist.load(out)

  def test_plan_writes_the_flag_and_load_defaults_it(self):
    raw, data = self.plan()
    self.assertEqual(['short_only' in b for b in raw['beat']], [False, True, True])
    self.assertEqual([b['short_only'] for b in data['beat']], [False, True, True])

  def test_the_long_video_leaves_short_only_sections_out(self):
    _, data = self.plan()
    self.assertEqual(shotlist.short_only(data), {'B02', 'B03'})
    self.assertEqual([b['id'] for b in shotlist.long_video(data, data['beat'])], ['B01'])


class SheetTest(unittest.TestCase):
  def test_short_only_rows_are_labeled_and_a_face_only_script_builds(self):
    with tempfile.TemporaryDirectory() as folder:
      path = pathlib.Path(folder) / 'script.md'
      path.write_text(SCRIPT)
      (pathlib.Path(folder) / 'shotlist.toml').write_text(shotlist.plan(path))
      page = sheet.build(shotlist.load(pathlib.Path(folder) / 'shotlist.toml'))
    self.assertIn('0:20 of it short-only', page)
    self.assertIn('Short only', page)
    self.assertIn('00_B01_face.mov', page)


class PrompterTest(unittest.TestCase):
  def test_short_only_sections_are_still_read_on_the_prompter(self):
    chapters, _ = prompter.build(SCRIPT)
    text = ' '.join(c['text'] for c in chapters)
    self.assertIn('this one is only for a short.', text)
    self.assertIn('said in a short only.', text)


if __name__ == '__main__':
  unittest.main()
