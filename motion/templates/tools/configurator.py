"""The gallery's cue block builder: for every template, a live preview, its fields as dropdowns,
sliders and text boxes, and the fenced cue block dgvt reads (dgvt/cueblock.py). Everything comes
from the template's own variable declarations, so a new template gets a builder for free.

gallery.py puts SLOT at the top of each tab and CSS and script() in the page. The preview runs
the template itself in an iframe from live/<category>/<template>/ (serve.py serves the templates
folder there; deploy.sh copies it), with the form's values handed to it the way HyperFrames does.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent
REPO = TEMPLATES.parent.parent
RENDERS = TEMPLATES.parent / 'renders' / 'templates'
sys.path.insert(0, str(REPO))
from dgvt import cueblock  # noqa: E402

# The pages' own chrome (gallery, overview, builder) takes its colors, type, radii and focus ring from the
# design system, through the copy of its tokens the brand kit pins. Video output does not use any of this.
DS_TOKENS = REPO / 'brand-kit' / 'design-system' / 'tokens.css'
FONTS = TEMPLATES / 'assets' / 'fonts'
PAGE_FONTS = ('WorkSans-Variable.ttf', 'AzeretMono-Variable.ttf', 'OFL-WorkSans.txt', 'OFL-AzeretMono.txt')


def design_system_css():
    """The design system's tokens, comments stripped. Its dark roles sit on :root and its light roles on
    [data-theme='light']; the light roles are repeated for a light system theme when no data-theme is set."""
    if not DS_TOKENS.exists():
        raise SystemExit(f'{DS_TOKENS} is missing: run `git submodule update --init brand-kit` (brand kit v1.3.0 or later)')
    css = re.sub(r'/\*.*?\*/', '', DS_TOKENS.read_text(), flags=re.S)
    css = re.sub(r'[ \t]+\n', '\n', css)
    light = re.search(r":root\[data-theme='light'\]\s*\{(.*?)\}", css, re.S)
    if not light:
        raise SystemExit(f"{DS_TOKENS}: no :root[data-theme='light'] block; the design system changed how it themes")
    return css + "@media (prefers-color-scheme: light) { :root:not([data-theme='dark']) {" + light.group(1) + '} }\n'


# the page roles the gallery, overview and builder CSS use, each mapped to a design system role
PAGE_CSS = '''
  @font-face { font-family: 'Work Sans'; src: url('fonts/WorkSans-Variable.ttf') format('truetype'); font-weight: 100 900; font-display: swap; }
  @font-face { font-family: 'Azeret Mono'; src: url('fonts/AzeretMono-Variable.ttf') format('truetype'); font-weight: 100 900; font-display: swap; }
  :root { --bg: var(--dg-background-canvas); --fg: var(--dg-foreground-primary); --muted: var(--dg-foreground-secondary);
          --faint: var(--dg-foreground-tertiary); --card: var(--dg-background-default); --raised: var(--dg-background-raised);
          --line: var(--dg-border-subtle); --code: var(--dg-background-subtle); --accent: var(--dg-background-action);
          --on-accent: var(--dg-foreground-on-action); --link: var(--dg-foreground-action);
          --mark: var(--dg-color-blue-600); /* the numbered detail boxes, drawn over stills, so the same in both themes */
          color-scheme: dark; }
  :root[data-theme='light'] { color-scheme: light; }
  @media (prefers-color-scheme: light) { :root:not([data-theme='dark']) { color-scheme: light; } }
  a { color: var(--link); }
  :focus-visible { outline: var(--dg-stroke-focus) solid var(--dg-border-focus); outline-offset: 2px; }
  code, pre, kbd { font-family: var(--dg-font-family-mono); }
'''

# what dgvt puts in a field the block leaves out, when that differs from the template default
# (dgvt/graphics.py _block_fills)
DGVT_FILLS = {
    'intro/title-card': 'Left out, dgvt fills title with the video title and turns music and the logo sting off.',
    'outro/brand-card': 'Left out, dgvt fills headline, name, role, links and next_label with the presenter, and turns music off.',
    'lower-third/lower-third': 'Left out, dgvt fills name, title and company with the presenter.',
    'extra/thumbnail': 'Left out, dgvt fills headline with the video title and leaves photo empty (no cutout of you in a video, RULES 12).',
    'extra/waveform': 'dgvt fills data, seconds and lead_seconds (and words, with captions on) from the [PLAY] clip after the block.',
}
LONG = {'quote', 'message', 'excerpt', 'links', 'text', 'description', 'output', 'caption'}
TEXTURES = [f'{i}-{c}' for i in 'abcd' for c in ('pink', 'teal', 'amber', 'green', 'rose')]
# brand color names every color field takes (motion/templates/assets/kit.js PALETTE)
PALETTE = ['fuchsia', 'off_white', 'off_black', 'brass', 'bakelite', 'clay', 'led', 'glass', 'phosphor',
           'light_gray', 'pure_black', 'pure_white']
COLOR_FIELDS = {'accent', 'active', 'fill', 'color', 'tint', 'kind_color', 'ok_color'}
PROP_FIELDS = {'prop', 'slab', 'globe', 'shape', 'rock'}
PROP_POOLS = ['auto', 'auto:globe', 'auto:block', 'auto:soundbar', 'auto:column', 'auto:rock']


def prop_names():
    for folder in (REPO / 'brand' / 'official' / 'shapes', RENDERS / 'reference' / 'props'):
        if folder.is_dir():
            names = sorted(p.stem for p in folder.glob('*.png'))
            if names:
                return names
    return []


def word_choices(label, default):
    """The values a label lists ("tip, warning, or note", "plain (...) or props (...)"), when the
    default is one of them. None when the label doesn't list its values."""
    text = label
    while re.search(r'\([^()]*\)', text):
        text = re.sub(r'\s*\([^()]*\)', '', text)
    for segment in re.split(r':(?!\d)|;|\.(?!\d)', text):
        segment = segment.strip()
        if ',' not in segment and ' or ' not in segment:
            words = segment.split()
            if len(words) >= 3 and all(re.fullmatch(r'[a-z][a-z0-9_-]*', w) for w in words) and default in words:
                return words
            continue
        parts = [p.strip() for p in re.split(r',\s*or\s+|,|\s+or\s+', segment) if p.strip()]
        found = []
        for part in reversed(parts):
            words = part.split()
            if len(words) == 1:
                found.insert(0, words[0])
            else:
                found.insert(0, words[-1])
                break
        if len(found) >= 2 and all(re.fullmatch(r'[a-z0-9][a-z0-9:_-]*', w) for w in found) and default in found:
            return found
    return None


