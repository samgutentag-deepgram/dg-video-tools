#!/usr/bin/env python3
"""Rewrite the field reference in docs/cue-blocks.md (between the FIELDS markers) from each
template's own variable declarations, the same data the cue block builder uses.

    python3 motion/templates/tools/cue_reference.py
"""
from pathlib import Path

import configurator

DOC = configurator.REPO / 'docs' / 'cue-blocks.md'
START, END = '<!-- FIELDS START -->', '<!-- FIELDS END -->'
TITLES = {'intro': 'Intro', 'outro': 'Outro', 'lower-third': 'Lower thirds', 'popover': 'Pop-overs',
          'transition': 'Transitions', 'extra': 'Extras'}


def cell(text):
    return str(text).replace('\n', '\\n').replace('|', '\\|')


def takes(v, slots):
    c = v['control']
    if v['id'] in configurator.PROP_FIELDS and v['type'] == 'string':
        # the prop list comes from the brand files, which not every machine has
        return 'an official prop name (Props tab), auto, or auto:<pool>' + (', 1, 0' if v['id'] == 'rock' else '')
    if c['kind'] == 'select':
        options = [o or '(empty)' for o in c['options']]
        if len(options) > 12:
            return f'{", ".join(options[:6])} and {len(options) - 6} more'
        return ', '.join(options)
    if c['kind'] == 'toggle':
        return f'1 = {c["on"]}, 0 = {c["off"]}'
    if c['kind'] == 'range':
        return f'number, {c["min"]:g} to {c["max"]:g} in the builder'
    return 'words on screen' if v['id'] in slots else 'text'


def section():
    defs = configurator.defs()
    out = []
    for category, title in TITLES.items():
        out.append(f'### {title} (`cue {category}`)\n')
        for name, d in defs.items():
            if d['category'] != category:
                continue
            shapes = ' and '.join('9:16' if c['h'] > c['w'] else '16:9' for c in d['compositions'])
            extra = ' Takes `side`.' if d['sided'] else ''
            fills = f' {d["fills"]}' if d['fills'] else ''
            out.append(f'**`type: {d["type"]}`** ({shapes}).{extra}{fills}\n')
            out.append('| Field | Default | Takes | What it does |\n|---|---|---|---|')
            for v in d['variables']:
                default = '(empty)' if v['default'] == '' else cell(v['default'])
                kind = cell(takes(v, d['slots']))
                out.append(f'| `{v["id"]}` | {default} | {kind} | {cell(v["label"])} |')
            out.append('')
    return '\n'.join(out)


def render(text):
    a, b = text.index(START) + len(START), text.index(END)
    return text[:a] + '\n\n' + section() + '\n' + text[b:]


if __name__ == '__main__':
    DOC.write_text(render(DOC.read_text()))
    print(f'field reference updated: {DOC}')
