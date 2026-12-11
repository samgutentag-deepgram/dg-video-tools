import contextlib
import io
import unittest

from dgvt.cli import newest_cut


def pick(names):
  with contextlib.redirect_stdout(io.StringIO()):
    return newest_cut(names)


class NewestCutTest(unittest.TestCase):
  def test_the_highest_version_wins(self):
    self.assertEqual(pick(['k s 16x9 v1', 'k s 16x9 v2', 'k s 16x9 v3']), 'k s 16x9 v3')

  def test_a_named_version_is_rendered(self):
    self.assertEqual(pick(['k s 16x9 v1', 'k s 16x9 v2-real']), 'k s 16x9 v2-real')
    self.assertEqual(pick(['k s 16x9 v1', 'k s 16x9 real']), 'k s 16x9 real')

  def test_the_placeholder_alone_is_never_rendered(self):
    self.assertIsNone(pick(['k s 16x9 v1', 'k s short hook']))


if __name__ == '__main__':
  unittest.main()
