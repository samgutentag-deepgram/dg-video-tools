"""The gallery's configurator: a form for every template, built from the template's own variable
declarations, that writes the fenced cue block svt reads (svt/cueblock.py). gallery.py calls
defs() for the data and PANEL, CSS and script() for the page parts.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent
REPO = TEMPLATES.parent.parent
sys.path.insert(0, str(REPO))
from svt import cueblock  # noqa: E402

# what svt puts in a field the block leaves out, when that differs from the template default
# (svt/graphics.py _block_fills)
SVT_FILLS = {
    'intro/title-card': 'svt fills title with the video title and turns music and the logo sting off.',
    'outro/brand-card': 'svt fills headline, name, role, links and next_label with the presenter, and turns music off.',
    'lower-third/speak-band': 'svt fills name, title and company with the presenter.',
    'extra/thumbnail': 'svt fills headline with the video title and photo with the presenter cutout.',
    'extra/waveform': 'svt fills data, seconds and the position from the [PLAY] clip after it.',
    'extra/waveform-captions': 'svt fills data, words, seconds and the position from the [PLAY] clip after it.',
}
LONG = {'quote', 'message', 'excerpt', 'links', 'text', 'description', 'output', 'caption'}


def defs():
    """{'category/type': {category, type, variables, slots, sided, vertical, fills}} for every template."""
    out = {}
    for category in cueblock.CATEGORIES:
        for folder in sorted(p for p in (TEMPLATES / category).iterdir() if p.is_dir()):
            name = f'{category}/{folder.name}'
            variables = cueblock.declared(name)
            if variables is None:
                continue
            out[name] = {
                'category': category, 'type': folder.name,
                'variables': [{'id': v['id'], 'type': v.get('type', 'string'), 'default': v.get('default', ''),
                               'label': v.get('label', ''), 'long': v['id'] in LONG} for v in variables],
                'slots': cueblock.text_slots(variables),
                'sided': name.startswith(cueblock.SIDED),
                'vertical': (folder / 'vertical.html').is_file(),
                'fills': SVT_FILLS.get(name, ''),
            }
    return out


def options():
    """Suggestions for the texture and prop fields: the official names."""
    textures = [f'{i}-{c}' for i in 'abcd' for c in ('pink', 'teal', 'amber', 'green', 'rose')]
    shapes = REPO / 'brand' / 'official' / 'shapes'
    props = sorted(p.stem for p in shapes.glob('*.png')) if shapes.is_dir() else []
    return {'textures': textures, 'props': ['auto', 'auto:globe', 'auto:block', 'auto:soundbar', 'auto:rock', ''] + props}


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


PANEL = '''
<dialog id="cfg">
  <form method="dialog" class="cfg-head"><h2 id="cfg-title">Cue block</h2><button class="x" aria-label="Close">Close</button></form>
  <p class="blurb" id="cfg-about"></p>
  <div class="cfg-cols">
    <div class="cfg-form" id="cfg-form"></div>
    <div class="cfg-out">
      <video id="cfg-video" loop muted playsinline autoplay></video>
      <div class="cfg-actions">
        <button type="button" id="cfg-copy" class="primary">Copy block</button>
        <label><input type="checkbox" id="cfg-every"> Write every field</label>
        <button type="button" id="cfg-reset">Reset</button>
      </div>
      <pre id="cfg-block"></pre>
      <p class="files">Paste it into script.md on its own lines, right after the line it goes with. Fields you leave alone use the template default and stay out of the block.</p>
    </div>
  </div>
</dialog>'''

CSS = '''
  .cfg-btn { font: 13px -apple-system, system-ui, sans-serif; padding: 3px 10px; border-radius: 999px; cursor: pointer;
             border: 1px solid #E042FF; background: transparent; color: inherit; margin-left: 8px; vertical-align: middle; }
  .cfg-btn:hover { background: #E042FF; color: #1D1D1D; }
  dialog#cfg { width: min(1200px, 96vw); max-height: 92vh; padding: 20px 24px; border: 1px solid var(--line); border-radius: 12px;
               background: var(--bg); color: var(--fg); }
  dialog#cfg::backdrop { background: rgba(0, 0, 0, .55); }
  .cfg-head { display: flex; justify-content: space-between; align-items: center; margin: 0; }
  .cfg-head h2 { margin: 0; border: 0; padding: 0; }
  .cfg-head .x, .cfg-actions button { font: 14px system-ui; padding: 6px 12px; border-radius: 6px; border: 1px solid var(--line);
                                      background: var(--card); color: var(--fg); cursor: pointer; }
  .cfg-actions button.primary { background: #E042FF; border-color: #E042FF; color: #1D1D1D; font-weight: 600; }
  .cfg-cols { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 24px; align-items: start; }
  .cfg-form { display: grid; gap: 10px; }
  .cfg-form .field { display: grid; gap: 2px; font-family: -apple-system, system-ui, sans-serif; }
  .cfg-form .field > span { font-size: 13px; font-weight: 600; }
  .cfg-form .field > span code { font-weight: 600; }
  .cfg-form .field small { color: var(--muted); font-size: 12px; }
  .cfg-form .field.changed > span::after { content: " (changed)"; color: #E042FF; font-weight: 400; }
  .cfg-form input, .cfg-form select, .cfg-form textarea { font: 14px system-ui; padding: 6px 8px; border-radius: 6px;
           border: 1px solid var(--line); background: var(--card); color: var(--fg); width: 100%; box-sizing: border-box; }
  .cfg-form textarea { min-height: 3.2em; resize: vertical; }
  .cfg-form h4 { margin: 8px 0 0; font: 600 13px system-ui; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); }
  .cfg-out { position: sticky; top: 0; }
  .cfg-out video { width: 100%; background: #000; border-radius: 8px; }
  .cfg-out video:not([src]) { display: none; }
  .cfg-actions { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin: 10px 0 0; font: 14px system-ui; }
  #cfg-block { font-size: 13px; min-height: 6em; user-select: all; }
  @media (max-width: 800px) { .cfg-cols { grid-template-columns: 1fr; } .cfg-out { position: static; } }
'''

UI = r'''
  // the configurator: one form per template, from DEFS (the template's own variables)
  const dlg = document.getElementById('cfg')
  const formEl = document.getElementById('cfg-form')
  const blockEl = document.getElementById('cfg-block')
  const everyEl = document.getElementById('cfg-every')
  let cur = null
  const el = (tag, attrs = {}, kids = []) => {
    const n = document.createElement(tag)
    for (const [k, v] of Object.entries(attrs)) if (v !== undefined && v !== null) n.setAttribute(k, v)
    for (const kid of [].concat(kids)) n.append(kid)
    return n
  }
  function suggestions (id) {
    if (id === 'texture') return 'cfg-textures'
    if (['prop', 'slab', 'globe', 'shape', 'rock'].includes(id)) return 'cfg-props'
    return undefined
  }
  function field (v, start) {
    const value = v.id in start ? start[v.id] : v.default
    let input
    if (v.long) {
      input = el('textarea', { name: v.id, rows: 2 })
      input.value = value ?? ''
    } else {
      input = el('input', { name: v.id, type: v.type === 'number' ? 'number' : 'text', step: v.type === 'number' ? 'any' : undefined,
                            list: suggestions(v.id) })
      input.value = value ?? ''
    }
    const slot = cur.def.slots.includes(v.id) ? ' (text on screen)' : ''
    return el('label', { class: 'field', 'data-id': v.id }, [
      el('span', {}, [el('code', {}, v.id), slot]), input,
      el('small', {}, [(v.label || '').replace(/([^.!?])$/, '$1.'),
        v.default !== '' && v.default !== undefined ? ` Default: ${v.default}.` : ' Default: empty.'].join(''))])
  }
  function readForm () {
    const form = {}
    for (const n of formEl.querySelectorAll('[name]')) if (!n.name.startsWith('_')) form[n.name] = n.value
    return form
  }
  function update () {
    const form = readForm()
    const values = changedValues(cur.def, form, everyEl.checked)
    const place = { side: formEl.querySelector('[name=_side]')?.value || '', at: formEl.querySelector('[name=_at]')?.value || 0 }
    blockEl.textContent = blockText(cur.def, values, place)
    const changed = changedValues(cur.def, form, false)
    for (const f of formEl.querySelectorAll('.field[data-id]')) f.classList.toggle('changed', f.dataset.id in changed)
  }
  function open (key, start = {}, video = '') {
    const def = DEFS[key]
    if (!def) return
    cur = { key, def, start, video }
    document.getElementById('cfg-title').textContent = `cue ${def.category} · ${def.type}`
    document.getElementById('cfg-about').textContent = [
      def.fills, def.vertical ? 'Has a 9:16 version: shorts use it on their own, always centered.' : ''].filter(Boolean).join(' ')
    const v = document.getElementById('cfg-video')
    if (video) v.src = video; else v.removeAttribute('src')
    formEl.replaceChildren()
    formEl.append(el('h4', {}, 'Placement'))
    if (def.sided) {
      const sel = el('select', { name: '_side' }, SIDE_WORDS.map(w => el('option', { value: w }, w || 'svt picks (right first)')))
      formEl.append(el('label', { class: 'field' }, [el('span', {}, [el('code', {}, 'side')]), sel,
        el('small', {}, 'Screen right or left is as the viewer sees it. My right is your right hand, which shows on screen left.')]))
    }
    const at = el('input', { name: '_at', type: 'number', step: '0.1', value: '0' })
    formEl.append(el('label', { class: 'field' }, [el('span', {}, [el('code', {}, 'at')]), at,
      el('small', {}, 'Seconds after the end of the line before the block. 0 lands it right there.')]))
    const slots = def.variables.filter(x => def.slots.includes(x.id))
    const rest = def.variables.filter(x => !def.slots.includes(x.id))
    if (slots.length) formEl.append(el('h4', {}, 'Text'))
    slots.forEach(x => formEl.append(field(x, start)))
    if (rest.length) formEl.append(el('h4', {}, 'Settings'))
    rest.forEach(x => formEl.append(field(x, start)))
    update()
    if (!dlg.open) dlg.showModal()
  }
  formEl.addEventListener('input', update)
  everyEl.addEventListener('change', update)
  document.getElementById('cfg-reset').addEventListener('click', () => open(cur.key, cur.start, cur.video))
  document.getElementById('cfg-copy').addEventListener('click', async e => {
    const b = e.currentTarget
    try { await navigator.clipboard.writeText(blockEl.textContent); b.textContent = 'Copied' } catch (err) {
      getSelection().selectAllChildren(blockEl); b.textContent = 'Press Cmd-C'
    }
    setTimeout(() => { b.textContent = 'Copy block' }, 1500)
  })
  dlg.addEventListener('close', () => document.getElementById('cfg-video').pause())
  document.addEventListener('click', e => {
    const b = e.target.closest('.cfg-btn')
    if (!b) return
    open(b.dataset.template, b.dataset.values ? JSON.parse(b.dataset.values) : {}, b.dataset.video || '')
  })
'''


def script():
    """The page's configurator script: the shared block writer, the data, and the form."""
    opts = options()
    lists = ''.join(f'<datalist id="cfg-{k}">' + ''.join(f'<option value="{v}">' for v in vals if v) + '</datalist>'
                    for k, vals in opts.items())
    data = json.dumps(defs(), ensure_ascii=False).replace('</', '<\\/')
    return lists, f'''<script>
(() => {{
{(HERE / 'cueblock.js').read_text()}
const DEFS = {data}
{UI}
}})()
</script>'''
