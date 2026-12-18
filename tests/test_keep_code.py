"""kit.js CODE_TOKEN, run under node: the tokens that keep their case inside mono caps copy."""
import json
import pathlib
import re
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
KIT = ROOT / 'motion' / 'templates' / 'assets' / 'kit.js'

RUN = '''
const re = eval(process.argv[1])
const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'))
console.log(JSON.stringify(cases.map(t => Array.from(t.matchAll(re), m => m[1] != null ? m[1] : m[0]))))
'''


def kept(*texts):
  literal = re.search(r'^\s*CODE_TOKEN: (/.*/g),$', KIT.read_text(), re.M).group(1)
  out = subprocess.run(['node', '-e', RUN, literal], input=json.dumps(texts),
                       capture_output=True, text=True, check=True)
  return json.loads(out.stdout)


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class KeepCodeTest(unittest.TestCase):
  def test_plural_acronyms_keep_their_s(self):
    self.assertEqual(kept('Same keys, SDKs, & pricing', 'APIs and URLs.', 'two CLIs'),
                     [['SDKs'], ['APIs', 'URLs'], ['CLIs']])

  def test_other_words_still_go_to_caps(self):
    # a plain word, a one-letter capital, an all-caps plural and a mixed-case word are left alone
    self.assertEqual(kept('Same keys & pricing', 'As in Bs', 'APIS', 'iOS SDKsX'), [[], [], [], []])

  def test_code_tokens_unchanged(self):
    self.assertEqual(kept('dg init --yes', 'use `model=nova-3`'), [['dg', '--yes'], ['model=nova-3']])


if __name__ == '__main__':
  unittest.main()
