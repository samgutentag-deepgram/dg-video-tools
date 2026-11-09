#!/usr/bin/env python3
"""Per-frame alpha coverage of a transition MOV: the share of fully opaque pixels.
A transition should reach 100% around its midpoint so the cut underneath is hidden.

    python3 motion/templates/tools/coverage.py motion/renders/templates/transition/felt-wipe.mov
"""
import json
import subprocess
import sys

import numpy as np

src = sys.argv[1]
info = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                           'stream=width,height', '-of', 'json', src]))['streams'][0]
w, h = info['width'] // 4, info['height'] // 4
raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', src, '-vf', f'scale={w}:{h}:flags=neighbor',
                               '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'])
frames = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 4)
cov = [(f[..., 3] >= 250).mean() for f in frames]
full = [i for i, c in enumerate(cov) if c >= 0.999]
print(' '.join(f'{c * 100:.0f}' for c in cov))
print(f'full cover on frames {full[0]}-{full[-1]} of {len(cov)}' if full else 'never fully covered')
