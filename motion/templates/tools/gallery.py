#!/usr/bin/env python3
"""Build motion/renders/templates/index.html: one tab per category, grouped by template, every template's looping
preview, its variables, and the command that renders it. Reads the .json that render.py writes.

    python3 motion/templates/tools/gallery.py
"""
import argparse
import html
import json
import shutil
from pathlib import Path

import configurator

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent
OUT_ROOT = TEMPLATES.parent / 'renders' / 'templates'

CATEGORIES = [
    ('intro', 'Intro bumpers', 'title-card: your episode title on a Voice Texture, then the logo animation. The texture is a setting.'),
    ('outro', 'Outro bumpers', 'The short outro card, and the end screen that holds 20 s with two boxes for the YouTube end-screen videos.'),
    ('lower-third', 'Lower thirds', 'Name and title, with an optional social handle row (the site logo and the handle), and the topic tag. A link is the callout; a command is the terminal one-liner.'),
    ('fullscreen', 'Full screens', 'Graphics that take the whole frame: the quote (*marked* words in pink), big text, and the showcase frame for a screenshot or a clip quoted from another video.'),
    ('popover', 'Pop-overs', 'Cards over the talking head: the callout card, bottom-left (a title, the message, an optional link row, and a pink highlight for warnings); the terminal one-liner for a command or one line of code; the square number card, top-right; the voice card; and the waveform card, with optional word-by-word captions.'),
    ('extra', 'Extras', 'Chapter cards, flows (steps in a stack or a row, where a row of two is before and after; the flowchart with its lit path; comparison columns), caption styles, thumbnails.'),
]
# Stills from svt itself (placeholder cards, shorts frames): any PNG or JPG dropped in renders/templates/stills/
STILLS = ('stills', 'Stills', 'Frames from svt: placeholder cards, shorts looks, test sheets. Drop PNGs in motion/renders/templates/stills/.')


# templates shown in a tab other than their folder's
TABS = {'extra/waveform': 'popover', 'popover/quote-card': 'fullscreen', 'extra/big-text': 'fullscreen', 'extra/showcase': 'fullscreen'}


def tab_of(rec):
    return TABS.get(f"{rec['category']}/{rec['style']}", rec['category'])


def esc(s):
    return html.escape(str(s), quote=True)


def card(rec):
    name = rec['name']
    vert = rec['height'] > rec['width']
    # older renders have no 'single'; they were all made side by side
    shown = 'full frame' if rec.get('single') else 'over dark and light'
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
    shapes_dir = TEMPLATES.parent.parent / 'brand' / 'official' / 'shapes'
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
    if shapes_dir.is_dir():
        groups = {}
        for src in sorted(shapes_dir.glob('*.png')):
            n = src.stem
            g = ('globe' if n.startswith('globe') else 'block' if n.startswith('block') else 'soundbar' if n.startswith('soundbar')
                 else 'column' if n.startswith('column') else 'rock' if n.startswith('rock') else 'subject')
            thumb(src, OUT_ROOT / 'reference' / 'props' / f'{n}.png', 320)
            groups.setdefault(g, []).append(n)
        body = ''
        for g in ('globe', 'block', 'soundbar', 'subject', 'column', 'rock'):
            if g not in groups:
                continue
            body += (f'<h3 class="style">{g} <span class="count">auto:{g}</span></h3><div class="grid ref props">'
                     + ''.join(f'<article class="card still"><div class="chk"><img src="reference/props/{esc(n)}.png" alt="" loading="lazy"></div>'
                               f'<div class="body"><h3><code>{esc(n)}</code></h3></div></article>' for n in groups[g]) + '</div>')
        out.append(('props', 'Props', 'Every official prop. Pass a name as prop (pop-overs), shape (thumbnail), slab or globe (speak-band), or in a comma list as shapes (stone-fall, the outro props look). auto picks one by prop_seed; auto:globe picks a globe. Sets for shapes: stones, copper, glass, warm, objects, columns, mixed.', body))
    return out


