import argparse
import contextlib
import io
import pathlib
import tempfile
import unittest

from dgvt import cli, prompter

SCRIPT = '''# Script: a test

## [P] Cold open · 0:00-0:10 · 12 words

**Cue:** to camera

**Prompter:**

> [PLAY · the demo runs]
> this is **the** opening, with `code` and a [link](https://example.com).
> >> TODO: say it shorter
> [CUE · lower third: name]
> and a second line.

## [B] Middle · 0:10-0:30 · 20 words

**Cue:** terminal

**Spoken:**

> part two starts here.
> [PLAY · Kai reads one line]
> then it keeps going.
```cue lower-third
type: speak-band
name: Every graphic, one video
title: This video
company: ""
```
> the last words.

## [B] Empty · 0:30-0:40

**Cue:** to camera
'''


class PrompterTest(unittest.TestCase):
  def setUp(self):
    self.chs, self.beats = prompter.build(SCRIPT)

  def test_one_chapter_per_spoken_stretch_and_playback(self):
    kinds = [('say' if c['text'] else 'stop') for c in self.chs]
    self.assertEqual(kinds, ['say', 'say', 'say', 'stop', 'say', 'say'])

  def test_playback_at_the_top_rides_on_the_first_line(self):
    self.assertEqual(self.chs[0]['cue'], 'PLAY · the demo runs · to camera')

  def test_cue_changes_the_line_for_the_words_after_it(self):
    self.assertEqual(self.chs[1]['cue'], 'lower third: name')
    self.assertEqual(self.chs[2]['cue'], 'terminal')
    self.assertEqual(self.chs[3]['cue'], 'PLAY · Kai reads one line')

  def test_cue_block_shows_its_short_name_and_words(self):
    self.assertEqual(self.chs[5]['cue'], 'lower third: "Every graphic, one video"')

  def test_markdown_and_review_notes_never_reach_the_glass(self):
    self.assertEqual(self.chs[0]['text'], 'this is the opening, with code and a link.')
    self.assertNotIn('TODO', prompter.render(self.chs))

  def test_section_length_from_heading_sets_the_next_start(self):
    self.assertEqual(self.chs[2]['time'], 10.0)

  def test_render_formats(self):
    text = prompter.render(self.chs)
    self.assertTrue(text.startswith('[0:00 · PLAY · the demo runs · to camera]\nthis is the opening'))
    self.assertIn('\n\n[0:', text)
    plain = prompter.render(self.chs, plain=True)
    self.assertNotIn('[', plain)
    self.assertEqual(plain.count('\n\n'), 4)

  def test_problems_name_a_section_with_nothing_to_say(self):
    self.assertTrue(any(p.startswith('Empty:') for p in prompter.problems(self.chs, self.beats)))

  def test_no_sections_is_an_error(self):
    with self.assertRaises(SystemExit):
      prompter.build('# just a title\n\nno sections here\n')


class BySectionTest(unittest.TestCase):
  def test_one_chapter_per_section_split_only_at_playbacks(self):
    chs, _ = prompter.build(SCRIPT, by='section', play_seconds=9)
    cues = [c['cue'] for c in chs]
    self.assertEqual(sum(1 for c in cues if c.startswith('STOP')), 1)
    self.assertIn('stay quiet 9 s', next(c for c in cues if c.startswith('STOP')))
    middle = [c for c in chs if c['section'] == chs[-1]['section'] and not c['cue'].startswith('STOP')]
    self.assertEqual(len(middle), 2)   # before and after the playback
    self.assertTrue(middle[-1]['text'].endswith('the last words.'))

  def test_project_toml_sets_the_default(self):
    with tempfile.TemporaryDirectory() as tmp:
      root = pathlib.Path(tmp)
      (root / 'project.toml').write_text('[prompter]\nby = "section"\nplay_seconds = 7\n')
      (root / 'source').mkdir()
      (root / 'source' / '01-script.md').write_text(SCRIPT)
      PrompterCommandTest().run_cmd(root, play_seconds=None)
      text = (root / 'build' / 'prompter.md').read_text()
      self.assertIn('stay quiet 7 s', text)
      self.assertIn('this is the opening, with code and a link. and a second line.', text)


class PrompterCommandTest(unittest.TestCase):
  def run_cmd(self, script, **kwargs):
    args = argparse.Namespace(script=str(script), output=None, plain=False, copy=False, check=False,
                              wpm=200, play_seconds=4.0, by=None)
    for key, value in kwargs.items():
      setattr(args, key, value)
    with contextlib.redirect_stdout(io.StringIO()) as out:
      cli.cmd_prompter(args)
    return out.getvalue()

  def test_project_folder_writes_into_build(self):
    with tempfile.TemporaryDirectory() as tmp:
      root = pathlib.Path(tmp)
      (root / 'project.toml').write_text('[project]\n')
      (root / 'source').mkdir()
      (root / 'source' / '01-script.md').write_text(SCRIPT)
      self.run_cmd(root)
      self.assertTrue((root / 'build' / 'prompter.md').is_file())
      self.run_cmd(root, plain=True)
      self.assertTrue((root / 'build' / 'prompter.plain.md').is_file())

  def test_script_outside_a_project_writes_beside_it(self):
    with tempfile.TemporaryDirectory() as tmp:
      script = pathlib.Path(tmp) / 'demo.md'
      script.write_text(SCRIPT)
      self.run_cmd(script)
      self.assertTrue((pathlib.Path(tmp) / 'demo.prompter.md').is_file())

  def test_check_writes_nothing(self):
    with tempfile.TemporaryDirectory() as tmp:
      script = pathlib.Path(tmp) / 'demo.md'
      script.write_text(SCRIPT)
      out = self.run_cmd(script, check=True)
      self.assertIn('chapters', out)
      self.assertEqual(list(pathlib.Path(tmp).iterdir()), [script])


if __name__ == '__main__':
  unittest.main()
