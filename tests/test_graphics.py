import unittest

from dgvt.graphics import TEXTURES, schedule, spec, time_cues, video_texture

VIDEO = {'title': 'The whole kit in one take'}


def words(text, start=10.0, step=0.5):
  out = []
  for i, w in enumerate(text.split()):
    out.append({'w': w, 'start': start + i * step, 'end': start + i * step + 0.4})
  return out


class TimeCuesTest(unittest.TestCase):
  def test_cue_lands_after_the_word_before_it(self):
    parts = [{'type': 'cue', 'text': 'chapter card: 01 Labels'},
             {'type': 'say', 'text': 'hi, I am Sam.'},
             {'type': 'cue', 'text': 'lower third: name'},
             {'type': 'say', 'text': 'I make videos.'}]
    heard = words('Hi. I am Sam. I make videos.')
    cues = time_cues(parts, [(9.8, 14.0)], heard)
    self.assertEqual([c['offset'] for c in cues], [0.0, round(10.0 + 3 * 0.5 + 0.4 - 9.8, 3)])

  def test_flubbed_words_still_place_the_cue(self):
    parts = [{'type': 'say', 'text': 'a stat that counts up'},
             {'type': 'cue', 'text': 'pop-over: stat, 31'},
             {'type': 'say', 'text': 'a big number'}]
    heard = words('a stat uh that counts up a big number')
    cues = time_cues(parts, [(10.0, 15.0)], heard)
    self.assertAlmostEqual(cues[0]['offset'], 5 * 0.5 + 0.4, places=3)


class SpecTest(unittest.TestCase):
  def check(self, text, template, **wanted):
    got, variables = spec({'type': 'cue', 'text': text}, VIDEO, 0)
    self.assertEqual(got, template)
    for key, value in wanted.items():
      self.assertEqual(variables[key], value)

  def test_kit_sampler_cues(self):
    self.check('intro bumper', 'intro/title-card', title=VIDEO['title'])
    got, _ = spec({'type': 'cue', 'text': 'intro: official bumper'}, VIDEO, 0)
    self.assertTrue(got.endswith('Deepgram_IntroBumper_Clean.mov'))
    self.check('intro: title card, "Barge-in, handled"', 'intro/title-card', title='Barge-in, handled')
    self.check('lower third: name', 'lower-third/lower-third', kind='name')
    self.check('lower third: link, "github.com/samgutentag"', 'popover/callout', title='github.com', url='github.com/samgutentag')
    self.check('chapter card: 02 Callouts', 'extra/chapter-card', number='02', title='Callouts')
    self.check('pop-over: tip, "Name your takes."', 'popover/callout', title='Tip', highlight=0, message='Name your takes.')
    self.check('pop-over: warning, "Mind the gap."', 'popover/callout', title='Heads up', highlight=1)
    self.check('pop-over: stat, 31, "graphics in the kit"', 'popover/stat-count', value=31, label='graphics in the kit')
    self.check('pop-over: stat, 9 s', 'popover/stat-count', value=9, suffix='s')
    self.check('big number, 62', 'extra/big-text', value='62')
    self.check('big number, 1, "take, start to finish"', 'extra/big-text', value='1', label='take, start to finish')
    self.check('pop-over: voice card, kai', 'popover/voice-card', voice='kai')
    self.check('voice pill, colin, "Colin"', 'popover/voice-card', voice='colin', name='Colin')
    self.check('before and after: cold, warm', 'extra/steps', direction='horizontal', steps='cold|warm',
               labels='Before|After')
    self.check('steps: "record", "cut", "ship", "post", "extra"', 'extra/steps', steps='record|cut|ship|post')
    self.check('flowchart: "slow", "stream", "batch", "ws", "rest"', 'extra/flowchart', problem='slow', left='stream',
               right='batch', left_result='ws', right_result='rest')
    self.check('comparison: "Before: a | b", "After: c|d"', 'extra/comparison', left_title='Before', left_items='a|b',
               right_title='After', right_items='c|d')
    self.check('pop-over: quote, "line", "Sam"', 'popover/callout', message='\u201cline\u201d', title='Sam')
    self.check('lower third: link, "deepgram.com/docs"', 'popover/callout', url='deepgram.com/docs')
    self.check('lower third: terminal tag, "pip install deepgram-sdk"', 'popover/terminal-oneliner',
               command='pip install deepgram-sdk')
    self.check('voice pill, kai', 'popover/voice-card', voice='kai')
    self.check('big text, "one take"', 'extra/big-text', value='one take')
    self.check('outro, end-screen mode', 'outro/brand-card', centered=0, music='')
    self.check('outro, centered', 'outro/brand-card', centered=1)
    self.check('pop-over: link card, "https://github.com/samgutentag-deepgram/dg-video-tools", "dgvt", "Script to Resolve"',
               'popover/callout', title='github.com', message='dgvt',
               url='https://github.com/samgutentag-deepgram/dg-video-tools')
    self.check('pop-over: docs callout, "https://developers.deepgram.com/docs/tts-websocket", "Flush", "Send Flush.", "Flush"',
               'popover/callout', title='Docs', message='Flush', url='https://developers.deepgram.com/docs/tts-websocket')

  def test_transitions_alternate(self):
    first, _ = spec({'type': 'cue', 'text': 'transition'}, VIDEO, 0)
    second, _ = spec({'type': 'cue', 'text': 'transition'}, VIDEO, 1)
    self.assertNotEqual(first, second)

  def test_unknown_cue_is_skipped_with_a_reason(self):
    template, why = spec({'type': 'cue', 'text': 'confetti cannon'}, VIDEO, 0)
    self.assertIsNone(template)
    self.assertTrue(why)


