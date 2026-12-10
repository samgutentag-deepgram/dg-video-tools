#!/usr/bin/env python3
"""Render the option samples in motion/templates/options.json, for the overview page's modal.

    python3 motion/templates/tools/render_options.py            # every option sample
    python3 motion/templates/tools/render_options.py callout    # only templates whose name has this

Each option starts from its template's first 16:9 sample in previews.json and changes the vars it
lists. The stills land in renders/templates/<category>/options/<style>--<n>.png with a .json beside
them (label and vars), out of the gallery's way; the MOV and MP4 are dropped, only the still is used.
Then the gallery and the overview page are rebuilt.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent
OUT_ROOT = TEMPLATES.parent / 'renders' / 'templates'
needle = sys.argv[1] if len(sys.argv) > 1 else ''

previews = json.loads((TEMPLATES / 'previews.json').read_text())
options = {k: v for k, v in json.loads((TEMPLATES / 'options.json').read_text()).items() if not k.startswith('_')}
failed = []
for template, opts in options.items():
    if needle and needle not in template:
        continue
    base = next((j for j in previews if j['template'] == template), None)
    if base is None:
        print(f'skip {template}: no sample in previews.json')
        continue
    category, style = template.split('/')
    folder = OUT_ROOT / category / 'options'
    folder.mkdir(parents=True, exist_ok=True)
    for n, opt in enumerate(opts, 1):
        name = f'opt-{style}-{n}'
        variables = {**base.get('vars', {}), **opt.get('vars', {})}
        cmd = [sys.executable, str(HERE / 'render.py'), template, '--name', name, '--vars', json.dumps(variables)]
        still = opt.get('still', base.get('still'))
        if still is not None:
            cmd += ['--still', str(still)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print(f'FAILED {template} {opt["label"]}: {r.stderr.strip()[-300:]}', flush=True)
            failed.append(f'{template} {opt["label"]}')
            continue
        # keep the plain still, move it out of the gallery's folder, and drop the rest
        made = OUT_ROOT / category
        shutil.move(str(made / f'{name}.png'), folder / f'{style}--{n}.png')
        for leftover in made.glob(f'{name}*'):
            leftover.unlink()
        (folder / f'{style}--{n}.json').write_text(json.dumps({'template': template, 'label': opt['label'],
                                                               'vars': opt.get('vars', {})}, indent=2) + '\n')
        print(f'ok {template}: {opt["label"]}', flush=True)

subprocess.run([sys.executable, str(HERE / 'gallery.py')])
if failed:
    print('failed:', ', '.join(failed))
    sys.exit(1)