def number_control(v):
    """A slider's range for a number field, from its name and label."""
    i, label, default = v['id'], v.get('label', ''), v.get('default', 0) or 0
    toggle = re.search(r'\b1 = ([^,;]+?)(?:[,;]\s*0 = ([^.;]+))?(?:\.|$|;|,)', label)
    if toggle and default in (0, 1):
        return {'kind': 'toggle', 'on': toggle.group(1).strip(), 'off': (toggle.group(2) or 'off').strip()}
    low = min(0, default)
    if '0 to 1' in label or 'fraction' in label or i in ('fill', 'dim'):
        return {'kind': 'range', 'min': low, 'max': 1, 'step': 0.01}
    if i in ('x', 'cx', 'right', 'width', 'media_width'):
        return {'kind': 'range', 'min': low, 'max': 1920, 'step': 1}
    if i in ('y', 'cy', 'center_y', 'caption_y', 'bottom', 'height'):
        return {'kind': 'range', 'min': low, 'max': 1920 if i == 'center_y' else 1080, 'step': 1}
    if 'seconds' in i or i in ('music_offset', 'media_start', 'backdrop_start'):
        return {'kind': 'range', 'min': 0, 'max': max(30, default * 2), 'step': 0.1}
    fixed = {'scale': (0, 3, 0.05), 'prop_seed': (0, 999, 1), 'seed': (0, 999, 1), 'bars': (4, 96, 1),
             'size': (12, 200, 1), 'decimals': (0, 4, 1), 'blur': (0, 100, 1), 'gain': (0, 4, 0.1),
             'max_chars': (4, 80, 1), 'words_per_chunk': (1, 8, 1), 'music_volume': (0, 2, 0.05),
             'pulse': (0, 2, 0.05), 'pulse_width': (0, 20, 1), 'wobble': (0, 1, 0.01), 'grain': (0, 1, 0.01),
             'depth': (-1, 1, 0.01), 'word_seconds': (0.05, 2, 0.05)}
    if i in fixed:
        lo, hi, step = fixed[i]
        return {'kind': 'range', 'min': lo, 'max': hi, 'step': step}
    top = max(10, abs(default) * 3)
    return {'kind': 'range', 'min': low, 'max': top, 'step': 1 if float(default).is_integer() else 0.01}


def control(v, slots, props):
    i, label, default = v['id'], v.get('label', ''), v.get('default', '')
    if v.get('type') == 'number':
        return number_control(v)
    if i in slots:
        return {'kind': 'textarea', 'rows': 3 if i in LONG else 1}
    empty = [''] if ('empty' in label.lower() or default == '') else []
    if i == 'texture':
        return {'kind': 'select', 'options': empty + TEXTURES}
    if i in PROP_FIELDS and props:
        extra = ['1', '0'] if i == 'rock' else []
        return {'kind': 'select', 'options': empty + extra + PROP_POOLS + props}
    if i in COLOR_FIELDS:
        return {'kind': 'select', 'options': empty + PALETTE, 'free': True}
    words = word_choices(label, str(default))
    if words:
        return {'kind': 'select', 'options': empty + words}
    return {'kind': 'textarea' if i in LONG else 'text'}


# the builder's sections, by field name; text slots go first and anything unlisted goes last
POSITION = {'x', 'y', 'cx', 'cy', 'center_y', 'caption_y', 'width', 'height', 'media_width', 'scale', 'right', 'bottom',
            'align', 'layout'}
LOOK = {'texture', 'look', 'accent', 'color', 'fill', 'kind', 'kind_color', 'ok_color', 'active', 'style', 'material',
        'prop', 'slab', 'globe', 'shape', 'shapes', 'rock', 'prop_seed', 'tint', 'mode', 'fit', 'aspect', 'panel',
        'unplayed', 'brick', 'direction', 'voice', 'avatar', 'endscreen', 'es_props', 'size', 'decimals', 'prompt',
        'window_title', 'chip', 'label', 'number'}


