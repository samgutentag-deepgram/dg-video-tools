#!/usr/bin/env python3
"""Render the loaded samples in motion/templates/options.json, for the overview page's modal.

    python3 motion/templates/tools/render_options.py            # every template
    python3 motion/templates/tools/render_options.py callout    # only templates whose name has this

Each template gets one loaded still (its first 16:9 sample in previews.json, plus the vars that
turn every detail on). measure_details.mjs then finds each feature's box in headless Chrome: the
elements that go away or change when that feature alone is off. The still and a .json with the
boxes land in renders/templates/<category>/options/ (<style>--loaded.png and
<style>--loaded.json), out of the gallery's way; the MOV and MP4 are dropped. Three renders run at
a time. Then the gallery and the overview page are rebuilt.
"""
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent
OUT_ROOT = TEMPLATES.parent / 'renders' / 'templates'
WORKERS = 3


def render(template, variables, still, name, dest):
    """One still into dest; None when it worked, else the error tail."""
    category = template.split('/')[0]
    cmd = [sys.executable, str(HERE / 'render.py'), template, '--name', name, '--vars', json.dumps(variables)]
    if still is not None:
        cmd += ['--still', str(still)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    made = OUT_ROOT / category
    try:
        if r.returncode != 0:
            return (r.stderr or r.stdout).strip()[-300:]
        shutil.move(str(made / f'{name}.png'), dest)
        return None
    finally:
        for leftover in made.glob(f'{name}*'):
            leftover.unlink()


def main():
    needle = sys.argv[1] if len(sys.argv) > 1 else ''
    previews = json.loads((TEMPLATES / 'previews.json').read_text())
    specs = {k: v for k, v in json.loads((TEMPLATES / 'options.json').read_text()).items() if not k.startswith('_')}
    jobs, metas = [], []
    for template, spec in specs.items():
        if needle and needle not in template:
            continue
        base = next((j for j in previews if j['template'] == template), None)
        if base is None:
            print(f'skip {template}: no sample in previews.json')
            continue
        category, style = template.split('/')
        folder = OUT_ROOT / category / 'options'
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob(f'{style}--*'):
            old.unlink()
        loaded = {**base.get('vars', {}), **spec.get('vars', {})}
        still = spec.get('still', base.get('still'))
        jobs.append((template, 'loaded', loaded, still, f'opt-{style}-loaded', folder / f'{style}--loaded.png'))
        if still is None:
            m = re.search(r'<meta name="still" content="([^"]*)"', (TEMPLATES / template / 'index.html').read_text())
            still = float(m.group(1)) if m else 1.5
        metas.append({'key': template, 'template': template, 'vars': loaded, 'still': still,
                      'features': spec['features'], 'out': str(folder / f'{style}--loaded.json')})

    failed = []

    def run(job):
        template, label, variables, still, name, dest = job
        error = render(template, variables, still, name, dest)
        print(f'{"FAILED" if error else "ok"} {template}: {label}{": " + error if error else ""}', flush=True)
        if error:
            failed.append(f'{template} {label}')

    with ThreadPoolExecutor(WORKERS) as pool:
        list(pool.map(run, jobs))
    # where each feature sits in the loaded still
    measured = subprocess.run(['node', str(HERE / 'measure_details.mjs')], input=json.dumps(metas),
                              capture_output=True, text=True)
    sys.stderr.write(measured.stderr)
    marks = {r['key']: r['marks'] for r in json.loads(measured.stdout)} if measured.returncode == 0 else {}
    if measured.returncode != 0:
        failed.append('measure_details')
    for meta in metas:
        Path(meta['out']).write_text(json.dumps({'template': meta['template'], 'vars': meta['vars'], 'still': meta['still'],
                                                 'marks': marks.get(meta['key'], [])}, indent=2) + '\n')
    subprocess.run([sys.executable, str(HERE / 'gallery.py')])
    if failed:
        print('failed:', ', '.join(failed))
        sys.exit(1)


if __name__ == '__main__':
    main()
