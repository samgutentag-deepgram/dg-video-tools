// Shared helpers for every template. Load after gsap.min.js:
//   <script src="assets/gsap.min.js"></script><script src="assets/kit.js"></script>
// Everything a person edits lives in the template's data-composition-variables, not here.
(function () {
  // The brand colors, from the brand kit's colors.css (kit.css imports it, and scripts run only after
  // stylesheets load). Read once here as plain hex, because HyperFrames paints colors per element.
  const PALETTE = (() => {
    const css = getComputedStyle(document.documentElement)
    const names = ['fuchsia', 'off_white', 'off_black', 'brass', 'bakelite', 'clay', 'led', 'glass',
                   'phosphor', 'light_gray', 'pure_black', 'pure_white']
    const out = {}
    for (const name of names) {
      const value = css.getPropertyValue('--dg-' + name.replace(/_/g, '-')).trim()
      if (!value) throw new Error(`brand color ${name} did not load: check assets/tokens/colors.css (the brand kit)`)
      out[name] = value
    }
    return out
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
    // set (the chest zone svt uses), else its center at v.center_y. 16:9: top-left corner at v.x, v.y.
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

    // deepgram.com's easing: fast out, long settle. GSAP takes the CSS curve through CustomEase-free
    // power curves, so these are the closest stock eases.
    EASE: { out: 'expo.out', soft: 'power4.out', in: 'power3.in', inOut: 'power3.inOut' },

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
    // pick for the same prop_seed, so svt can pass a new seed per cue and get variety.
    MATERIALS: ['aluminium', 'bakelite', 'clay', 'copper', 'glass', 'paper', 'stone', 'vinyl'],
    get PROPS() {
      const m = K.MATERIALS
      const pools = {
        globe: m.map(x => 'globe-' + x), block: m.map(x => 'block-' + x), soundbar: m.map(x => 'soundbar-' + x),
        subject: ['bulb-stone', 'key-paper', 'megaphone-copper', 'player-bakelite', 'sand-clock-aluminium', 'speaker-clay', 'trophy-vinyl'],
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
    // Needs <video id="logo-anim"> in the template; it starts at `at` seconds and plays to the end.
    // v.logo_sting 1 adds the animation's own sound through <audio id="sting">.
    logoEnd(v, at) {
      const vid = document.getElementById('logo-anim')
      const sting = document.getElementById('sting')
      if (vid) vid.setAttribute('data-start', String(at))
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

    // finish: hold to the full length and hand the paused timeline to HyperFrames
    done(tl, seconds) {
      const total = Number(seconds)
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