def group(i, slots):
    if i in slots:
        return 'Text'
    if i in POSITION:
        return 'Position and size'
    if i in LOOK:
        return 'Look'
    if i == 'seconds' or i.endswith('_seconds') or i in ('entrance', 'count', 'progress'):
        return 'Timing'
    return 'More'


def only(label):
    """'16:9' or '9:16' when the label says the field only works in that shape."""
    for shape in ('16:9', '9:16'):
        if f'{shape} only' in label[:40]:
            return shape
    return ''


# settings that size, place or time a graphic; forms and lists show them after the details
SIZING = re.compile(r'^(x|y|cx|cy|width|height|top|bottom|center_y|scale|size|max_chars|bars|bar_width|min_height|max_height'
                    r'|words_per_chunk|aspect|blur|dim|shade|grain|wobble|entrance|decimals|from)$|seconds|_start$|offset|volume|fade')


def setting_group(var_id):
    return 'sizing' if SIZING.search(var_id) else 'details'


def defs():
    """{'category/type': {category, type, variables, slots, sided, compositions, fills}} for every template."""
    out = {}
    props = prop_names()
    for category in cueblock.CATEGORIES:
        for folder in sorted(p for p in (TEMPLATES / category).iterdir() if p.is_dir()):
            name = f'{category}/{folder.name}'
            variables = cueblock.declared(name)
            if variables is None:
                continue
            slots = cueblock.text_slots(variables)
            comps = []
            for comp in ('index.html', 'vertical.html'):
                html = folder / comp
                if html.is_file():
                    size = re.search(r'data-width="(\d+)" data-height="(\d+)"', html.read_text())
                    still = re.search(r'<meta name="still" content="([\d.]+)"', html.read_text())
                    w, h = (int(size.group(1)), int(size.group(2))) if size else (1920, 1080)
                    comps.append({'file': comp, 'w': w, 'h': h, 'still': float(still.group(1)) if still else 1.0})
            out[name] = {
                'category': category, 'type': folder.name,
                'variables': [{'id': v['id'], 'type': v.get('type', 'string'), 'default': v.get('default', ''),
                               'label': v.get('label', ''), 'control': control(v, slots, props),
                               'group': group(v['id'], slots), 'only': only(v.get('label', '')),
                               'split': setting_group(v['id'])} for v in variables],
                'slots': slots,
                'sided': name.startswith(cueblock.SIDED),
                'compositions': comps,
                'fills': DGVT_FILLS.get(name, ''),
            }
    return out


def render_values(rec):
    """The variables a gallery render was made with, from its command line, to start the form from."""
    match = re.search(r"--variables '(\{.*\})'", rec.get('command', ''))
    if not match:
        return {}
    try:
        values = json.loads(match.group(1))
    except json.JSONDecodeError:
        return {}
    if not isinstance(values, dict):
        return {}
    # settings a template has since dropped (prop, prop_seed ...) stay out of the block
    known = {v['id'] for v in rec.get('variables') or []}
    return {k: v for k, v in values.items() if not known or k in known}


def slot(category):
    return f'<div class="builder-slot" data-category="{category}"></div>'


BUILDER = '''
<div id="builder" class="builder">
  <div class="b-head">
    <h3>Build a cue block</h3>
    <select id="b-template" aria-label="Template"></select>
    <label class="b-style">Style <select id="b-preset" aria-label="Style"></select></label>
    <span id="b-comps"></span>
    <span class="b-note" id="b-about"></span>
  </div>
  <div class="b-cols">
    <div class="b-left">
      <p class="b-missing" id="b-missing" hidden></p>
      <div class="b-stage" id="b-stage"><iframe id="b-frame" title="Live preview" tabindex="-1"></iframe></div>
      <div class="b-transport">
        <button type="button" id="b-play">Pause</button>
        <input type="range" id="b-scrub" min="0" max="1000" value="0" aria-label="Scrub">
        <span id="b-time">0.0 s</span>
      </div>
      <p class="b-note" id="b-drag"></p>
      <div class="b-actions">
        <button type="button" id="b-copy" class="primary">Copy block</button>
        <button type="button" id="b-reset">Reset all</button>
        <label><input type="checkbox" id="b-every"> Every field</label>
      </div>
      <pre id="b-block"></pre>
      <p class="b-note">Paste it into script.md on its own lines, right after the line it goes with. Fields left at
      the template default stay out of the block.</p>
    </div>
    <div class="b-right">
      <div class="b-tools"><span class="b-note">Click a field name for what it does.</span></div>
      <div class="b-form" id="b-form"></div>
    </div>
  </div>
</div>'''

