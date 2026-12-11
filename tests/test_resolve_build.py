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


if __name__ == '__main__':
  unittest.main()
