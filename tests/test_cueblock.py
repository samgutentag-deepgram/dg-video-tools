import unittest

from dgvt import cueblock, script
from dgvt.graphics import POPOVER_SIDES, block_spec, schedule, spec

VIDEO = {'id': 'kit', 'title': 'The whole kit in one take', 'out': '/tmp/dgvt-test/edit'}

SCRIPT = '''# Script: blocks

## [B] Hello · 0:00-0:10 · 9 words

**Cue:** to camera

**Spoken:**

> hi, I'm Sam.
```cue lower-third
type: speak-band
color: amber
text: Every graphic, one video
```
> a tip, on my right.
> ```cue popover
> type: callout
> side: my right
> at: +0.5
> message: "Name your takes."
> ```
> [CUE · lower third: name]
'''


def block(category, body):
  return cueblock.parse_body(category, body.strip().splitlines())


class ParseTest(unittest.TestCase):
  def test_blocks_sit_between_lines_in_or_out_of_the_blockquote(self):
    parts = script.parse(SCRIPT)[0]['parts']
    self.assertEqual([p['type'] for p in parts], ['say', 'cue', 'say', 'cue', 'cue'])
    self.assertTrue(parts[1]['text'].startswith('lower third block {'))
    self.assertTrue(parts[3]['text'].startswith('pop-over block {'))
    self.assertEqual(parts[4]['text'], 'lower third: name')

  def test_the_agreed_example(self):
    fields = cueblock.decode(script.parse(SCRIPT)[0]['parts'][1]['text'])
    template, variables = block_spec(fields, VIDEO, 0)
    # speak-band is retired: the block lands on the glass lower third, its texture dropped
    self.assertEqual(template, 'lower-third/lower-third')
    self.assertEqual(variables['name'], 'Every graphic, one video')
    self.assertNotIn('texture', variables)

  def test_a_showcase_quote_moves_onto_the_quote_card(self):
    # the showcase lost its quote mode: the full-screen quote card takes the quote and who said it
    template, variables, placement = cueblock.resolve(
      block('extra', 'type: showcase\nmode: quote\nquote: Talk plainly\nattribution: Sam\nat: 2'))
    self.assertEqual(template, 'popover/quote-card')
    self.assertEqual(variables['quote'], 'Talk plainly')
    self.assertEqual(variables['attribution'], 'Sam')
    self.assertNotIn('mode', variables)
    self.assertEqual(placement['at'], 2.0)

  def test_typos_stop_the_plan_with_the_line_number(self):
    # a live template, since a retired one's block is moved over field by field
    bad = SCRIPT.replace('message: "Name your takes."', 'mesage: "Name your takes."')
    with self.assertRaises(SystemExit) as caught:
      script.parse(bad)
    self.assertIn('line 16', str(caught.exception))
    self.assertIn('no field "mesage"', str(caught.exception))

  def test_unclosed_block(self):
    with self.assertRaises(SystemExit):
      script.parse(SCRIPT.split('> [CUE')[0].replace('> ```\n', ''))


class ResolveTest(unittest.TestCase):
  def test_numbers_quotes_and_line_breaks(self):
    template, variables, place = cueblock.resolve(block('outro', '''
type: brand-card
seconds: 6
links: "developers.deepgram.com\\n@deepgram"
headline: ""
'''))
    self.assertEqual(template, 'outro/brand-card')
    self.assertEqual(variables, {'seconds': 6, 'links': 'developers.deepgram.com\n@deepgram', 'headline': ''})

  def test_side_words_follow_the_camera(self):
    def side(word):
      return cueblock.resolve(block('popover', f'type: callout\nside: {word}'))[2]['side']
    self.assertEqual(side('right'), 'right')
    self.assertEqual(side('screen right'), 'right')
    self.assertEqual(side('my right'), 'left')
    self.assertEqual(side('my left'), 'right')
    self.assertEqual(side('centered'), 'centered')

  def test_side_on_a_lower_third_is_noted_not_fatal(self):
    _, _, place = cueblock.resolve(block('lower-third', 'side: right'))
    self.assertIn('ignored', place)

  def test_a_lower_third_is_the_glass_card_and_speak_band_folds_into_it(self):
    self.assertEqual(cueblock.resolve(block('lower-third', 'kind: tag'))[0], 'lower-third/lower-third')
    template, variables, _ = cueblock.resolve(block('lower-third', 'type: speak-band\nname: Ada\ntexture: amber'))
    self.assertEqual(template, 'lower-third/lower-third')
    self.assertEqual(variables['name'], 'Ada')
    self.assertNotIn('texture', variables)

  def test_errors(self):
    for category, body in [('popover', 'type: confetti'), ('popover', 'message: hi'),
                           ('popover', 'type: stat-count\nvalue: lots'), ('popover', 'type: callout\nside: up')]:
      with self.assertRaises(cueblock.BlockError):
        cueblock.resolve(block(category, body))
    with self.assertRaises(cueblock.BlockError):
      block('confetti', 'type: x')

  def test_defaults_dgvt_fills(self):
    template, variables = spec({'text': cueblock.encode(block('intro', ''))}, VIDEO, 0)
    self.assertEqual((template, variables['title'], variables['music']), ('intro/title-card', VIDEO['title'], ''))
    template, _ = spec({'text': cueblock.encode(block('intro', 'type: official'))}, VIDEO, 0)
    self.assertTrue(template.endswith('Deepgram_IntroBumper_Clean.mov'))
    first, _ = spec({'text': cueblock.encode(block('transition', ''))}, VIDEO, 0)
    second, _ = spec({'text': cueblock.encode(block('transition', ''))}, VIDEO, 1)
    self.assertNotEqual(first, second)


class PlacementTest(unittest.TestCase):
  def entry(self, side, offset=1.0):
    return {'template': 'popover/callout', 'vars': {}, 'offset': offset, 'planned': 4.0, 'side': side}

  def test_a_named_side_wins_and_waits_for_its_band(self):
    first, second = self.entry('left'), self.entry('left', 1.5)
    schedule({'graphics': [first, second]}, 30.0)
    self.assertEqual(first['vars']['x'], POPOVER_SIDES[1]['x'])
    self.assertEqual(second['vars']['x'], POPOVER_SIDES[1]['x'])
    self.assertGreaterEqual(second['offset'], 5.0)

  def test_centered_stays_put(self):
    template, variables = block_spec(block('popover', 'type: callout\nside: centered'), VIDEO, 0)
    entry = dict(self.entry('centered'), vars=variables)
    schedule({'graphics': [entry]}, 30.0)
    self.assertEqual(entry['vars']['x'], (1920 - 440) // 2)


if __name__ == '__main__':
  unittest.main()
