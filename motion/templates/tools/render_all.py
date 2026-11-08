#!/usr/bin/env python3
"""Render every preview listed in motion/templates/previews.json, then rebuild the gallery.

    python3 motion/templates/tools/render_all.py               # everything (about 15 minutes)
    python3 motion/templates/tools/render_all.py outro/        # only jobs whose name or template contains this
    python3 motion/templates/tools/render_all.py --only kinetic-stack-endscreen

Each job: {"template": "outro/kinetic-stack", "name": "kinetic-stack-endscreen",
           "vars": {...}, "still": 8}. name, vars and still are optional.
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
jobs = json.loads((HERE.parent / 'previews.json').read_text())
args = sys.argv[1:]
only = None
if args[:1] == ['--only']:
    only, args = args[1], args[2:]
needle = args[0] if args else ''

failed = []
for job in jobs:
    name = job.get('name') or ''
    if only and name != only and job['template'].split('/')[-1] != only:
        continue
    if needle and needle not in job['template'] and needle not in name:
        continue
    cmd = [sys.executable, str(HERE / 'render.py'), job['template']]
    if name:
        cmd += ['--name', name]
    if job.get('vars'):
        cmd += ['--vars', json.dumps(job['vars'])]
    if job.get('still') is not None:
        cmd += ['--still', str(job['still'])]
    r = subprocess.run(cmd, capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or ['(no output)'])[-1]
    print(last if r.returncode == 0 else f'FAILED {job["template"]} {name}: {r.stderr.strip()[-300:]}', flush=True)
    if r.returncode != 0:
        failed.append(job['template'] + (' ' + name if name else ''))

subprocess.run([sys.executable, str(HERE / 'gallery.py')])
if failed:
    print('failed:', ', '.join(failed))
    sys.exit(1)
