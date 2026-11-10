// Waveform lab help: hover or focus any setting to see what it does, what each value means, how to
// set it on a page and in a video, and small live previews of its values drawn with the current
// settings. Lab only; nothing here ships with dg-waveform.
(function () {
  'use strict'

  const PH = 'Placeholder look until design sends real textures.'
  const LIVE = ['scroll', 'spectrum', 'level']

  // what:   one plain sentence
  // opts:   value -> what it does (for menus, and for slider landmarks)
  // pv:     values to preview, drawn with every other setting as it is now
  // modes:  only matters in these modes (a warning shows otherwise)
  // video:  how to set it on a render; web: false = has no effect in video
  const HELP = {
    material: {
      what: 'What the bars are made of.',
      opts: {
        glass: 'Clear frosted bars, drawn in code. The deepgram.com site look.',
        'glass-outline': 'See-through bars with a thin light rim. Measured from the Speak chapter glyph.',
        flat: 'Solid white, no lighting. Measured from the voice agent card.',
        paper: `Multiply blend, so it nearly vanishes on dark backdrops. ${PH}`,
        clay: PH, stone: PH, 'dark-stone': `${PH} The name is ours; the kit doesn't name it.`,
        bakelite: PH, vinyl: PH, copper: PH, aluminum: PH,
      },
      pv: ['glass', 'glass-outline', 'flat', 'stone', 'bakelite', 'copper'],
      video: '--material NAME',
      note: 'Every material plays live in the gallery below; click a tile to pick it.',
    },
    unplayed: {
      what: 'How the bars after the play point look, so you can see how far along the clip is.',
      opts: {
        auto: 'Picks for you: outline normally, flat on a brick, ghost for glass-outline and flat.',
        outline: 'Hollow glass rim, like the site.',
        flat: 'Sunk into the surface, unlit.',
        ghost: 'A faded copy of the played bars.',
        glass: 'Clear glass bars.',
        same: 'Identical to played bars. Progress is invisible; pair it with the playhead.',
        hidden: 'Not drawn at all. Bars appear as the clip plays.',
      },
      pv: ['auto', 'outline', 'flat', 'ghost', 'same', 'hidden'],
      modes: ['progress'],
      video: '--set unplayed=VALUE',
    },
    brick: {
      what: 'A slab behind the bars, so they look carved out of a block, like the Speak tablets. Turns the panel off and makes the stage taller.',
      opts: { off: 'No slab.', match: 'Slab in the same material as the bars.', 'any material': 'Slab in that material, bars in theirs.' },
      pv: ['', 'match', 'stone', 'dark-stone'],
      video: '--set brick=match  (add --panel none and a taller --set height=…)',
      note: `${PH} The real slabs have a carved pocket and stepped bars this doesn't draw yet.`,
    },
    depth: {
      what: 'How far each bar stands out of the surface: the size of its edge highlight and side shading.',
      opts: { '-1 (auto)': 'Flat normally, raised 0.35 on a brick.', 0: 'Flush with the surface.', 1: 'Raised a full bar width.' },
      pv: [-1, 0, 0.5, 1],
      video: '--set depth=0.5',
      note: 'Easiest to see with a brick on.',
    },
    panel: {
      what: 'The rounded box behind the waveform.',
      opts: {
        glass: 'Blurs whatever is behind it. Web only: a video file can\'t blur footage it doesn\'t have, so renders use frost instead.',
        frost: 'Dark wash plus white haze. Reads over any footage. The video default.',
        none: 'Bars only, nothing behind them.',
      },
      pv: ['glass', 'frost', 'none'],
      video: '--panel frost  or  --panel none',
    },
    tint: {
      what: 'A color for the bars, as a hex value. Empty means none.',
      opts: { glass: 'A color wash over the clear bars.', 'glass-outline': 'A light wash inside the rim.', flat: 'The bar color itself.', others: 'Ignored.' },
      pv: ['', '#E042FF', '#13EF93', '#FFB800'],
      video: '--set tint=#E042FF',
    },
    backdrop: {
      what: 'What sits behind the stage and the gallery in this lab, to check contrast. It is not part of the waveform and doesn\'t ship.',
      opts: { 'teal … violet': 'The felt textures from the motion kit.', dark: 'Plain dark gray.', light: 'Plain light gray.' },
    },
    mode: {
      what: 'What the bars show.',
      opts: {
        progress: 'The whole clip at once. Bars fill left to right as it plays. Use for voice samples and clips.',
        scroll: 'Recent loudness scrolling right to left, like a live meter. Use for the mic.',
        spectrum: 'Each bar is a pitch band, mirrored from the center. Moves with the voice.',
        level: 'One shape that swells with overall loudness. A "speaking" indicator.',
      },
      pv: ['progress', 'scroll', 'spectrum', 'level'],
      video: '--style VALUE',
    },
    bars: {
      what: 'How many bars.',
      opts: { 12: 'Chunky, reads at a glance.', 28: 'Default.', 60: 'Fine detail, like an audio editor.' },
      pv: [12, 28, 60],
      video: '--set bars=48',
    },
    gap: {
      what: 'Space between bars, as a share of each bar\'s slot.',
      opts: { 0: 'Bars touch.', 0.16: 'Default.', 0.5: 'Half bar, half space.' },
      pv: [0.04, 0.16, 0.46],
      video: '--set gap=0.3',
    },
    radius: {
      what: 'How rounded the bar corners are, as a share of bar width.',
      opts: { 0: 'Square corners.', 0.24: 'Default, slightly rounded.', 0.5: 'Fully round ends (pills).' },
      pv: [0, 0.24, 0.5],
      video: '--set radius=0.5',
    },
    minheight: {
      what: 'The shortest a bar can get, as a share of full height, so silence still shows a row of bars.',
      opts: { 0: 'Silent bars vanish.', 0.07: 'Default, a thin row.', 0.3: 'Always a solid band (the glyph look).' },
      pv: [0, 0.07, 0.3],
      video: '--set min_height=0.2',
    },
    align: {
      what: 'Which way bars grow.',
      opts: { center: 'Up and down from the middle, mirrored. The site look.', bottom: 'Up from the bottom, like an equalizer.', top: 'Down from the top.' },
      pv: ['center', 'bottom', 'top'],
      video: '--set align=bottom',
    },
    shadow: {
      what: 'A soft drop shadow under each bar.',
      opts: { true: 'On. Lifts bars off busy footage.', false: 'Off. Cleaner, flatter.' },
      pv: ['true', 'false'],
      video: '--set shadow=0',
    },
    bevel: {
      what: 'A light edge on the top left of each bar and shade on the bottom right, for a 3D feel.',
      opts: { true: 'On.', false: 'Off.' },
      pv: ['true', 'false'],
      web: false,
    },
    pulse: {
      what: 'How much the bars near the play point bounce with the voice while it plays.',
      opts: { 0: 'Still; only the fill moves.', 0.8: 'Default, a lively bump.', 1: 'Strongest bounce.' },
      pv: [0, 0.8],
      modes: ['progress'],
      video: '--set pulse=0',
      note: 'Previews freeze one moment; press Play to see it move.',
    },
    pulsewidth: {
      what: 'How many bars on each side of the play point bounce.',
      opts: { 1: 'Just the bars at the play point.', 4: 'Default.', 10: 'A wide swell.' },
      pv: [1, 4, 10],
      modes: ['progress'],
      video: '--set pulse_width=6',
    },
    playhead: {
      what: 'A thin vertical line at the play point.',
      opts: { false: 'No line.', true: 'Line on. The voice card has one.' },
      pv: ['false', 'true'],
      modes: ['progress'],
      video: '--set playhead=1',
    },
    scale: {
      what: 'How loudness turns into bar height.',
      opts: {
        linear: 'True to the signal. Quiet parts look small.',
        sqrt: 'Lifts quiet parts. Busier, still honest.',
        db: 'Like a meter: everything above the floor looks tall.',
      },
      pv: ['linear', 'sqrt', 'db'],
      video: '--set scale=sqrt',
    },
    gain: {
      what: 'Multiplies loudness before scaling. Use it when a quiet recording makes short bars.',
      opts: { 0.6: 'Shorter.', 1: 'As recorded.', 2: 'Taller. Loud parts hit the top.' },
      pv: [0.6, 1, 2],
      video: '--set gain=1.5',
    },
    attack: {
      what: 'How fast bars jump up when the sound gets louder.',
      opts: { 1: 'Instant, twitchy.', 0.6: 'Default.', 0.1: 'Slow rise, smooth.' },
      modes: LIVE, web: false,
      note: 'Only for live input and the moving modes. Try it with Mic or Live from file.',
    },
    release: {
      what: 'How fast bars fall when the sound gets quieter.',
      opts: { 1: 'Drops instantly.', 0.18: 'Default, a short fall.', 0.04: 'Slow decay, floaty.' },
      modes: LIVE, web: false,
      note: 'Only for live input and the moving modes. Try it with Mic or Live from file.',
    },
    rate: {
      what: 'Scroll mode: new bars per second, which is how fast the waveform moves.',
      opts: { 8: 'Slow drift.', 30: 'Default.', 60: 'Fast ticker.' },
      modes: ['scroll'], web: false,
    },
    // buttons
    play: { what: 'Plays the loaded clip through the waveform. Click the waveform itself to seek.' },
    mic: { what: 'Draws your microphone live. Switches the mode to scroll if it was on progress. On a page: el.startMic().' },
    listen: { what: 'Draws from the clip\'s actual sound as it plays, instead of the precomputed data. Switches progress to spectrum. On a page: el.listenToMedia().' },
    'preset-glyph': {
      what: 'Sets the look measured from the outline glass glyph at the start of each Speak chapter: glass-outline, 21 touching bars, no panel, no shadow.',
      video: '--preset glyph',
      note: 'Only changes shape and material; your other settings stay.',
    },
    'preset-card': {
      what: 'Sets the look measured from the voice agent card in the Speak video: 48 white pills, a playhead, no panel.',
      video: '--preset card',
      note: 'White bars: on light footage add a frost panel so they read.',
    },
    pick: { what: 'Load your own audio or video file (or drop one on the stage). It stays in this browser; nothing uploads.' },
  }

  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]))
  const label = v => v === '' ? 'off' : String(v) === '-1' ? 'auto' : String(v)

  function init({ wf, stage, modeOf }) {
    const box = document.getElementById('help')
    let timer = 0, current = null

    // a "?" next to every setting that has help
    const targets = []
    for (const c of document.querySelectorAll('aside [data-k], #backdrop')) {
      const key = c.dataset.k || c.id
      const row = c.closest('label')
      if (!HELP[key] || !row) continue
      row.querySelector('span').insertAdjacentHTML('beforeend', '<i class="q" aria-hidden="true">?</i>')
      targets.push([row, key, c])
    }
    for (const b of document.querySelectorAll('aside button')) {
      const key = b.dataset.preset ? 'preset-' + b.dataset.preset : b.id
      if (!HELP[key]) continue
      b.dataset.help = ''  // the ? is drawn by CSS, so buttons that rename themselves keep it
      targets.push([b, key, null])
    }

    const valueOf = (key, c) => c ? c.value : null

    function previews(key, h, cur) {
      if (!h.pv || !wf.waveform.data) return ''
      const bg = getComputedStyle(stage)
      const style = `background-image:${bg.backgroundImage};background-color:${bg.backgroundColor}`
      return '<div class="pv">' + h.pv.map(v =>
        `<figure class="${String(v) === String(cur) ? 'cur' : ''}" style="${esc(style)}"><dg-waveform data-v="${esc(v)}"></dg-waveform><figcaption>${esc(label(v))}</figcaption></figure>`
      ).join('') + '</div>'
    }

    function fill(key, c) {
      const h = HELP[key]
      const cur = valueOf(key, c)
      let html = `<h3>${esc(c ? (c.closest('label').querySelector('span').firstChild.textContent) : key.replace('preset-', 'preset: '))}</h3><p>${esc(h.what)}</p>`
      if (h.opts) {
        html += '<ul class="opts">' + Object.entries(h.opts).map(([v, d]) =>
          `<li class="${cur !== null && v === label(cur) || v === String(cur) ? 'cur' : ''}"><b>${esc(v)}</b> ${esc(d)}</li>`).join('') + '</ul>'
      }
      if (h.modes && !h.modes.includes(modeOf())) html += `<p class="warn">No effect in ${esc(modeOf())} mode. Works in: ${esc(h.modes.join(', '))}.</p>`
      if (h.note) html += `<p class="meta">${esc(h.note)}</p>`
      if (key !== 'backdrop' && !key.startsWith('preset') && !['play', 'mic', 'listen', 'pick'].includes(key)) {
        html += `<p class="meta">On a page: <code>${esc(key)}="…"</code> &nbsp; In video: ${h.web === false ? 'not used' : `<code>${esc(h.video || '')}</code>`}</p>`
      } else if (h.video) html += `<p class="meta">In video: <code>${esc(h.video)}</code></p>`
      html += previews(key, h, cur)
      box.innerHTML = html
    }

    // each preview copies the main waveform's settings, changes one, and freezes one moment
    function draw(key) {
      const src = wf.waveform
      const t = src.t > 0.3 ? src.t : (src.data.duration || 5) * 0.45
      for (const el of box.querySelectorAll('.pv dg-waveform')) {
        for (const a of wf.attributes) {
          if (['id', 'src', 'peaks', 'for', 'controls', 'aria-label', 'style', 'class'].includes(a.name)) continue
          el.setAttribute(a.name, a.value)
        }
        const v = el.dataset.v
        if (v === '') el.removeAttribute(key)
        else el.setAttribute(key, v)
        if (key === 'brick' && v) el.setAttribute('panel', 'none')
        const w = el.waveform
        w.data = src.data
        w.overview = src.overview
        w.ready().then(() => { w.fit(); w.setTime(t) })
      }
    }

    function place(anchor) {
      const r = anchor.getBoundingClientRect()
      const aside = document.querySelector('aside').getBoundingClientRect()
      const wide = innerWidth > 860
      box.classList.add('on')
      const bh = box.offsetHeight, bw = box.offsetWidth
      let x = wide ? aside.right + 12 : Math.max(16, Math.min(r.left, innerWidth - bw - 16))
      let y = wide ? r.top - 10 : r.bottom + 6
      if (!wide && y + bh > innerHeight - 12) y = r.top - bh - 6
      y = Math.max(12, Math.min(y, innerHeight - bh - 12))
      box.style.left = x + 'px'
      box.style.top = y + 'px'
    }

    function show(anchor, key, c) {
      current = anchor
      fill(key, c)
      place(anchor)
      draw(key)
    }
    function hide(anchor) {
      clearTimeout(timer)
      if (anchor && anchor !== current) return
      current = null
      box.classList.remove('on')
      box.innerHTML = ''
    }

    for (const [el, key, c] of targets) {
      el.addEventListener('mouseenter', () => { clearTimeout(timer); timer = setTimeout(() => show(el, key, c), 180) })
      el.addEventListener('mouseleave', () => hide(el))
      el.addEventListener('focusin', () => show(el, key, c))
      el.addEventListener('focusout', () => hide(el))
      // changing the value redraws the help, so the highlighted option and previews follow
      if (c) c.addEventListener('input', () => { if (current === el) show(el, key, c) })
    }
    document.addEventListener('keydown', e => { if (e.key === 'Escape') hide() })
  }

  window.LabHelp = { init, HELP }
})()
