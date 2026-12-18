import pathlib
import shutil
import tempfile
import tomllib
import unittest
from fractions import Fraction

from PIL import Image

from dgvt import capture, cdp, paths

BRAND = {'formats': {'landscape': {'fps': '29.97', 'width': 3840, 'height': 2160}}}


def plan(**extra):
  raw = {'url': 'https://example.com', 'step': [{'hold': 1}]}
  raw.update(extra)
  return capture.parse_plan(raw)


class PlanTest(unittest.TestCase):
  def test_defaults_are_a_retina_1080p_page(self):
    p = plan()
    self.assertEqual(p['viewport'], (1920, 1080))
    self.assertEqual(p['scale'], 2)
    self.assertIsNone(p['fps'])
    self.assertEqual(p['hide'], [])

  def test_hide_takes_one_selector_or_a_list(self):
    self.assertEqual(plan(hide='#banner')['hide'], ['#banner'])
    self.assertEqual(plan(hide=['#a', '.b'])['hide'], ['#a', '.b'])

  def test_steps_get_their_seconds(self):
    p = plan(step=[{'hold': 1.5}, {'scroll_to': 'h2', 'seconds': 3}, {'scroll_to': 800},
                   {'highlight': 'pre'}, {'unhighlight': True}, {'click': 'a'}, {'hide': '.x'}])
    seconds = [s['seconds'] for s in p['steps']]
    self.assertEqual(seconds, [1.5, 3.0, capture.DEFAULT_SCROLL_SECONDS, capture.DEFAULT_FADE, 0.3, 0.0, 0.0])
    self.assertEqual(p['steps'][1]['ease'], 'in-out')
    self.assertEqual(p['steps'][6]['value'], ['.x'])

  def test_bad_plans_say_what_is_wrong(self):
    cases = [
      ({'step': [{'hold': 1}]}, 'url'),
      ({'url': 'x', 'step': [{'click': 'a'}]}, 'records nothing'),
      ({'url': 'x', 'step': [{'hold': 1, 'click': 'a'}]}, 'exactly one action'),
      ({'url': 'x', 'step': [{'hold': 1, 'speed': 2}]}, 'unknown key speed'),
      ({'url': 'x', 'step': [{'scroll_to': 'h2', 'ease': 'bouncy'}]}, 'ease'),
      ({'url': 'x', 'step': [{'hold': 1}, {'click': 'a', 'seconds': 2}]}, 'takes no seconds'),
      ({'url': 'x', 'step': [{'hold': -1}]}, 'above zero'),
      ({'url': 'x', 'viewport': [1920], 'step': [{'hold': 1}]}, 'viewport'),
      ({'url': 'x', 'step': [{'highlight': 'a', 'seconds': 0.1, 'fade': 0.5}]}, 'shorter than the fade'),
      ({'url': 'x', 'step': [{'highlight': 'a', 'cursor': True, 'seconds': 1.0}]}, 'shorter than the cursor move'),
      ({'url': 'x', 'step': [{'hold': 1}, {'unhighlight': True, 'cursor': True}]}, 'goes on a highlight step'),
      ({'url': 'x', 'step': [{'highlight': 'a', 'cursor': 'left'}]}, 'cursor is true'),
      ({'url': 'x', 'step': [{'highlight': 'a', 'cursor_seconds': 2}]}, 'needs cursor = true'),
    ]
    for raw, words in cases:
      with self.subTest(words=words):
        with self.assertRaises(capture.PlanError) as caught:
          capture.parse_plan(raw)
        self.assertIn(words, str(caught.exception))

  def test_a_highlight_cursor_is_opt_in_and_takes_its_move_time(self):
    plain = capture.parse_plan({'url': 'x', 'step': [{'highlight': 'a'}]})['steps'][0]
    self.assertIsNone(plain['cursor'])
    self.assertEqual(plain['seconds'], capture.DEFAULT_FADE)
    moved = capture.parse_plan({'url': 'x', 'step': [{'highlight': 'a', 'cursor': True}]})['steps'][0]
    self.assertIs(moved['cursor'], True)
    self.assertAlmostEqual(moved['seconds'], capture.CURSOR_SECONDS + capture.DEFAULT_FADE)
    placed = capture.parse_plan({'url': 'x', 'step': [
      {'highlight': 'a', 'cursor': [100, 200], 'cursor_seconds': 0.5}]})['steps'][0]
    self.assertEqual(placed['cursor'], [100.0, 200.0])
    self.assertAlmostEqual(placed['seconds'], 0.5 + capture.DEFAULT_FADE)

  def test_the_cursor_glides_then_presses_as_it_lands(self):
    start, end = capture.cursor_at(0.0, 1.0), capture.cursor_at(1.0, 1.0)
    self.assertEqual((start['p'], start['alpha']), (0.0, 0.0))
    self.assertEqual(end['p'], 1.0)
    self.assertLess(capture.cursor_at(1.1, 1.0)['scale'], 1.0)
    self.assertEqual(capture.cursor_at(1.5, 1.0)['scale'], 1.0)

  def test_example_plan_parses(self):
    example = pathlib.Path(__file__).resolve().parent.parent / 'examples' / 'changelog-2026-11-20.capture.toml'
    p = capture.load_plan(example)
    self.assertEqual(p['url'], 'https://developers.deepgram.com/changelog/2026/11/20')
    self.assertIn('#fern-announcement', p['hide'])