def main():
    recs = [json.loads(p.read_text()) for p in sorted(OUT_ROOT.glob('*/*.json'))]
    sections = []
    total = 0
    for key, title, blurb in CATEGORIES:
        items = [r for r in recs if tab_of(r) == key]
        styles = sorted({r['style'] for r in items})
        built = sorted(p.parent.name for p in (TEMPLATES / key).glob('*/index.html')
                       if TABS.get(f'{key}/{p.parent.name}', key) == key)
        built += [t.split('/')[1] for t, k in TABS.items() if k == key]
        missing = [s for s in built if s not in styles]
        total += len(items)
        # one row per template style, so every variant of a lower third (16:9, 9:16, topic, link) sits together
        by_style = {}
        for r in sorted(items, key=lambda r: (r['style'], r['height'] > r['width'], r['name'])):
            by_style.setdefault(r['style'], []).append(r)
        body = ''.join(f'<h3 class="style">{esc(st)} <span class="count">{len(rs)}</span>{style_button(f"{key}/{st}")}</h3>'
                       f'<div class="grid">{"".join(card(r) for r in rs)}</div>' for st, rs in by_style.items())
        if not items:
            body = '<p class="empty">Not rendered yet.</p>'
        note = (f'<p class="empty">Built but not rendered: '
                + ' '.join(f'{esc(m)}{style_button(f"{key}/{m}")}' for m in missing) + '</p>') if missing else ''
        sections.append(f'''
<section id="{key}">
  <h2>{esc(title)} <span class="count">{len(styles)} styles, {len(items)} renders</span></h2>
  <p class="blurb">{esc(blurb)}</p>
  {'' if PUBLIC else configurator.slot(key)}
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
    cfg_builder, cfg_script = ('', '') if PUBLIC else configurator.script(recs)
    page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Motion templates</title>
<style>
  :root {{ --bg: {configurator.BRAND_COLORS["off_white"]}; --fg: {configurator.BRAND_COLORS["off_black"]}; --muted: #666; --card: #fff; --line: #ddd; --code: #f2efe9; }}
  :root[data-theme="dark"] {{ --bg: {configurator.BRAND_COLORS["off_black"]}; --fg: {configurator.BRAND_COLORS["off_white"]}; --muted: #aaa; --card: #262626; --line: #3a3a3a; --code: #2e2e2e; }}
  @media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg: {configurator.BRAND_COLORS["off_black"]}; --fg: {configurator.BRAND_COLORS["off_white"]}; --muted: #aaa; --card: #262626; --line: #3a3a3a; --code: #2e2e2e; }} }}
  nav {{ position: sticky; top: 0; z-index: 10; display: flex; gap: 4px; overflow-x: auto; padding: 10px 0; margin: 0 -4px;
         background: var(--bg); border-bottom: 1px solid var(--line); scrollbar-width: none; }}
  nav a {{ flex: none; padding: 8px 14px; border-radius: 999px; text-decoration: none; font-size: 15px; border: 1px solid var(--line); }}
  nav a.on {{ background: {configurator.BRAND_COLORS["fuchsia"]}; border-color: {configurator.BRAND_COLORS["fuchsia"]}; color: {configurator.BRAND_COLORS["off_black"]}; font-weight: 600; }}
  section {{ display: none; }} section.on {{ display: block; }}
  .card.still img {{ display: block; width: 100%; }}
  body {{ max-width: 1600px; margin: 0 auto; padding: 24px 32px 64px; background: var(--bg); color: var(--fg); font: 16px/1.5 Georgia, serif; }}
  h1, h2, h3, nav, .tag, .count, summary, .files {{ font-family: -apple-system, system-ui, sans-serif; }}
  h1 {{ margin: 0 0 4px; }} h2 {{ margin: 20px 0 4px; border-bottom: 2px solid {configurator.BRAND_COLORS["fuchsia"]}; padding-bottom: 6px; }}
  .count {{ font-size: 14px; font-weight: 400; color: var(--muted); margin-left: 8px; }}
  .blurb, .empty {{ color: var(--muted); margin: 6px 0 16px; }}
  nav a, .files a {{ color: inherit; }}
  .grid {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px; align-items: start; }}
  h3.style {{ margin: 28px 0 10px; font-size: 20px; }}
  .grid.ref {{ grid-template-columns: repeat(5, minmax(0, 1fr)); }}
  .grid.ref.props {{ grid-template-columns: repeat(6, minmax(0, 1fr)); }}
  .chk {{ aspect-ratio: 1; display: flex; align-items: center; justify-content: center; padding: 12px;
          background: repeating-conic-gradient(#e8e5df 0 25%, #f6f4f0 0 50%) 0 0/20px 20px; }}
  .chk img {{ max-width: 100%; max-height: 100%; object-fit: contain; }}
  .card {{ background: var(--card); border: 1px solid var(--line); border-radius: 10px; overflow: hidden; }}
  .card video {{ display: block; width: 100%; background: #000; }}
  .card.vertical video {{ max-height: 70vh; object-fit: contain; }}
  .body {{ padding: 12px 16px 16px; }}
  h3 {{ margin: 0 0 4px; font-size: 18px; }}
  .tag {{ font-size: 12px; font-weight: 500; border: 1px solid var(--line); border-radius: 4px; padding: 1px 6px; color: var(--muted); }}
  p {{ margin: 4px 0; }} .files {{ font-size: 13px; color: var(--muted); }}
  table {{ border-collapse: collapse; font-size: 13px; width: 100%; margin-top: 6px; }}
  td {{ border-top: 1px solid var(--line); padding: 3px 6px; vertical-align: top; word-break: break-word; }}
  pre {{ background: var(--code); padding: 8px 10px; border-radius: 6px; font-size: 12px; white-space: pre-wrap; word-break: break-all; margin: 10px 0 0; }}
  #theme-toggle {{ position: fixed; bottom: 16px; right: 16px; z-index: 20; font: 13px system-ui; padding: 6px 10px; border-radius: 6px;
                  border: 1px solid var(--line); background: var(--card); color: var(--fg); cursor: pointer; }}
  @media (max-width: 1100px) {{ .grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
  @media (max-width: 640px) {{ body {{ padding: 16px; }} .grid {{ grid-template-columns: 1fr; }} .grid.ref, .grid.ref.props {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
  @media print {{ #theme-toggle, video {{ display: none; }} }}
{"" if PUBLIC else configurator.CSS}
</style></head>
<body>
<button id="theme-toggle" type="button">Toggle theme</button>
<h1>Motion templates</h1>
<p class="blurb">{total} renders. Templates with transparency show over a dark and a light test background, side by side;
templates that fill the frame show once, at full size.
Edit words, colors, logo, music and timing with <code>--variables</code>; see <code>motion/templates/README.md</code>.
{'' if PUBLIC else 'Each tab starts with a cue block builder: a live preview, the settings, and the block to paste into a script. <strong>Cue block</strong> on any render loads it there.'}</p>
<nav>{nav}</nav>
{''.join(sections)}
{cfg_builder}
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
    print(f'gallery: {total} renders -> {out}' + (' (public: no cue block builder)' if PUBLIC else ''))
    overview(recs)


def overview(recs):
    """all.html: a still of every default 16:9 layout, grouped by tab, no video and no settings,
    the quick look at the whole set. 9:16 is left out for now: those get built from the 16:9 set
    when vertical videos start."""
    rows = []
    for key, title, _ in CATEGORIES:
        items = sorted([r for r in recs if tab_of(r) == key and r['height'] <= r['width']], key=lambda r: (r['style'], r['name']))
        if not items:
            continue
        cells = []
        for r in items:
            # the plain frame (transparent where the footage goes, so it sits on a gray stand-in);
            # the -check still doubles it over dark and light, which reads as two versions here.
            # ?v= is the file's time, so a re-render shows up on a plain reload, not a cached copy
            png = OUT_ROOT / r['category'] / f"{r['name']}.png"
            stamp = int(png.stat().st_mtime) if png.exists() else 0
            cells.append(f'<figure><img src="{esc(r["category"])}/{esc(r["name"])}.png?v={stamp}" alt="" loading="lazy">'
                         f'<figcaption><b>{esc(r["style"])}</b> {esc(r["name"])}</figcaption></figure>')
        rows.append(f'<h2>{esc(title)} <span>{len(items)}</span></h2><div class="row">{"".join(cells)}</div>')
    page = f'''<!doctype html><html><head><meta charset="utf-8"><title>Every default layout</title>
<style>
  body {{ margin: 24px; font: 15px/1.4 system-ui, sans-serif; background: #f4f3f1; color: #1a1a1a; }}
  h1 {{ font-size: 22px; margin: 0 0 4px; }} p.sub {{ margin: 0 0 20px; color: #555; }}
  h2 {{ font-size: 16px; margin: 28px 0 10px; }} h2 span {{ color: #888; font-weight: 400; }}
  .row {{ display: flex; flex-wrap: wrap; gap: 14px; align-items: flex-end; }}
  figure {{ margin: 0; width: 400px; }}
  img {{ width: 100%; display: block; border-radius: 6px; background: #5a5a5a; }}
  figcaption {{ font-size: 12px; margin-top: 5px; color: #444; }} figcaption b {{ color: #1a1a1a; }}
</style></head><body>
<h1>Every default layout</h1>
<p class="sub">One 16:9 still per template, as svt renders it by default. Colors, titles and toggles are settings; the full gallery is <a href="index.html">index.html</a>.</p>
{"".join(rows)}
</body></html>
'''
    out = OUT_ROOT / 'all.html'
    out.write_text(page)
    stale = OUT_ROOT / 'all-vertical.html'
    if stale.exists():
        stale.unlink()
    print(f'overview: {len(rows)} groups -> {out}')


PUBLIC, OUT = False, None

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--public', action='store_true',
                    help='the hosted page: no cue block builder (it needs the brand files, which stay off the web)')
    ap.add_argument('--out', help='write the page here instead of renders/templates/index.html')
    a = ap.parse_args()
    PUBLIC, OUT = a.public, Path(a.out) if a.out else None
    main()
