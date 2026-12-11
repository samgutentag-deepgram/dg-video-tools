import pathlib
import shutil
import subprocess
import tempfile
import tomllib
import unittest
from unittest import mock

from dgvt import ingest, shotlist

SCRIPT = '''# Script: ingest test

## [B] Hook · 0:00-0:10

**Cue:** to camera

**Spoken:**

> hello and welcome to the ingest test.
'''

SAID = 'hello and welcome to the ingest test.'


def _words(text):
  return [{'w': w, 'start': i * 0.4, 'end': i * 0.4 + 0.3} for i, w in enumerate(text.split())]


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'needs ffmpeg')
class IngestTest(unittest.TestCase):
  """Runs ingest through to the takes draft, in a new-layout project, with Deepgram mocked."""

  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.root = pathlib.Path(self.tmp.name) / '2026-11-ingest-test'
    (self.root / 'source' / 'takes').mkdir(parents=True)
    (self.root / 'project.toml').write_text('[project]\nid = "2026-11-ingest-test"\ntitle = "Ingest test"\n')
    script = self.root / 'source' / '01-script.md'
    script.write_text(SCRIPT)
    self.shotlist = self.root / 'source' / '02-shotlist.toml'
    self.shotlist.write_text(shotlist.plan(script))
    clip = self.root / 'source' / 'takes' / 'face_take1.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=size=320x180:rate=30',
                    '-f', 'lavfi', '-i', 'sine=frequency=440', '-t', '3', '-shortest',
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(clip)], check=True)

  def tearDown(self):
    self.tmp.cleanup()

  def test_ingest_drafts_the_takes_file(self):
    data = shotlist.load(self.shotlist)
    work = self.root / 'build' / 'ingest'
    with mock.patch.object(ingest, 'deepgram_key', return_value='test-key'), \
         mock.patch.object(ingest, 'transcribe', return_value={'text': SAID, 'words': _words(SAID)}):
      clips = ingest.ingest(self.root / 'source' / 'takes', data, work)
    self.assertEqual(len(clips), 1)
    self.assertTrue((work / 'clips.json').is_file())
    takes = self.root / 'source' / '04-takes.toml'
    self.assertTrue(takes.is_file(), 'ingest should draft source/04-takes.toml')
    drafted = tomllib.loads(takes.read_text())
    self.assertIn('c01', drafted.get('clips', {}))
    self.assertEqual(drafted['clips']['c01']['file'], 'source/takes/face_take1.mp4')

  def test_a_second_ingest_keeps_the_reviewed_takes(self):
    data = shotlist.load(self.shotlist)
    work = self.root / 'build' / 'ingest'
    takes = self.root / 'source' / '04-takes.toml'
    takes.parent.mkdir(parents=True, exist_ok=True)
    takes.write_text('# reviewed\n')
    with mock.patch.object(ingest, 'deepgram_key', return_value='test-key'), \
         mock.patch.object(ingest, 'transcribe', return_value={'text': SAID, 'words': _words(SAID)}):
      ingest.ingest(self.root / 'source' / 'takes', data, work)
    self.assertEqual(takes.read_text(), '# reviewed\n')
    self.assertTrue((self.root / 'source' / '04-takes.draft.toml').is_file())


class BringInRecordingsTest(unittest.TestCase):
  def setUp(self):
    self.tmp = pathlib.Path(tempfile.mkdtemp())
    self.addCleanup(shutil.rmtree, self.tmp)
    self.original = self.tmp / 'elsewhere' / 'take 1.mov'
    self.original.parent.mkdir()
    self.original.write_bytes(b'recording' * 100)
    self.takes = self.tmp / 'project' / 'source' / 'takes'
    self.takes.mkdir(parents=True)
    self.link = self.takes / 'take 1.mov'
    self.link.symlink_to(self.original)

  def test_move_takes_the_original(self):
    ingest.bring_in_recordings(self.takes, move=True)
    self.assertFalse(self.original.exists())
    self.assertFalse(self.link.is_symlink())
    self.assertEqual(self.link.read_bytes(), b'recording' * 100)


if __name__ == '__main__':
  unittest.main()