CSS = '''
  .cfg-btn { font: var(--dg-typography-label-md); padding: 3px 10px; border-radius: var(--dg-radius-full); cursor: pointer;
             border: 1px solid var(--accent); background: transparent; color: inherit; margin-left: 8px; vertical-align: middle; }
  .cfg-btn:hover { background: var(--accent); color: var(--on-accent); }
  .builder { border: 1px solid var(--line); border-radius: var(--dg-radius-lg); background: var(--card); padding: 16px 18px; margin: 12px 0 8px; }
  .b-head { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 12px; }
  .b-head h3 { margin: 0; font: var(--dg-typography-heading-sm); letter-spacing: var(--dg-font-letter-spacing-heading); }
  .b-style { display: flex; align-items: center; gap: 6px; font-size: 14px; color: var(--muted); }
  .builder select, .builder input[type=text], .builder input[type=number], .builder textarea, .builder button:not(.cfg-btn) {
    font: var(--dg-typography-body-md); padding: 5px 8px; border-radius: var(--dg-radius-md); border: 1px solid var(--line); background: var(--bg); color: var(--fg); }
  .builder button:not(.cfg-btn) { cursor: pointer; }
  #b-comps button.on { background: var(--accent); border-color: var(--accent); color: var(--on-accent); }
  .b-note { color: var(--muted); font-size: 13px; margin: 6px 0 0; }
  .b-head .b-note, .b-tools .b-note { margin: 0; }
  .b-cols { display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); gap: 24px; align-items: start; }
  .b-left { position: sticky; top: 64px; }
  .b-stage { position: relative; width: 100%; overflow: hidden; border-radius: var(--dg-radius-md); background: #5a5a5a; }
  .b-stage.drag { cursor: move; }
  .b-missing { margin: 0 0 10px; padding: 10px 12px; border-radius: var(--dg-radius-md); border: 1px solid var(--accent); font-size: 14px; }
  .b-missing code { font-size: 13px; }
  .b-stage iframe { position: absolute; left: 0; top: 0; border: 0; transform-origin: 0 0; pointer-events: none; }
  .b-transport { display: flex; align-items: center; gap: 10px; margin-top: 8px; font-size: 13px; }
  .b-transport input { flex: 1; accent-color: var(--accent); }
  #b-time { min-width: 4.5em; text-align: right; color: var(--muted); font-variant-numeric: tabular-nums; }
  .b-actions { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; font-size: 14px; margin-top: 12px; }
  .b-actions button.primary { background: var(--accent); border-color: var(--accent); color: var(--on-accent); font: var(--dg-typography-label-md); }
  #b-block { font-size: 13px; margin-top: 8px; max-height: 32vh; overflow: auto; word-break: normal; overflow-wrap: anywhere; }
  .b-tools { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; font-size: 14px; margin-bottom: 8px; }
  .b-form details { border-top: 1px solid var(--line); padding: 8px 0; }
  .b-form summary { cursor: pointer; font: var(--dg-typography-label-mono-caps); text-transform: uppercase; letter-spacing: var(--dg-font-letter-spacing-mono); color: var(--muted);
                    padding: 4px 0; list-style-position: inside; }
  .b-form summary .n { font-weight: 400; text-transform: none; letter-spacing: 0; margin-left: 6px; color: var(--accent); }
  .b-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px 14px; margin-top: 8px; }
  .b-grid .field { display: grid; gap: 3px; align-content: start; min-width: 0; }
  .b-grid .field.wide { grid-column: 1 / -1; }
  .b-grid .field[hidden] { display: none; }
  .b-grid .field > span { display: flex; align-items: center; gap: 6px; font-size: 13px; min-height: 20px; }
  .b-grid .field > span .name { font: var(--dg-typography-label-mono) !important; letter-spacing: var(--dg-font-letter-spacing-mono);
                                padding: 0 !important; border: 0 !important; background: none !important; color: inherit !important;
                                text-decoration: underline dotted var(--faint); text-underline-offset: 3px; cursor: pointer; }
  .b-grid .field > span .name[aria-expanded=true] { text-decoration-color: currentColor; }
  .b-grid .field.changed > span .name { color: var(--accent) !important; }
  #b-tip { inset: auto; margin: 0; max-width: 300px; padding: 8px 10px; border: 1px solid var(--line); border-radius: var(--dg-radius-md);
           background: var(--raised); color: var(--fg); box-shadow: var(--dg-shadow-md); font: var(--dg-typography-body-sm); }
  .b-grid .field .undo { display: none; border: 0 !important; background: none !important; padding: 0 2px !important; color: var(--muted) !important;
                         font-size: 13px !important; }
  .b-grid .field.changed .undo { display: inline; }
  .b-grid select, .b-grid input[type=text], .b-grid textarea { width: 100%; box-sizing: border-box; }
  .b-grid textarea { resize: vertical; overflow: hidden; line-height: 1.35; }
  .b-grid .range { display: flex; gap: 6px; align-items: center; }
  .b-grid .range input[type=range] { flex: 1; min-width: 0; accent-color: var(--accent); }
  .b-grid .range input[type=number] { width: 5.5em; }
  .b-grid .toggle { display: flex; gap: 8px; align-items: center; font-size: 13px; }
  .b-grid .toggle input { accent-color: var(--accent); width: 18px; height: 18px; flex: none; }
  @media (max-width: 1000px) { .b-cols { grid-template-columns: 1fr; } .b-left { position: static; } }
  @media (max-width: 560px) { .b-grid { grid-template-columns: 1fr; } }
  @media print { .builder { display: none; } }
'''

