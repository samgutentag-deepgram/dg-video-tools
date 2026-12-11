#!/usr/bin/env python3
"""Build motion/renders/templates/index.html: one tab per category, grouped by template, every template's looping
preview, its variables, and the command that renders it. Reads the .json that render.py writes.

    python3 motion/templates/tools/gallery.py
"""
import argparse
import html
import json
import re
import shutil
from pathlib import Path

import configurator

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent
OUT_ROOT = TEMPLATES.parent / 'renders' / 'templates'

CATEGORIES = [
    ('bumpers', 'Bumpers', 'The pieces that open and close a video or a chapter: title-card (your episode title on a Voice Texture, then the logo animation), the outro card and end screen, chapter cards, and thumbnails.'),
    ('fullscreen', 'Full screens', 'Graphics that take the whole frame: the quote (*marked* words in pink), big text, and the showcase frame for a screenshot or a clip quoted from another video.'),
    ('popover', 'Pop-overs', 'Cards over the talking head: the lower third (name and title, with an optional social handle row, or a tag), bottom-left; the callout card, bottom-left (a title, the message, an optional link row, and a pink highlight for warnings); the terminal one-liner for a command or one line of code; the square number card, top-right; the voice card; and the waveform card, with optional word-by-word captions.'),
    ('extra', 'Flows', 'Steps in a stack or a row (a row of two is before and after), the flowchart with its lit path, comparison columns, the handoff chip, and the caption styles.'),
]
# Stills from dgvt itself (placeholder cards, shorts frames): any PNG or JPG dropped in renders/templates/stills/
STILLS = ('stills', 'Stills', 'Frames from dgvt: placeholder cards, shorts looks, test sheets. Drop PNGs in motion/renders/templates/stills/.')


# templates shown in a tab other than their folder's
TABS = {'extra/waveform': 'popover', 'popover/quote-card': 'fullscreen', 'extra/big-text': 'fullscreen', 'extra/showcase': 'fullscreen',
        'extra/chapter-card': 'bumpers', 'extra/thumbnail': 'bumpers'}
# whole folders shown under another tab
FOLDER_TABS = {'intro': 'bumpers', 'outro': 'bumpers', 'lower-third': 'popover'}


def tab_for(key):
    return TABS.get(key) or FOLDER_TABS.get(key.split('/')[0], key.split('/')[0])


def tab_of(rec):
    return tab_for(f"{rec['category']}/{rec['style']}")


def esc(s):
    return html.escape(str(s), quote=True)


def card(rec):
    name = rec['name']
    vert = rec['height'] > rec['width']
    # older renders have no 'single'; they were all made side by side
    shown = 'full frame' if rec.get('single') else 'over dark and light'
    # the template's settings as they are now, not as they were when this render was made
    rec = {**rec, 'variables': current_variables(f"{rec['category']}/{rec['style']}", rec['variables'])}
    vars_rows = ''.join(
        f'<tr><td><code>{esc(v["id"])}</code></td><td>{esc(v.get("default", ""))}</td></tr>'
        for v in rec['variables'])
    cmd = rec['command']
    example = next((v for v in rec['variables'] if v.get('type') == 'string'), None)
    if example and '--variables' not in cmd:
        cmd += f" --variables '{{\"{example['id']}\":\"...\"}}'"
    template = f"{rec['category']}/{rec['style']}"
    button = ''
    if template in DEFS and not PUBLIC:
        values = esc(json.dumps(configurator.render_values(rec)))
        button = (f'<button type="button" class="cfg-btn" data-template="{esc(template)}" data-values="{values}" '
                  f'data-video="{esc(rec["category"])}/{esc(name)}.mp4">Cue block</button>')
    return f'''
<article class="card{' vertical' if vert else ''}">
  <video src="{esc(rec['category'])}/{esc(name)}.mp4" loop muted playsinline controls preload="none"></video>
  <div class="body">
    <h3>{esc(name)} <span class="tag">{'9:16' if vert else '16:9'}</span> <span class="tag">{shown}</span>{button}</h3>
    <p>{esc(rec['description'])}</p>
    <p class="files"><a href="{esc(rec['category'])}/{esc(name)}.mov">alpha MOV</a> ·
      <a href="{esc(rec['category'])}/{esc(name)}.png">PNG still</a> ·
      <a href="{esc(rec['category'])}/{esc(name)}-check.png">check frame</a> ·
      {rec['frames'] / (30000 / 1001):.1f} s</p>
    <details><summary>Variables ({len(rec['variables'])})</summary>
      <table>{vars_rows}</table></details>
    <pre>{esc(cmd)}</pre>
  </div>
</article>'''