class ClockTest(unittest.TestCase):
  def test_named_rates_are_exact(self):
    self.assertEqual(capture.parse_fps('23.976'), Fraction(24000, 1001))
    self.assertEqual(capture.parse_fps('24000/1001'), Fraction(24000, 1001))
    self.assertEqual(capture.parse_fps(23.976), Fraction(24000, 1001))
    self.assertEqual(capture.parse_fps('30'), 30)
    with self.assertRaises(capture.PlanError):
      capture.parse_fps('fast')

  def test_easing_runs_from_zero_to_one_without_going_back(self):
    for kind in capture.EASES:
      values = [capture.ease(kind, i / 50) for i in range(51)]
      self.assertAlmostEqual(values[0], 0)
      self.assertAlmostEqual(values[-1], 1)
      self.assertEqual(values, sorted(values), kind)

  def test_frame_spans_do_not_drift(self):
    fps = Fraction(24000, 1001)
    steps = [{'seconds': 1 / 3} for _ in range(90)] + [{'seconds': 0.0}]
    spans = capture.frame_spans(steps, fps)
    total = sum(count for _, _, count in spans)
    self.assertEqual(total, round(30 * fps))
    for (_, first, count), (_, after, _) in zip(spans, spans[1:]):
      self.assertEqual(first + count, after)
    self.assertEqual(spans[-1][2], 0)


