// Shared helpers for every template. Load after gsap.min.js:
//   <script src="assets/gsap.min.js"></script><script src="assets/kit.js"></script>
// Everything a person edits lives in the template's data-composition-variables, not here.
(function () {
  const PALETTE = {
    fuchsia: '#E042FF', off_white: '#FCFAF8', off_black: '#1D1D1D', brass: '#F7F300',
    bakelite: '#FA8100', clay: '#EB2A2E', led: '#7F39FF', glass: '#00B2FF',
    phosphor: '#7CD941', light_gray: '#C4C4C4', pure_black: '#000000', pure_white: '#FFFFFF',
  }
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
      return el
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
    fit(sel, maxW, maxH) {
      const el = typeof sel === 'string' ? K.$(sel) : sel
      if (!el) return
      let size = parseFloat(getComputedStyle(el).fontSize)
      let guard = 0
      // measure the text itself, not its box: a full-width block is always as wide as its parent
      const range = document.createRange()
      const box = () => { range.selectNodeContents(el); return range.getBoundingClientRect() }
      while (guard++ < 200 && size > 8 && (box().width > maxW + 1 || (maxH && box().height > maxH + 1))) {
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

    // place a card after layout. 9:16: centered in the safe rectangle, its center at v.center_y.
    // 16:9: top-left corner at v.x, v.y.
    place(el, v) {
      if (K.vertical) {
        const s = K.SAFE
        el.style.left = (s.left + (s.right - s.left - el.offsetWidth) / 2) + 'px'
        el.style.top = (Number(v.center_y) - el.offsetHeight / 2) + 'px'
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

    // The closing beat: Mac's logo animation (white wordmark builds, then holds), centered and alone.
    // Needs <video id="logo-anim"> in the template; it starts at `at` seconds and plays to the end.
    // v.logo_sting 1 adds the animation's own sound through <audio id="sting">.
    logoEnd(v, at) {
      const vid = document.getElementById('logo-anim')
      const sting = document.getElementById('sting')
      if (vid) vid.setAttribute('data-start', String(at))
      if (sting) {
        if (v.logo_sting === 0 || v.logo_sting === '0') sting.remove()
        else sting.setAttribute('data-start', String(at))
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
