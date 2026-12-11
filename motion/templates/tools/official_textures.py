#!/usr/bin/env python3
"""Put the official Voice Textures (Speak 2026 Figma library) into brand/textures.

    python3 motion/templates/tools/official_textures.py

Reads ~/VideoContent/brand-official/08-figma-assets/voice-textures/ (4 images A to D, 5 colorways
each, 1920x1080) and writes, for every one, <name>-wide.png (16:9) and <name>.png (cut to 9:16):

  new names   a-pink, a-teal, a-amber, a-green, a-rose, b-pink ... d-rose
  old names   purple, violet, magenta, teal, mint, green, amber, dusk, each a copy of the official
              texture nearest in color, so previews.json, brand.toml and shorts settings keep working

brand/textures is gitignored: these are Deepgram's images. `python3 -m dgvt textures` writes the old
brand-kit PDF cuts over the old names, so rerun this script after it.
"""
import sys
from pathlib import Path

from PIL import Image

SOURCE = Path('~/VideoContent/brand-official/08-figma-assets/voice-textures').expanduser()
OUT = Path(__file__).resolve().parents[3] / 'brand' / 'textures'
COLORS = {1: 'pink', 2: 'teal', 3: 'amber', 4: 'green', 5: 'rose'}
# old felt name -> official texture with the nearest average color (measured 2026-11-10)
OLD = {'purple': 'd-pink', 'violet': 'c-pink', 'magenta': 'a-pink', 'teal': 'b-teal',
       'mint': 'd-teal', 'green': 'd-green', 'amber': 'd-amber', 'dusk': 'a-rose'}
VERTICAL = (1080, 1920)


def cut(image, frame):
    scale = max(frame[0] / image.width, frame[1] / image.height)
    image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
    left, top = (image.width - frame[0]) // 2, (image.height - frame[1]) // 2
    return image.crop((left, top, left + frame[0], top + frame[1]))


def main():
    if not SOURCE.is_dir():
        sys.exit(f'no official textures at {SOURCE}')
    OUT.mkdir(parents=True, exist_ok=True)
    made = {}
    for path in sorted(SOURCE.glob('voice-texture-*-style*.*')):
        letter, style = path.stem.replace('voice-texture-', '').split('-style')
        name = f'{letter}-{COLORS[int(style)]}'
        image = Image.open(path).convert('RGB')
        made[name] = image
    if len(made) != 20:
        sys.exit(f'expected 20 official textures, found {len(made)} in {SOURCE}')
    for name, image in list(made.items()) + [(old, made[new]) for old, new in OLD.items()]:
        cut(image, (1920, 1080)).save(OUT / f'{name}-wide.png')
        cut(image, VERTICAL).save(OUT / f'{name}.png')
    print(f'{len(made)} official textures and {len(OLD)} old names -> {OUT}')


if __name__ == '__main__':
    main()
