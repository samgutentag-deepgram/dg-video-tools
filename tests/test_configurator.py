"""The gallery configurator's block text (motion/templates/tools/cueblock.js, run under node)
parses in dgvt to exactly the values the form held, for every template."""
import json
import pathlib
import shutil
import subprocess
import sys
import unittest

from dgvt import cueblock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'motion' / 'templates' / 'tools'))
import configurator  # noqa: E402

RUN = '''
const { blockText, changedValues } = require(process.argv[1])
const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'))
console.log(JSON.stringify(cases.map(c => blockText(c.def, changedValues(c.def, c.form, c.every), c.place))))
'''
TRICKY = ['  edge spaces  ', '', 'two\nlines', '"quoted"', 'a: colon, comma', 'Every graphic, one video']


def form_for(def_, n):
  """Change every field: strings get awkward text, numbers a new value."""
  form = {}
  for i, v in enumerate(def_['variables']):
    if v['type'] == 'number':
      form[v['id']] = str((v['default'] or 0) + 1.5 if i % 2 else (v['default'] or 0) + 2)
    else:
      form[v['id']] = TRICKY[(n + i) % len(TRICKY)]
  return form


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class RoundTripTest(unittest.TestCase):
  def test_every_template(self):
    defs = configurator.defs()
    self.assertGreater(len(defs), 15)
    cases = []
    for n, (name, d) in enumerate(sorted(defs.items())):
      cases.append({'name': name, 'def': d, 'form': form_for(d, n), 'every': False,
                    'place': {'side': 'my right' if d['sided'] else '', 'at': 0.5}})
      # untouched form: only the type line
      cases.append({'name': name, 'def': d, 'form': {v['id']: v['default'] for v in d['variables']},
                    'every': False, 'place': {}})
    out = subprocess.run(['node', '-e', RUN, str(ROOT / 'motion/templates/tools/cueblock.js')],
                         input=json.dumps(cases), capture_output=True, text=True, check=True)
    for case, text in zip(cases, json.loads(out.stdout)):
      lines = text.split('\n')
      fence = cueblock.FENCE.match(lines[0])
      self.assertTrue(fence, text)
      self.assertEqual(lines[-1], '```')
      template, variables, place = cueblock.resolve(cueblock.parse_body(fence['category'], lines[1:-1]))
      self.assertEqual(template, case['name'])
      wanted = {}
      for v in case['def']['variables']:
        value = case['form'][v['id']]
        if v['type'] == 'number':
          if float(value) != float(v['default']):
            wanted[v['id']] = float(value)
        elif value != str(v['default']):
          wanted[v['id']] = value
      self.assertEqual({k: (float(x) if isinstance(x, (int, float)) else x) for k, x in variables.items()}, wanted, text)
      if case['place']:
        self.assertEqual(place['at'], 0.5)
        self.assertEqual(place['side'], 'left' if case['def']['sided'] else '')


class ReferenceTest(unittest.TestCase):
  def test_the_field_reference_in_the_docs_is_current(self):
    import cue_reference
    text = cue_reference.DOC.read_text()
    self.assertEqual(cue_reference.render(text), text, 'rerun python3 motion/templates/tools/cue_reference.py')


if __name__ == '__main__':
  unittest.main()
