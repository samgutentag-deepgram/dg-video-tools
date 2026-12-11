import pathlib
import tempfile
import unittest
from unittest import mock

from dgvt import transcribe as tr

WORDS = [{'w': 'Okay.', 'start': 0.2, 'end': 0.5}, {'w': 'This', 'start': 65.0, 'end': 65.2},
         {'w': 'is', 'start': 65.3, 'end': 65.4}, {'w': 'a', 'start': 65.5, 'end': 65.6},
         {'w': 'ramble?', 'start': 65.7, 'end': 66.0}, {'w': 'trailing', 'start': 70.0, 'end': 70.4}]


class TranscribeTest(unittest.TestCase):
  def test_sentences_start_at_their_first_word(self):
    self.assertEqual(tr.sentences(WORDS), [(0.2, 'Okay.'), (65.0, 'This is a ramble?'), (70.0, 'trailing')])

  def test_markdown_has_times_in_minutes(self):
    text = tr.markdown('ramble.mov', WORDS)
    self.assertIn('# Transcript: ramble.mov', text)
    self.assertIn('**1:05** This is a ramble?', text)

  def test_in_a_project_it_writes_the_numbered_transcript(self):
    with tempfile.TemporaryDirectory() as folder:
      root = pathlib.Path(folder).resolve() / '2026-11-ramble'
      (root / 'source' / 'takes').mkdir(parents=True)
      (root / 'project.toml').write_text('[project]\n')
      clip = root / 'source' / 'takes' / 'ramble.mov'
      clip.write_bytes(b'video')
      with mock.patch.object(tr.ingest, 'audio_tracks', return_value=1), \
           mock.patch.object(tr.ingest, 'loudest_track', return_value=(0, -20.0)), \
           mock.patch.object(tr.ingest, 'transcribe', return_value={'text': '', 'words': WORDS}), \
           mock.patch.object(tr, 'deepgram_key', return_value='k'):
        out, count = tr.transcribe(clip)
        self.assertEqual(out, root / 'source' / '00-transcript.md')
        self.assertEqual(count, len(WORDS))
        with self.assertRaises(SystemExit):
          tr.transcribe(clip)   # never overwrites a transcript


if __name__ == '__main__':
  unittest.main()
