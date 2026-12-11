import argparse
import pathlib
import tempfile
import tomllib
import unittest

from dgvt import cli, paths, shotlist

SCRIPT = """\
# A tiny video

## [P] Hello
**Prompter:**
> Say hello.
"""


def plan(root, force):
  cli.cmd_plan(argparse.Namespace(script=str(root), id=None, out=None, opener=None, closer=None,
                                  angles=None, output=None, force=force))


class PlanForceTest(unittest.TestCase):
  def test_force_keeps_hand_set_video_keys(self):
    with tempfile.TemporaryDirectory() as tmp:
      root = pathlib.Path(tmp)
      (root / 'project.toml').write_text('[project]\ntitle = "tiny"\n')
      (root / 'source').mkdir()
      p = paths.Project(root)
      p.script.write_text(SCRIPT)
      plan(root, force=False)
      text = p.shotlist.read_text().replace(
        'keyterms = ["Deepgram"]',
        'voice = "flux-cole-en"   # set by hand\nkeyterms = ["Deepgram", "Flux"]\nlut = "warm"')
      p.shotlist.write_text(text)
      p.script.write_text(SCRIPT.replace('A tiny video', 'A renamed video'))

      plan(root, force=True)

      out = p.shotlist.read_text()
      video = tomllib.loads(out)['video']
      self.assertEqual(video['voice'], 'flux-cole-en')
      self.assertEqual(video['keyterms'], ['Deepgram', 'Flux'])
      self.assertEqual(video['lut'], 'warm')
      self.assertEqual(video['title'], 'A renamed video')  # derived keys still follow the script
      self.assertIn('voice = "flux-cole-en"   # set by hand', out)
      self.assertEqual(out.count('keyterms ='), 1)

  def test_nothing_hand_set_leaves_the_plan_as_is(self):
    fresh = '[video]\nid = "x"\nout = "o"\nkeyterms = ["Deepgram"]\n'
    self.assertEqual(shotlist.keep_video(fresh, '[video]\nid = "old"\n'), fresh)


if __name__ == '__main__':
  unittest.main()
