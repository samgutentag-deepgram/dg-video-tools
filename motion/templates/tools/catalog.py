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


# string variables that are settings, not words on screen
NOT_TEXT = {'look', 'accent', 'texture', 'shapes', 'shape', 'prop', 'slab', 'globe', 'logo', 'music', 'photo', 'avatar',
            'color', 'voice', 'kind', 'style', 'layout', 'data', 'words', 'audio', 'material', 'unplayed', 'brick',
            'panel', 'align', 'scale', 'tint', 'active', 'fill', 'kind_color', 'ok_color', 'direction', 'chapters',
            'highlight', 'mode', 'media', 'fit', 'aspect', 'backdrop', 'icon'}
# how much fits, by slot name; anything else is a short line
LENGTH = {
    'title': 'a few words; wraps to 3 balanced lines, then shrinks', 'headline': 'a few words; wraps to 3 lines',
    'name': 'a name; shrinks, then wraps to 2 lines', 'kicker': 'one short line', 'label': 'one short line',
    'number': '1 to 3 characters', 'value': 'a number', 'quote': 'one or two sentences', 'message': 'one or two sentences',
    'excerpt': 'one or two sentences', 'description': 'one line', 'attribution': 'a name and a few words',
    'command': 'one command; shrinks to fit, never wraps', 'output': 'one line', 'url': 'a URL; shrinks to fit',
    'breadcrumb': 'parts split by /', 'links': 'one link per \\n', 'descriptor': 'a few words',
    'before_value': 'a few words', 'after_value': 'a few words', 'text': 'a sentence; shown a few words at a time',
    'labels': 'section names split by |', 'caption': 'one line; shrinks to fit', 'role': 'one line', 'company': 'one or two words', 'hero': 'a phrase from the headline',
}


SPECIAL = {('speak-band', 'title'): 'a job title; shrinks, then wraps to 2 lines',
           ('glass-card', 'name'): 'a name, a command or a link; wraps to 2 lines, then shrinks',
           ('glass-card', 'title'): 'a job title, an eyebrow or a label; one short line',
           ('link-card', 'title'): 'a page title; wraps, then shrinks', ('chapter-card', 'number'): '1 to 3 characters',
           ('thumbnail', 'headline'): 'a few words; break lines with \\\\n'}


def slots(vars_, style=''):
    rows = [v for v in vars_ if v.get('type') == 'string' and v['id'] not in NOT_TEXT
            and not str(v.get('default', '')).startswith('assets/')]
    if not rows:
        return []
    out = ['Text slots (the default text is the slot name, so a render with no text shows which is which):', '',
           '| Slot | Shows by default | How much fits |', '|---|---|---|']
    for v in rows:
        d = str(v.get('default', '')).replace('\n', '\\n').replace('|', '\\|') or '(empty)'
        out.append(f'| `{v["id"]}` | {d} | {SPECIAL.get((style, v["id"])) or LENGTH.get(v["id"], "a short line")} |')
    return out + ['']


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
            out.extend(slots(vars_, tdir.name))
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
