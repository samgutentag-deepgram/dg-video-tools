#!/usr/bin/env python3
"""Put the official props, paper shapes and logo animation into brand/official.

    python3 motion/templates/tools/official_assets.py

Reads ~/VideoContent/brand-official/ (08-figma-assets from the Speak 2026 Figma library, and
01-logo-animation from Mac's render) and writes brand/official/, which templates reach as
assets/official/:

  artifacts/<file>.png   the Figma "Artifacts" props (globe, block, soundbar, subjects), as exported
  paper/<file>.png       the Figma paper textures and shapes, as exported (3000x1700 canvases)
  shapes/<name>.png      every prop and paper shape cut tight to its own edges, so it can be placed by
                         size: column-01 to column-04, rock-a1 ... rock-b10 (one per rock on the two
                         sheets), globe-<material>, block-<material>, soundbar-<material>, and the
                         subjects (speaker-clay, trophy-vinyl, ...)
  avatars/<voice>.png    the 17 voice agent avatars (Figma "Voice Avatars" and the storyboard row), cut tight
                         and capped at 1200 px; voices.json maps each voice to its tile color
  logo/logo-white.webm   Mac's logo animation (white wordmark, alpha) as VP9 with alpha, which Chrome
                         and so HyperFrames can play; logo/logo-sting.wav is its sound

brand/official is gitignored: these are Deepgram's files. Needs ffmpeg with libvpx-vp9.
"""
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import numpy as np
from PIL import Image

OFFICIAL = Path('~/VideoContent/brand-official').expanduser()
FIGMA = OFFICIAL / '08-figma-assets'
LOGO = OFFICIAL / '01-logo-animation' / 'render' / 'Deepgram - Logo Animation (white alpha).mov'
OUT = Path(__file__).resolve().parents[3] / 'brand' / 'official'
PALETTE = tomllib.loads((Path(__file__).resolve().parents[3] / 'brand-kit' / 'tokens' / 'tokens.toml').read_text())['palette']

# Tile and progress color per voice, from the Speak 2026 file's variables (08-figma-assets/notes.md)
VOICES = {
    'colin': PALETTE['bakelite'], 'gemma': PALETTE['bakelite'],
    'alexis': PALETTE['led'], 'brittany': PALETTE['led'],
    'haley': PALETTE['brass'], 'kit': PALETTE['brass'], 'sean': PALETTE['brass'], 'sienna': PALETTE['brass'],
    'kai': PALETTE['glass'], 'miles': PALETTE['glass'], 'cliff': PALETTE['glass'], 'brooke': PALETTE['glass'],
    'meena': PALETTE['fuchsia'], 'bree': PALETTE['fuchsia'],
    'cole': PALETTE['clay'], 'hannah': PALETTE['clay'],
    'heather': PALETTE['phosphor'],
}


def trim(image, pad=8):
    box = image.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()
    if not box:
        return image
    l, t, r, b = box
    return image.crop((max(0, l - pad), max(0, t - pad), min(image.width, r + pad), min(image.height, b + pad)))


def pieces(image, step=6, min_area=60):
    """Split a sprite sheet into its separate cutouts: label connected alpha on a small copy."""
    alpha = np.asarray(image.getchannel('A'))[::step, ::step] > 24
    h, w = alpha.shape
    seen = np.zeros_like(alpha)
    boxes = []
    for y0 in range(h):
        for x0 in range(w):
            if not alpha[y0, x0] or seen[y0, x0]:
                continue
            stack, xs, ys = [(y0, x0)], [], []
            seen[y0, x0] = True
            while stack:
                y, x = stack.pop()
                xs.append(x)
                ys.append(y)
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and alpha[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
            if len(xs) >= min_area:
                boxes.append((min(xs) * step, min(ys) * step, (max(xs) + 1) * step, (max(ys) + 1) * step))
    # reading order: top to bottom by row, then left to right
    boxes.sort(key=lambda b: (round(b[1] / 300), b[0]))
    return [trim(image.crop(b)) for b in boxes]


def main():
    if not FIGMA.is_dir():
        sys.exit(f'no Figma exports at {FIGMA}')
    for sub in ('artifacts', 'paper'):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
        for f in sorted((FIGMA / sub).glob('*.png')):
            shutil.copy2(f, OUT / sub / f.name)
    shapes = OUT / 'shapes'
    shapes.mkdir(exist_ok=True)
    count = 0
    for i in range(1, 5):
        trim(Image.open(FIGMA / 'paper' / f'paper-shape-column-0{i}.png').convert('RGBA')).save(shapes / f'column-0{i}.png')
        count += 1
    for sheet in ('a', 'b'):
        img = Image.open(FIGMA / 'paper' / f'paper-shape-rock-sheet-{sheet}.png').convert('RGBA')
        for n, piece in enumerate(pieces(img), 1):
            piece.save(shapes / f'rock-{sheet}{n}.png')
            count += 1
    for f in sorted((FIGMA / 'artifacts').glob('*.png')):
        name = f.stem.replace('artifact-', '').replace('subject-', '')
        trim(Image.open(f).convert('RGBA')).save(shapes / f'{name}.png')
        count += 1
    # voice agent avatars: the same image serves the card tile and the name pill's round icon
    avatars = OUT / 'avatars'
    avatars.mkdir(exist_ok=True)
    n_av = 0
    for f in sorted((FIGMA / 'voice-agent-card' / 'avatars').glob('avatar-*.png')):
        if 'source' in f.stem:
            continue
        img = trim(Image.open(f).convert('RGBA'))
        img.thumbnail((1200, 1200), Image.LANCZOS)
        img.save(avatars / f'{f.stem.replace("avatar-", "")}.png')
        n_av += 1
    (avatars / 'voices.json').write_text(json.dumps(VOICES, indent=2) + '\n')
    logo = OUT / 'logo'
    logo.mkdir(exist_ok=True)
    if LOGO.exists():
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(LOGO), '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p',
                        '-b:v', '2M', '-auto-alt-ref', '0', '-an', str(logo / 'logo-white.webm')], check=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(LOGO), '-vn', '-c:a', 'pcm_s16le',
                        str(logo / 'logo-sting.wav')], check=True)
    else:
        print(f'no logo animation at {LOGO}; skipped logo/')
    print(f'props, paper, {count} shapes, {n_av} avatars and the logo animation -> {OUT}')


if __name__ == '__main__':
    main()
