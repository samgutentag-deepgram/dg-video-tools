import pathlib
import unittest

from dgvt import convert_cues, graphics, script

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'examples' / 'test-scripts'
VIDEO = {'id': 'everything', 'title': 'Every graphic, one video', 'out': '/nonexistent/dgvt-test/edit'}


def rendered(path):
  """Each section's spoken words, and every cue as the template and values dgvt renders it with."""
  out, transitions = [], 0
  for beat in script.parse(path.read_text()):
    said = ' '.join(p['text'] for p in beat['parts'] if p['type'] == 'say')
    cues = []
    for part in beat['parts']:
      if part['type'] != 'cue':
        continue
      template, variables = graphics.spec(part, VIDEO, transitions)
      if template in graphics.TRANSITIONS:
        transitions += 1
      cues.append(convert_cues.effective(template, variables))
    out.append((beat['id'], beat['title'], said, cues))
  return out


class BlockCopyTest(unittest.TestCase):
  def test_the_block_copy_builds_the_same_video(self):
    one_line = rendered(SCRIPTS / 'everything.md')
    blocks = rendered(SCRIPTS / 'everything-blocks.md')
    self.assertEqual(len(one_line), len(blocks))
    for a, b in zip(one_line, blocks):
      self.assertEqual(a, b, a[0])

  def test_the_block_copy_is_current(self):
    text, kept = convert_cues.convert((SCRIPTS / 'everything.md').read_text(), note=True)
    self.assertEqual(kept, [])
    copy = (SCRIPTS / 'everything-blocks.md').read_text()
    self.assertTrue(copy.endswith(text.split('\n', 1)[1]), 'rerun python3 -m dgvt.convert_cues --note')


if __name__ == '__main__':
  unittest.main()
