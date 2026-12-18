import unittest

from dgvt import resolve_build as rb


class FakeManager:
  def __init__(self, names):
    self.names = set(names)
    self.closed = []

  def GetCurrentProject(self):
    return None

  def CloseProject(self, project):
    self.closed.append(project)

  def DeleteProject(self, name):
    if name in self.names:
      self.names.remove(name)
      return True
    return False


class FakeResolve:
  def __init__(self, names):
    self.manager = FakeManager(names)

  def GetProjectManager(self):
    return self.manager


class FreshTest(unittest.TestCase):
  def test_fresh_deletes_the_project_named_after_its_folder(self):
    resolve = FakeResolve(['2026-11-kit-sampler'])
    rb.delete_project(resolve, '2026-11-kit-sampler', folder='2026-11-kit-sampler')
    self.assertEqual(resolve.manager.names, set())

  def test_fresh_still_deletes_an_old_layout_project(self):
    resolve = FakeResolve(['svt 01 kit-sampler'])
    rb.delete_project(resolve, 'svt 01 kit-sampler')
    self.assertEqual(resolve.manager.names, set())

  def test_fresh_never_deletes_a_project_dgvt_did_not_make(self):
    resolve = FakeResolve(['My wedding edit'])
    with self.assertRaises(SystemExit):
      rb.delete_project(resolve, 'My wedding edit', folder='2026-11-kit-sampler')
    self.assertEqual(resolve.manager.names, {'My wedding edit'})



class BugSpansTest(unittest.TestCase):
  def test_whole_cut_without_logos(self):
    self.assertEqual(rb.bug_spans(1000, []), [(0, 1000)])

  def test_gaps_over_title_and_end_card(self):
    self.assertEqual(rb.bug_spans(1000, [(900, 1000), (100, 220)]), [(0, 100), (220, 900)])

  def test_overlapping_logos_and_slivers(self):
    # two logo spans that overlap make one gap; a 1-frame sliver between them is dropped
    self.assertEqual(rb.bug_spans(500, [(0, 50), (40, 120), (121, 200)]), [(200, 500)])


class OwnLogoTest(unittest.TestCase):
  def test_which_graphics_keep_their_own_logo(self):
    from dgvt import graphics
    for t in ('intro/title-card', 'outro/brand-card', 'extra/showcase', graphics.OFFICIAL_INTRO):
      self.assertTrue(graphics.own_logo(t), t)
    for t in ('popover/callout', 'extra/chapter-card', 'extra/steps'):
      self.assertFalse(graphics.own_logo(t), t)



if __name__ == '__main__':
  unittest.main()