class TextureTest(unittest.TestCase):
  def test_each_video_gets_its_own_felt_unless_one_is_set(self):
    picks = {video_texture({'id': f'v{n}'}) for n in range(20)}
    self.assertGreater(len(picks), 5)
    self.assertTrue(picks <= set(TEXTURES))
    self.assertEqual(video_texture({'id': 'kit'}), video_texture({'id': 'kit'}))
    self.assertEqual(video_texture({'id': 'kit', 'texture': 'd-pink'}), 'd-pink')


class ScheduleTest(unittest.TestCase):
  def entry(self, template, offset, planned=5.0):
    return {'template': template, 'vars': {}, 'offset': offset, 'planned': planned}

  def test_overlays_keep_off_the_face_and_each_other(self):
    beat = {'graphics': [self.entry('extra/chapter-card', 0.0, 3.0),
                         self.entry('lower-third/lower-third', 1.0),
                         self.entry('lower-third/lower-third', 2.0),
                         self.entry('popover/callout', 4.0),
                         self.entry('popover/terminal-oneliner', 4.0),
                         self.entry('popover/callout', 5.0)]}
    schedule(beat, 40.0)
    chapter, name, tag, tip, terminal, link = beat['graphics']
    self.assertEqual(name['offset'], 3.3)          # after the chapter card
    # bottom-left cards take turns: the name, the tag, the tip, then the link
    self.assertGreaterEqual(tag['offset'], name['offset'] + 5.0)
    self.assertGreaterEqual(tip['offset'], tag['offset'] + 5.0)
    self.assertGreaterEqual(link['offset'], tip['offset'] + 5.0)
    # the terminal sits top-right, so it doesn't wait for them
    self.assertEqual(terminal['offset'], 4.0)
    # each keeps the template's own spot (Mac's), so dgvt sets no position
    self.assertNotIn('x', tip['vars'])
    self.assertNotIn('x', terminal['vars'])

  def test_a_full_quote_holds_the_cards_back(self):
    beat = {'graphics': [self.entry('popover/quote-card', 1.0, 4.0), self.entry('popover/callout', 2.0)]}
    schedule(beat, 30.0)
    quote, tip = beat['graphics']
    self.assertEqual(quote['offset'], 1.0)
    self.assertGreaterEqual(tip['offset'], 5.0)

  def test_nothing_runs_past_its_section(self):
    beat = {'graphics': [self.entry('popover/terminal-oneliner', 9.0)]}
    schedule(beat, 10.0)
    pop = beat['graphics'][0]
    self.assertLessEqual(pop['offset'] + pop['vars']['seconds'], 10.0)


class CaptionPiecesTest(unittest.TestCase):
  def test_captions_step_out_while_a_card_is_up(self):
    from dgvt.short_graphics import caption_pieces
    self.assertEqual(caption_pieces([(100, 200), (300, 350)], 500), [(0, 100), (200, 300), (350, 500)])

  def test_overlapping_cards_and_edges(self):
    from dgvt.short_graphics import caption_pieces
    # a voice card under its waveform overlaps it; a card at frame 0 and one running to the end
    self.assertEqual(caption_pieces([(0, 50), (120, 200), (150, 260), (400, 600)], 500), [(50, 120), (260, 400)])

  def test_a_sliver_between_cards_stays_empty(self):
    from dgvt.short_graphics import caption_pieces
    # the rebuilt test short had 4-frame gaps between back-to-back cards
    self.assertEqual(caption_pieces([(0, 100), (104, 200)], 400, 15), [(200, 400)])

  def test_no_cards_keeps_the_whole_short(self):
    from dgvt.short_graphics import caption_pieces
    self.assertEqual(caption_pieces([], 500), [(0, 500)])



class ShapeTest(unittest.TestCase):
  def test_shape_spellings_read_the_same(self):
    from dgvt.shorts import shape_of
    for written in ('problem/fix', 'Problem / Fix', 'problem-fix', 'problem fix'):
      self.assertEqual(shape_of({'id': 'a', 'shape': written}), 'problem/fix')

  def test_no_shape_is_allowed(self):
    from dgvt.shorts import shape_of
    self.assertIsNone(shape_of({'id': 'a'}))

  def test_unknown_shape_names_the_choices(self):
    from dgvt.shorts import shape_of
    with self.assertRaises(SystemExit) as caught:
      shape_of({'id': 'a', 'shape': 'hook'})
    self.assertIn('claim/proof', str(caught.exception))


if __name__ == '__main__':
  unittest.main()
