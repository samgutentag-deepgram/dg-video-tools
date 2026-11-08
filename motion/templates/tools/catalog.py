#!/usr/bin/env python3
"""Rewrite the template catalog in motion/templates/README.md (between the CATALOG markers)
from each template's own variable declarations, so the README never drifts from the HTML.

    python3 motion/templates/tools/catalog.py
"""
import json
import re
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent
README = TEMPLATES / 'README.md'
ORDER = ['intro', 'outro', 'lower-third', 'popover', 'transition', 'extra']
TITLES = {'intro': 'Intro bumpers', 'outro': 'Outro bumpers', 'lower-third': 'Lower thirds',
          'popover': 'Pop-overs', 'transition': 'Transitions', 'extra': 'Extras'}


def parse(html):
    m = re.search(r"data-composition-variables='(.*?)'>", html, re.S)
    d = re.search(r'<meta name="description" content="([^"]*)"', html)
    size = re.search(r'data-width="(\d+)" data-height="(\d+)"', html)
    return (json.loads(m.group(1)) if m else []), (d.group(1) if d else ''), (size.groups() if size else ('?', '?'))


def section():
    out = []
    for cat in ORDER:
        out.append(f'### {TITLES[cat]}\n')
        for tdir in sorted(p for p in (TEMPLATES / cat).iterdir() if p.is_dir()):
            comps = [c for c in ('index.html', 'vertical.html') if (tdir / c).exists()]
            if not comps:
                continue
            vars_, desc, (w, h) = parse((tdir / comps[0]).read_text())
            fmts = ', '.join(('9:16' if int(parse((tdir / c).read_text())[2][1]) > int(parse((tdir / c).read_text())[2][0]) else
                              ('16:9' if parse((tdir / c).read_text())[2] == ('1920', '1080') else 'x'.join(parse((tdir / c).read_text())[2])))
                             + f' `{c}`' for c in comps)
            out.append(f'**`{cat}/{tdir.name}`** ({fmts}). {desc}\n')
            out.append('| Variable | Default | What it does |\n|---|---|---|')
            for v in vars_:
                default = str(v.get('default', '')).replace('\n', '\\n').replace('|', '\\|')
                label = v.get('label', '').replace('|', '\\|')
                out.append(f'| `{v["id"]}` | {default} | {label} |')
            out.append('')
    return '\n'.join(out)


text = README.read_text()
start, end = '<!-- CATALOG START -->', '<!-- CATALOG END -->'
a, b = text.index(start) + len(start), text.index(end)
README.write_text(text[:a] + '\n\n' + section() + '\n' + text[b:])
print('catalog updated')