DEFS = configurator.defs()


def style_button(template):
    if template not in DEFS or PUBLIC:
        return ''
    return f'<button type="button" class="cfg-btn" data-template="{esc(template)}">Cue block</button>'


OFFICIAL_CLIPS = TEMPLATES / 'official-clips.json'


def official(key):
    """Mac's finished clips for a category (official-clips.json), shown first and used as is. The mp4 is
    copied next to the renders so the gallery (and the Fly copy) can play it; the .mov master is linked."""
    if not OFFICIAL_CLIPS.exists():
        return ''
    out = OUT_ROOT / 'official'
    cards = []
    for c in json.loads(OFFICIAL_CLIPS.read_text()):
        if c['category'] != key:
            continue
        src = Path(c['mp4']).expanduser()
        if not src.exists():
            continue
        out.mkdir(parents=True, exist_ok=True)
        dst = out / (c['name'] + '.mp4')
        if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
            shutil.copy2(src, dst)
        mov = Path(c.get('mov', '')).expanduser()
        link = out / (c['name'] + '.mov')
        if c.get('mov') and mov.exists() and not link.exists():
            link.symlink_to(mov)
        cards.append(f'''
<article class="card">
  <video src="official/{esc(c['name'])}.mp4" loop muted playsinline controls preload="none"></video>
  <div class="body">
    <h3>{esc(c['name'])} <span class="tag">16:9</span> <span class="tag">Official Speak bumper, use only when asked for by name</span></h3>
    <p>{esc(c['description'])}</p>
    <p class="files"><a href="official/{esc(c['name'])}.mov">ProRes master</a> (local only)</p>
  </div>
</article>''')
    if not cards:
        return ''
    return f'<h3 class="style">official Speak bumper <span class="count">{len(cards)}</span></h3><div class="grid">{"".join(cards)}</div>'


REF_TEXTURES = ['a', 'b', 'c', 'd']
REF_COLORS = ['pink', 'teal', 'amber', 'green', 'rose']
ALIASES = {'purple': 'd-pink', 'violet': 'c-pink', 'magenta': 'a-pink', 'teal': 'b-teal', 'mint': 'd-teal',
           'green': 'd-green', 'amber': 'd-amber', 'dusk': 'a-rose'}


def thumb(src, dst, width):
    """A small PNG of src for the reference tabs, rebuilt only when src is newer."""
    from PIL import Image
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(src)
    im.thumbnail((width, width * 4))
    im.save(dst)


def reference():
    """Two reference tabs: the 20 official Voice Textures (the texture variable) and every official prop
    (prop, shape, shapes, slab, globe), each with the exact name to type."""
    try:
        import PIL  # noqa: F401  the thumbnails need it
    except ImportError:
        print('gallery: no Pillow, so no Colors and Props tabs (python3 -m pip install pillow)')
        return []
    tex_dir = TEMPLATES.parent.parent / 'brand' / 'textures'
    out = []
    cards = []
    for i in REF_TEXTURES:
        for c in REF_COLORS:
            name = f'{i}-{c}'
            src = tex_dir / f'{name}-wide.png'
            if not src.exists():
                continue
            thumb(src, OUT_ROOT / 'reference' / 'textures' / f'{name}.png', 480)
            alias = ', '.join(k for k, v in ALIASES.items() if v == name)
            cards.append(f'<article class="card still"><img src="reference/textures/{esc(name)}.png" alt="" loading="lazy">'
                         f'<div class="body"><h3><code>{esc(name)}</code></h3>'
                         + (f'<p class="files">old name: {esc(alias)}</p>' if alias else '') + '</div></article>')
    if cards:
        out.append(('colors', 'Colors', 'Every official Voice Texture. Pass the name as texture, like texture d-pink. Images a to d, five colorways each. The old felt names still work and map to the one shown.', f'<div class="grid ref">{"".join(cards)}</div>'))
    return out


