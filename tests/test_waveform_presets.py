import importlib.util
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('waveform', ROOT / 'motion' / 'waveform' / 'tools' / 'waveform.py')
waveform = importlib.util.module_from_spec(spec)
spec.loader.exec_module(waveform)
EXTRA = ROOT / 'motion' / 'templates' / 'extra'
JS = ROOT / 'motion' / 'waveform' / 'dg-waveform.js'


class TwoModes(unittest.TestCase):
  def test_only_the_two_modes(self):
    self.assertEqual(sorted(waveform.PRESETS), ['visualizer', 'visualizer-live'])

  def test_pre_recorded_is_the_default_and_uses_the_template_as_designed(self):
    self.assertEqual(waveform.look(None), (EXTRA / 'waveform' / 'index.html', {}))
    self.assertEqual(waveform.look('visualizer'), (EXTRA / 'waveform' / 'index.html', {}))

  def test_live_is_the_same_card_with_live_on(self):
    self.assertEqual(waveform.look('visualizer-live'), (EXTRA / 'waveform' / 'index.html', {'live': 1}))

  def test_vertical_has_a_composition(self):
    comp, _ = waveform.look('visualizer-live', vertical=True)
    self.assertEqual(comp.name, 'vertical.html')
    self.assertTrue(comp.is_file())

  def test_template_defaults_are_macs_values(self):
    html = (EXTRA / 'waveform' / 'index.html').read_text()
    for var in ('"bars", "type": "number", "label": "Number of bars across the whole clip", "default": 20',
                '"bar_width", "type": "number", "label": "Bar width, px (bars touch, no gap)", "default": 20'):
      self.assertIn(var, html)
    css = (EXTRA / 'waveform' / 'style.css').read_text()
    for rule in ('padding: 40px', 'border-radius: 4px', 'var(--dg-color-white-alpha-5)', 'rgba(255,255,255,0.8)'):
      self.assertIn(rule, css)

  def test_template_variable_lists_parse(self):
    for path in [EXTRA / 'waveform' / 'index.html', EXTRA / 'waveform' / 'vertical.html']:
      with self.subTest(path=path.name):
        found = re.search(r"data-composition-variables='([^']*)'", path.read_text())
        ids = [v['id'] for v in json.loads(found.group(1))]
        self.assertIn('live', ids)
        self.assertIn('x', ids)


class WebsiteElement(unittest.TestCase):
  """dg-waveform.js copies the template's bar code and CSS; they must not drift apart."""

  def test_bar_helpers_are_the_templates(self):
    tpl = (EXTRA / 'waveform' / 'main.js').read_text()
    js = JS.read_text()
    for name in ('barHeights', 'buildBars', 'paintBars', 'liveHeights'):
      start = tpl.index(f'function {name}(')
      body = tpl[start:tpl.index('\n}\n', start) + 2]
      indented = '\n'.join(('  ' + line) if line else line for line in body.splitlines())
      self.assertIn(indented, js, f'{name} in dg-waveform.js differs from extra/waveform/main.js')

  def test_bar_css_is_the_templates(self):
    js = JS.read_text()
    css = (EXTRA / 'waveform' / 'style.css').read_text()
    for rule in ('.wf-bar {', '.wf-fill {'):
      line = next(l for l in css.splitlines() if l.startswith(rule))
      self.assertIn(line.split('{', 1)[1].strip().split(';')[0], js)

  def test_sizes_are_the_template_defaults(self):
    html = (EXTRA / 'waveform' / 'index.html').read_text()
    js = JS.read_text()
    vis = js[js.index('const VIS = {'):].split('\n', 1)[0]
    for var, key in (('bars', 'bars'), ('bar_width', 'barWidth'), ('min_height', 'minHeight'), ('max_height', 'maxHeight')):
      default = html.split(f'"id": "{var}"', 1)[1].split('"default": ', 1)[1].split('}', 1)[0].strip()
      self.assertIn(f'{key}: {default}', vis)

  def test_no_old_looks_or_captions(self):
    js = JS.read_text()
    for gone in ('MATERIALS', 'canvas part', 'transcript', 'glass-outline'):
      self.assertNotIn(gone, js)


if __name__ == '__main__':
  unittest.main()
