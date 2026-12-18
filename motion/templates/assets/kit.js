// Shared helpers for every template. Load after gsap.min.js:
//   <script src="assets/gsap.min.js"></script><script src="assets/kit.js"></script>
// Everything a person edits lives in the template's data-composition-variables, not here.
(function () {
  // The brand colors, from the brand kit's colors.css (kit.css imports it, and scripts run only after
  // stylesheets load). Read once here as plain hex, because HyperFrames paints colors per element.
  const PALETTE = (() => {
    const css = getComputedStyle(document.documentElement)
    const names = ['fuchsia', 'off_white', 'off_black', 'brass', 'bakelite', 'clay', 'led', 'glass',
                   'phosphor', 'light_gray', 'canvas', 'pure_black', 'pure_white']
    const out = {}
    for (const name of names) {
      const value = css.getPropertyValue('--dg-' + name.replace(/_/g, '-')).trim()
      if (!value) throw new Error(`brand color ${name} did not load: check assets/tokens/colors.css (the brand kit)`)
      out[name] = value
    }
    return out
  })()
  // The design system's easing curves (--dg-motion-easing-*, from the design system tokens kit.css
  // imports), as GSAP eases. GSAP has no cubic-bezier ease without the CustomEase plugin, so each curve
  // is solved here: find s where x(s) = p by bisection, return y(s). Durations stay video length.
  const EASING = (() => {
    const css = getComputedStyle(document.documentElement)
    const bezier = name => {
      const value = css.getPropertyValue('--dg-motion-easing-' + name).trim()
      const n = (value.match(/-?[\d.]+/g) || []).map(Number)
      if (n.length !== 4) throw new Error(`easing ${name} did not load: check assets/design-system/tokens.css (the brand kit)`)
      const [x1, y1, x2, y2] = n
      const at = (a, b, s) => 3 * (1 - s) * (1 - s) * s * a + 3 * (1 - s) * s * s * b + s * s * s
      return p => {
        if (p <= 0) return 0
        if (p >= 1) return 1
        let lo = 0, hi = 1, s = p
        for (let i = 0; i < 30; i++) {
          s = (lo + hi) / 2
          if (at(x1, x2, s) < p) lo = s; else hi = s
        }
        return at(y1, y2, s)
      }
    }
    return { standard: bezier('standard'), enter: bezier('enter'), exit: bezier('exit') }
  })()
  const root = document.getElementById('root')
  const W = Number(root.dataset.width)
  const H = Number(root.dataset.height)

  const K = {
    PALETTE, root, W, H,
    vertical: H > W,

    // Run the template once the brand fonts are loaded, so K.fit measures the real glyphs.
    // document.fonts.ready alone resolves too early: @font-face files only start loading once
    // text that uses them is laid out. HyperFrames waits for the timeline to be registered.
    ready(fn) {
      const faces = ['400', '500', '600', '700', '800', '900'].map(w => `${w} 100px "Work Sans"`)
        .concat(['400', '500', '700'].map(w => `${w} 100px "Azeret Mono"`))
        .concat(['400', '600'].map(w => `${w} 100px "Perfektta"`))
      Promise.all(faces.map(f => document.fonts.load(f).catch(() => null)))
        .then(() => fn(), () => fn())
    },

    vars() {
      const v = (window.__hyperframes && window.__hyperframes.getVariables()) || {}
      return v
    },

    // a variable color can be a brand name from brand.toml ("fuchsia", "glass") or any hex
    color(x, fallback) {
      if (!x) return fallback || PALETTE.fuchsia
      const key = String(x).trim().toLowerCase().replace(/[\s-]/g, '_')
      return PALETTE[key] || x
    },

    // Paint color variables onto elements as inline styles. Elements opt in with attributes
    // naming a variable: data-c="ink" (text color), data-bg="accent" (background),
    // data-bd="accent" (border color), data-fill="accent" (svg fill), data-stroke (svg stroke).
    // CSS custom properties changed at runtime did not reach the rendered frames in
    // HyperFrames 0.8.190 (text came out black), so colors go on each element directly.
    // Call it after building any elements that carry these attributes.
    theme(v, scope) {
      const base = scope || document
      K.keepCode(base)
      // a variable name resolves to its value; anything else is taken as a brand name or hex
      const pick = name => (name in v ? (v[name] === '' ? null : K.color(v[name])) : K.color(name))
      const rules = [['c', 'color'], ['bg', 'background'], ['bd', 'borderColor'], ['fill', 'fill'], ['stroke', 'stroke']]
      for (const [attr, prop] of rules) {
        base.querySelectorAll(`[data-${attr}]`).forEach(el => {
          const val = pick(el.getAttribute(`data-${attr}`))
          if (!val) return
          if (prop === 'fill' || prop === 'stroke') el.setAttribute(prop, val)
          else el.style[prop] = val
        })
      }
    },

    // Mono caps labels must not uppercase code. Inside any element drawn with text-transform:
    // uppercase, a code token keeps its case: a word in backticks (the backticks are dropped), a
    // --flag or -f, anything with _ = ( ) { } < > $ in it, and dg, the Deepgram CLI. URLs and plain
    // words still go to caps. A plural acronym (SDKs, APIs, URLs) keeps its lowercase s, so it never
    // reads SDKS. Safe to call more than once; theme and done both call it.
    CODE_TOKEN: /`([^`]+)`|(?<![\w.])(?:--?[a-z][\w-]*|[\w.-]*[_=(){}<>$][\w.=(){}<>$:\/-]*|dg)(?![\w.])|(?<![\w.])[A-Z]{2,}s(?!\w)/g,
    keepCode(scope) {
      const base = scope && scope.querySelectorAll ? scope : root
      const capped = Array.from(base.querySelectorAll('*'))
        .filter(el => !el.closest('.dg-code') && getComputedStyle(el).textTransform === 'uppercase')
      for (const el of capped) {
        const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT)
        const nodes = []
        while (walker.nextNode()) nodes.push(walker.currentNode)
        for (const node of nodes) {
          if (node.parentElement.closest('.dg-code')) continue
          const text = node.textContent
          K.CODE_TOKEN.lastIndex = 0
          if (!K.CODE_TOKEN.test(text)) continue
          K.CODE_TOKEN.lastIndex = 0
          const frag = document.createDocumentFragment()
          let at = 0
          for (const m of text.matchAll(K.CODE_TOKEN)) {
            if (m.index > at) frag.appendChild(document.createTextNode(text.slice(at, m.index)))
            const span = document.createElement('span')
            span.className = 'dg-code'
            span.textContent = m[1] != null ? m[1] : m[0]
            frag.appendChild(span)
            at = m.index + m[0].length
          }
          if (at < text.length) frag.appendChild(document.createTextNode(text.slice(at)))
          node.replaceWith(frag)
        }
      }
    },

    $(sel) { return document.querySelector(sel) },
    $$(sel) { return Array.from(document.querySelectorAll(sel)) },

    // set text; a literal \n in a variable becomes a line break (elements use white-space: pre-line)
    text(sel, str) {
      const el = typeof sel === 'string' ? K.$(sel) : sel
      if (el) el.textContent = String(str == null ? '' : str).replace(/\\n/g, '\n')
      // a real line break shows as one, and the rest still wraps (and K.fit measures it that way)
      if (el && el.textContent.includes('\n')) el.style.whiteSpace = 'pre-line'
      return el
    },

    // Break text into lines for templates that animate whole lines. A literal \n (or a real newline)
    // always breaks. Text with no breaks is split at word boundaries into the fewest lines (up to
    // maxLines) that fit maxW at `el`'s current font, with the lines balanced so none is a lone word.
    // If it still doesn't fit in maxLines, it returns maxLines balanced lines and the caller shrinks.
    wrapLines(text, el, maxW, maxLines) {
      const raw = String(text == null ? '' : text).replace(/\\n/g, '\n')
      if (raw.includes('\n')) return raw.split('\n').map(x => x.trim())
      const words = raw.split(/\s+/).filter(Boolean)
      if (!words.length) return ['']
      const probe = document.createElement('span')
      const cs = getComputedStyle(el)
      Object.assign(probe.style, { position: 'absolute', visibility: 'hidden', whiteSpace: 'nowrap',
        font: cs.font, letterSpacing: cs.letterSpacing, textTransform: cs.textTransform })
      document.body.appendChild(probe)
      const width = t => { probe.textContent = t; return probe.getBoundingClientRect().width }
      // best split of words into n lines: minimize the widest line (small n, so brute force is fine)
      const best = n => {
        let bestLines = null, bestW = Infinity
        const rec = (start, left, acc) => {
          if (left === 1) {
            const lines = [...acc, words.slice(start).join(' ')]
            const w = Math.max(...lines.map(width))
            if (w < bestW) { bestW = w; bestLines = lines }
            return
          }
          for (let i = start + 1; i <= words.length - left + 1; i++) rec(i, left - 1, [...acc, words.slice(start, i).join(' ')])
        }
        rec(0, Math.min(n, words.length), [])
        return [bestLines, bestW]
      }
      let out = [words.join(' ')]
      for (let n = 1; n <= Math.max(1, maxLines || 3); n++) {
        const [lines, w] = best(n)
        out = lines
        if (w <= maxW || n >= words.length) break
      }
      probe.remove()
      return out
    },

    // wrap each character (or word) in a span so it can animate on its own
    split(sel, by) {
      const el = typeof sel === 'string' ? K.$(sel) : sel
      const txt = el.textContent
      el.textContent = ''
      const parts = by === 'words' ? txt.split(/(\s+)/) : Array.from(txt)
      const out = []
      for (const p of parts) {
        if (p === '\n') { el.appendChild(document.createElement('br')); continue }
        if (/^\s+$/.test(p) && by === 'words') { el.appendChild(document.createTextNode(p)); continue }
        const s = document.createElement('span')
        s.className = by === 'words' ? 'w' : 'c'
        s.style.display = 'inline-block'
        s.style.whiteSpace = 'pre'
        s.textContent = p
        el.appendChild(s)
        out.push(s)
      }
      return out
    },

    // shrink an element's font size until it fits the box. Long words never clip.
    // Text wraps at word boundaries (kit.css balances the lines), so shrinking only starts once the
    // wrapped block is too tall, or a single word is too wide. It stops at `min` px: past that the
    // text keeps its size and the box grows, which beats unreadable type.
    fit(sel, maxW, maxH, min) {
      const el = typeof sel === 'string' ? K.$(sel) : sel
      if (!el) return
      let size = parseFloat(getComputedStyle(el).fontSize)
      const floor = Number(min) || 8
      let guard = 0
      // measure the text itself, not its box: a full-width block is always as wide as its parent
      const range = document.createRange()
      const box = () => { range.selectNodeContents(el); return range.getBoundingClientRect() }
      while (guard++ < 200 && size * 0.96 >= floor && (box().width > maxW + 1 || (maxH && box().height > maxH + 1))) {
        size *= 0.96
        el.style.fontSize = size + 'px'
      }
      return size
    },

    // Widen a card until one line (a command, a URL) fits on it unwrapped and uncut, up to maxW
    // (default: the frame less 64 px margins, 895 in 9:16). `extra` is anything that hangs past the
    // text on that line, like a cursor. Returns the card's new width.
    grow(card, sel, maxW, extra) {
      const el = typeof sel === 'string' ? K.$(sel) : sel
      if (!card || !el) return card ? card.offsetWidth : 0
      const ws = el.style.whiteSpace
      el.style.whiteSpace = 'pre'
      const range = document.createRange()
      range.selectNodeContents(el)
      const text = range.getBoundingClientRect().width + (Number(extra) || 0)
      el.style.whiteSpace = ws
      const cs = getComputedStyle(card)
      const pad = parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight) + parseFloat(cs.borderLeftWidth) + parseFloat(cs.borderRightWidth)
      const cap = Number(maxW) > 0 ? Number(maxW) : K.vertical ? 895 : K.W - 2 * 64
      const want = Math.min(cap, Math.ceil(text + pad + 2))
      if (want > card.offsetWidth) card.style.width = want + 'px'
      return card.offsetWidth
    },

    // A URL on one line: the card grows for it (K.grow); past the widest card it shrinks to `min`
    // px, then wraps anywhere. Never an ellipsis: a viewer has to be able to read the whole link.
    oneLine(card, sel, min) {
      const el = typeof sel === 'string' ? K.$(sel) : sel
      if (!card || !el) return
      el.style.whiteSpace = 'nowrap'
      K.grow(card, el)
      const cs = getComputedStyle(card)
      const inner = card.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)
      K.fit(el, inner, 0, Number(min) || 16)
      const range = document.createRange()
      range.selectNodeContents(el)
      if (range.getBoundingClientRect().width > inner + 1) Object.assign(el.style, { whiteSpace: 'normal', overflowWrap: 'anywhere' })
    },

    // deterministic random numbers, so every render of the same variables matches
    rng(seed) {
      let a = (Number(seed) || 1) >>> 0
      return function () {
        a |= 0; a = (a + 0x6D2B79F5) | 0
        let t = Math.imul(a ^ (a >>> 15), 1 | a)
        t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
        return ((t ^ (t >>> 14)) >>> 0) / 4294967296
      }
    },

    // speech-shaped bar heights 0..1: syllable bumps under a phrase envelope
    voice(n, seed) {
      const r = K.rng(seed || 7)
      const out = []
      let syll = 0
      for (let i = 0; i < n; i++) {
        const x = i / (n - 1)
        const env = Math.sin(Math.PI * x) ** 0.6
        if (i % 4 === 0) syll = 0.35 + r() * 0.65
        out.push(Math.max(0.06, env * syll * (0.7 + r() * 0.3)))
      }
      return out
    },

    // optional music: a static <audio id="music"> in the template; empty path = silent
    music(v) {
      const a = document.getElementById('music')
      if (!a) return
      if (!v.music) { a.remove(); return }
      a.setAttribute('src', v.music)
      if (v.music_offset) a.setAttribute('data-media-start', String(v.music_offset))
      if (v.music_volume != null) a.setAttribute('data-volume', String(v.music_volume))
    },

    // Shorts safe rectangle on 1080x1920 (brand.toml [shorts] safe): anything read sits inside it
    SAFE: { left: 65, right: 960, top: 270, bottom: 1248 },

    // a 9:16 card's top: at v.top_y when set, moved up as far as a tall card needs to end
    // 40 px above the bottom of the frame; else centered on v.center_y
    cardTop(v, h) {
      if (Number(v.top_y) > 0) return Math.min(Number(v.top_y), 1880 - h)
      return Number(v.center_y) - h / 2
    },

    // place a card after layout. 9:16: centered in the safe rectangle, its top at v.top_y when
    // set (the chest zone dgvt uses), else its center at v.center_y. 16:9: top-left corner at v.x, v.y.
    place(el, v) {
      if (K.vertical) {
        const s = K.SAFE
        el.style.left = (s.left + (s.right - s.left - el.offsetWidth) / 2) + 'px'
        el.style.top = K.cardTop(v, el.offsetHeight) + 'px'
      } else {
        el.style.left = v.x + 'px'
        el.style.top = v.y + 'px'
      }
    },

    // YouTube end screen: the last 20 s of a video can carry clickable elements. These boxes are
    // where the outro end-screen layouts leave room for them, on a 1920x1080 frame [x, y, w, h].
    // In YouTube Studio, place the elements over these boxes.
    ENDSCREEN: {
      videoA: [1136, 170, 640, 360],
      videoB: [1136, 570, 640, 360],
      subscribe: [192, 742, 188, 188],
    },
    // dashed placement guides for the end-screen boxes; turn off (guides 0) for the final render
    guides(show) {
      if (!show) return
      const labels = { videoA: 'End-screen video', videoB: 'End-screen video or playlist', subscribe: 'Subscribe' }
      for (const [k, [x, y, w, h]] of Object.entries(K.ENDSCREEN)) {
        const d = document.createElement('div')
        d.className = 'abs'
        Object.assign(d.style, {
          left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px',
          border: '3px dashed rgba(252,250,248,0.55)', borderRadius: k === 'subscribe' ? '50%' : '12px',
          display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center',
          font: '500 20px "Azeret Mono", monospace', color: 'rgba(252,250,248,0.7)', zIndex: 50,
        })
        d.textContent = labels[k]
        root.appendChild(d)
      }
    },

    // The design system's easing: things arriving use enter (out and soft), things leaving use exit,
    // things that stay on screen while they move use standard. 'none' stays linear.
    EASE: { out: EASING.enter, soft: EASING.enter, in: EASING.exit, inOut: EASING.standard },

    // Felt backdrop: the kit texture named by v.texture (brand/textures/<name>-wide.png), pushed in
    // slowly over the whole clip. v.texture "" leaves the frame transparent for stacking on footage.
    felt(tl, v, seconds) {
      const el = document.querySelector('.felt')
      if (!el) return
      if (!v.texture) { el.remove(); return }
      el.style.backgroundImage = `url("assets/textures/${v.texture}-wide.png")`
      tl.fromTo(el, { scale: 1 }, { scale: 1.06, duration: Number(seconds), ease: 'none' }, 0)
      K.feltLife(tl, el, v, seconds)
    },

    // Keep the felt alive: it drifts on a slow sway, breathes a little brighter and back, and a
    // soft pool of light wanders across it. v.felt_motion scales all of it (0 = still, 1 = default).
    feltLife(tl, el, v, seconds) {
      const k = v.felt_motion == null || v.felt_motion === '' ? 1 : Number(v.felt_motion)
      if (!(k > 0)) return
      const T = Number(seconds)
      const loop = (target, from, to, period, delay) => {
        const n = Math.max(1, Math.ceil((T - delay) / period))
        tl.fromTo(target, from, { ...to, duration: period, ease: 'sine.inOut', repeat: n - 1, yoyo: true }, delay)
      }
      // sway: a few pixels each way, x and y out of step so it never moves in a straight line
      loop(el, { x: -14 * k }, { x: 14 * k }, 5.2, 0)
      loop(el, { y: 9 * k }, { y: -9 * k }, 3.9, 0)
      // breathe: brightness and saturation rise and fall together
      loop(el, { filter: 'brightness(1) saturate(1)' },
        { filter: `brightness(${1 + 0.07 * k}) saturate(${1 + 0.08 * k})` }, 2.6, 0)
      // light: a wide soft highlight that wanders, laid over the felt and under everything else
      const light = document.createElement('div')
      light.className = 'felt-light'
      Object.assign(light.style, {
        position: 'absolute', left: '-30%', top: '-30%', width: '90%', height: '110%', pointerEvents: 'none',
        background: 'radial-gradient(closest-side, rgba(255,255,255,0.55), rgba(255,255,255,0) 100%)',
        mixBlendMode: 'soft-light', opacity: String(0.5 * Math.min(k, 1.6)),
      })
      el.after(light)
      tl.fromTo(light, { xPercent: 0, yPercent: 10 }, { xPercent: 95, yPercent: -5, duration: T, ease: 'sine.inOut' }, 0)
      loop(light, { opacity: 0.25 * Math.min(k, 1.6) }, { opacity: 0.6 * Math.min(k, 1.6) }, 3.1, 0)
    },

    // Film grain that moves 12 times a second. v.grain 0 turns it off.
    grain(tl, v, seconds) {
      const el = document.querySelector('.grain')
      if (!el) return
      if (v.grain === 0 || v.grain === '0') { el.remove(); return }
      if (v.grain != null) el.style.opacity = String(v.grain)
      const r = K.rng(99)
      for (let t = 0; t < Number(seconds); t += 1 / 12) {
        tl.set(el, { x: Math.round(r() * 60 - 30), y: Math.round(r() * 60 - 30) }, t)
      }
    },

    // Official props and paper shapes (Speak 2026 Figma library), cut tight to their edges by
    // tools/official_assets.py into assets/official/shapes. Names: column-01..04, rock-a1..a10,
    // rock-b1..b10, globe-<material>, block-<material>, soundbar-<material>, speaker-clay, ...
    // The deepgram.com site shape names used before still work and map to the nearest official piece.
    SHAPES: {
      column_02: 'column-02', column_03: 'column-03', column_04: 'column-04',
      rock_02: 'rock-b9', rock_03: 'rock-a2', rock_06: 'rock-b1', rock_06_wide: 'rock-b2', rock_07: 'rock-a4',
      globe_paper: 'globe-paper', block_paper: 'block-paper', block_stone: 'block-stone',
    },
    shape(name) {
      const n = String(name || '').trim()
      if (!n) return ''
      if (n.includes('/')) return n
      return `assets/official/shapes/${K.SHAPES[n] || n}.png`
    },

    // Every official prop by name, in pools. `auto` picks from the corner pool, `auto:<pool>` from one
    // pool (auto:globe, auto:soundbar, auto:subject, auto:column, auto:rock ...), always the same
    // pick for the same prop_seed, so dgvt can pass a new seed per cue and get variety.
    MATERIALS: ['aluminium', 'bakelite', 'clay', 'copper', 'glass', 'paper', 'stone', 'vinyl'],
    get PROPS() {
      const m = K.MATERIALS
      const pools = {
        globe: m.map(x => 'globe-' + x), block: m.map(x => 'block-' + x), soundbar: m.map(x => 'soundbar-' + x),
        subject: ['bowl-glass', 'bulb-stone', 'key-paper', 'megaphone-copper', 'player-bakelite', 'sand-clock-aluminium', 'speaker-clay', 'trophy-vinyl'],
        column: ['column-01', 'column-02', 'column-03', 'column-04'],
        rock: [...Array(10)].flatMap((_, i) => ['rock-a' + (i + 1), 'rock-b' + (i + 1)]),
      }
      pools.artifact = [...pools.globe, ...pools.block, ...pools.soundbar]
      // what `auto` means: the 3D artifacts and objects; rocks and columns are paper shapes, picked by name
      pools.corner = [...pools.artifact, ...pools.subject]
      pools.all = [...pools.corner, ...pools.column, ...pools.rock]
      for (const mat of m) pools[mat] = Object.values({ g: 'globe-', b: 'block-', s: 'soundbar-' }).map(x => x + mat)
      return pools
    },
    // Named lists for templates that take several props (stone-fall, the outro props look).
    PROP_SETS: {
      stones: 'rock-a2,column-03,globe-stone,block-stone,rock-a4,block-paper',
      copper: 'globe-copper,soundbar-copper,block-copper,megaphone-copper,rock-b3,speaker-clay',
      glass: 'globe-glass,soundbar-glass,block-glass,globe-aluminium,soundbar-aluminium,sand-clock-aluminium',
      warm: 'block-bakelite,speaker-clay,globe-clay,soundbar-bakelite,player-bakelite,block-clay',
      objects: 'speaker-clay,trophy-vinyl,megaphone-copper,player-bakelite,bulb-stone,key-paper',
      columns: 'column-01,column-02,column-03,column-04,rock-a6,rock-b6',
      mixed: 'auto,auto,auto,auto,auto,auto',
    },
    // one prop name: a name, a path, `auto` or `auto:<pool>`; '' or 'none' gives ''
    prop(name, seed, salt) {
      const n = String(name == null ? '' : name).trim()
      if (!n || n === 'none') return ''
      if (!n.startsWith('auto')) return K.shape(n)
      const pool = K.PROPS[n.split(':')[1] || 'corner'] || K.PROPS.corner
      const r = K.rng((Number(seed) || 1) * 7919 + (Number(salt) || 0) * 104729)
      r(); r()
      return K.shape(pool[Math.floor(r() * pool.length)])
    },
    // a list of props: a set name from PROP_SETS, or comma-separated names, each may be `auto`.
    // Autos never repeat a pick already in the list.
    props(list, seed) {
      let s = String(list == null ? '' : list).trim()
      if (K.PROP_SETS[s]) s = K.PROP_SETS[s]
      const names = s.split(',').map(x => x.trim()).filter(Boolean)
      const out = []
      names.forEach((n, i) => {
        let src = K.prop(n, seed, i), tries = 0
        while (n.startsWith('auto') && out.includes(src) && tries++ < 20) src = K.prop(n, seed, i + 100 * tries)
        if (src) out.push(src)
      })
      return out
    },

    // An official prop tucked behind a card's corner (every pop-over). v.prop names it (or v.shape,
    // the older name); `auto` picks by v.prop_seed; '' or 'none' leaves it off. Call after the card
    // is placed. corner: 'tr' (default), 'tl', 'br', 'bl'. Returns the img or null.
    cornerProp(card, v, tl, opts) {
      const o = Object.assign({ corner: 'auto', size: Math.min(K.vertical ? 330 : 280, Math.round(card.offsetWidth * 0.5)), at: 0.05 }, opts || {})
      // auto: the side of the card with more room in the frame, and the top unless the card is too
      // close to the top edge, so the prop stays inside the frame next to a card in a side band
      if (o.corner === 'auto') {
        const roomR = K.W - (card.offsetLeft + card.offsetWidth), roomL = card.offsetLeft
        const side = roomR >= o.size * 0.5 ? 'r' : roomL >= roomR ? 'l' : 'r'
        o.corner = (card.offsetTop >= o.size * 0.5 ? 't' : 'b') + side
      }
      const name = v.prop != null && v.prop !== '' ? v.prop : v.shape
      const src = K.prop(name, v.prop_seed, 0)
      if (!src) return null
      const img = document.createElement('img')
      img.className = 'shape prop'
      img.src = src
      img.style.width = o.size + 'px'
      card.before(img)
      const right = o.corner.includes('r'), top = o.corner.includes('t')
      const x = right ? card.offsetLeft + card.offsetWidth - o.size * 0.72 : card.offsetLeft - o.size * 0.28
      img.style.left = Math.round(x) + 'px'
      // the image's height is known once it loads; place by its top so the card hides about half
      const place = () => {
        // tall props (columns, sound bars on end) get narrower, so none is taller than 1.1 x size
        const ratio = img.naturalWidth ? img.naturalHeight / img.naturalWidth : 1
        const w = ratio > 1.1 ? o.size * 1.1 / ratio : o.size
        img.style.width = Math.round(w) + 'px'
        if (right) img.style.left = Math.round(card.offsetLeft + card.offsetWidth - w * 0.72) + 'px'
        else img.style.left = Math.round(card.offsetLeft - w * 0.28) + 'px'
        const h = w * ratio
        img.style.top = Math.round(top ? card.offsetTop - h * 0.55 : card.offsetTop + card.offsetHeight - h * 0.45) + 'px'
      }
      place()
      if (!img.complete) img.addEventListener('load', place)
      const r = K.rng(Number(v.prop_seed) || 1)
      const rot = (right ? 1 : -1) * (4 + r() * 8)
      const T = Number(v.seconds)
      if (tl) {
        tl.fromTo(img, { opacity: 0, y: 50, rotation: rot + 6 }, { opacity: 1, y: 0, rotation: rot, duration: 1.0, ease: K.EASE.out }, o.at)
        tl.to(img, { y: -10, duration: Math.max(0.5, T - 1.6), ease: 'none' }, o.at + 1.0)
        tl.to(img, { opacity: 0, y: -30, duration: 0.4, ease: K.EASE.in }, T - 0.45)
      }
      return img
    },

    // The 20 official Voice Textures (Figma "Voice Textures": images a to d, five colorways each).
    // The old felt names still work as aliases (brand/textures holds a copy under each).
    TEXTURES: ['a', 'b', 'c', 'd'].flatMap(i => ['pink', 'teal', 'amber', 'green', 'rose'].map(c => `${i}-${c}`)),

    // Wobble: the haze in Mac's logo animation and intro bumper warps and drifts (After Effects:
    // Fractal Noise driving a Displacement Map). Same idea here on the official Voice Texture: an SVG
    // fractal-noise field that slides and slowly changes scale, displacing the image. It moves the
    // official picture; it adds no new texture. v.wobble 0 to 1 (0 = off); `def` is the template default.
    wobble(tl, v, seconds, def) {
      const k = v.wobble == null || v.wobble === '' ? Number(def || 0) : Number(v.wobble)
      const el = document.querySelector('.felt')
      if (!el || !(k > 0)) return
      const id = 'wobble' + Math.floor(Math.random() * 1e6)
      const ns = 'http://www.w3.org/2000/svg'
      const svg = document.createElementNS(ns, 'svg')
      svg.setAttribute('width', '0'); svg.setAttribute('height', '0')
      svg.style.position = 'absolute'
      svg.innerHTML = `<filter id="${id}" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB">
        <feTurbulence type="fractalNoise" baseFrequency="0.0016 0.0026" numOctaves="2" seed="${(Number(v.prop_seed) || 3) % 97}" result="n"/>
        <feOffset in="n" dx="0" dy="0" result="m"/>
        <feDisplacementMap in="SourceGraphic" in2="m" scale="0" xChannelSelector="R" yChannelSelector="G"/></filter>`
      root.appendChild(svg)
      // The filter goes on a still wrapper (so the felt's own push-in and breathing tweens keep
      // working) that reaches past the frame, so the displacement pulls texture in from beyond the
      // edges instead of transparent; an outer box clips it back to the frame.
      const clip = document.createElement('div')
      Object.assign(clip.style, { position: 'absolute', inset: '0', overflow: 'hidden' })
      const wrap = document.createElement('div')
      wrap.className = 'wobble'
      Object.assign(wrap.style, { position: 'absolute', inset: '-8%', filter: `url(#${id})` })
      el.before(clip)
      clip.appendChild(wrap)
      wrap.appendChild(el)
      const light = clip.nextElementSibling
      if (light && light.classList.contains('felt-light')) wrap.appendChild(light)
      const T = Number(seconds)
      const f = svg.querySelector('feTurbulence'), off = svg.querySelector('feOffset'), disp = svg.querySelector('feDisplacementMap')
      const scale = 160 * k
      tl.fromTo(disp, { attr: { scale: scale * 0.55 } }, { attr: { scale }, duration: Math.max(1, T / 2), ease: 'sine.inOut', repeat: 1, yoyo: true }, 0)
      tl.fromTo(off, { attr: { dx: 0, dy: 0 } }, { attr: { dx: -260 * Math.max(0.5, k), dy: 70 * Math.max(0.5, k) }, duration: T, ease: 'none' }, 0)
      tl.fromTo(f, { attr: { baseFrequency: '0.0016 0.0026' } }, { attr: { baseFrequency: '0.0021 0.0031' }, duration: T, ease: 'sine.inOut' }, 0)
    },

    // The closing beat: Mac's logo animation (white wordmark builds, then holds), centered and alone.
    // It starts at `at` seconds and plays to the end. The <video id="logo-anim"> is made here, under
    // the grain: the render reads a media tag in the page's own HTML with its written data-start, so a
    // start set later from script was ignored and the logo always came in at the template's default.
    // v.logo_sting 1 adds the animation's own sound through <audio id="sting">.
    logoEnd(v, at) {
      K.logoAt = Number(at)
      const vid = document.createElement('video')
      vid.id = 'logo-anim'
      vid.muted = true
      for (const [k, val] of [['src', 'assets/official/logo/logo-white.webm'], ['data-start', String(at)], ['muted', ''], ['playsinline', '']]) vid.setAttribute(k, val)
      root.insertBefore(vid, root.querySelector(':scope > .grain'))
      const sting = document.getElementById('sting')
      // The sting is only created when asked for (logo_sting 1): an <audio> in the page's own HTML
      // is mixed into the MOV even if the script removes it, so it can't sit there by default.
      if (sting) sting.remove()
      if (Number(v.logo_sting) === 1) {
        const a = document.createElement('audio')
        a.id = 'sting'
        a.setAttribute('src', 'assets/official/logo/logo-sting.wav')
        a.setAttribute('data-start', String(at))
        root.appendChild(a)
      }
    },

    // Icons from the design review Figma (Deepgram's icon set), inlined so a render needs no fetch.
    // They draw in currentColor: set the color on the element that holds them.
    ICONS: {
      "arrow-outward": "<svg viewBox=\"0 0 8 8\" fill=\"none\" xmlns=\"http://www.w3.org/2000/svg\"> <path d=\"M7.33333 0C7.37085 0 7.40753 0.00380893 7.44336 0.00976562C7.4492 0.010739 7.45512 0.0112404 7.46094 0.0123698L7.46745 0.0136719C7.47402 0.0150135 7.48048 0.016696 7.48698 0.0182292C7.50069 0.021464 7.51447 0.0245328 7.528 0.0286458C7.56052 0.0385553 7.59154 0.0518685 7.62175 0.0664062C7.63109 0.0708967 7.64057 0.0751267 7.64974 0.0800781C7.74687 0.132582 7.82943 0.208366 7.88997 0.30013C7.90647 0.325121 7.92082 0.351078 7.93359 0.377604C7.94813 0.407727 7.96078 0.43892 7.9707 0.471354C7.97484 0.484878 7.97787 0.498657 7.98112 0.51237C7.99289 0.561958 8 0.61348 8 0.666667V7.33333C8 7.70152 7.70152 8 7.33333 8C6.96514 8 6.66667 7.70152 6.66667 7.33333V2.27604L1.13802 7.80469C0.877671 8.06504 0.455662 8.06504 0.195312 7.80469C-0.0650371 7.54434 -0.0650371 7.12233 0.195312 6.86198L5.72396 1.33333H0.666667C0.298477 1.33333 0 1.03486 0 0.666667C0 0.298477 0.298477 0 0.666667 0H7.33333Z\" fill=\"currentColor\"/> </svg>",
      "copy": "<svg viewBox=\"0 0 14.6667 14.6667\" fill=\"none\" xmlns=\"http://www.w3.org/2000/svg\"> <path d=\"M12.6667 4C13.7712 4 14.6667 4.89543 14.6667 6V12.6667C14.6667 13.7712 13.7712 14.6667 12.6667 14.6667H6C4.89543 14.6667 4 13.7712 4 12.6667V6C4 4.89543 4.89543 4 6 4H12.6667ZM6 5.33333C5.63181 5.33333 5.33333 5.63181 5.33333 6V12.6667C5.33333 13.0349 5.63181 13.3333 6 13.3333H12.6667C13.0349 13.3333 13.3333 13.0349 13.3333 12.6667V6C13.3333 5.63181 13.0349 5.33333 12.6667 5.33333H6ZM8.66667 0C9.76819 0 10.6667 0.898477 10.6667 2C10.6667 2.36819 10.3682 2.66667 10 2.66667C9.63181 2.66667 9.33333 2.36819 9.33333 2C9.33333 1.63486 9.03181 1.33333 8.66667 1.33333H2C1.63486 1.33333 1.33333 1.63486 1.33333 2V8.66667C1.33333 9.03181 1.63486 9.33333 2 9.33333C2.36819 9.33333 2.66667 9.63181 2.66667 10C2.66667 10.3682 2.36819 10.6667 2 10.6667C0.898477 10.6667 0 9.76819 0 8.66667V2C0 0.898477 0.898477 0 2 0H8.66667Z\" fill=\"currentColor\"/> </svg>",
      "discord": "<svg viewBox=\"0 0 43 32.7755\" fill=\"none\" xmlns=\"http://www.w3.org/2000/svg\"> <path d=\"M36.4013 2.71691C33.6606 1.45937 30.7217 0.53287 27.6488 0.00222598C27.5929 -0.00801528 27.537 0.0175782 27.5081 0.0687664C27.1302 0.741027 26.7115 1.61804 26.4183 2.30738C23.1132 1.81257 19.8251 1.81257 16.5878 2.30738C16.2946 1.60272 15.8607 0.741027 15.481 0.0687664C15.4522 0.0192861 15.3963 -0.0063074 15.3403 0.00222598C12.2692 0.531174 9.33021 1.45767 6.58784 2.71691C6.5641 2.72714 6.54375 2.74422 6.53025 2.76639C0.95566 11.0947 -0.571453 19.2183 0.177698 27.2412C0.181087 27.2804 0.203121 27.318 0.23363 27.3419C3.91158 30.0429 7.47431 31.6826 10.9709 32.7695C11.0268 32.7866 11.0861 32.7661 11.1217 32.72C11.9489 31.5905 12.6862 30.3995 13.3183 29.1471C13.3556 29.0737 13.32 28.9867 13.2438 28.9577C12.0743 28.5141 10.9607 27.9732 9.88952 27.3589C9.80479 27.3095 9.798 27.1883 9.87595 27.1302C10.1014 26.9613 10.3268 26.7856 10.5421 26.6081C10.581 26.5757 10.6353 26.5689 10.6811 26.5894C17.7183 29.8023 25.3369 29.8023 32.2911 26.5894C32.3369 26.5672 32.3912 26.574 32.4318 26.6064C32.6471 26.7839 32.8725 26.9613 33.0996 27.1302C33.1776 27.1883 33.1725 27.3095 33.0878 27.3589C32.0166 27.9851 30.903 28.5141 29.7318 28.956C29.6556 28.985 29.6217 29.0737 29.659 29.1471C30.3047 30.3978 31.042 31.5887 31.8539 32.7183C31.8878 32.7661 31.9488 32.7866 32.0047 32.7695C35.5182 31.6826 39.0809 30.0429 42.7589 27.3419C42.7911 27.318 42.8115 27.2821 42.8149 27.2429C43.7114 17.9676 41.3131 9.91057 36.4572 2.76808C36.4453 2.74422 36.4251 2.72714 36.4013 2.71691ZM14.3692 22.3561C12.2505 22.3561 10.5048 20.411 10.5048 18.0222C10.5048 15.6334 12.2167 13.6883 14.3692 13.6883C16.5386 13.6883 18.2675 15.6505 18.2336 18.0222C18.2336 20.411 16.5217 22.3561 14.3692 22.3561ZM28.6573 22.3561C26.5386 22.3561 24.7929 20.411 24.7929 18.0222C24.7929 15.6334 26.5047 13.6883 28.6573 13.6883C30.8268 13.6883 32.5555 15.6505 32.5217 18.0222C32.5217 20.411 30.8268 22.3561 28.6573 22.3561Z\" fill=\"currentColor\"/> </svg>",
      "link": "<svg viewBox=\"0 0 25.8245 25.8015\" fill=\"none\" xmlns=\"http://www.w3.org/2000/svg\"> <path d=\"M11.0537 8.19385C12.0662 8.26636 13.0516 8.55524 13.9424 9.04189C14.8332 9.52861 15.6089 10.2016 16.2169 11.0145C16.6071 11.5362 16.5009 12.2753 15.9795 12.6657C15.4578 13.056 14.7176 12.95 14.3272 12.4283C13.9219 11.8864 13.4048 11.4369 12.8109 11.1125C12.2171 10.7881 11.5603 10.5951 10.8855 10.5467C10.2106 10.4984 9.53298 10.5961 8.89902 10.8325C8.26495 11.069 7.68829 11.4393 7.20984 11.9179L3.68398 15.4426C2.82432 16.3327 2.34931 17.5259 2.36006 18.7633C2.37087 20.0007 2.86775 21.1849 3.74274 22.0599C4.61764 22.9346 5.80108 23.4306 7.03815 23.4414C8.2756 23.4522 9.46879 22.9761 10.3589 22.1164L12.3615 20.1138C12.8223 19.653 13.5692 19.653 14.0299 20.1138C14.4906 20.5745 14.4907 21.3215 14.0299 21.7822L11.9974 23.8148C10.6624 25.1039 8.87436 25.8172 7.01856 25.8012C5.1626 25.7851 3.38683 25.0406 2.0743 23.7283C0.761841 22.4159 0.0165205 20.6401 0.000267262 18.7841C-0.0158585 16.9279 0.698322 15.1393 1.98788 13.8041L2.00171 13.7891L5.54139 10.2494C6.25904 9.53159 7.12297 8.97609 8.07402 8.62133C9.02501 8.26662 10.0413 8.12137 11.0537 8.19385ZM18.8071 0.000265044C20.663 0.0165148 22.439 0.762014 23.7514 2.0743C25.0636 3.38675 25.8081 5.1627 25.8243 7.01856C25.8403 8.87436 25.127 10.6624 23.8378 11.9974L20.2832 15.5521C19.5655 16.2699 18.7016 16.8254 17.7505 17.1802C16.7996 17.5348 15.7832 17.6802 14.7708 17.6077C13.7584 17.5351 12.7729 17.2463 11.8822 16.7596C10.9915 16.2729 10.2156 15.5997 9.60765 14.787C9.21784 14.2652 9.32457 13.526 9.84616 13.1358C10.3678 12.7458 11.107 12.8529 11.4973 13.3743C11.9026 13.916 12.42 14.3646 13.0137 14.689C13.6074 15.0134 14.2643 15.2064 14.9391 15.2548C15.6139 15.3031 16.2916 15.2054 16.9255 14.969C17.5596 14.7325 18.1363 14.3622 18.6147 13.8836L22.1394 10.3589C22.9991 9.46879 23.4752 8.2756 23.4645 7.03815C23.4535 5.80119 22.9575 4.61756 22.083 3.74274C21.208 2.86793 20.0236 2.37087 18.7864 2.36005C17.5491 2.34937 16.3568 2.82554 15.4668 3.68513L15.4656 3.68398L13.4492 5.69003C12.9871 6.14946 12.2402 6.14754 11.7808 5.68542C11.3217 5.22328 11.3234 4.4763 11.7854 4.01697L13.8145 1.9994C13.8185 1.99544 13.8231 1.99179 13.8272 1.98788C15.1623 0.698387 16.9511 -0.0157929 18.8071 0.000265044Z\" fill=\"currentColor\"/> </svg>",
      "play": "<svg viewBox=\"0 0 12.0007 13.334\" fill=\"none\" xmlns=\"http://www.w3.org/2000/svg\"> <path d=\"M2.00651 1.05943e-05C2.35835 0.00120501 2.70391 0.0955001 3.00781 0.272797L11.0039 4.93686H11.0046C11.3072 5.11249 11.5589 5.36482 11.7337 5.66798C11.9085 5.97116 12.0003 6.31542 12.0007 6.66537C12.0009 7.0153 11.9092 7.35929 11.735 7.66277C11.5825 7.92834 11.3715 8.15502 11.1185 8.32553L11.0078 8.39519L3.00781 13.0619C2.70394 13.2391 2.35831 13.3328 2.00651 13.334C1.65475 13.3351 1.30894 13.2436 1.00391 13.0684C0.698865 12.8931 0.445093 12.6404 0.26888 12.3359C0.0927162 12.0314 -0.000104158 11.6852 8.77113e-08 11.3333V2.00066C-5.7406e-05 1.64894 0.0927753 1.30317 0.26888 0.998708C0.445114 0.6942 0.698831 0.440891 1.00391 0.265636C1.30889 0.0905011 1.65482 -0.0011341 2.00651 1.05943e-05Z\" fill=\"currentColor\"/> </svg>"
    },
    icon(name) {
      const svg = K.ICONS[String(name || '').trim()]
      if (!svg) return ''
      return `<span class="dg-icon">${svg}</span>`
    },

    // The design review's text reveal (Mac): a minimal left-to-right sweep with a fade, in place of
    // lines rising through a mask. A soft-edged gradient mask slides across each target in turn.
    sweep(tl, targets, at, opts) {
      const o = Object.assign({ duration: 0.9, stagger: 0.12, ease: K.EASE.out }, opts || {})
      // the mask is written as a plain string each frame: CSS custom properties set at runtime do
      // not reach HyperFrames' rendered frames (PROGRESS.md findings)
      const paint = (el, p) => {
        const m = p >= 1 ? 'none' : `linear-gradient(90deg, #000 ${p * 118 - 18}%, transparent ${p * 118}%)`
        el.style.webkitMaskImage = m
        el.style.maskImage = m
      }
      // a mask only paints inside the element's box, and the design system's display line heights
      // (0.95) put descenders and accents outside it, so they stayed hidden until the sweep ended.
      // Grow the box by padding and pull it back with an equal negative margin: nothing moves.
      // Boxes with a fill or border are left alone, since the padding would show on them.
      const room = el => {
        const cs = getComputedStyle(el)
        const filled = cs.backgroundColor !== 'rgba(0, 0, 0, 0)' || cs.backgroundImage !== 'none' ||
          parseFloat(cs.borderTopWidth) || parseFloat(cs.borderBottomWidth) || cs.boxShadow !== 'none'
        if (filled || !/px$/.test(cs.marginTop) || !/px$/.test(cs.marginBottom)) return
        const size = Math.max(parseFloat(cs.fontSize), ...Array.from(el.querySelectorAll('*'), c => parseFloat(getComputedStyle(c).fontSize) || 0))
        const e = 0.3 * size
        Object.assign(el.style, {
          paddingTop: parseFloat(cs.paddingTop) + e + 'px', paddingBottom: parseFloat(cs.paddingBottom) + e + 'px',
          marginTop: parseFloat(cs.marginTop) - e + 'px', marginBottom: parseFloat(cs.marginBottom) - e + 'px',
        })
      }
      gsap.utils.toArray(targets).forEach((el, i) => {
        const s = { p: 0 }
        room(el)
        paint(el, 0)
        tl.fromTo(s, { p: 0 }, { p: 1, duration: o.duration, ease: o.ease, onUpdate: () => paint(el, s.p) }, at + i * o.stagger)
      })
      return tl
    },

    // The logo bug (Mac, brand review 2026-12-17): the brand kit's off-white wordmark, small at the
    // bottom right of every 16:9 graphic. It fades in with the graphic, and out at its end or as
    // the closing logo animation starts, so the wordmark is never on screen twice. Off for 9:16,
    // for a template whose #root says data-logo-bug="0" (transitions, the thumbnail), and for a
    // block that sets logo_bug: 0. A template whose bottom right is light sets data-logo-bug-on=
    // "light" and gets the off-black wordmark instead (brand rules: off-white on dark, off-black on light).
    bug(tl, seconds) {
      const v = K.vars()
      if (K.vertical || root.dataset.logoBug === '0' || Number(v.logo_bug) === 0) return null
      const img = document.createElement('img')
      img.className = 'dg-bug'
      img.alt = ''
      img.src = `assets/logo/deepgram-logo-2026-${root.dataset.logoBugOn === 'light' ? 'light' : 'dark'}.svg`
      root.appendChild(img)
      const end = Math.min(Number(seconds), K.logoAt != null ? K.logoAt : Infinity)
      const fade = Math.min(0.4, end / 4)
      tl.fromTo(img, { opacity: 0 }, { opacity: 1, duration: fade, ease: 'none' }, 0)
      tl.to(img, { opacity: 0, duration: fade, ease: 'none' }, Math.max(fade, end - fade))
      return img
    },

    // finish: hold to the full length and hand the paused timeline to HyperFrames
    done(tl, seconds) {
      const total = Number(seconds)
      K.keepCode(root)
      K.bug(tl, total)
      tl.set({}, {}, total)
      root.setAttribute('data-duration', String(total))
      const a = document.getElementById('music')
      if (a) a.setAttribute('data-duration', String(total))
      window.__timelines = window.__timelines || {}
      window.__timelines.root = tl
    },
  }
  window.K = K
})()