def main():
    recs = [json.loads(p.read_text()) for p in sorted(OUT_ROOT.glob('*/*.json'))]
    sections = []
    total = 0
    # one still per template, 16:9; a still opens the modal: live and editable here, read-only on
    # the public copy (the builder needs the brand files, which stay off the web)
    wide, models = build_models(recs)
    for key, title, blurb in CATEGORIES:
        cells = still_cells(wide, models, key)
        total += len(cells)
        built = sorted(f'{p.parent.parent.name}/{p.parent.name}' for p in TEMPLATES.glob('*/*/index.html')
                       if p.parent.parent.name != 'retired' and tab_for(f'{p.parent.parent.name}/{p.parent.name}') == key)
        missing = [b.split('/')[1] for b in built if b not in models]
        note = f'<p class="empty">No 16:9 still yet: {esc(", ".join(missing))}</p>' if missing else ''
        body = f'<div class="row">{"".join(cells)}</div>' if cells else '<p class="empty">Not rendered yet.</p>'
        sections.append(f'''
<section id="{key}">
  <h2>{esc(title)} <span class="count">{len(cells)} templates</span></h2>
  <p class="blurb">{esc(blurb)}</p>
  {note}
  {body}
</section>''')
    stills = sorted(p for p in (OUT_ROOT / 'stills').glob('*') if p.suffix.lower() in ('.png', '.jpg', '.jpeg'))
    if stills:
        key, title, blurb = STILLS
        body = ''.join(f'<article class="card still"><a href="stills/{esc(p.name)}"><img src="stills/{esc(p.name)}" alt="" loading="lazy"></a>'
                       f'<div class="body"><h3>{esc(p.stem)}</h3></div></article>' for p in stills)
        sections.append(f'<section id="{key}"><h2>{esc(title)} <span class="count">{len(stills)}</span></h2>'
                        f'<p class="blurb">{esc(blurb)}</p><div class="grid">{body}</div></section>')
    refs = reference()
    for key, title, blurb, body in refs:
        sections.append(f'<section id="{key}"><h2>{esc(title)}</h2><p class="blurb">{esc(blurb)}</p>{body}</section>')
    tabs = CATEGORIES + ([STILLS] if stills else []) + [(k, t, b) for k, t, b, _ in refs]
    nav = ''.join(f'<a href="#{k}">{esc(t)}</a>' for k, t, _ in tabs)
    _, cfg_script = ('', '') if PUBLIC else configurator.script(recs, tab_for)
    data = json.dumps(models).replace('</', '<\\/')
    page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Motion templates</title>