UI = r'''
  const $ = id => document.getElementById(id)
  const builder = $('builder'), formEl = $('b-form'), blockEl = $('b-block'), everyEl = $('b-every')
  const frame = $('b-frame'), stage = $('b-stage'), scrub = $('b-scrub'), playBtn = $('b-play')
  const htmlCache = {}
  // details first, then size, place and timing (configurator.setting_group sorts them)
  const GROUPS = ['Details', 'Size, place and timing']
  const SPLIT = { details: 'Details', sizing: 'Size, place and timing' }
  const openGroups = new Set(GROUPS)
  let cur = null, tl = null, playing = true, timer = null, token = 0, scale = 1
  const el = (tag, attrs = {}, kids = []) => {
    const n = document.createElement(tag)
    for (const [k, v] of Object.entries(attrs)) if (v !== undefined && v !== null && v !== false) n.setAttribute(k, v)
    for (const kid of [].concat(kids)) n.append(kid)
    return n
  }
  const sentence = s => (s || '').replace(/([^.!?])$/, '$1.')
  const shape = () => (cur.comp.h > cur.comp.w ? '9:16' : '16:9')
  // a field name is a button: a click opens what the field does under it, a second click, a click elsewhere or Esc closes it
  const tipEl = el('div', { id: 'b-tip', popover: 'manual', role: 'tooltip' })
  builder.append(tipEl)
  let tipFor = null
  const fieldName = (id, tip) => el('button', { type: 'button', class: 'name', 'data-tip': tip, 'aria-expanded': 'false', 'aria-controls': 'b-tip' }, id)
  function closeTip () {
    if (!tipFor) return
    tipFor.setAttribute('aria-expanded', 'false')
    tipFor.removeAttribute('aria-describedby')
    tipFor = null
    tipEl.hidePopover()
  }
  function openTip (b) {
    closeTip()
    tipEl.textContent = b.dataset.tip
    tipEl.showPopover()
    const r = b.getBoundingClientRect(), w = tipEl.offsetWidth, h = tipEl.offsetHeight
    const below = r.bottom + 6 + h <= innerHeight
    tipEl.style.left = Math.max(8, Math.min(r.left, innerWidth - w - 8)) + 'px'
    tipEl.style.top = (below ? r.bottom + 6 : r.top - 6 - h) + 'px'
    b.setAttribute('aria-expanded', 'true')
    b.setAttribute('aria-describedby', 'b-tip')
    tipFor = b
  }
  formEl.addEventListener('click', e => {
    const b = e.target.closest('button.name')
    if (!b) return
    e.preventDefault()
    if (tipFor === b) closeTip(); else openTip(b)
  })
  document.addEventListener('click', e => { if (tipFor && !e.target.closest('button.name, #b-tip')) closeTip() })
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && tipFor) { e.preventDefault(); e.stopPropagation(); const b = tipFor; closeTip(); b.focus() }
  }, true)
  document.addEventListener('scroll', closeTip, true)
  builder.closest('dialog')?.addEventListener('close', closeTip)

  function setValue (name, value) {
    const n = formEl.querySelector(`[name="${name}"]`)
    if (!n) return
    if (n.dataset.toggle) n.checked = Number(value) === 1
    else n.value = value
    const r = formEl.querySelector(`[data-pair="${name}"]`)
    if (r) r.value = value
  }

  function input (v, value) {
    const c = v.control
    if (c.kind === 'select') {
      const opts = [...c.options]
      if (!opts.includes(String(value ?? ''))) opts.unshift(String(value ?? ''))
      const s = el('select', { name: v.id }, opts.map(o => el('option', { value: o }, o === '' ? '(none)' : o)))
      s.value = String(value ?? '')
      return s
    }
    if (c.kind === 'toggle') {
      const box = el('input', { type: 'checkbox', name: v.id, 'data-toggle': '1' })
      box.checked = Number(value) === 1
      return el('label', { class: 'toggle' }, [box, c.on])
    }
    if (c.kind === 'range') {
      const num = Number(value)
      const r = el('input', { type: 'range', min: Math.min(c.min, num), max: Math.max(c.max, num), step: c.step, 'data-pair': v.id })
      const n = el('input', { type: 'number', name: v.id, step: 'any' })
      r.value = n.value = num
      return el('div', { class: 'range' }, [r, n])
    }
    const t = el(c.kind === 'textarea' ? 'textarea' : 'input', { name: v.id, type: c.kind === 'text' ? 'text' : undefined, rows: c.rows || 3 })
    t.value = value ?? ''
    if (c.kind === 'textarea') grow(t)
    return t
  }

  // a text box as tall as its lines, so a line break you type shows
  function grow (t) {
    requestAnimationFrame(() => { t.style.height = 'auto'; t.style.height = t.scrollHeight + 2 + 'px' })
  }

  function field (v, value, wide) {
    const dflt = v.default === '' ? 'empty' : v.default
    const tip = sentence(v.label) + ` Default: ${dflt}.`
    const undo = el('button', { type: 'button', class: 'undo', title: `Back to ${dflt}`, 'data-undo': v.id }, '↺')
    return el('label', { class: 'field' + (wide ? ' wide' : ''), 'data-id': v.id, hidden: v.only && v.only !== shape() ? '' : false }, [
      el('span', {}, [fieldName(v.id, tip), undo]), input(v, value)])
  }

  function readForm () {
    const form = {}
    for (const n of formEl.querySelectorAll('[name]')) {
      if (n.name.startsWith('_') || n.closest('[hidden]')) continue
      form[n.name] = n.dataset.toggle ? (n.checked ? '1' : '0') : n.value
    }
    return form
  }

  // the values the template sees: every field, numbers as numbers
  function liveVars (form) {
    const out = {}
    for (const v of cur.def.variables) {
      const raw = form[v.id] ?? v.default
      out[v.id] = v.type === 'number' ? Number(raw) : raw
    }
    return out
  }

  function update (rebuild = true) {
    const form = readForm()
    const place = { side: formEl.querySelector('[name=_side]')?.value || '', at: formEl.querySelector('[name=_at]')?.value || 0 }
    blockEl.textContent = blockText(cur.def, changedValues(cur.def, form, everyEl.checked), place)
    const changed = changedValues(cur.def, form, false)
    for (const f of formEl.querySelectorAll('.field[data-id]')) f.classList.toggle('changed', f.dataset.id in changed)
    for (const d of formEl.querySelectorAll('details')) {
      const n = d.querySelectorAll('.field.changed').length
      d.querySelector('.n').textContent = n ? `${n} changed` : ''
    }
    if (rebuild) { clearTimeout(timer); timer = setTimeout(() => preview(liveVars(form)), 250) }
  }

  function fit () {
    const comp = cur.comp
    const width = stage.clientWidth
    const tall = comp.h > comp.w
    const height = tall ? Math.min(width * comp.h / comp.w, window.innerHeight * 0.62) : width * comp.h / comp.w
    scale = height / comp.h
    stage.style.height = height + 'px'
    frame.style.width = comp.w + 'px'
    frame.style.height = comp.h + 'px'
    frame.style.transform = `scale(${scale})`
    frame.style.left = ((width - comp.w * scale) / 2) + 'px'
  }

  async function preview (vars) {
    const mine = ++token
    const key = `${cur.key}/${cur.comp.file}`
    try {
      htmlCache[key] = htmlCache[key] || await fetch(`live/${key}`).then(r => { if (!r.ok) throw new Error(r.status); return r.text() })
    } catch (e) {
      frame.srcdoc = '<p style="font:16px system-ui;color:#888;padding:40px">No live preview here: the template files are not served.</p>'
      return
    }
    if (mine !== token) return
    const base = new URL(`live/${cur.key}/`, location.href).href
    const shim = `<base href="${base}"><script>window.__hyperframes={getVariables:()=>(${JSON.stringify(vars).replace(/</g, '\\u003c')})}<\/script>`
    const at = tl ? tl.time() : cur.comp.still
    tl = null
    frame.onload = () => attach(mine, at)
    frame.srcdoc = htmlCache[key].replace(/<head>/i, '<head>' + shim)
  }

  function attach (mine, at, tries = 0) {
    if (mine !== token) return
    const t = frame.contentWindow && frame.contentWindow.__timelines && frame.contentWindow.__timelines.root
    if (!t) { if (tries < 100) setTimeout(() => attach(mine, at, tries + 1), 80); return }
    tl = t
    frame.contentDocument.querySelectorAll('audio, video').forEach(m => { m.muted = true })
    tl.eventCallback('onComplete', () => setTimeout(() => { if (tl === t && playing) t.play(0) }, 700))
    // seek with events on: the text sweep paints its mask in onUpdate, which a plain seek skips
    tl.seek(Math.min(at, tl.duration()), false)
    if (playing) tl.play(); else tl.pause()
  }

  function tick () {
    if (tl) {
      const d = tl.duration() || 1
      if (!scrub.matches(':active')) scrub.value = Math.round(tl.time() / d * 1000)
      $('b-time').textContent = tl.time().toFixed(1) + ' s'
    }
    requestAnimationFrame(tick)
  }
  scrub.addEventListener('input', () => { if (tl) { tl.pause(); tl.seek(scrub.value / 1000 * tl.duration(), false); if (playing) tl.play() } })
  playBtn.addEventListener('click', () => {
    playing = !playing
    playBtn.textContent = playing ? 'Pause' : 'Play'
    if (tl) { if (playing) tl.play(tl.progress() >= 1 ? 0 : undefined); else tl.pause() }
  })

  // drag the graphic in the preview to place it: x and y (or cx and cy) in 16:9, center_y in 9:16
  function dragKeys () {
    const ids = new Set(cur.def.variables.filter(v => !v.only || v.only === shape()).map(v => v.id))
    if (shape() === '9:16') return ids.has('center_y') ? [null, 'center_y'] : null
    if (ids.has('x') && ids.has('y')) return ['x', 'y']
    if (ids.has('cx') && ids.has('cy')) return ['cx', 'cy']
    return null
  }
  let drag = null
  stage.addEventListener('pointerdown', e => {
    const keys = cur && dragKeys()
    if (!keys) return
    const form = readForm()
    const start = keys.map(k => (k ? Number(form[k]) : null))
    if (start.some(n => n === -1)) return   // -1 means centered by the template: set a number first
    // the element the template placed: its inline left or top is the value being dragged
    const doc = frame.contentDocument
    const target = doc && [...doc.querySelectorAll('[style]')].find(n =>
      keys[0] ? n.style.left === start[0] + 'px' : n.style.top !== '')
    drag = { keys, start, x: e.clientX, y: e.clientY, target, left: target && parseFloat(target.style.left), top: target && parseFloat(target.style.top) }
    stage.setPointerCapture(e.pointerId)
    if (tl) tl.pause()
  })
  stage.addEventListener('pointermove', e => {
    if (!drag) return
    const dx = Math.round((e.clientX - drag.x) / scale), dy = Math.round((e.clientY - drag.y) / scale)
    const [kx, ky] = drag.keys
    if (kx) setValue(kx, drag.start[0] + dx)
    setValue(ky, drag.start[1] + dy)
    if (drag.target) {
      if (kx) drag.target.style.left = (drag.left + dx) + 'px'
      drag.target.style.top = (drag.top + dy) + 'px'
    }
    update(false)
  })
  stage.addEventListener('pointerup', () => {
    if (!drag) return
    drag = null
    update()
    if (tl && playing) tl.play()
  })

  function load (key, start = {}, compFile) {
    const def = DEFS[key]
    if (!def) return
    cur = { key, def, start, comp: def.compositions.find(c => c.file === compFile) || def.compositions[0] }
    tl = null
    $('b-template').value = key
    const presets = PRESETS[key] || []
    $('b-preset').replaceChildren(el('option', { value: '' }, 'template defaults'),
      ...presets.map((p, i) => el('option', { value: String(i) }, p.label)))
    $('b-preset').value = presetIndex(key, start, compFile)
    $('b-about').textContent = def.fills
    $('b-comps').replaceChildren(...(def.compositions.length > 1 ? def.compositions.map(c => {
      const b = el('button', { type: 'button', class: c === cur.comp ? 'on' : '' }, c.h > c.w ? '9:16' : '16:9')
      b.addEventListener('click', () => load(key, readFormAll(), c.file))
      return b
    }) : []))
    const keys = dragKeys()
    stage.classList.toggle('drag', !!keys)
    $('b-drag').textContent = keys ? `Drag the graphic in the preview to move it (sets ${keys.filter(Boolean).join(' and ')}).` : ''
    const groups = Object.fromEntries(GROUPS.map(g => [g, []]))
    for (const v of def.variables) {
      const value = v.id in start ? start[v.id] : v.default
      groups[SPLIT[v.split]].push(field(v, value, v.group === 'Text' || v.control.kind === 'textarea'))
    }
    if (def.sided) {
      const sel = el('select', { name: '_side' }, SIDE_WORDS.map(w => el('option', { value: w }, w || 'dgvt picks (right first)')))
      sel.value = start._side || ''
      const tip = 'Screen right or left is as the viewer sees it. My right is your right hand, which shows on screen left. Shorts center every card.'
      groups['Size, place and timing'].unshift(el('label', { class: 'field', hidden: shape() === '9:16' ? '' : false },
        [el('span', {}, [fieldName('side', tip)]), sel]))
    }
    const atTip = 'Seconds after the line before the block. 0 lands it right there.'
    const at = el('div', { class: 'range' }, [el('input', { type: 'range', min: 0, max: 5, step: 0.1, value: start._at || 0, 'data-pair': '_at' }),
      el('input', { type: 'number', name: '_at', step: '0.1', value: start._at || 0 })])
    groups['Size, place and timing'].push(el('label', { class: 'field' }, [el('span', {}, [fieldName('at', atTip)]), at]))
    closeTip()
    formEl.replaceChildren(...GROUPS.filter(g => groups[g].some(f => !f.hidden)).map(g => {
      const d = el('details', { open: openGroups.has(g) ? '' : false, 'data-group': g },
        [el('summary', {}, [g, el('span', { class: 'n' })]), el('div', { class: 'b-grid' }, groups[g])])
      d.addEventListener('toggle', () => { if (d.open) openGroups.add(g); else openGroups.delete(g) })
      return d
    }))
    fit()
    update()
  }

  // every value on the form, including the other shape's fields and placement, to carry across a switch
  function readFormAll () {
    const form = {}
    for (const n of formEl.querySelectorAll('[name]')) form[n.name] = n.dataset.toggle ? (n.checked ? '1' : '0') : n.value
    return form
  }

  formEl.addEventListener('input', e => {
    const t = e.target
    if (t.dataset.pair) formEl.querySelector(`[name="${t.dataset.pair}"]`).value = t.value
    else if (t.type === 'number') { const r = formEl.querySelector(`[data-pair="${t.name}"]`); if (r) r.value = t.value }
    if (t.tagName === 'TEXTAREA') grow(t)
    const name = t.name || t.dataset.pair || ''
    update(!name.startsWith('_'))
  })
  formEl.addEventListener('change', e => { if (e.target.tagName === 'SELECT' || e.target.type === 'checkbox') update(!(e.target.name || '').startsWith('_')) })
  formEl.addEventListener('click', e => {
    const b = e.target.closest('[data-undo]')
    if (!b) return
    e.preventDefault()
    const v = cur.def.variables.find(x => x.id === b.dataset.undo)
    setValue(v.id, v.default)
    update()
  })
  everyEl.addEventListener('change', () => update(false))
  function presetIndex (key, start, compFile) {
    if (!Object.keys(start || {}).length) return ''
    const i = (PRESETS[key] || []).findIndex(p => JSON.stringify(p.values) === JSON.stringify(start) && (!compFile || p.comp === compFile))
    return i < 0 ? '' : String(i)
  }
  $('b-preset').addEventListener('change', e => {
    const picked = e.target.value
    const p = (PRESETS[cur.key] || [])[Number(picked)]
    if (picked === '' || !p) load(cur.key, {}, cur.comp.file)
    // load() picks the menu entry from the values; two styles can share values, so keep the one chosen
    else { load(cur.key, p.values, p.comp); $('b-preset').value = picked }
  })
  $('b-reset').addEventListener('click', () => load(cur.key, cur.start, cur.comp.file))
  $('b-template').addEventListener('change', e => load(e.target.value))
  $('b-copy').addEventListener('click', async e => {
    const b = e.currentTarget
    try { await navigator.clipboard.writeText(blockEl.textContent); b.textContent = 'Copied' } catch (err) {
      getSelection().selectAllChildren(blockEl); b.textContent = 'Press Cmd-C'
    }
    setTimeout(() => { b.textContent = 'Copy block' }, 1500)
  })
  new ResizeObserver(() => cur && fit()).observe(stage)

  // one builder, moved to the top of whichever tab is open
  const remembered = {}
  // the gallery's modal hosts the builder itself: it calls load when a still opens and stop when it closes
  window.cueBuilder = {
    load,
    stop () { token++; if (tl) tl.pause(); tl = null; frame.removeAttribute('srcdoc') }
  }
  function place () {
    if (!document.querySelector('.builder-slot')) return
    const id = (location.hash || '').slice(1) || document.querySelector('section')?.id
    const target = document.querySelector(`.builder-slot[data-category="${id}"]`)
    if (!target) { builder.hidden = true; if (tl) tl.pause(); return }
    builder.hidden = false
    target.append(builder)
    const keys = Object.keys(DEFS).filter(k => DEFS[k].tab === id)
    $('b-template').replaceChildren(...keys.map(k => el('option', { value: k }, DEFS[k].type)))
    if (!cur || DEFS[cur.key].tab !== id) {
      const r = remembered[id]
      if (r) { load(r.key, r.values, r.comp); $('b-preset').value = r.preset } else load(keys[0])
    }
    else $('b-template').value = cur.key
  }
  addEventListener('hashchange', () => {
    if (!document.querySelector('.builder-slot')) return
    if (cur) remembered[DEFS[cur.key].tab] = { key: cur.key, values: readFormAll(), comp: cur.comp.file, preset: $('b-preset').value }
    place()
  })
  document.addEventListener('click', e => {
    const b = e.target.closest('.cfg-btn')
    if (!b) return
    const comp = (b.dataset.video || '').includes('vertical') ? 'vertical.html' : undefined
    load(b.dataset.template, b.dataset.values ? JSON.parse(b.dataset.values) : {}, comp)
    builder.scrollIntoView({ behavior: 'smooth', block: 'start' })
  })
  // a fresh clone has no brand pack or motion packages until `dgvt setup`: say so instead of a blank preview
  Promise.all(['live/assets/gsap.min.js', 'live/assets/textures/d-pink-wide.png', 'live/assets/official/shapes/globe-copper.png']
    .map(u => fetch(u, { method: 'HEAD' }).then(r => r.ok, () => false))).then(([gsap, tex, props]) => {
    const gone = [!gsap && 'the motion packages', !(tex && props) && 'the brand pack'].filter(Boolean)
    if (!gone.length) return
    const m = $('b-missing')
    m.hidden = false
    m.innerHTML = `The live preview needs ${gone.join(' and ')}. Run <code>python3 -m dgvt setup</code>, then refresh. ` +
      'The settings and the block work without them.'
  })
  place()
  tick()
'''


