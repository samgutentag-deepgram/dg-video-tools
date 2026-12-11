"""Fonts and material images from deepgram.com, for the motion templates and stills.

`dgvt site` reads the live site's stylesheets for the Perfektta headline font and its pages for
the paper and stone shapes, and saves them into brand/site/ (kept out of git, like the kit
textures). File names on the site carry a build hash, so this looks them up each run.

  brand/site/fonts/Perfektta-SemiBold.woff2, Perfektta-Regular.woff2
  brand/site/shapes/<name>.png      transparent cutouts: block_paper, column_03, rock_06, ...
"""
import re
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from .config import BRAND_DIR

SITE = 'https://deepgram.com'
PAGES = ['/', '/product/text-to-speech', '/product/voice-agents', '/product/speech-to-text', '/pricing']
SITE_DIR = BRAND_DIR / 'site'
FONTS = {'Perfektta_SemiBold': 'Perfektta-SemiBold.woff2', 'Perfektta_Regular': 'Perfektta-Regular.woff2'}


def _get(url):
  req = urllib.request.Request(url, headers={'User-Agent': 'dgvt (dg-video-tools)'})
  with urllib.request.urlopen(req, timeout=30) as r:
    return r.read()


def fetch():
  pages = []
  for page in PAGES:
    try:
      pages.append(_get(SITE + page).decode('utf-8', 'replace'))
    except OSError as e:
      print(f'  skipped {page}: {e}')
  if not pages:
    raise SystemExit(f'Could not reach {SITE}.')
  html = '\n'.join(pages)
  done = []

  (SITE_DIR / 'fonts').mkdir(parents=True, exist_ok=True)
  css = '\n'.join(_get(SITE + u).decode('utf-8', 'replace')
                  for u in sorted(set(re.findall(r'/_next/static/chunks/[^"?]+\.css', html))))
  for stem, name in FONTS.items():
    m = re.search(rf'/_next/static/media/{stem}[^)"?]*\.woff2', css + html) or \
        re.search(rf'\.\./media/({stem}[^)"?]*\.woff2)', css)
    if not m:
      raise SystemExit(f'{stem}: not found in the site stylesheets. The site may have changed fonts.')
    path = m.group(0) if m.group(0).startswith('/') else f'/_next/static/media/{m.group(1)}'
    out = SITE_DIR / 'fonts' / name
    out.write_bytes(_get(SITE + path))
    done.append(out)

  (SITE_DIR / 'shapes').mkdir(parents=True, exist_ok=True)
  shapes = sorted(set(re.findall(r'/(?:paper-shapes|artifacts)/[A-Za-z0-9_]+\.avif', html)))
  shapes = sorted({re.sub(r'-(sm|md)\.avif$', '.avif', s) for s in shapes})
  with tempfile.TemporaryDirectory() as tmp:
    for rel in shapes:
      src = Path(tmp) / Path(rel).name
      src.write_bytes(_get(SITE + rel))
      out = SITE_DIR / 'shapes' / f'{src.stem}.png'
      # sips keeps the alpha and ships with macOS; Pillow here has no AVIF decoder
      subprocess.run(['sips', '-s', 'format', 'png', str(src), '--out', str(out)], check=True, capture_output=True)
      done.append(out)
  return done