class FpsTest(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    root = pathlib.Path(self.tmp.name)
    (root / 'project.toml').write_text('[project]\nid = "demo"\n')
    (root / 'source').mkdir()
    self.project = paths.Project(root)

  def tearDown(self):
    self.tmp.cleanup()

  def choose(self, flag=None, p=None, resolve=None, takes=None, project='yes'):
    return capture.choose_fps(flag, p or plan(), self.project if project else None, BRAND,
                              resolve_rate=lambda name: resolve, takes_rate=lambda folder: takes)

  def test_order_of_trust(self):
    self.assertEqual(self.choose(flag='24', resolve='23.976'), (24, '--fps'))
    self.assertEqual(self.choose(p=plan(fps='25'), resolve='23.976'), (25, 'the plan'))
    self.assertEqual(self.choose(resolve='23.976', takes=Fraction(30))[0], Fraction(24000, 1001))
    self.assertEqual(self.choose(takes=Fraction(24000, 1001)), (Fraction(24000, 1001), 'the recorded takes'))
    self.assertEqual(self.choose(), (Fraction(30000, 1001), 'brand.toml'))
    self.assertEqual(self.choose(project=None, resolve='24'), (Fraction(30000, 1001), 'brand.toml'))

  def test_output_goes_to_source_screen(self):
    p = plan()
    self.assertEqual(capture.output_path(p, None, self.project), self.project.root / 'source' / 'screen' / 'capture.mov')
    self.assertEqual(capture.output_path(p, '/tmp/x.mov', None), pathlib.Path('/tmp/x.mov'))
    with self.assertRaises(SystemExit):
      capture.output_path(p, None, None)

  def test_takes_snippet_is_toml_with_a_relative_path(self):
    out = self.project.screen / 'changelog.mov'
    text = capture.takes_snippet(self.project, out, 12.5)
    data = tomllib.loads(text)
    self.assertEqual(data['clips']['changelog'], {'file': 'source/screen/changelog.mov', 'angle': 'browser'})
    self.assertEqual(data['take'][0]['out'], 12.5)


class WebSocketTest(unittest.TestCase):
  def test_frames_round_trip_at_every_length_size(self):
    for size in (0, 5, 125, 126, 65535, 65536, 200000):
      payload = bytes(i % 251 for i in range(size))
      frame = cdp.encode_frame(payload, mask=b'\x01\x02\x03\x04')
      pos = 0

      def read(n):
        nonlocal pos
        chunk = frame[pos:pos + n]
        pos += n
        return chunk
      fin, opcode, data = cdp.read_frame(read)
      self.assertTrue(fin)
      self.assertEqual(opcode, 1)
      self.assertEqual(data, payload, size)
      self.assertEqual(pos, len(frame))


PAGE = """<!doctype html><html><head><style>
  body { margin: 0; font: 16px sans-serif; background: #fff; }
  #banner { height: 30px; background: #f00; }
  section { height: 400px; border-top: 4px solid #000; }
  @keyframes spin { to { transform: rotate(360deg); } }
  .spinner { width: 20px; height: 20px; background: #00f; animation: spin 1s linear infinite; }
</style></head><body>
  <div id="banner">announcement</div>
  <div class="spinner"></div>
  <section><h2 id="2026-one">One</h2></section>
  <section><h2>Two</h2></section>
  <section><h2>Three</h2></section>
</body></html>"""


@unittest.skipUnless(cdp.find_chrome() and shutil.which('ffmpeg'), 'needs Chrome and ffmpeg')
class RenderTest(unittest.TestCase):
  def render(self, folder, name):
    p = capture.parse_plan({
      'url': (folder / 'page.html').as_uri(), 'viewport': [160, 90], 'scale': 1, 'settle': 0,
      'preload': False, 'hide': ['#banner'],
      'step': [{'hold': 0.1}, {'scroll_to': 'text=Two', 'seconds': 0.3, 'offset': 0},
               {'highlight': '#2026-one', 'fade': 0.1}, {'hold': 0.1}]})
    frames = folder / name
    count, seconds = capture.render(p, folder / f'{name}.mov', Fraction(24), (160, 90), '#E042FF',
                                    frames_dir=frames, log=lambda *a: None)
    return count, sorted(frames.glob('*.png'))

  def test_two_runs_give_the_same_frames_and_the_banner_is_gone(self):
    with tempfile.TemporaryDirectory() as tmp:
      folder = pathlib.Path(tmp)
      (folder / 'page.html').write_text(PAGE)
      count, first = self.render(folder, 'a')
      _, second = self.render(folder, 'b')
      self.assertEqual(count, 14)   # 0.6 s at 24 fps
      self.assertEqual(len(first), 14)
      self.assertEqual([f.read_bytes() for f in first], [f.read_bytes() for f in second])
      top = Image.open(first[0]).convert('RGB').getpixel((150, 5))
      self.assertNotEqual(top, (255, 0, 0), 'the hidden banner is still in frame')
      self.assertTrue((folder / 'a.mov').stat().st_size > 0)
      self.assertFalse((folder / 'a.partial.mov').exists())

  def test_the_cursor_lands_before_the_box_shows(self):
    with tempfile.TemporaryDirectory() as tmp:
      folder = pathlib.Path(tmp)
      (folder / 'page.html').write_text(PAGE)
      p = capture.parse_plan({
        'url': (folder / 'page.html').as_uri(), 'viewport': [160, 90], 'scale': 1, 'settle': 0,
        'preload': False, 'hide': ['#banner', '.spinner'],
        'step': [{'highlight': '#2026-one', 'cursor': [150, 80], 'cursor_seconds': 0.5, 'fade': 0.25}]})
      frames = folder / 'f'
      count, _ = capture.render(p, folder / 'c.mov', Fraction(24), (160, 90), '#E042FF',
                                frames_dir=frames, log=lambda *a: None)
      shots = sorted(frames.glob('*.png'))
      self.assertEqual(count, 18)   # 0.75 s at 24 fps
      pink = lambda f: sum(1 for px in Image.open(f).convert('RGB').get_flattened_data()
                           if px[0] > 200 and px[1] < 120 and px[2] > 200)
      dark = lambda f: sum(1 for px in Image.open(f).convert('RGB').get_flattened_data() if max(px) < 40)
      self.assertEqual(pink(shots[5]), 0, 'the box showed before the cursor landed')
      self.assertGreater(pink(shots[-1]), 0, 'the box never showed')
      self.assertGreater(dark(shots[5]), dark(shots[0]), 'no cursor drawn while it moves')


if __name__ == '__main__':
  unittest.main()