def presets(recs=None):
    """{'category/type': [{label, values, comp}]}: every gallery style of a template, to start from.
    Read from previews.json (the list render_all.py renders), so a fresh clone with no renders has
    the same styles. The bare style (named after the template) is the template's own look, so it is
    left out. The slots style shows each text field's name where its words go."""
    out = {}
    jobs = json.loads((TEMPLATES / 'previews.json').read_text())
    for job in sorted(jobs, key=lambda j: j.get('name') or ''):
        parts = job['template'].split('/')
        key, comp = '/'.join(parts[:2]), (parts[2] if len(parts) > 2 else 'index.html')
        style = parts[1]
        # render.py names an unnamed 9:16 job <template>-vertical
        name = job.get('name') or (f'{style}-vertical' if comp == 'vertical.html' else style)
        if name == style:
            continue
        label = name[len(style) + 1:] if name.startswith(style + '-') else name
        if label == 'slots':
            label = 'slots (each text field shows its name)'
        out.setdefault(key, []).append({'label': label, 'values': job.get('vars') or {}, 'comp': comp})
    return {k: sorted(v, key=lambda x: x['label']) for k, v in out.items()}


def script(recs=None, tab=None):
    """The builder markup and script: the shared block writer, the data, the gallery's renders as
    styles to start from, and the form. tab(key) names the gallery tab a template shows under,
    when that isn't its folder."""
    found = defs()
    for key, d in found.items():
        d['tab'] = tab(key) if tab else d['category']
    data = json.dumps(found, ensure_ascii=False).replace('</', '<\\/')
    styles = json.dumps(presets(recs), ensure_ascii=False).replace('</', '<\\/')
    return BUILDER, f'''<script>
(() => {{
{(HERE / 'cueblock.js').read_text()}
const DEFS = {data}
const PRESETS = {styles}
{UI}
}})()
</script>'''