<style>
{configurator.design_system_css()}{configurator.PAGE_CSS}
  nav {{ position: sticky; top: 0; z-index: 10; display: flex; gap: 4px; overflow-x: auto; padding: 10px 0; margin: 0 -4px;
         background: var(--bg); border-bottom: 1px solid var(--line); scrollbar-width: none; }}
  nav a {{ flex: none; padding: 8px 14px; border-radius: var(--dg-radius-full); text-decoration: none; font: var(--dg-typography-label-md); border: 1px solid var(--line); }}
  nav a.on {{ background: var(--accent); border-color: var(--accent); color: var(--on-accent); }}
  section {{ display: none; }} section.on {{ display: block; }}
  .card.still img {{ display: block; width: 100%; }}
  body {{ max-width: 2200px; margin: 0 auto; padding: 24px 32px 64px; background: var(--bg); color: var(--fg); font: var(--dg-typography-body-lg); letter-spacing: var(--dg-font-letter-spacing-body); }}
  h1 {{ margin: 0 0 8px; font: var(--dg-typography-display-md); letter-spacing: var(--dg-font-letter-spacing-display); }}
  h2 {{ margin: 20px 0 4px; font: var(--dg-typography-heading-md); letter-spacing: var(--dg-font-letter-spacing-heading); border-bottom: 2px solid var(--accent); padding-bottom: 6px; }}
  .count {{ font: var(--dg-typography-body-md); color: var(--muted); margin-left: 8px; }}
  .blurb, .empty {{ color: var(--muted); margin: 6px 0 16px; }}
  nav a, .files a {{ color: inherit; }}
  .grid {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px; align-items: start; }}
  h3.style {{ margin: 28px 0 10px; }}
  .grid.ref {{ grid-template-columns: repeat(5, minmax(0, 1fr)); }}
  .grid.ref.props {{ grid-template-columns: repeat(6, minmax(0, 1fr)); }}
  .chk {{ aspect-ratio: 1; display: flex; align-items: center; justify-content: center; padding: 12px;
          background: repeating-conic-gradient(#e8e5df 0 25%, #f6f4f0 0 50%) 0 0/20px 20px; }}
  .chk img {{ max-width: 100%; max-height: 100%; object-fit: contain; }}
  .card {{ background: var(--card); border: 1px solid var(--line); border-radius: var(--dg-radius-lg); overflow: hidden; }}
  .card video {{ display: block; width: 100%; background: #000; }}
  .card.vertical video {{ max-height: 70vh; object-fit: contain; }}
  .body {{ padding: 12px 16px 16px; }}
  h3 {{ margin: 0 0 4px; font: var(--dg-typography-heading-sm); letter-spacing: var(--dg-font-letter-spacing-heading); }}
  .tag {{ font: var(--dg-typography-label-mono-caps); text-transform: uppercase; letter-spacing: var(--dg-font-letter-spacing-mono); border: 1px solid var(--line); border-radius: var(--dg-radius-xs); padding: 2px 6px; color: var(--muted); }}
  p {{ margin: 4px 0; }} .files {{ font: var(--dg-typography-body-sm); color: var(--muted); }}
  table {{ border-collapse: collapse; font: var(--dg-typography-body-sm); width: 100%; margin-top: 6px; }}
  td {{ border-top: 1px solid var(--line); padding: 3px 6px; vertical-align: top; word-break: break-word; }}
  pre {{ background: var(--code); padding: 8px 10px; border-radius: var(--dg-radius-lg); font: var(--dg-typography-code); white-space: pre-wrap; word-break: break-all; margin: 10px 0 0; }}
  #theme-toggle {{ position: fixed; bottom: 16px; right: 16px; z-index: 20; font: var(--dg-typography-label-md); padding: 6px 10px; border-radius: var(--dg-radius-md);
                  border: 1px solid var(--line); background: var(--card); color: var(--fg); cursor: pointer; }}
  @media (max-width: 1100px) {{ .grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
  @media (max-width: 640px) {{ body {{ padding: 16px; }} .grid {{ grid-template-columns: 1fr; }} .grid.ref, .grid.ref.props {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
  @media print {{ #theme-toggle, video {{ display: none; }} }}
{MODAL_CSS}
  /* the gallery's grid: two wide columns, not fixed-width stills */
  section .row {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 24px; align-items: start; }}
  section .row figure {{ width: auto; }}
  section .row figcaption {{ font: var(--dg-typography-body-md); }}
  @media (max-width: 800px) {{ section .row {{ grid-template-columns: 1fr; }} }}
{"" if PUBLIC else configurator.CSS + MODAL_BUILDER_CSS}
</style></head>
<body>
<button id="theme-toggle" type="button">Toggle theme</button>
<h1>Motion templates</h1>
<p class="blurb">{total} templates, one 16:9 still each, on a gray stand-in for the footage. Click a still for
{'a sample with every detail on, boxed and labeled, and every setting it takes' if PUBLIC else 'a live preview you can edit, a sample with every detail on, boxed and labeled, and the cue block to paste into a script'}.
Every still on one page: <a href="all.html">all.html</a>. Render from the command line with <code>--variables</code>; see <code>motion/templates/README.md</code>.</p>
<nav>{nav}</nav>
{''.join(sections)}
<dialog id="modal" aria-labelledby="m-title">
  <div class="head"><div><h3 id="m-title"></h3><p id="m-desc"></p></div><button class="close" type="button">Close</button></div>
  <div class="mbody" id="m-body">{'' if PUBLIC else BUILDER_IN_MODAL}</div>
</dialog>
<script>
const MODELS = {data}
{MODAL_JS}
{MODAL_OPEN_PUBLIC if PUBLIC else MODAL_OPEN_LIVE}
</script>
{cfg_script}
<script>
  // one tab at a time: the hash picks the section, and only its videos play
  const show = () => {{
    const id = (location.hash || '#{tabs[0][0]}').slice(1)
    document.querySelectorAll('section').forEach(s => {{
      const on = s.id === id
      s.classList.toggle('on', on)
      s.querySelectorAll('video').forEach(v => {{ if (on) {{ v.play().catch(() => {{}}) }} else v.pause() }})
    }})
    document.querySelectorAll('nav a').forEach(a => a.classList.toggle('on', a.getAttribute('href') === '#' + id))
    window.scrollTo(0, 0)
  }}
  addEventListener('hashchange', show); show()
  const t = document.getElementById('theme-toggle')
  try {{ const s = localStorage.getItem('theme'); if (s) document.documentElement.dataset.theme = s }} catch (e) {{}}
  t.addEventListener('click', () => {{
    const dark = document.documentElement.dataset.theme
      ? document.documentElement.dataset.theme === 'dark'
      : matchMedia('(prefers-color-scheme: dark)').matches
    document.documentElement.dataset.theme = dark ? 'light' : 'dark'
    try {{ localStorage.setItem('theme', document.documentElement.dataset.theme) }} catch (e) {{}}
  }})
</script>
</body></html>
'''
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    out = OUT if OUT else OUT_ROOT / 'index.html'
    out.write_text(page)
    for d in {out.parent, OUT_ROOT}:   # the pages load Work Sans and Azeret Mono from fonts/ beside them
        page_fonts(d / 'fonts')
    print(f'gallery: {total} renders -> {out}' + (' (public: no cue block builder)' if PUBLIC else ''))
    overview(recs)


def page_fonts(dst):
    dst.mkdir(parents=True, exist_ok=True)
    for name in configurator.PAGE_FONTS:
        src, to = configurator.FONTS / name, dst / name
        if not src.exists():
            raise SystemExit(f'{src} is missing: the gallery pages need it')
        if not to.exists() or to.stat().st_mtime < src.stat().st_mtime:
            shutil.copy2(src, to)


# the builder, laid out like the overview modal: live preview left, the loaded sample right, the
# settings (details, then size, place and timing) and the cue block under both. Same ids as
# configurator.BUILDER, so its script drives it
BUILDER_IN_MODAL = """
<div id="builder" class="builder in-modal">
  <div class="b-head">
    <select id="b-template" aria-label="Template" hidden></select>
    <label class="b-style">Start from <select id="b-preset" aria-label="Style"></select></label>
    <span id="b-comps"></span>
    <span class="b-note" id="b-about"></span>
  </div>
  <div class="cols">
    <div class="b-left">
      <h4>Live preview</h4>
      <p class="b-missing" id="b-missing" hidden></p>
      <div class="b-stage" id="b-stage"><iframe id="b-frame" title="Live preview" tabindex="-1"></iframe></div>
      <div class="b-transport">
        <button type="button" id="b-play">Pause</button>
        <input type="range" id="b-scrub" min="0" max="1000" value="0" aria-label="Scrub">
        <span id="b-time">0.0 s</span>
      </div>
      <p class="b-note" id="b-drag"></p>
    </div>
    <div id="m-loaded"></div>
  </div>
  <h4>Settings</h4>
  <div class="b-tools"><label><input type="checkbox" id="b-help"> Show descriptions</label>
    <span class="b-note">Hover a field name for what it does. Changes show in the live preview.</span></div>
  <div class="b-form" id="b-form"></div>
  <h4>Cue block</h4>
  <div class="b-actions">
    <button type="button" id="b-copy" class="primary">Copy block</button>
    <button type="button" id="b-reset">Reset all</button>
    <label><input type="checkbox" id="b-every"> Every field</label>
  </div>
  <pre id="b-block"></pre>
  <p class="b-note">Paste it into script.md on its own lines, right after the line it goes with. Fields left at
  the template default stay out of the block.</p>
</div>"""

MODAL_BUILDER_CSS = """
  .builder.in-modal { border: 0; padding: 0; margin: 0; background: none; }
  .builder.in-modal .b-left { position: static; }
  .builder.in-modal .b-head { margin: 12px 0 0; }
"""

MODAL_OPEN_LIVE = """
function openModal(key, values) {
  const m = MODELS[key]
  document.getElementById('m-title').textContent = key
  document.getElementById('m-desc').textContent = m.description
  document.getElementById('m-loaded').replaceChildren(loadedColumn(m))
  modal.showModal()
  modal.scrollTop = 0
  window.cueBuilder.load(key, values)
}
modal.addEventListener('close', () => window.cueBuilder.stop())
"""

MODAL_OPEN_PUBLIC = """
function openModal(key) {
  const m = MODELS[key]
  document.getElementById('m-title').textContent = key
  document.getElementById('m-desc').textContent = m.description
  const body = document.getElementById('m-body')
  body.replaceChildren()
  const cols = mk('div', { className: 'cols' }), left = mk('div')
  left.append(mk('h4', null, 'Default'))
  const g1 = mk('div', { className: 'stack' }); m.samples.forEach(s => g1.append(shot(s))); left.append(g1)
  cols.append(left, loadedColumn(m))
  body.append(cols, ...settingsTables(m))
  modal.showModal()
  modal.scrollTop = 0
}
"""


def current_variables(key, fallback):
    """The settings the template declares now (its index.html), not the copy saved with an older
    render, so a removed setting leaves the modal without a re-render."""
    page = TEMPLATES / key / 'index.html'
    if not page.exists():
        return fallback
    text = page.read_text()
    start = text.find("data-composition-variables='")
    if start < 0:
        return fallback
    start += len("data-composition-variables='")
    try:
        return json.loads(text[start:text.index("'", start)])
    except ValueError:
        return fallback


setting_group = configurator.setting_group


def overview(recs):
    """all.html: a still of every default 16:9 layout, grouped by tab, no video. Click a still for
    its modal: the template's loaded sample, every detail on and boxed (options.json, rendered by
    tools/render_options.py), and every setting it takes, details first. 9:16 is left out for now: those get built from the 16:9 set when
    vertical videos start."""
    wide, models = build_models(recs)
    rows = []
    for key, title, _ in CATEGORIES:
        cells = still_cells(wide, models, key)
        if cells:
            rows.append(f'<h2>{esc(title)} <span>{len(cells)}</span></h2><div class="row">{"".join(cells)}</div>')
    data = json.dumps(models).replace('</', '<\\/')
    page = OVERVIEW_PAGE.format(rows=''.join(rows), data=data, modal_css=MODAL_CSS, modal_js=MODAL_JS,
                                ds_css=configurator.design_system_css() + configurator.PAGE_CSS)
    out = OUT_ROOT / 'all.html'
    out.write_text(page)
    stale = OUT_ROOT / 'all-vertical.html'
    if stale.exists():
        stale.unlink()
    print(f'overview: {len(rows)} groups -> {out}')


def still(path):
    # ?v= is the file's time, so a re-render shows up on a plain reload, not a cached copy
    stamp = int(path.stat().st_mtime) if path.exists() else 0
    return f'{path.relative_to(OUT_ROOT).as_posix()}?v={stamp}'


def build_models(recs):
    """(16:9 renders, {key: modal model}): each template's samples, loaded sample with its boxes,
    and current settings, details first."""
    wide = [r for r in recs if r['height'] <= r['width']]
    models = {}
    for r in wide:
        key = f"{r['category']}/{r['style']}"
        m = models.setdefault(key, {'key': key, 'description': r.get('description', ''), 'samples': [],
                                    'variables': current_variables(key, r.get('variables', [])), 'loaded': None})
        m['samples'].append({'label': r['name'], 'src': still(OUT_ROOT / r['category'] / f"{r['name']}.png"),
                             'path': OUT_ROOT / r['category'] / f"{r['name']}.png"})
    for key, m in models.items():
        category, style = key.split('/')
        for v in m['variables']:
            v['group'] = setting_group(v['id'])
        # the loaded sample: every detail on, each one boxed where turning it off changes the frame
        meta = OUT_ROOT / category / 'options' / f'{style}--loaded.json'
        loaded = meta.with_suffix('.png')
        if meta.exists() and loaded.exists():
            marks = json.loads(meta.read_text()).get('marks', [])
            m['loaded'] = {'label': 'everything on', 'src': still(loaded), 'marks': [x for x in marks if x.get('box')]}
    for m in models.values():
        for x in m['samples']:
            x.pop('path', None)
    return wide, models


def still_cells(wide, models, tab):
    """The still buttons for one tab: the plain frame, on a gray stand-in for the footage."""
    cells = []
    for r in sorted([r for r in wide if tab_of(r) == tab], key=lambda r: (r['style'], r['name'])):
        k = f"{r['category']}/{r['style']}"
        n = len((models[k]['loaded'] or {}).get('marks', []))
        more = f' <i>{n} details</i>' if n else ''
        values = esc(json.dumps(configurator.render_values({**r, 'variables': models[k]['variables']})))
        cells.append(f'<figure><button type="button" data-key="{esc(k)}" data-values="{values}" aria-label="{esc(k)}: options and settings">'
                     f'<img src="{esc(still(OUT_ROOT / r["category"] / (r["name"] + ".png")))}" alt="" loading="lazy"></button>'
                     f'<figcaption><b>{esc(r["style"])}</b> {esc(r["name"])}{more}</figcaption></figure>')
    return cells


# the still grid and the modal, shared by all.html and the gallery (index.html)
MODAL_CSS = """
  .row { display: flex; flex-wrap: wrap; gap: 14px; align-items: flex-end; }
  .row figure, .stack figure { margin: 0; width: 400px; }
  figure button { all: unset; display: block; width: 100%; cursor: pointer; border-radius: var(--dg-radius-md); }
  figure button:focus-visible { outline: var(--dg-stroke-focus) solid var(--dg-border-focus); outline-offset: 2px; }
  figure button:hover img { box-shadow: 0 0 0 3px var(--mark); }
  .row img, .shot img { width: 100%; display: block; border-radius: var(--dg-radius-md); background: #5a5a5a; }
  .row figcaption { font: var(--dg-typography-body-sm); margin-top: 5px; color: var(--muted); }
  .row figcaption i { font-style: normal; color: var(--link); margin-left: 6px; }
  dialog#modal { width: 94vw; max-width: 1360px; max-height: 92vh; border: 0; border-radius: var(--dg-radius-lg); padding: 0;
                 background: var(--raised); color: var(--fg); font: var(--dg-typography-body-md); box-shadow: var(--dg-shadow-overlay); }
  dialog#modal::backdrop { background: var(--dg-background-scrim); }
  #modal .head { position: sticky; top: 0; display: flex; justify-content: space-between; align-items: center; gap: 16px;
           padding: 16px 24px; background: var(--raised); border-bottom: 1px solid var(--line); z-index: 3; }
  #modal .head h3 { margin: 0; font: var(--dg-typography-heading-sm); letter-spacing: var(--dg-font-letter-spacing-heading); } #modal .head p { margin: 2px 0 0; color: var(--muted); font: var(--dg-typography-body-sm); }
  #modal .close { font: var(--dg-typography-label-md); padding: 8px 14px; border: 1px solid var(--line); border-radius: var(--dg-radius-md);
                  background: var(--card); color: inherit; cursor: pointer; }
  #modal .mbody { padding: 8px 24px 24px; }
  #modal h4 { font: var(--dg-typography-label-mono-caps); text-transform: uppercase; letter-spacing: var(--dg-font-letter-spacing-mono); color: var(--muted); margin: 18px 0 8px; }
  #modal .cols { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 28px; align-items: start; }
  .stack { display: grid; gap: 14px; } .stack figure, .loaded figure { width: auto; margin: 0; }
  .shot { position: relative; }
  /* each detail of the loaded sample: a dashed blue box with a numbered badge, named in the legend */
  .box { position: absolute; border: 2px dashed var(--mark); border-radius: var(--dg-radius-xs); box-sizing: border-box; pointer-events: none; }
  .box span, .legend b { display: inline-grid; place-items: center; min-width: 20px; height: 20px; border-radius: 50%;
               background: var(--mark); color: #fff; font: 600 11px/1 var(--dg-font-family-sans); padding: 0 3px; box-sizing: border-box; }
  .box span { position: absolute; left: -10px; top: -10px; }
  .legend { list-style: none; padding: 0; margin: 10px 0 0; display: flex; flex-wrap: wrap; gap: 6px 16px; font: var(--dg-typography-body-sm); }
  .legend li { display: flex; align-items: center; gap: 6px; }
  @media (max-width: 900px) { #modal .cols { grid-template-columns: 1fr; } }
  #modal table { border-collapse: collapse; width: 100%; font: var(--dg-typography-body-sm); }
  #modal th, #modal td { text-align: left; vertical-align: top; padding: 6px 10px; border-bottom: 1px solid var(--line); }
  #modal th { font-weight: 500; background: var(--code); }
  #modal td code { font: var(--dg-typography-label-mono); } #modal td.def { color: var(--muted); max-width: 220px; overflow-wrap: anywhere; }
"""

MODAL_JS = """
const modal = document.getElementById('modal')
const mk = (tag, attrs, text) => { const e = document.createElement(tag); Object.assign(e, attrs || {}); if (text != null) e.textContent = text; return e }
function shot(s) {
  const f = mk('figure'), wrap = mk('div', { className: 'shot' })
  wrap.append(mk('img', { src: s.src, alt: s.label, loading: 'lazy' }))
  const legend = mk('ol', { className: 'legend' })
  ;(s.marks || []).forEach((m, i) => {
    const [x, y, w, h] = m.box
    const b = mk('div', { className: 'box' })
    Object.assign(b.style, { left: x + '%', top: y + '%', width: w + '%', height: h + '%' })
    b.append(mk('span', null, String(i + 1)))
    wrap.append(b)
    const li = mk('li'); li.append(mk('b', null, String(i + 1)), mk('code', null, m.label)); legend.append(li)
  })
  f.append(wrap)
  if (s.marks && s.marks.length) f.append(legend)
  else f.append(mk('figcaption', null, s.label))
  return f
}
function loadedColumn(m) {
  const box = mk('div', { className: 'loaded' })
  box.append(mk('h4', null, 'Everything on (each detail boxed)'))
  if (m.loaded) box.append(shot(m.loaded))
  else box.append(mk('p', null, 'No loaded sample yet: add it to options.json and run tools/render_options.py.'))
  return box
}
function settingsTables(m) {
  const out = []
  ;[['details', 'Details'], ['sizing', 'Size, place and timing']].forEach(([group, title]) => {
    const vars = m.variables.filter(v => v.group === group)
    if (!vars.length) return
    out.push(mk('h4', null, title + ' (' + vars.length + ')'))
    const t = mk('table'), head = mk('tr')
    ;['Setting', 'Default', 'What it does'].forEach(h => head.append(mk('th', null, h)))
    t.append(head)
    vars.forEach(v => {
      const tr = mk('tr'), name = mk('td'), def = mk('td', { className: 'def' })
      name.append(mk('code', null, v.id))
      def.append(mk('code', null, v.default === '' || v.default == null ? '(empty)' : String(v.default)))
      tr.append(name, def, mk('td', null, v.label || ''))
      t.append(tr)
    })
    out.push(t)
  })
  return out
}
document.querySelectorAll('figure button[data-key]').forEach(b => b.addEventListener('click', () => openModal(b.dataset.key, JSON.parse(b.dataset.values || '{}'))))
modal.querySelector('.close').addEventListener('click', () => modal.close())
modal.addEventListener('click', e => { if (e.target === modal) modal.close() })
"""

OVERVIEW_PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Every default layout</title>
<style>
{ds_css}
  body {{ margin: 24px; font: var(--dg-typography-body-md); letter-spacing: var(--dg-font-letter-spacing-body); background: var(--bg); color: var(--fg); }}
  h1 {{ font: var(--dg-typography-heading-lg); letter-spacing: var(--dg-font-letter-spacing-heading); margin: 0 0 4px; }} p.sub {{ margin: 0 0 20px; color: var(--muted); }}
  h2 {{ font: var(--dg-typography-heading-sm); letter-spacing: var(--dg-font-letter-spacing-heading); margin: 28px 0 10px; }} h2 span {{ color: var(--faint); font-weight: 400; }}
{modal_css}
</style></head><body>
<h1>Every default layout</h1>
<p class="sub">One 16:9 still per template, as dgvt renders it by default. Click a still for a sample with every detail on, boxed and labeled, and every setting it takes; the gallery, where each one is live, is <a href="index.html">index.html</a>.</p>
{rows}
<dialog id="modal" aria-labelledby="m-title">
  <div class="head"><div><h3 id="m-title"></h3><p id="m-desc"></p></div><button class="close" type="button">Close</button></div>
  <div class="mbody" id="m-body"></div>
</dialog>
<script>
const MODELS = {data}
{modal_js}
function openModal(key) {{
  const m = MODELS[key]
  document.getElementById('m-title').textContent = key
  document.getElementById('m-desc').textContent = m.description
  const body = document.getElementById('m-body')
  body.replaceChildren()
  // default on the left, everything on (boxed and labeled) on the right, the settings under both
  const cols = mk('div', {{ className: 'cols' }}), left = mk('div')
  left.append(mk('h4', null, 'Default'))
  const g1 = mk('div', {{ className: 'stack' }}); m.samples.forEach(s => g1.append(shot(s))); left.append(g1)
  cols.append(left, loadedColumn(m))
  body.append(cols, ...settingsTables(m))
  modal.showModal()
  modal.scrollTop = 0
}}
</script>
</body></html>
"""


PUBLIC, OUT = False, None

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--public', action='store_true',
                    help='the hosted page: no cue block builder (it needs the brand files, which stay off the web)')
    ap.add_argument('--out', help='write the page here instead of renders/templates/index.html')
    a = ap.parse_args()
    PUBLIC, OUT = a.public, Path(a.out) if a.out else None
    main()
