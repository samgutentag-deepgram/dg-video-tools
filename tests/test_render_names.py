import pathlib
import tempfile
import unittest
from unittest import mock

from dgvt import render


def fake_ffmpeg(cmd):
  target = pathlib.Path(cmd[-1])
  if target.exists():
    raise AssertionError(f'ffmpeg asked to overwrite {target}')
  target.write_bytes(b'encoded')


class PlaceholderNames(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.dir = pathlib.Path(self.tmp.name)
    self.card = self.dir / 'card.png'
    self.card.write_bytes(b'card one')
    self.mov = self.dir / '01_C01_face.mov'
    patcher = mock.patch.object(render, 'run', side_effect=fake_ffmpeg)
    self.ffmpeg = patcher.start()
    self.addCleanup(patcher.stop)
    self.addCleanup(self.tmp.cleanup)

  def encode(self):
    return render._encode(self.card, None, 3.0, '24', self.mov)

  def test_first_render_uses_the_plain_name(self):
    self.assertEqual(self.encode(), ('new', self.mov))

  def test_unchanged_inputs_reuse_the_file(self):
    self.encode()
    self.assertEqual(self.encode(), ('same', self.mov))
    self.assertEqual(self.ffmpeg.call_count, 1)

  def test_changed_inputs_never_overwrite_the_old_file(self):
    self.encode()
    self.card.write_bytes(b'card two')
    status, path = self.encode()
    self.assertEqual((status, path.name), ('changed', '01_C01_face.r2.mov'))
    self.assertEqual(self.mov.read_bytes(), b'encoded')
    self.card.write_bytes(b'card three')
    self.assertEqual(self.encode()[1].name, '01_C01_face.r3.mov')

  def test_going_back_to_old_inputs_reuses_the_old_file(self):
    self.encode()
    self.card.write_bytes(b'card two')
    self.encode()
    self.card.write_bytes(b'card one')
    self.assertEqual(self.encode(), ('same', self.mov))

  def test_an_unstamped_file_is_left_alone(self):
    self.mov.write_bytes(b'from an older dgvt')
    status, path = self.encode()
    self.assertEqual((status, path.name), ('changed', '01_C01_face.r2.mov'))
    self.assertEqual(self.mov.read_bytes(), b'from an older dgvt')


if __name__ == '__main__':
  unittest.main()
