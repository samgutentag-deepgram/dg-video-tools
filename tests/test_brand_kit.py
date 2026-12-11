"""dgvt takes its brand from the brand-kit/ submodule (samgutentag-deepgram/devrel-brand-kit)."""
import json
import pathlib
import re
import subprocess
import tempfile
import tomllib
import unittest
import zipfile
from unittest import mock

from dgvt import brand_pack, config, doctor

ROOT = pathlib.Path(__file__).resolve().parent.parent
KIT = ROOT / 'brand-kit'


def kit_palette():
  return tomllib.loads((KIT / 'tokens' / 'tokens.toml').read_text())['palette']


class KitCheckout(unittest.TestCase):
  def test_kit_is_pinned_to_a_release_tag(self):
    tag = subprocess.run(['git', '-C', str(KIT), 'describe', '--tags', '--exact-match'],
                         capture_output=True, text=True)
    self.assertEqual(tag.returncode, 0, 'brand-kit is not checked out at a tag')
    self.assertRegex(tag.stdout.strip(), r'^v\d+\.\d+\.\d+$')

  def test_palette_comes_from_the_kit(self):
    self.assertEqual(config.load_brand()['palette'], kit_palette())
    self.assertNotIn('[palette]\n', (ROOT / 'brand' / 'brand.toml').read_text())

  def test_fonts_and_logo_resolve_into_the_kit(self):
    brand = config.load_brand()
    for key in brand['fonts']:
      path = pathlib.Path(brand['font_path'](key))
      self.assertTrue(path.is_file(), path)
      self.assertEqual(path.resolve().parent, (KIT / 'fonts').resolve())
    for key in brand['logo']:
      self.assertEqual(pathlib.Path(brand['logo_path'](key)).resolve().parent, (KIT / 'logo').resolve())

  def test_motion_templates_take_colors_from_the_kit(self):
    # kit.css imports the kit's colors.css; kit.js reads PALETTE from those variables. No template
    # (retired ones and the parked waveform aside) carries its own copy of a brand hex.
    for assets in ('motion/templates/assets', 'motion/collage/assets', 'motion/code-popover/assets'):
      self.assertTrue((ROOT / assets / 'tokens' / 'colors.css').is_file(), f'{assets}/tokens should link to brand-kit/tokens')
    css = (ROOT / 'motion' / 'templates' / 'assets' / 'kit.css').read_text()
    self.assertIn("@import url('tokens/colors.css');", css)
    hexes = '|'.join(v.lstrip('#') for v in kit_palette().values() if v.upper() not in ('#000000', '#FFFFFF'))
    pattern = re.compile(rf'#({hexes})\b', re.I)
    found = []
    for folder in ('motion/templates', 'motion/collage', 'motion/code-popover'):
      for path in (ROOT / folder).rglob('*'):
        rel = path.relative_to(ROOT).as_posix()
        if (path.suffix not in ('.css', '.js', '.html', '.py') or '/retired/' in rel or 'node_modules' in rel
            or '/assets/' in rel and path.is_symlink() or not path.is_file() or 'assets/tokens/' in rel
            or rel.endswith('gsap.min.js')):
          continue
        found += [f'{rel}: {m.group(0)}' for m in pattern.finditer(path.read_text(errors='ignore'))]
    self.assertEqual(found, [])

class Pack(unittest.TestCase):
  def setUp(self):
    tmp = tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    self.root = pathlib.Path(tmp.name)
    self.kit = self.root / 'brand-kit'
    (self.kit / 'tokens').mkdir(parents=True)
    (self.kit / 'tokens' / 'tokens.toml').write_text('')
    (self.kit / 'scripts').mkdir()
    (self.kit / 'scripts' / 'media').write_text((KIT / 'scripts' / 'media').read_text())
    (self.kit / 'media.toml').write_text('repo = "x/y"\nrelease = "media-test"\nasset = "m.zip"\n'
                                         '[folders]\ntextures = "a.png"\nmusic = "music.toml"\n')
    (self.root / 'brand').mkdir()
    for name, value in {'BRAND': self.root / 'brand', 'KIT': self.kit, 'MEDIA': self.kit / 'media',
                        'MANIFEST': self.kit / 'media' / 'pack.json'}.items():
      patcher = mock.patch.object(brand_pack, name, value)
      patcher.start()
      self.addCleanup(patcher.stop)

  def zip(self):
    path = self.root / 'm.zip'
    with zipfile.ZipFile(path, 'w') as z:
      z.writestr('media/textures/a.png', 'png')
      z.writestr('media/music/music.toml', '')
      z.writestr('media/pack.json', json.dumps({'release': 'media-test', 'files': 2, 'bytes': 3,
                                                'folders': ['textures', 'music']}))
    return path

  def test_fetch_links_media_into_brand(self):
    manifest = brand_pack.fetch(self.zip())
    self.assertEqual(manifest['release'], 'media-test')
    link = self.root / 'brand' / 'textures'
    self.assertTrue(link.is_symlink())
    self.assertEqual(str(link.readlink()), '../brand-kit/media/textures')
    self.assertEqual(brand_pack.status()[0], {'textures': True, 'music': True})

  def test_existing_folders_are_left_alone(self):
    own = self.root / 'brand' / 'music'
    own.mkdir()
    (own / 'music.toml').write_text('# mine')
    brand_pack.fetch(self.zip())
    self.assertFalse(own.is_symlink())
    self.assertEqual((own / 'music.toml').read_text(), '# mine')

  def test_missing_kit_says_how_to_fix(self):
    (self.kit / 'tokens' / 'tokens.toml').unlink()
    with mock.patch.object(brand_pack.subprocess, 'run',
                           return_value=subprocess.CompletedProcess([], 128, '', 'denied')):
      with self.assertRaisesRegex(SystemExit, 'devrel-brand-kit'):
        brand_pack.init_kit()
    self.assertFalse(doctor._kit()['ok'])


if __name__ == '__main__':
  unittest.main()
