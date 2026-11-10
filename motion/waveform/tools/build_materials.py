#!/usr/bin/env python3
"""Cut the material swatches out of the official assets and write dg-materials.js.

    python3 motion/waveform/tools/build_materials.py [path/to/brand-kit.pdf]

The 2026 brand starter kit, page 14 ("Material palette"), shows eight materials as cards in a
4 x 2 grid: paper, clay, stone, bakelite, vinyl, copper, aluminum, glass. This finds that grid
image inside the PDF, takes a crop from the middle of each object (so no edges or shadows come
along) and embeds the crops as base64 JPEGs, so the waveform needs no image files on a website.
Glass is drawn in code, so its card is skipped.

Where an official render shows the material bigger, that wins over the kit: the carved
waveform slabs in the Speak entrance video (bakelite, aluminum, clay, stone, dark stone) and
the LinkedIn stone banner. Only flat, bar-free areas of each slab are cut, then stacked.
These are PLACEHOLDERS until design sends real textures (see the design ask).

Needs pdfimages (poppler), numpy and Pillow.
"""
import base64
import io
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'dg-materials.js'
DEFAULT_PDF = Path.home() / 'VideoContent/brand-official/06-brand-kit/Deepgram brand starter kit 2026.pdf'
PAGE = 14
NAMES = ['paper', 'clay', 'stone', 'bakelite', 'vinyl', 'copper', 'aluminum', 'glass']
# fraction of each object's bounding box to keep: (left, top, right, bottom). Paper and stone
# have torn corners and a cast shadow low on the left, so their crops sit higher and tighter.
CROP = {
    'paper': (0.24, 0.08, 0.80, 0.70),
    'stone': (0.18, 0.10, 0.82, 0.78),
}
DEFAULT_CROP = (0.18, 0.12, 0.82, 0.88)


BRAND = Path.home() / 'VideoContent/brand-official'
ENTRY = BRAND / '03-speak-entrance/Deepgram-Entry-Experience.mp4'
STONE_BANNER = BRAND / '06-brand-kit/Header/Employee_LinkedIn_AccountBanner_Stone_Waveform_1583x396.png'
# name: (source, seconds into the video or None for a still, [(x0, y0, x1, y1), ...])
OFFICIAL = {
    'bakelite': (ENTRY, 120, [(260, 94, 650, 145), (160, 300, 640, 348)]),
    'aluminum': (ENTRY, 111, [(440, 32, 840, 88), (340, 297, 820, 337)]),
    'clay': (ENTRY, 115, [(400, 928, 700, 955)]),
    'stone': (STONE_BANNER, None, [(1150, 280, 2050, 400)]),
    'dark-stone': (ENTRY, 120, [(1870, 702, 2290, 765), (1860, 898, 2290, 936)]),
}


def official(name):
    src, t, boxes = OFFICIAL[name]
    if not src.exists():
        return None
    if t is None:
        im = Image.open(src).convert('RGB')
    else:
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', str(src),
                                       '-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'])
        im = Image.open(io.BytesIO(raw)).convert('RGB')
    parts = [im.crop(b) for b in boxes]
    w = min(p.width for p in parts)
    parts = [p.resize((w, round(p.height * w / p.width))) for p in parts]
    if len(parts) > 1:
        # the strips sit above and below the bars, under different light: match their per-column
        # color, which evens out both the overall level and the left-to-right falloff so the stack doesn't show a band where they meet
        arrs = [np.asarray(p).astype(float) for p in parts]
        cols = [a.mean(axis=0) for a in arrs]
        col_target = np.mean(cols, axis=0)
        parts = [Image.fromarray(np.clip(a * (col_target / np.maximum(c, 1))[None], 0, 255).astype(np.uint8))
                 for a, c in zip(arrs, cols)]
    out = Image.new('RGB', (w, sum(p.height for p in parts)))
    y = 0
    for p in parts:
        out.paste(p, (0, y))
        y += p.height
    return out, f'{src.name}' + (f' @ {t}s' if t is not None else '')


