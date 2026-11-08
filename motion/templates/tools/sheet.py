#!/usr/bin/env python3
"""Contact sheet of a preview MP4, for checking motion at a glance (dark half only).

    python3 motion/templates/tools/sheet.py motion/renders/templates/intro/kinetic-type.mp4 out.png [count]
"""
import subprocess
import sys

src, out = sys.argv[1], sys.argv[2]
count = int(sys.argv[3]) if len(sys.argv) > 3 else 12
dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                     '-of', 'csv=p=0', src]).decode().strip())
fps = count / dur
cols = 4
rows = -(-count // cols)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf',
                f'crop=iw/2:ih:0:0,fps={fps:.4f},scale=480:-1,'
                f'tile={cols}x{rows}',
                '-frames:v', '1', out], check=True)
