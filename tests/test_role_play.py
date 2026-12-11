import unittest
from dgvt import script


SCRIPT = '''# t

## CAMERA · Cold open

**Cue:** to camera

> You order a burger.
> [PLAY · voice agent reads it back]
> And you drive off hungry.
'''


class RolePlayTest(unittest.TestCase):
  def test_play_in_a_role_section_is_a_gap_not_speech(self):
    beats = script.parse(SCRIPT)
    types = [p['type'] for p in beats[0]['parts']]
    self.assertEqual(types, ['say', 'play', 'say'])
    self.assertNotIn('PLAY', ' '.join(p['text'] for p in beats[0]['parts'] if p['type'] == 'say'))


if __name__ == '__main__':
  unittest.main()
