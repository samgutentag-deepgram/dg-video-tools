#!/usr/bin/env python3
"""Render a template to an alpha MOV, then make its previews.

    python3 motion/templates/tools/render.py intro/glass-title
    python3 motion/templates/tools/render.py lower-third/glass-bar/vertical.html
    python3 motion/templates/tools/render.py intro/type-stack --vars '{"title":"Hi"}' --name my-take

Writes to motion/renders/templates/<category>/:
  <style>[-vertical].mov        ProRes 4444 with alpha, 29.97 fps: the file for Resolve
  <style>[-vertical].mp4        H.264 preview: over a dark and a light background side by side when the
                                clip has transparency, or once at full size when it fills the frame
  <style>[-vertical].png        transparent still at the template's most readable frame
  <style>[-vertical]-check.png  that still over dark and light, with the safe area drawn in
  <style>[-vertical].json       what was rendered and how, read by gallery.py

Only numpy, Pillow and ffmpeg, which are already installed. Telemetry stays off.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent
MOTION = TEMPLATES.parent
OUT_ROOT = MOTION / 'renders' / 'templates'
FPS = '30000/1001'

DARK = ((0x3A, 0x3D, 0x42), (0x22, 0x24, 0x28))
LIGHT = ((0xEE, 0xEB, 0xE5), (0xD2, 0xCE, 0xC6))
SHORTS_SAFE = (65, 270, 960, 1248)  # brand.toml [shorts] safe


def resolve(target):
    p = (TEMPLATES / target)
    if p.is_dir():
        p = p / 'index.html'
    if not p.exists():
        sys.exit(f'no such template: {p}')
    return p


def meta(html, name):
    m = re.search(rf'<meta name="{name}" content="([^"]*)"', html)
    return m.group(1) if m else None


def variables(html):
    m = re.search(r"data-composition-variables='(.*?)'>", html, re.S)
    return json.loads(m.group(1)) if m else []


def gradient(w, h, pair):
    top, bot = np.array(pair[0], float), np.array(pair[1], float)
    t = np.linspace(0, 1, h)[:, None, None]
    col = top * (1 - t) + bot * t
    return np.broadcast_to(col, (h, w, 3)).astype(np.float32)


def composite(rgba, bg):
    a = rgba[..., 3:4].astype(np.float32) / 255.0
    return (rgba[..., :3].astype(np.float32) * a + bg * (1 - a)).clip(0, 255).astype(np.uint8)


def probe(path):
    out = subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,pix_fmt,duration',
        '-of', 'json', str(path)])
    streams = json.loads(out)['streams']
    v = next(s for s in streams if s['codec_type'] == 'video')
    has_audio = any(s['codec_type'] == 'audio' for s in streams)
    return int(v['width']), int(v['height']), v.get('pix_fmt'), float(v.get('duration') or 0), has_audio


def fills_frame(mov):
    """True when no sampled frame is more than 1% see-through: a dark and a light background would
    look identical, so the preview shows the clip once. Measured at 4 fps on a small copy."""
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(mov), '-vf',
                                   'fps=4,scale=320:-2,format=rgba,alphaextract', '-f', 'rawvideo',
                                   '-pix_fmt', 'gray', '-'])
    w, h = probe(mov)[:2]
    a = np.frombuffer(raw, np.uint8).reshape(-1, round(h * 320 / w / 2) * 2 * 320)
    return bool(len(a)) and float((a < 250).mean(axis=1).max()) < 0.01


def previews(mov, base, still_at, vertical):
    w, h, pix, dur, has_audio = probe(mov)
    vertical = h > w  # draw the shorts safe rectangle on any portrait frame
    single = fills_frame(mov)
    # a clip that fills the frame shows once at full size; one with transparency shows twice at half size
    hw, hh = (w, h) if single else (w // 2, h // 2)
    bg_dark, bg_light = gradient(hw, hh, DARK), gradient(hw, hh, LIGHT)
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', str(mov), '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'],
                           stdout=subprocess.PIPE)
    enc_cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{hw if single else hw * 2}x{hh}',
               '-r', FPS, '-i', '-']
    if has_audio:
        enc_cmd += ['-i', str(mov), '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '160k']
    enc_cmd += ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'medium',
                '-movflags', '+faststart', str(base.with_suffix('.mp4'))]
    enc = subprocess.Popen(enc_cmd, stdin=subprocess.PIPE)
    frame_bytes = w * h * 4
    still_frame = round(still_at * 30000 / 1001)
    i, best = 0, None
    while True:
        buf = dec.stdout.read(frame_bytes)
        if len(buf) < frame_bytes:
            break
        rgba = np.frombuffer(buf, np.uint8).reshape(h, w, 4)
        if i == still_frame or best is None:
            best = rgba.copy()
        if single:
            row = composite(rgba, bg_dark)
        else:
            small = np.asarray(Image.fromarray(rgba, 'RGBA').resize((hw, hh), Image.LANCZOS))
            row = np.concatenate([composite(small, bg_dark), composite(small, bg_light)], axis=1)
        enc.stdin.write(row.tobytes())
        i += 1
    enc.stdin.close()
    enc.wait()
    dec.wait()
    if best is None:
        sys.exit('no frames decoded')

    Image.fromarray(best, 'RGBA').save(base.with_suffix('.png'))
    full_dark, full_light = gradient(w, h, DARK), gradient(w, h, LIGHT)
    pair = np.concatenate([composite(best, full_dark), composite(best, full_light)], axis=1)
    img = Image.fromarray(pair)
    d = ImageDraw.Draw(img)
    for ox in (0, w):
        if vertical:
            x0, y0, x1, y1 = SHORTS_SAFE
        else:
            x0, y0, x1, y1 = w * 0.1, h * 0.1, w * 0.9, h * 0.9  # title safe
        d.rectangle([ox + x0, y0, ox + x1, y1], outline=(0, 220, 255), width=2)
    img.save(base.parent / (base.name + '-check.png'))
    alpha_max = int(best[..., 3].max())
    return {'frames': i, 'width': w, 'height': h, 'pix_fmt': pix, 'has_audio': has_audio,
            'still_frame': still_frame, 'still_alpha_max': alpha_max, 'single': single}


def link_media(variables, tdir):
    """A variable that names a file outside the template (an absolute or ~ path, like a screenshot or
    a talking-head clip) is linked into <template>/media/ and passed as media/<name>, because the
    render only serves files from inside the template folder. media/ is gitignored."""
    out = {}
    for k, val in variables.items():
        if isinstance(val, str) and val.strip() and (val.startswith('/') or val.startswith('~')):
            src = Path(val).expanduser()
            if src.is_file():
                media = tdir / 'media'
                media.mkdir(exist_ok=True)
                tag = hashlib.sha1(str(src.resolve()).encode()).hexdigest()[:10]
                link = media / f'{tag}{src.suffix.lower()}'
                if not link.exists():
                    link.symlink_to(src.resolve())
                val = f'media/{link.name}'
        out[k] = val
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('template', help='e.g. intro/glass-title or lower-third/glass-bar/vertical.html')
    ap.add_argument('--vars', help='JSON object of variable overrides')
    ap.add_argument('--name', help='output name instead of the style name')
    ap.add_argument('--skip-render', action='store_true', help='reuse the MOV, rebuild previews only')
    ap.add_argument('--still', type=float, help='seconds for the PNG still, instead of the template meta')
    args = ap.parse_args()

    comp = resolve(args.template)
    tdir = comp.parent
    rel = tdir.relative_to(TEMPLATES)
    category, style = rel.parts[0], rel.parts[1]
    vertical = comp.name != 'index.html'
    html = comp.read_text()
    name = args.name or (style + ('-' + comp.stem if vertical else ''))
    out_dir = OUT_ROOT / category
    out_dir.mkdir(parents=True, exist_ok=True)
    base = out_dir / name
    mov = base.with_suffix('.mov')

    if args.vars:
        args.vars = json.dumps(link_media(json.loads(args.vars), tdir))
    cmd = ['npx', 'hyperframes', 'render', str(tdir), '--format', 'mov', '--fps', FPS, '--quiet', '-o', str(mov)]
    if vertical:
        cmd += ['-c', comp.name]
    if args.vars:
        cmd += ['--variables', args.vars]
    if not args.skip_render:
        env = dict(os.environ, HYPERFRAMES_NO_TELEMETRY='1')
        r = subprocess.run(cmd, cwd=MOTION, env=env)
        if r.returncode != 0 or not mov.exists():
            sys.exit(f'render failed: {comp}')

    still_at = args.still if args.still is not None else float(meta(html, 'still') or 1.5)
    info = previews(mov, base, still_at, vertical)
    shown = ['npx', 'hyperframes', 'render', f'templates/{rel}', '--format', 'mov', '--fps', FPS]
    if vertical:
        shown += ['-c', comp.name]
    shown += ['-o', f'renders/templates/{category}/{name}.mov']
    if args.vars:
        shown += ['--variables', f"'{json.dumps(json.loads(args.vars), separators=(',', ':'))}'"]
    record = {
        'category': category, 'style': style, 'name': name, 'composition': comp.name,
        'description': meta(html, 'description') or '', 'variables': variables(html),
        'overrides': json.loads(args.vars) if args.vars else {},
        'command': 'cd motion && ' + ' '.join(shown),
        **info,
    }
    base.with_suffix('.json').write_text(json.dumps(record, indent=2))
    print(f'ok {category}/{name}: {info["frames"]} frames, {info["width"]}x{info["height"]}, '
          f'{info["pix_fmt"]}, audio={info["has_audio"]}, still alpha max {info["still_alpha_max"]}')


if __name__ == '__main__':
    main()