def runs(mask, min_len=50):
    out, start = [], None
    for i, on in enumerate(mask):
        if on and start is None:
            start = i
        elif not on and start is not None:
            out.append((start, i))
            start = None
    if start is not None:
        out.append((start, len(mask)))
    return [r for r in out if r[1] - r[0] >= min_len]


def find_grid(images):
    """The page image whose near-white cards fall into 4 columns and 2 rows."""
    for path in images:
        im = Image.open(path).convert('RGB')
        a = np.asarray(im).astype(int)
        white = a.min(axis=2) > 225
        cols, rows = runs(white.mean(axis=0) > 0.3), runs(white.mean(axis=1) > 0.3)
        if len(cols) == 4 and len(rows) == 2:
            return im, a, cols, rows
    sys.exit(f'no 4 x 2 material grid found on page {PAGE}')


def object_box(a, x0, y0, x1, y1):
    """Bounding box of whatever differs from the card's own background."""
    t = a[y0:y1, x0:x1]
    bg = np.median(t.reshape(-1, 3), axis=0)
    ys, xs = np.where(np.abs(t - bg).sum(axis=2) > 40)
    if not len(xs):
        sys.exit('empty material card')
    return x0 + xs.min(), y0 + ys.min(), x0 + xs.max(), y0 + ys.max()


def main():
    pdf = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PDF
    if not pdf.exists():
        sys.exit(f'brand kit not found: {pdf}')
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['pdfimages', '-f', str(PAGE), '-l', str(PAGE), '-j', str(pdf), f'{tmp}/p'],
                       check=True, stderr=subprocess.DEVNULL)
        images = sorted(Path(tmp).glob('p-*.jpg'))
        im, a, cols, rows = find_grid(images)

    swatches = {}
    for k, name in enumerate(NAMES):
        if name == 'glass':
            continue
        (cx0, cx1), (cy0, cy1) = cols[k % 4], rows[k // 4]
        # skip the label pill at the top of the card, and paper's footnote at the bottom
        bottom = cy0 + int((cy1 - cy0) * 0.86) if name == 'paper' else cy1 - 20
        x0, y0, x1, y1 = object_box(a, cx0 + 20, cy0 + 80, cx1 - 20, bottom)
        w, h = x1 - x0, y1 - y0
        l, t, r, b = CROP.get(name, DEFAULT_CROP)
        crop = im.crop((int(x0 + w * l), int(y0 + h * t), int(x0 + w * r), int(y0 + h * b)))
        swatches[name] = (crop, 'brand kit p14')
    for name in OFFICIAL:
        got = official(name)
        if got:
            swatches[name] = got

    enc = {}
    for name, (crop, src) in swatches.items():
        buf = io.BytesIO()
        crop.save(buf, 'JPEG', quality=86)
        enc[name] = (crop.size, base64.b64encode(buf.getvalue()).decode(), src)
        print(f'{name:10s} {crop.size[0]}x{crop.size[1]}  {len(buf.getvalue()) // 1024:3d} KB  {src}')

    lines = [
        '// Generated by tools/build_materials.py from the official assets. PLACEHOLDER textures:',
        '// crops of renders, not source textures. Do not edit by hand: rerun the script.',
        '(function (root) {',
        '  const S = {',
    ]
    for name, ((w, h), b64, src) in enc.items():
        lines.append(f"    '{name}': {{ w: {w}, h: {h}, from: '{src}', src: 'data:image/jpeg;base64,{b64}' }},")
    lines += [
        '  }',
        '  root.DG_MATERIAL_SWATCHES = S',
        "  if (typeof module === 'object' && module.exports) module.exports = S",
        "})(typeof window !== 'undefined' ? window : globalThis)",
        '',
    ]
    OUT.write_text('\n'.join(lines))
    print(f'wrote {OUT} ({OUT.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
