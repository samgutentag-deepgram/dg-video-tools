"""The gallery's cue block builder: for every template, a live preview, its fields as dropdowns,
sliders and text boxes, and the fenced cue block svt reads (svt/cueblock.py). Everything comes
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
from svt import cueblock  # noqa: E402

# what svt puts in a field the block leaves out, when that differs from the template default
# (svt/graphics.py _block_fills)
SVT_FILLS = {
    'intro/title-card': 'Left out, svt fills title with the video title and turns music and the logo sting off.',
    'outro/brand-card': 'Left out, svt fills headline, name, role, links and next_label with the presenter, and turns music off.',
    'lower-third/speak-band': 'Left out, svt fills name, title and company with the presenter.',
    'extra/thumbnail': 'Left out, svt fills headline with the video title and photo with the presenter cutout.',
    'extra/waveform': 'svt fills data, seconds and the position from the [PLAY] clip after the block.',
    'extra/waveform-captions': 'svt fills data, words, seconds and the position from the [PLAY] clip after the block.',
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
        return {'kind': 'textarea' if i in LONG else 'text'}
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
                               'label': v.get('label', ''), 'control': control(v, slots, props)} for v in variables],
                'slots': slots,
                'sided': name.startswith(cueblock.SIDED),
                'compositions': comps,
                'fills': SVT_FILLS.get(name, ''),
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
    return values if isinstance(values, dict) else {}


def slot(category):
    return f'<div class="builder-slot" data-category="{category}"></div>'


BUILDER = '''
<div id="builder" class="builder">
  <div class="b-head">
    <h3>Build a cue block</h3>
    <select id="b-template" aria-label="Template"></select>
    <span id="b-comps"></span>
    <span class="b-note" id="b-about"></span>
  </div>
  <div class="b-cols">
    <div class="b-preview">
      <div class="b-stage" id="b-stage"><iframe id="b-frame" title="Live preview" tabindex="-1"></iframe></div>
      <div class="b-transport">
        <button type="button" id="b-play">Pause</button>
        <input type="range" id="b-scrub" min="0" max="1000" value="0" aria-label="Scrub">
        <span id="b-time">0.0 s</span>
      </div>
      <p class="b-note">Live: the template itself, running in the page with these values. Final renders come from svt.</p>
    </div>
    <div class="b-form" id="b-form"></div>
    <div class="b-out">
      <div class="b-actions">
        <button type="button" id="b-copy" class="primary">Copy block</button>
        <button type="button" id="b-reset">Reset</button>
        <label><input type="checkbox" id="b-every"> Every field</label>
      </div>
      <pre id="b-block"></pre>
      <p class="b-note">Paste it into script.md on its own lines, right after the line it goes with. Fields left at
      the template default stay out of the block.</p>
    </div>
  </div>
</div>'''

CSS = '''
  .cfg-btn { font: 13px -apple-system, system-ui, sans-serif; padding: 3px 10px; border-radius: 999px; cursor: pointer;
             border: 1px solid #E042FF; background: transparent; color: inherit; margin-left: 8px; vertical-align: middle; }
  .cfg-btn:hover { background: #E042FF; color: #1D1D1D; }
  .builder { border: 1px solid var(--line); border-radius: 12px; background: var(--card); padding: 16px 18px; margin: 12px 0 8px;
             font-family: -apple-system, system-ui, sans-serif; }
  .b-head { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 12px; }
  .b-head h3 { margin: 0; font-size: 18px; }
  .b-head select, .b-form input, .b-form select, .b-form textarea, .b-actions button, .b-transport button, #b-comps button {
    font: 14px system-ui; padding: 6px 8px; border-radius: 6px; border: 1px solid var(--line); background: var(--bg); color: var(--fg); }
  #b-comps button.on { background: #E042FF; border-color: #E042FF; color: #1D1D1D; }
  .b-note { color: var(--muted); font-size: 13px; margin: 6px 0 0; }
  .b-head .b-note { margin: 0; }
  .b-cols { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr) minmax(0, .9fr); gap: 20px; align-items: start; }
  .b-stage { position: relative; width: 100%; overflow: hidden; border-radius: 8px;
             background: linear-gradient(90deg, #2b2e35 0 50%, #e8e5df 50% 100%); }
  .b-stage iframe { position: absolute; left: 0; top: 0; border: 0; transform-origin: 0 0; pointer-events: none; }
  .b-transport { display: flex; align-items: center; gap: 10px; margin-top: 8px; font-size: 13px; }
  .b-transport input { flex: 1; accent-color: #E042FF; }
  #b-time { min-width: 4.5em; text-align: right; color: var(--muted); font-variant-numeric: tabular-nums; }
  .b-form { display: grid; gap: 10px; max-height: 72vh; overflow-y: auto; padding-right: 6px; }
  .b-form h4 { margin: 6px 0 0; font: 600 12px system-ui; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); }
  .b-form .field { display: grid; gap: 3px; }
  .b-form .field > span { font-size: 13px; font-weight: 600; display: flex; justify-content: space-between; gap: 8px; }
  .b-form .field.changed > span code { color: #E042FF; }
  .b-form .field small { color: var(--muted); font-size: 12px; line-height: 1.35; }
  .b-form input[type=text], .b-form select, .b-form textarea { width: 100%; box-sizing: border-box; }
  .b-form textarea { min-height: 3.2em; resize: vertical; }
  .b-form .range { display: flex; gap: 8px; align-items: center; }
  .b-form .range input[type=range] { flex: 1; accent-color: #E042FF; }
  .b-form .range input[type=number] { width: 6.5em; }
  .b-form .toggle { display: flex; gap: 8px; align-items: center; font-size: 14px; }
  .b-form .toggle input { accent-color: #E042FF; width: 18px; height: 18px; }
  .b-out { position: sticky; top: 64px; }
  .b-actions { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; font-size: 14px; }
  .b-actions button.primary { background: #E042FF; border-color: #E042FF; color: #1D1D1D; font-weight: 600; cursor: pointer; }
  #b-block { font-size: 13px; min-height: 8em; margin-top: 10px; word-break: normal; overflow-wrap: anywhere; }
  @media (max-width: 1100px) { .b-cols { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); } .b-out { grid-column: 1 / -1; position: static; } }
  @media (max-width: 700px) { .b-cols { grid-template-columns: 1fr; } .b-form { max-height: none; } }
  @media print { .builder { display: none; } }
'''

UI = r'''
  const $ = id => document.getElementById(id)
  const builder = $('builder'), formEl = $('b-form'), blockEl = $('b-block'), everyEl = $('b-every')
  const frame = $('b-frame'), stage = $('b-stage'), scrub = $('b-scrub'), playBtn = $('b-play')
  const htmlCache = {}
  let cur = null, tl = null, playing = true, timer = null, token = 0
  const el = (tag, attrs = {}, kids = []) => {
    const n = document.createElement(tag)
    for (const [k, v] of Object.entries(attrs)) if (v !== undefined && v !== null && v !== false) n.setAttribute(k, v)
    for (const kid of [].concat(kids)) n.append(kid)
    return n
  }
  const sentence = s => (s || '').replace(/([^.!?])$/, '$1.')

  function field (v, start) {
    const c = v.control
    const value = v.id in start ? start[v.id] : v.default
    let input
    if (c.kind === 'select') {
      const opts = [...c.options]
      if (!opts.includes(String(value ?? ''))) opts.unshift(String(value ?? ''))
      input = el('select', { name: v.id }, opts.map(o => el('option', { value: o }, o === '' ? '(none)' : o)))
      input.value = String(value ?? '')
    } else if (c.kind === 'toggle') {
      input = el('label', { class: 'toggle' }, [el('input', { type: 'checkbox', name: v.id, 'data-toggle': '1' }), c.on])
      input.querySelector('input').checked = Number(value) === 1
    } else if (c.kind === 'range') {
      const num = Number(value)
      const lo = Math.min(c.min, num), hi = Math.max(c.max, num)
      const r = el('input', { type: 'range', min: lo, max: hi, step: c.step, 'data-pair': v.id })
      const n = el('input', { type: 'number', name: v.id, step: 'any' })
      r.value = n.value = num
      input = el('div', { class: 'range' }, [r, n])
    } else {
      input = el(c.kind === 'textarea' ? 'textarea' : 'input', { name: v.id, type: c.kind === 'text' ? 'text' : undefined, rows: 2 })
      input.value = value ?? ''
    }
    const text = cur.def.slots.includes(v.id) ? 'text on screen' : ''
    const dflt = v.default === '' ? 'empty' : v.default
    return el('label', { class: 'field', 'data-id': v.id }, [
      el('span', {}, [el('code', {}, v.id), el('small', {}, text)]), input,
      el('small', {}, sentence(v.label) + ` Default: ${dflt}.`)])
  }

  function readForm () {
    const form = {}
    for (const n of formEl.querySelectorAll('[name]')) {
      if (n.name.startsWith('_')) continue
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
    if (rebuild) { clearTimeout(timer); timer = setTimeout(() => preview(liveVars(form)), 250) }
  }

  function fit () {
    const comp = cur.comp
    const width = stage.clientWidth
    const tall = comp.h > comp.w
    const height = tall ? Math.min(width * comp.h / comp.w, window.innerHeight * 0.7) : width * comp.h / comp.w
    const scale = height / comp.h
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
    tl.seek(Math.min(at, tl.duration()))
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
  scrub.addEventListener('input', () => { if (tl) { tl.pause(); tl.seek(scrub.value / 1000 * tl.duration()); if (playing) tl.play() } })
  playBtn.addEventListener('click', () => {
    playing = !playing
    playBtn.textContent = playing ? 'Pause' : 'Play'
    if (tl) { if (playing) tl.play(tl.progress() >= 1 ? 0 : undefined); else tl.pause() }
  })

  function load (key, start = {}, compFile) {
    const def = DEFS[key]
    if (!def) return
    cur = { key, def, start, comp: def.compositions.find(c => c.file === compFile) || def.compositions[0] }
    tl = null
    $('b-template').value = key
    $('b-about').textContent = def.fills
    $('b-comps').replaceChildren(...(def.compositions.length > 1 ? def.compositions.map(c => {
      const b = el('button', { type: 'button', class: c === cur.comp ? 'on' : '' }, c.h > c.w ? '9:16' : '16:9')
      b.addEventListener('click', () => load(key, readForm(), c.file))
      return b
    }) : []))
    formEl.replaceChildren()
    formEl.append(el('h4', {}, 'Placement'))
    if (def.sided) {
      const sel = el('select', { name: '_side' }, SIDE_WORDS.map(w => el('option', { value: w }, w || 'svt picks (right first)')))
      formEl.append(el('label', { class: 'field' }, [el('span', {}, [el('code', {}, 'side')]), sel,
        el('small', {}, 'Screen right or left is as the viewer sees it. My right is your right hand, which shows on screen left. Shorts center every card.')]))
    }
    const at = el('div', { class: 'range' }, [el('input', { type: 'range', min: 0, max: 5, step: 0.1, value: 0, 'data-pair': '_at' }),
      el('input', { type: 'number', name: '_at', step: '0.1', value: 0 })])
    formEl.append(el('label', { class: 'field' }, [el('span', {}, [el('code', {}, 'at')]), at,
      el('small', {}, 'Seconds after the line before the block. 0 lands it right there.')]))
    const slots = def.variables.filter(x => def.slots.includes(x.id))
    const rest = def.variables.filter(x => !def.slots.includes(x.id))
    if (slots.length) formEl.append(el('h4', {}, 'Text'))
    slots.forEach(x => formEl.append(field(x, start)))
    if (rest.length) formEl.append(el('h4', {}, 'Settings'))
    rest.forEach(x => formEl.append(field(x, start)))
    fit()
    update()
  }

  formEl.addEventListener('input', e => {
    const t = e.target
    if (t.dataset.pair) formEl.querySelector(`[name="${t.dataset.pair}"]`).value = t.value
    else if (t.type === 'number') { const r = formEl.querySelector(`[data-pair="${t.name}"]`); if (r) r.value = t.value }
    update(!t.name || !t.name.startsWith('_') ? true : false)
  })
  formEl.addEventListener('change', e => { if (e.target.tagName === 'SELECT' || e.target.type === 'checkbox') update() })
  everyEl.addEventListener('change', () => update(false))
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
  function place () {
    const id = (location.hash || '').slice(1) || document.querySelector('section')?.id
    const target = document.querySelector(`.builder-slot[data-category="${id}"]`)
    if (!target) { builder.hidden = true; if (tl) tl.pause(); return }
    builder.hidden = false
    target.append(builder)
    const keys = Object.keys(DEFS).filter(k => DEFS[k].category === id)
    $('b-template').replaceChildren(...keys.map(k => el('option', { value: k }, DEFS[k].type)))
    if (!cur || DEFS[cur.key].category !== id) load(remembered[id] || keys[0])
    else $('b-template').value = cur.key
  }
  addEventListener('hashchange', () => { if (cur) remembered[DEFS[cur.key].category] = cur.key; place() })
  document.addEventListener('click', e => {
    const b = e.target.closest('.cfg-btn')
    if (!b) return
    const comp = (b.dataset.video || '').includes('vertical') ? 'vertical.html' : undefined
    load(b.dataset.template, b.dataset.values ? JSON.parse(b.dataset.values) : {}, comp)
    builder.scrollIntoView({ behavior: 'smooth', block: 'start' })
  })
  place()
  tick()
'''


def script():
    """The builder markup and script: the shared block writer, the data, and the form."""
    data = json.dumps(defs(), ensure_ascii=False).replace('</', '<\\/')
    return BUILDER, f'''<script>
(() => {{
{(HERE / 'cueblock.js').read_text()}
const DEFS = {data}
{UI}
}})()
</script>'''
