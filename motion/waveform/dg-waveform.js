// dg-waveform: a real audio waveform drawn as bars in the Deepgram brand materials.
//
// One file, no dependencies. Works three ways:
//   1. <dg-waveform src="talk.mp3" material="copper" controls></dg-waveform>   (websites)
//   2. new DGWaveform(canvas, options), then load(), setProgress(), setTime(), push()  (your own code)
//   3. inside a HyperFrames template, driven by the timeline clock  (video, with alpha)
//
// Load dg-materials.js first for the textured materials (paper, clay, stone, bakelite, vinyl,
// copper, aluminum). Without it those fall back to flat colors. Glass is always drawn in code.
//
// Data: a plain array of levels 0..1, or the JSON that tools/waveform.py writes:
//   { duration, overview: [...], rate, levels: [...], bands: [[...]], scale }
// overview is the whole-file shape, levels is loudness per frame, bands is a spectrum per frame.
(function (root) {
  'use strict'

  // How each material catches light. base is the flat fallback color, kind picks the lighting.
  // Paper is applied with multiply blending, per the brand kit's note on paper artifacts.
  const MATERIALS = {
    // base colors of clay, stone, bakelite, aluminum and dark stone are the median of their
    // official swatches (tools/build_materials.py); the rest come from the brand kit page
    glass:    { base: '#f2f2f0', kind: 'glass' },
    // the Speak glass waveform glyph: bars that touch, a thin light rim, see-through
    'glass-outline': { base: '#ffffff', kind: 'outline' },
    // the voice agent card waveform: solid white pills and dots, no lighting
    flat:     { base: '#fcfaf8', kind: 'flat' },
    paper:    { base: '#e9e6e0', kind: 'matte', blend: 'multiply' },
    clay:     { base: '#be4e2f', kind: 'matte' },
    stone:    { base: '#e3d4ce', kind: 'matte' },
    'dark-stone': { base: '#312a32', kind: 'matte' },
    bakelite: { base: '#ce560c', kind: 'gloss' },
    vinyl:    { base: '#1e1e20', kind: 'satin' },
    copper:   { base: '#c27b5c', kind: 'metal' },
    aluminum: { base: '#8a8a8a', kind: 'metal' },
  }

  const DEFAULTS = {
    bars: 28,             // number of bars
    gap: 0.16,            // space between bars, as a fraction of each bar's slot
    radius: 0.24,         // corner radius as a fraction of bar width (0.5 = pill)
    minHeight: 0.07,      // shortest bar, as a fraction of full height, so silence still shows
    align: 'center',      // center (mirrored, like the site), bottom, top
    padding: 0,           // px inside the canvas, all sides
    material: 'glass',    // glass paper clay stone bakelite vinyl copper aluminum
    unplayed: 'auto',     // auto, outline (hollow glass rim), flat (sunk, unlit), ghost (faded), glass, same, hidden
                          // auto = outline, or flat when the bars sit on a brick
    progress: 0,          // 0..1, file mode: bars left of this are played
    playhead: false,      // draw a thin line at the progress point
    mode: 'progress',     // progress (whole file), scroll (live history), spectrum, level
    scale: 'linear',      // linear, sqrt, db: how loudness maps to height
    gain: 1,              // multiply levels before scaling
    floor: -48,           // db scale only: the quietest level that still shows, in dB
    attack: 0.6,          // live smoothing toward a louder value, 0..1 per frame (1 = instant)
    release: 0.18,        // live smoothing toward a quieter value
    shadow: true,         // soft drop shadow under each bar
    bevel: true,          // light rim on the top-left, shade on the bottom-right
    tint: '',             // optional color washed over glass, e.g. '#E042FF'
    rate: 30,             // scroll style: how many new bars per second
    pulse: 0.8,           // progress style: how much the bars near the play point bounce with the voice (0 = still)
    pulseWidth: 4,        // progress style: how many bars either side of the play point bounce
    brick: '',            // a slab behind the bars: '' off, 'match' = the bars' material, or any material name
    depth: -1,            // how far bars stand out of the surface, fraction of bar width; -1 = auto (0.35 on a brick)
  }

  const clamp = (x, a, b) => Math.min(b, Math.max(a, x))

  function rgba(hex, a) {
    const h = hex.replace('#', '')
    const n = parseInt(h.length === 3 ? h.split('').map(c => c + c).join('') : h, 16)
    return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`
  }

  function roundRect(ctx, x, y, w, h, r) {
    r = Math.max(0, Math.min(r, w / 2, h / 2))
    ctx.beginPath()
    ctx.moveTo(x + r, y)
    ctx.arcTo(x + w, y, x + w, y + h, r)
    ctx.arcTo(x + w, y + h, x, y + h, r)
    ctx.arcTo(x, y + h, x, y, r)
    ctx.arcTo(x, y, x + w, y, r)
    ctx.closePath()
  }

  // Resample any-length levels to n bars.
  function resample(src, n) {
    const out = new Float32Array(n)
    if (!src || !src.length) return out
    const step = src.length / n
    for (let i = 0; i < n; i++) {
      const a = Math.floor(i * step)
      const b = Math.max(a + 1, Math.floor((i + 1) * step))
      let m = 0, sum = 0, k = 0
      for (let j = a; j < b && j < src.length; j++) { if (src[j] > m) m = src[j]; sum += src[j]; k++ }
      // blend of peak and mean: syllables still show, but speech doesn't flatten into a wall
      out[i] = k ? 0.5 * m + 0.5 * (sum / k) : 0
    }
    return out
  }

  // In-place radix-2 FFT; re and im have a power-of-two length.
  function fft(re, im) {
    const n = re.length
    for (let i = 1, j = 0; i < n; i++) {
      let bit = n >> 1
      for (; j & bit; bit >>= 1) j ^= bit
      j ^= bit
      if (i < j) { [re[i], re[j]] = [re[j], re[i]]; [im[i], im[j]] = [im[j], im[i]] }
    }
    for (let len = 2; len <= n; len <<= 1) {
      const ang = -2 * Math.PI / len, wr = Math.cos(ang), wi = Math.sin(ang)
      for (let i = 0; i < n; i += len) {
        let cr = 1, ci = 0
        for (let k = 0; k < len / 2; k++) {
          const a = i + k, b = a + len / 2
          const tr = re[b] * cr - im[b] * ci, ti = re[b] * ci + im[b] * cr
          re[b] = re[a] - tr; im[b] = im[a] - ti
          re[a] += tr; im[a] += ti
          const nr = cr * wr - ci * wi
          ci = cr * wi + ci * wr; cr = nr
        }
      }
    }
  }

  // Per-frame attack/release, the same follower tools/waveform.py uses.
  function follow(a, attack, release) {
    let p = 0
    return a.map(v => (p += (v - p) * (v > p ? attack : release)))
  }

  // Analyze an AudioBuffer decoded in the browser into the same shape tools/waveform.py
  // writes: overview (whole-file shape), levels (loudness per frame) and bands (a log-spaced
  // spectrum per frame, 90 Hz to 7 kHz), all 0..1, so every mode works on a dropped file.
  function analyze(buffer, { overviewPoints = 1000, rate = 30, bands = 32, lo = 90, hi = 7000 } = {}) {
    const len = buffer.length, sr = buffer.sampleRate
    const x = new Float32Array(len)
    for (let c = 0; c < buffer.numberOfChannels; c++) {
      const ch = buffer.getChannelData(c)
      for (let i = 0; i < len; i++) x[i] += ch[i] / buffer.numberOfChannels
    }
    const rms = (a, b) => {
      let s = 0
      a = Math.max(0, a); b = Math.min(len, b)
      for (let i = a; i < b; i++) s += x[i] * x[i]
      return b > a ? Math.sqrt(s / (b - a)) : 0
    }
    // overview: RMS per 10 ms, averaged down
    const w10 = Math.max(1, Math.round(sr / 100))
    const fine = []
    for (let i = 0; i < len; i += w10) fine.push(rms(i, i + w10))
    const m = Math.min(overviewPoints, fine.length), ov = []
    for (let i = 0; i < m; i++) {
      const a = Math.floor(i * fine.length / m), b = Math.max(a + 1, Math.floor((i + 1) * fine.length / m))
      let s = 0
      for (let j = a; j < b; j++) s += fine[j]
      ov.push(s / (b - a))
    }
    const peak = Math.max(1e-9, ...ov)
    // levels: RMS over twice the hop, so it doesn't flicker
    const hop = sr / rate, n = Math.ceil(len / hop)
    const levels = []
    for (let i = 0; i < n; i++) levels.push(Math.min(1, rms(i * hop - hop, i * hop + hop) / peak))
    // bands: max magnitude per log band, in dB, 60 dB of range below the loudest
    const N = 2048, win = new Float32Array(N), re = new Float32Array(N), im = new Float32Array(N)
    for (let i = 0; i < N; i++) win[i] = 0.5 - 0.5 * Math.cos(2 * Math.PI * i / (N - 1))
    const bin = f => Math.round(f / sr * N)
    const idx = []
    for (let k = 0; k < bands; k++) {
      const a = bin(lo * (hi / lo) ** (k / bands)), b = bin(lo * (hi / lo) ** ((k + 1) / bands))
      idx.push([a, Math.max(a + 1, b)])
    }
    const db = []
    for (let i = 0; i < n; i++) {
      const s = Math.round(i * hop) - N / 2
      for (let j = 0; j < N; j++) { const v = x[s + j]; re[j] = (v || 0) * win[j]; im[j] = 0 }
      fft(re, im)
      db.push(idx.map(([a, b]) => {
        let mx = 0
        for (let j = a; j < b; j++) mx = Math.max(mx, re[j] * re[j] + im[j] * im[j])
        return 10 * Math.log10(Math.max(mx, 1e-18))
      }))
    }
    const all = db.flat().sort((p, q) => p - q)
    const top = all.length ? all[Math.floor(all.length * 0.995)] : 0
    const spec = db.map(row => row.map(v => clamp((v - (top - 60)) / 60, 0, 1)))
    for (let k = 0; k < bands; k++) {
      const col = follow(spec.map(r => r[k]), 0.6, 0.25)
      for (let i = 0; i < n; i++) spec[i][k] = col[i]
    }
    return {
      duration: buffer.duration, rate,
      overview: ov.map(v => v / peak),
      levels: follow(levels, 0.6, 0.25),
      bands: spec,
    }
  }

  // ---------------------------------------------------------------------------------------------
  class DGWaveform {
    constructor(canvas, options = {}) {
      this.canvas = canvas
      this.ctx = canvas.getContext('2d')
      this.o = { ...DEFAULTS }
      this.data = null           // analyzed data (see top of file)
      this.overview = null       // Float32Array 0..1, whole-file shape
      this.history = []          // scroll style: most recent levels, newest last
      this.bands = null          // spectrum style: current band levels 0..1
      this.level = 0             // current loudness 0..1 (level style, and the progress pulse)
      this.t = 0                 // clock in seconds, for the pulse's flicker
      this.swatches = {}
      this._loadSwatches()
      this.set(options)
    }

    set(options = {}) {
      for (const [k, v] of Object.entries(options)) {
        if (v === undefined || v === null) continue
        if (v === '' && typeof DEFAULTS[k] !== 'string') continue
        this.o[k] = typeof DEFAULTS[k] === 'number' ? Number(v)
          : typeof DEFAULTS[k] === 'boolean' ? (v === true || v === 'true' || v === '1' || v === 1 || v === '')
          : v
      }
      if (!MATERIALS[this.o.material]) this.o.material = 'glass'
      this.draw()
      return this
    }

    // data: an array of levels, or the analyzed/peaks JSON object
    load(data) {
      if (Array.isArray(data) || ArrayBuffer.isView(data)) data = { overview: Array.from(data) }
      const s = data.scale || 1
      const norm = a => a ? a.map(v => v / s) : null
      this.data = {
        ...data,
        overview: norm(data.overview),
        levels: norm(data.levels),
        bands: data.bands ? data.bands.map(norm) : null,
      }
      this.overview = this.data.overview
      this.draw()
      return this
    }

    setProgress(p) { this.o.progress = clamp(Number(p) || 0, 0, 1); this.draw(); return this }

    // The recorded history, loudness and spectrum at time t, from the loaded data.
    _sample(t) {
      const d = this.data, out = { history: null, level: 0, bands: null }
      if (!d || !d.rate) return out
      if (d.levels) {
        const f = clamp(Math.floor(t * d.rate), 0, d.levels.length - 1)
        // scroll: the last `bars` steps of history at this.o.rate steps per second
        const n = this.o.bars, step = d.rate / this.o.rate
        const h = []
        for (let i = n - 1; i >= 0; i--) {
          const at = Math.round(f - i * step)
          let m = 0
          for (let j = Math.max(0, Math.round(at - step + 1)); j <= at; j++) m = Math.max(m, d.levels[j] || 0)
          h.push(at < 0 ? 0 : m)
        }
        out.history = h
        out.level = d.levels[f] || 0
      }
      if (d.bands) out.bands = d.bands[clamp(Math.floor(t * d.rate), 0, d.bands.length - 1)]
      return out
    }

    // Drive everything from one clock, for video: progress for the file style, and the
    // recorded levels/bands at time t for the live-looking styles.
    setTime(t) {
      const d = this.data
      if (!d) return this
      this.t = t
      this.o.progress = clamp(t / (d.duration || 1), 0, 1)
      const s = this._sample(t)
      if (s.history) { this.history = s.history; this.level = s.level }
      if (s.bands) this.bands = s.bands
      this.draw()
      return this
    }

    // Follow a playing media element: progress from its time, and the recorded loudness,
    // history and spectrum at that time, smoothed like live input. playing false lets the
    // pulse, level and spectrum settle to rest.
    followTime(t, playing) {
      const d = this.data
      if (d && d.duration) this.o.progress = clamp(t / d.duration, 0, 1)
      const s = playing ? this._sample(t) : { history: null, level: 0, bands: null }
      if (s.history) this.history = s.history
      this.level += (s.level - this.level) * (s.level > this.level ? this.o.attack : this.o.release)
      const nb = (d && d.bands && d.bands[0] && d.bands[0].length) || (this.bands && this.bands.length) || 0
      if (nb) this.setBands(s.bands || new Float32Array(nb))
      this.t = t
      this.draw()
      return this
    }

    // Is anything still moving after playback stops?
    get settling() {
      return this.level > 0.002 || (this.bands ? Array.prototype.some.call(this.bands, v => v > 0.002) : false)
    }

    // Live input: one new loudness value per call (0..1), smoothed by attack/release.
    push(level) {
      const prev = this.level
      const k = level > prev ? this.o.attack : this.o.release
      this.level = prev + (level - prev) * k
      this.history.push(this.level)
      const keep = this.o.bars
      if (this.history.length > keep) this.history.splice(0, this.history.length - keep)
      return this
    }

    setBands(bands) {
      if (!this.bands || this.bands.length !== bands.length) this.bands = Array.from(bands)
      for (let i = 0; i < bands.length; i++) {
        const p = this.bands[i], v = bands[i]
        this.bands[i] = p + (v - p) * (v > p ? this.o.attack : this.o.release)
      }
      return this
    }

    // Size the backing store to the element's CSS size times the device pixel ratio.
    fit(dpr = (root.devicePixelRatio || 1)) {
      const r = this.canvas.getBoundingClientRect()
      const w = Math.max(1, Math.round(r.width * dpr)), h = Math.max(1, Math.round(r.height * dpr))
      this.canvas._dpr = dpr
      if (this.canvas.width !== w || this.canvas.height !== h) {
        this.canvas.width = w
        this.canvas.height = h
      }
      this.draw()
      return this
    }

    // The bar heights 0..1 for the current style, before scaling.
    values() {
      const n = this.o.bars, st = this.o.mode
      if (st === 'scroll') {
        const h = this.history
        const out = new Float32Array(n)
        for (let i = 0; i < n; i++) out[i] = h[h.length - n + i] || 0
        return out
      }
      if (st === 'spectrum') {
        const b = this.bands
        if (!b || !b.length) return new Float32Array(n)
        // mirrored around the middle: low frequencies in the center, highs at both ends
        const half = Math.ceil(n / 2)
        const one = resample(b, half)
        const out = new Float32Array(n)
        for (let i = 0; i < n; i++) {
          const k = Math.abs(i - (n - 1) / 2)
          out[i] = one[Math.min(half - 1, Math.floor(k))]
        }
        return out
      }
      if (st === 'level') {
        // a speaking shape: tallest in the middle, ragged, scaled by the current loudness
        const out = new Float32Array(n)
        for (let i = 0; i < n; i++) {
          const x = i / Math.max(1, n - 1)
          const env = Math.sin(Math.PI * x) ** 0.7
          const jag = 0.55 + 0.45 * Math.abs(Math.sin(i * 12.9898 + 78.233) * 43758.5453 % 1)
          out[i] = env * jag * this.level
        }
        return out
      }
      return resample(this.overview, n)
    }

    scaled(v) {
      v = Math.max(0, v * this.o.gain)
      if (this.o.scale === 'sqrt') v = Math.sqrt(v)
      else if (this.o.scale === 'db') {
        const db = 20 * Math.log10(Math.max(v, 1e-6))
        v = (db - this.o.floor) / -this.o.floor
      }
      return clamp(v, 0, 1)
    }

    draw() {
      const c = this.canvas, ctx = this.ctx, o = this.o
      if (!c || !ctx) return
      const W = c.width, H = c.height
      ctx.clearRect(0, 0, W, H)
      const dpr = c._dpr || (root.devicePixelRatio || 1)
      const pad = o.padding * dpr
      const shadowRoom = o.shadow ? Math.min(W, H) * 0.06 : 0
      let x0 = pad, y0 = pad, w = W - pad * 2, h = H - pad * 2 - shadowRoom
      if (w <= 0 || h <= 0) return
      const brick = this.brickMaterial()
      if (brick) {
        // the slab fills the canvas less room for its shadow; the bars sit in its middle
        const room = Math.min(W, H) * 0.08
        const sx = pad, sy = pad, sw = W - pad * 2 - room, sh = H - pad * 2 - room
        this.paintBrick(ctx, sx, sy, sw, sh, brick)
        x0 = sx + sw * 0.1; w = sw * 0.8
        y0 = sy + sh * 0.2; h = sh * 0.6
      }
      const n = Math.max(1, Math.round(o.bars))
      const slot = w / n
      const bw = Math.max(1, slot * (1 - o.gap))
      const r = bw * o.radius
      const vals = this.values()
      const playX = x0 + w * o.progress
      const showProgress = o.mode === 'progress'
      const mat = MATERIALS[o.material]

      // pulse: bars near the play point lean toward the current loudness, each with its own flicker
      const pulseOn = showProgress && o.pulse > 0 && this.level > 0.001
      const pi = o.progress * n - 0.5, pw = Math.max(0.5, o.pulseWidth), lv = this.scaled(this.level)
      for (let i = 0; i < n; i++) {
        let v = Math.max(o.minHeight, this.scaled(vals[i] || 0))
        if (pulseOn) {
          const f = Math.exp(-(((i - pi) / pw) ** 2)) * clamp(o.pulse, 0, 1)
          // quiet: the bar dips to 40% of its shape; loud: it stretches up to double
          const jag = 0.7 + 0.3 * Math.sin(i * 2.39 + this.t * 11)
          v = Math.max(o.minHeight, Math.min(1, v * (1 + f * (lv * jag * 1.6 - 0.6))))
        }
        const bh = Math.max(bw * (o.radius >= 0.5 ? 1 : 0.9), h * v)  // never shorter than square, so corners stay round
        const bx = x0 + i * slot + (slot - bw) / 2
        const by = o.align === 'bottom' ? y0 + h - bh : o.align === 'top' ? y0 : y0 + (h - bh) / 2
        if (!showProgress || this.unplayedStyle() === 'same') {
          this.paint(ctx, bx, by, bw, bh, r, mat, i, h)
          continue
        }
        if (bx + bw <= playX) { this.paint(ctx, bx, by, bw, bh, r, mat, i, h); continue }
        this.paintUnplayed(ctx, bx, by, bw, bh, r, mat, i, h)
        if (bx < playX) {
          // the playhead is inside this bar: fill only its played part
          ctx.save()
          ctx.beginPath()
          ctx.rect(0, 0, playX, H)
          ctx.clip()
          this.paint(ctx, bx, by, bw, bh, r, mat, i, h)
          ctx.restore()
        }
      }

      if (showProgress && o.playhead && o.progress > 0 && o.progress < 1) {
        ctx.save()
        ctx.fillStyle = 'rgba(252,250,248,0.9)'
        ctx.shadowColor = 'rgba(0,0,0,0.35)'
        ctx.shadowBlur = 6 * dpr
        const pw = Math.max(1.5, 2 * dpr)
        roundRect(ctx, playX - pw / 2, y0, pw, h, pw / 2)
        ctx.fill()
        ctx.restore()
      }
    }

    brickMaterial() {
      const b = this.o.brick
      if (!b || b === 'none' || b === 'false') return null
      return MATERIALS[b === 'match' || b === 'true' ? this.o.material : b] || MATERIALS[this.o.material]
    }

    unplayedStyle() {
      const u = this.o.unplayed
      if (u && u !== 'auto') return u
      if (this.brickMaterial()) return 'flat'
      const k = (MATERIALS[this.o.material] || {}).kind
      return k === 'outline' || k === 'flat' ? 'ghost' : 'outline'
    }

    barDepth(w) {
      const d = this.o.depth
      return w * (d < 0 ? (this.brickMaterial() ? 0.35 : 0) : d)
    }

    paintUnplayed(ctx, x, y, w, h, r, mat, i, full) {
      const u = this.unplayedStyle()
      if (u === 'hidden') return
      if (u === 'flat') {
        // not yet played: the same material, flush with the surface and in shade
        this.paint(ctx, x, y, w, h, r, mat, i, full, true, true)
        ctx.save()
        roundRect(ctx, x, y, w, h, r)
        ctx.fillStyle = 'rgba(0,0,0,0.22)'
        ctx.fill()
        ctx.restore()
        return
      }
      if (u === 'ghost') {
        ctx.save()
        ctx.globalAlpha = 0.3
        this.paint(ctx, x, y, w, h, r, mat, i, full, true)
        ctx.restore()
        return
      }
      if (u === 'glass') { this.paint(ctx, x, y, w, h, r, MATERIALS.glass, i, full); return }
      // outline: a hollow glass bar, a faint fill and a thin bright rim (the deepgram.com look)
      const dpr = this.canvas._dpr || (root.devicePixelRatio || 1)
      ctx.save()
      roundRect(ctx, x, y, w, h, r)
      ctx.fillStyle = 'rgba(255,255,255,0.06)'
      ctx.fill()
      const lw = Math.max(1, 1.4 * dpr)
      roundRect(ctx, x + lw / 2, y + lw / 2, w - lw, h - lw, Math.max(0, r - lw / 2))
      const g = ctx.createLinearGradient(x, y, x + w, y + h)
      g.addColorStop(0, 'rgba(255,255,255,0.75)')
      g.addColorStop(0.5, 'rgba(255,255,255,0.4)')
      g.addColorStop(1, 'rgba(255,255,255,0.6)')
      ctx.strokeStyle = g
      ctx.lineWidth = lw
      ctx.stroke()
      ctx.restore()
    }

    // One bar in one material: shadow, body (texture or glass), lighting, bevel.
    paint(ctx, x, y, w, h, r, mat, i, full, noShadow, flush) {
      const o = this.o
      const dpr = this.canvas._dpr || (root.devicePixelRatio || 1)
      if (mat.kind === 'flat') {
        roundRect(ctx, x, y, w, h, r)
        ctx.fillStyle = o.tint || mat.base
        ctx.fill()
        return
      }
      if (mat.kind === 'outline') {
        // measured from the entrance video at 1080p: rim about 1.5 px on a 33 px bar
        ctx.save()
        roundRect(ctx, x, y, w, h, r)
        const g = ctx.createLinearGradient(0, y, 0, y + h)
        g.addColorStop(0, 'rgba(255,255,255,0.14)')
        g.addColorStop(1, 'rgba(255,255,255,0.06)')
        ctx.fillStyle = g
        ctx.fill()
        if (o.tint) { ctx.fillStyle = rgba(o.tint, 0.18); ctx.fill() }
        const lw = Math.max(1, w * 0.045)
        roundRect(ctx, x + lw / 2, y + lw / 2, w - lw, h - lw, Math.max(0, r - lw / 2))
        ctx.strokeStyle = 'rgba(255,255,255,0.78)'
        ctx.lineWidth = lw
        ctx.stroke()
        ctx.restore()
        return
      }
      const glass = mat.kind === 'glass'

      // standing out of the surface: the face moves up-left and the sides show down-right
      const d = flush ? 0 : this.barDepth(w)
      if (d > 0) {
        const dx = d * 0.7, dy = d
        ctx.save()
        if (o.shadow && !noShadow) {
          roundRect(ctx, x + dx * 0.4, y + dy * 0.4, w, h, r)
          ctx.shadowColor = 'rgba(0,0,0,0.45)'
          ctx.shadowBlur = Math.max(2, d * 2.2)
          ctx.shadowOffsetX = d * 1.1
          ctx.shadowOffsetY = d * 1.5
          ctx.fillStyle = glass ? 'rgba(255,255,255,0.2)' : mat.base
          ctx.fill()
          ctx.shadowColor = 'transparent'
        }
        const steps = Math.max(2, Math.ceil(d))
        for (let k = steps; k >= 1; k--) {
          const t = k / steps
          roundRect(ctx, x + dx * t * 0.4, y + dy * t * 0.4, w, h, r)
          ctx.fillStyle = glass ? 'rgba(210,210,208,0.9)' : mat.base
          ctx.fill()
        }
        // shade the sides
        for (let k = steps; k >= 1; k--) {
          const t = k / steps
          roundRect(ctx, x + dx * t * 0.4, y + dy * t * 0.4, w, h, r)
          ctx.fillStyle = `rgba(0,0,0,${glass ? 0.06 : 0.12})`
          ctx.fill()
        }
        ctx.restore()
        x -= dx * 0.6; y -= dy * 0.6
        noShadow = true
      }

      if (o.shadow && !noShadow) {
        ctx.save()
        roundRect(ctx, x, y, w, h, r)
        ctx.shadowColor = glass ? 'rgba(0,0,0,0.18)' : 'rgba(0,0,0,0.38)'
        ctx.shadowBlur = Math.max(2, w * 0.5)
        ctx.shadowOffsetY = Math.max(1, w * 0.14)
        ctx.fillStyle = glass ? 'rgba(255,255,255,0.01)' : mat.base
        ctx.fill()
        ctx.restore()
      }

      ctx.save()
      if (mat.blend) ctx.globalCompositeOperation = mat.blend
      roundRect(ctx, x, y, w, h, r)
      ctx.clip()

      if (glass) {
        // frosted body: bright at the top, a touch clearer low down, like the site's played bars
        const g = ctx.createLinearGradient(0, y, 0, y + h)
        g.addColorStop(0, 'rgba(250,250,248,0.92)')
        g.addColorStop(0.55, 'rgba(236,236,234,0.82)')
        g.addColorStop(1, 'rgba(222,222,220,0.78)')
        ctx.fillStyle = g
        ctx.fillRect(x, y, w, h)
        if (o.tint) {
          ctx.fillStyle = rgba(o.tint, 0.32)
          ctx.fillRect(x, y, w, h)
        }
      } else {
        const sw = this.swatches[this._nameOf(mat)]
        if (sw && sw.complete && sw.naturalWidth) {
          // one texture scale for every bar (set by the full bar height), each bar a different
          // window into it, so the bars read as cut from one material rather than stretched
          const s = Math.max(full / sw.naturalHeight, w / sw.naturalWidth)
          const dw = sw.naturalWidth * s, dh = sw.naturalHeight * s
          const spanX = Math.max(0, dw - w), spanY = Math.max(0, dh - h)
          const fx = ((i * 0.618034) % 1) * spanX, fy = ((i * 0.381966) % 1) * spanY
          ctx.drawImage(sw, x - fx, y - fy, dw, dh)
        } else {
          ctx.fillStyle = mat.base
          ctx.fillRect(x, y, w, h)
        }
      }

      this.light(ctx, x, y, w, h, mat)

      if (o.bevel) {
        const lw = Math.max(1, Math.min(w, h) * (glass ? 0.08 : 0.12))
        roundRect(ctx, x, y, w, h, r)
        const g = ctx.createLinearGradient(x, y, x + w, y + h * 0.35)
        g.addColorStop(0, `rgba(255,255,255,${glass ? 0.95 : 0.5})`)
        g.addColorStop(0.5, 'rgba(255,255,255,0)')
        g.addColorStop(1, `rgba(0,0,0,${glass ? 0.08 : 0.32})`)
        ctx.strokeStyle = g
        ctx.lineWidth = lw * 2  // half of it is clipped away, leaving an inner rim
        ctx.stroke()
        if (glass) {
          ctx.lineWidth = Math.max(1, 1.2 * dpr)
          ctx.strokeStyle = 'rgba(255,255,255,0.85)'
          ctx.stroke()
        }
      }
      ctx.restore()
    }

    light(ctx, x, y, w, h, mat) {
      const k = mat.kind
      if (k === 'metal') {
        // a rounded bar of brushed metal: dark edges, a bright band just left of center
        const g = ctx.createLinearGradient(x, 0, x + w, 0)
        g.addColorStop(0, 'rgba(0,0,0,0.30)')
        g.addColorStop(0.32, 'rgba(255,255,255,0.28)')
        g.addColorStop(0.5, 'rgba(255,255,255,0.08)')
        g.addColorStop(1, 'rgba(0,0,0,0.34)')
        ctx.fillStyle = g
        ctx.fillRect(x, y, w, h)
      } else if (k === 'gloss') {
        // bakelite: a hard specular at the top, a soft one down the left side
        const g = ctx.createLinearGradient(0, y, 0, y + h)
        g.addColorStop(0, 'rgba(255,255,255,0.42)')
        g.addColorStop(Math.min(0.3, (w * 0.9) / h), 'rgba(255,255,255,0)')
        g.addColorStop(1, 'rgba(0,0,0,0.22)')
        ctx.fillStyle = g
        ctx.fillRect(x, y, w, h)
        const s = ctx.createLinearGradient(x, 0, x + w, 0)
        s.addColorStop(0, 'rgba(0,0,0,0.18)')
        s.addColorStop(0.25, 'rgba(255,255,255,0.18)')
        s.addColorStop(0.45, 'rgba(255,255,255,0)')
        s.addColorStop(1, 'rgba(0,0,0,0.25)')
        ctx.fillStyle = s
        ctx.fillRect(x, y, w, h)
      } else if (k === 'satin') {
        const g = ctx.createLinearGradient(x, y, x + w, y + h)
        g.addColorStop(0, 'rgba(255,255,255,0.16)')
        g.addColorStop(0.5, 'rgba(255,255,255,0.02)')
        g.addColorStop(1, 'rgba(0,0,0,0.3)')
        ctx.fillStyle = g
        ctx.fillRect(x, y, w, h)
      } else if (k === 'matte') {
        const g = ctx.createLinearGradient(0, y, 0, y + h)
        g.addColorStop(0, 'rgba(255,255,255,0.12)')
        g.addColorStop(1, 'rgba(0,0,0,0.16)')
        ctx.fillStyle = g
        ctx.fillRect(x, y, w, h)
      } else if (k === 'glass') {
        // a soft vertical sheen down the left third
        const g = ctx.createLinearGradient(x, 0, x + w, 0)
        g.addColorStop(0, 'rgba(255,255,255,0.0)')
        g.addColorStop(0.3, 'rgba(255,255,255,0.35)')
        g.addColorStop(0.55, 'rgba(255,255,255,0)')
        g.addColorStop(1, 'rgba(0,0,0,0.06)')
        ctx.fillStyle = g
        ctx.fillRect(x, y, w, h)
      }
    }

    // The slab: a block with chamfered corners, textured, lit from the top left, bevelled edges
    // and a soft shadow down and right. Drawn once per frame under the bars.
    paintBrick(ctx, x, y, w, h, mat) {
      const o = this.o
      const glass = mat.kind === 'glass'
      const s = Math.min(w, h)
      // uneven chamfers, like a cut stone: big top left, small elsewhere
      const c = [0.2, 0.08, 0.05, 0.07].map(k => k * s)
      const poly = (inset = 0) => {
        const e = inset
        ctx.beginPath()
        ctx.moveTo(x + c[0] + e, y + e)
        ctx.lineTo(x + w - c[1] - e, y + e)
        ctx.lineTo(x + w - e, y + c[1] + e)
        ctx.lineTo(x + w - e, y + h - c[2] - e)
        ctx.lineTo(x + w - c[2] - e, y + h - e)
        ctx.lineTo(x + c[3] + e, y + h - e)
        ctx.lineTo(x + e, y + h - c[3] - e)
        ctx.lineTo(x + e, y + c[0] + e)
        ctx.closePath()
      }

      if (o.shadow) {
        ctx.save()
        poly()
        ctx.shadowColor = glass ? 'rgba(0,0,0,0.2)' : 'rgba(0,0,0,0.42)'
        ctx.shadowBlur = s * 0.1
        ctx.shadowOffsetX = s * 0.03
        ctx.shadowOffsetY = s * 0.05
        ctx.fillStyle = glass ? 'rgba(255,255,255,0.02)' : mat.base
        ctx.fill()
        ctx.restore()
      }

      ctx.save()
      if (mat.blend) ctx.globalCompositeOperation = mat.blend
      poly()
      ctx.clip()
      if (glass) {
        const g = ctx.createLinearGradient(x, y, x + w, y + h)
        g.addColorStop(0, 'rgba(255,255,255,0.34)')
        g.addColorStop(1, 'rgba(255,255,255,0.16)')
        ctx.fillStyle = g
        ctx.fillRect(x, y, w, h)
        ctx.fillStyle = 'rgba(24,22,20,0.35)'
        ctx.fillRect(x, y, w, h)
      } else {
        const pat = this.brickPattern(mat, h)
        ctx.fillStyle = pat || mat.base
        ctx.fillRect(x, y, w, h)
      }
      // one light for the whole slab: bright top left, falling off to the bottom right
      const g = ctx.createLinearGradient(x, y, x + w * 0.6, y + h)
      g.addColorStop(0, 'rgba(255,255,255,0.22)')
      g.addColorStop(0.55, 'rgba(255,255,255,0)')
      g.addColorStop(1, 'rgba(0,0,0,0.28)')
      ctx.fillStyle = g
      ctx.fillRect(x, y, w, h)
      if (mat.kind === 'metal' || mat.kind === 'gloss') {
        // a broad soft reflection across the face
        const sh = ctx.createLinearGradient(x, y, x + w, y + h * 0.4)
        sh.addColorStop(0.25, 'rgba(255,255,255,0)')
        sh.addColorStop(0.45, 'rgba(255,255,255,0.18)')
        sh.addColorStop(0.65, 'rgba(255,255,255,0)')
        ctx.fillStyle = sh
        ctx.fillRect(x, y, w, h)
      }
      // bevelled edges: lit on the top and left, shaded on the bottom and right
      const e = s * 0.05
      poly()
      const b = ctx.createLinearGradient(x, y, x + w * 0.35, y + h)
      b.addColorStop(0, `rgba(255,255,255,${glass ? 0.8 : 0.45})`)
      b.addColorStop(0.5, 'rgba(255,255,255,0.05)')
      b.addColorStop(1, `rgba(0,0,0,${glass ? 0.15 : 0.45})`)
      ctx.strokeStyle = b
      ctx.lineWidth = e * 2
      ctx.stroke()
      poly(e)
      ctx.strokeStyle = glass ? 'rgba(255,255,255,0.5)' : 'rgba(0,0,0,0.14)'
      ctx.lineWidth = Math.max(1, s * 0.006)
      ctx.stroke()
      ctx.restore()
    }

    // A swatch mirrored into a 2 x 2 tile, so it repeats without seams across a whole slab.
    brickPattern(mat, slabH) {
      const name = this._nameOf(mat)
      const img = this.swatches[name]
      if (!img || !img.complete || !img.naturalWidth || typeof document === 'undefined') return null
      this._tiles = this._tiles || {}
      if (!this._tiles[name]) {
        // a tall kit swatch is turned on its side so brushed metal runs along the slab; the
        // official strips are already cut along the slab
        const turn = img.naturalHeight > img.naturalWidth
        const iw = turn ? img.naturalHeight : img.naturalWidth, ih = turn ? img.naturalWidth : img.naturalHeight
        const t = document.createElement('canvas')
        t.width = iw * 2; t.height = ih * 2
        const g = t.getContext('2d')
        for (const [fx, fy] of [[0, 0], [1, 0], [0, 1], [1, 1]]) {
          g.save()
          g.translate(fx ? iw * 2 : 0, fy ? ih * 2 : 0)
          g.scale(fx ? -1 : 1, fy ? -1 : 1)
          g.translate(iw / 2, ih / 2)
          if (turn) { g.rotate(Math.PI / 2); g.drawImage(img, -ih / 2, -iw / 2) }
          else g.drawImage(img, -iw / 2, -ih / 2)
          g.restore()
        }
        this._tiles[name] = t
      }
      const tile = this._tiles[name]
      const pat = this.ctx.createPattern(tile, 'repeat')
      const k = Math.max(1, (slabH * 0.9) / tile.height)
      if (pat && pat.setTransform && typeof DOMMatrix !== 'undefined') pat.setTransform(new DOMMatrix().scale(k))
      return pat
    }

    _nameOf(mat) {
      for (const [k, v] of Object.entries(MATERIALS)) if (v === mat) return k
      return 'glass'
    }

    _loadSwatches() {
      const S = root.DG_MATERIAL_SWATCHES
      if (!S || typeof Image === 'undefined') return
      for (const [name, s] of Object.entries(S)) {
        const img = new Image()
        img.onload = () => this.draw()
        img.src = s.src
        this.swatches[name] = img
      }
    }

    // Resolves once every material swatch has decoded, so a video frame never draws a fallback.
    ready() {
      return Promise.all(Object.values(this.swatches).map(img =>
        img.complete ? Promise.resolve() : new Promise(r => { img.onload = () => { r(); this.draw() }; img.onerror = r })))
    }
  }
  DGWaveform.MATERIALS = MATERIALS
  DGWaveform.DEFAULTS = DEFAULTS
  DGWaveform.analyze = analyze
  DGWaveform.resample = resample

  // ---------------------------------------------------------------------------------------------
  // Live sources, for the browser. Each returns { stop() }.

  let sharedCtx = null
  const audioCtx = () => (sharedCtx = sharedCtx || new (root.AudioContext || root.webkitAudioContext)())

  // Spectrum bands from an AnalyserNode, log spaced between lo and hi Hz, 0..1.
  function readBands(an, freq, n, lo = 90, hi = 7000) {
    an.getByteFrequencyData(freq)
    const ny = an.context.sampleRate / 2, bins = freq.length
    const out = new Float32Array(n)
    for (let i = 0; i < n; i++) {
      const f0 = lo * Math.pow(hi / lo, i / n), f1 = lo * Math.pow(hi / lo, (i + 1) / n)
      const a = Math.floor(f0 / ny * bins), b = Math.max(a + 1, Math.ceil(f1 / ny * bins))
      let m = 0
      for (let j = a; j < b && j < bins; j++) m = Math.max(m, freq[j])
      out[i] = m / 255
    }
    return out
  }

  // Feed a waveform from any audio node: loudness per frame, plus spectrum bands.
  function attachAnalyser(wf, node, { onFrame } = {}) {
    const ctx = node.context
    const an = ctx.createAnalyser()
    an.fftSize = 2048
    an.smoothingTimeConstant = 0.5
    node.connect(an)
    const time = new Float32Array(an.fftSize), freq = new Uint8Array(an.frequencyBinCount)
    let raf = 0, last = 0, acc = 0, live = true
    const tick = now => {
      if (!live) return
      raf = root.requestAnimationFrame(tick)
      const dt = last ? (now - last) / 1000 : 0
      last = now
      an.getFloatTimeDomainData(time)
      let s = 0
      for (let i = 0; i < time.length; i++) s += time[i] * time[i]
      const level = Math.min(1, Math.sqrt(s / time.length) * 4)  // speech RMS sits near 0.05..0.25
      if (wf.o.mode === 'scroll') {
        acc += dt
        const step = 1 / wf.o.rate
        while (acc >= step) { wf.push(level); acc -= step }
      } else {
        wf.push(level)
      }
      wf.setBands(readBands(an, freq, Math.ceil(wf.o.bars / 2)))
      if (onFrame) onFrame()
      wf.draw()
    }
    raf = root.requestAnimationFrame(tick)
    return { analyser: an, stop() { live = false; root.cancelAnimationFrame(raf); try { node.disconnect(an) } catch (e) {} } }
  }

  async function fromMic(wf, constraints = { audio: { echoCancellation: true, noiseSuppression: true } }) {
    const stream = await navigator.mediaDevices.getUserMedia(constraints)
    const ctx = audioCtx()
    if (ctx.state === 'suspended') await ctx.resume()
    const src = ctx.createMediaStreamSource(stream)
    const a = attachAnalyser(wf, src)
    return { stop() { a.stop(); stream.getTracks().forEach(t => t.stop()) } }
  }

  async function decode(input) {
    let buf
    if (input instanceof ArrayBuffer) buf = input
    else if (typeof Blob !== 'undefined' && input instanceof Blob) buf = await input.arrayBuffer()
    else {
      const res = await fetch(input)
      if (!res.ok) throw new Error(`could not load audio: ${input} (${res.status})`)
      buf = await res.arrayBuffer()
    }
    return audioCtx().decodeAudioData(buf)
  }

  DGWaveform.fromMic = fromMic
  DGWaveform.attachAnalyser = attachAnalyser
  DGWaveform.decode = decode
  DGWaveform.audioContext = audioCtx

  // ---------------------------------------------------------------------------------------------
  // <dg-waveform>: the drop-in element for websites.
  //
  //   src        audio file to show and play
  //   peaks      precomputed JSON from tools/waveform.py (skips decoding; use for long files)
  //   for        id of an existing <audio> or <video> on the page to follow instead of src
  //   controls   click to play/pause, click or drag on the bars to seek, arrow keys seek 5 s
  //   panel      glass (blurs the page behind it), frost (opaque enough for any background), none
  //   brick      a slab behind the bars: match (same material as the bars) or a material name
  //   mode, material, brick, unplayed, bars, gap, radius, align, scale, gain, playhead, tint, ...
  //              every DGWaveform option, as attributes
  // Methods: play(), pause(), startMic(), stopLive(). Events: ready, seek, live.
  if (typeof HTMLElement === 'undefined' || !root.customElements) {
    root.DGWaveform = DGWaveform
    return
  }

  const CSS = `
    :host { display: block; position: relative; height: 120px; --dg-radius: 18px; --dg-pad: 18px; }
    :host([hidden]) { display: none; }
    .panel { position: absolute; inset: 0; border-radius: var(--dg-radius); padding: var(--dg-pad);
      box-sizing: border-box; outline: none; }
    .panel.glass { background:
        linear-gradient(rgba(255,255,255,0.14), rgba(255,255,255,0.08)) padding-box,
        linear-gradient(135deg, rgba(255,255,255,0.75), rgba(255,255,255,0.12) 40%, rgba(255,255,255,0.12) 60%, rgba(255,255,255,0.6)) border-box;
      border: 1.5px solid transparent;
      -webkit-backdrop-filter: blur(14px) saturate(1.35); backdrop-filter: blur(14px) saturate(1.35);
      box-shadow: 0 10px 30px rgba(0,0,0,0.18); }
    .panel.frost { background:
        linear-gradient(rgba(255,255,255,0.16), rgba(255,255,255,0.1)) padding-box,
        linear-gradient(rgba(24,22,20,0.62), rgba(24,22,20,0.62)) padding-box,
        linear-gradient(135deg, rgba(255,255,255,0.75), rgba(255,255,255,0.12) 40%, rgba(255,255,255,0.12) 60%, rgba(255,255,255,0.6)) border-box;
      border: 1.5px solid transparent;
      -webkit-backdrop-filter: blur(18px) saturate(1.2); backdrop-filter: blur(18px) saturate(1.2);
      box-shadow: 0 10px 30px rgba(0,0,0,0.25); }
    .panel.none { padding: 0; }
    .panel:focus-visible { box-shadow: 0 0 0 3px rgba(224,66,255,0.7); }
    canvas { display: block; width: 100%; height: 100%; }
    :host([controls]) .panel { cursor: pointer; }
    :host([material="paper"]) canvas { mix-blend-mode: multiply; }
  `

  const OPTION_ATTRS = Object.keys(DEFAULTS).map(k => k.toLowerCase())
  const ATTR_TO_KEY = Object.fromEntries(Object.keys(DEFAULTS).map(k => [k.toLowerCase(), k]))

  class DGWaveformElement extends HTMLElement {
    static get observedAttributes() { return [...OPTION_ATTRS, 'src', 'peaks', 'for', 'panel', 'controls'] }

    constructor() {
      super()
      const sh = this.attachShadow({ mode: 'open' })
      sh.innerHTML = `<style>${CSS}</style><div class="panel glass" part="panel"><canvas part="canvas"></canvas></div>`
      this.panel = sh.querySelector('.panel')
      this.canvas = sh.querySelector('canvas')
      this.wf = new DGWaveform(this.canvas, this._opts())
      this.media = null
      this.live = null
      this._raf = 0
      this._ro = new ResizeObserver(() => this.wf.fit())
    }

    connectedCallback() {
      this._ro.observe(this.canvas)
      this.panel.setAttribute('role', 'slider')
      this.panel.setAttribute('aria-label', this.getAttribute('aria-label') || 'Audio waveform')
      this.panel.setAttribute('aria-valuemin', '0')
      this.panel.setAttribute('aria-valuemax', '100')
      this._bindControls()
      this._applyPanel()
      this._load()
    }

    disconnectedCallback() {
      this._ro.disconnect()
      this.stopLive()
      root.cancelAnimationFrame(this._raf)
    }

    attributeChangedCallback(name, oldV, newV) {
      if (oldV === newV || !this.wf) return
      if (name === 'src' || name === 'peaks' || name === 'for') { if (this.isConnected) this._load(); return }
      if (name === 'panel') { this._applyPanel(); return }
      if (name === 'brick') this._applyPanel()
      if (name === 'controls') return
      // a removed attribute goes back to its default
      if (newV === null && ATTR_TO_KEY[name]) this.wf.set({ [ATTR_TO_KEY[name]]: DEFAULTS[ATTR_TO_KEY[name]] })
      this.wf.set(this._opts())
    }

    _opts() {
      const o = {}
      for (const a of OPTION_ATTRS) if (this.hasAttribute(a)) o[ATTR_TO_KEY[a]] = this.getAttribute(a)
      return o
    }

    _applyPanel() {
      // a brick is its own background, so it drops the panel unless one is asked for
      const brick = this.getAttribute('brick')
      const p = this.getAttribute('panel') || (brick && brick !== 'none' ? 'none' : 'glass')
      this.panel.className = 'panel ' + (['glass', 'frost', 'none'].includes(p) ? p : 'glass')
      requestAnimationFrame(() => this.wf.fit())
    }

    async _load() {
      this.stopLive()
      const peaks = this.getAttribute('peaks'), src = this.getAttribute('src'), forId = this.getAttribute('for')
      try {
        if (forId) {
          this.media = document.getElementById(forId)
        } else if (src) {
          this.media = this.media && !this.media.isConnected ? this.media : new Audio()
          this.media.crossOrigin = 'anonymous'
          this.media.preload = 'metadata'
          this.media.src = src
        }
        if (this.media) this._follow(this.media)
        if (peaks) {
          const res = await fetch(peaks)
          if (!res.ok) throw new Error(`could not load peaks: ${peaks} (${res.status})`)
          this.wf.load(await res.json())
        } else {
          const url = src || (this.media && (this.media.currentSrc || this.media.src))
          if (url) this.wf.load(analyze(await decode(url)))
        }
        this.dispatchEvent(new CustomEvent('ready', { detail: this.wf.data }))
      } catch (err) {
        console.error('[dg-waveform]', err)
        this.dispatchEvent(new CustomEvent('error', { detail: err }))
      }
    }

    // Keep progress in step with a media element while it plays.
    _follow(m) {
      const sync = () => {
        const d = m.duration
        if (d && isFinite(d)) {
          // while a live analyser drives the bars, only the progress follows the file
          if (this.wf.data && this.wf.data.levels && !this.live) this.wf.followTime(m.currentTime, !m.paused)
          else this.wf.setProgress(m.currentTime / d)
          this.panel.setAttribute('aria-valuenow', String(Math.round(m.currentTime / d * 100)))
          this.panel.setAttribute('aria-valuetext', `${fmt(m.currentTime)} of ${fmt(d)}`)
        }
      }
      // keep drawing while playing, and a moment after a pause so the pulse settles
      const loop = () => { sync(); if (!m.paused || this.wf.settling) this._raf = root.requestAnimationFrame(loop) }
      m.addEventListener('play', () => { root.cancelAnimationFrame(this._raf); loop() })
      m.addEventListener('pause', () => { root.cancelAnimationFrame(this._raf); loop() })
      m.addEventListener('seeked', sync)
      m.addEventListener('timeupdate', sync)
      m.addEventListener('loadedmetadata', sync)
    }

    _bindControls() {
      if (this._bound) return
      this._bound = true
      const seekTo = e => {
        const m = this.media
        if (!m || !m.duration) return
        const r = this.canvas.getBoundingClientRect()
        const p = clamp((e.clientX - r.left) / r.width, 0, 1)
        m.currentTime = p * m.duration
        this.wf.setProgress(p)
        this.dispatchEvent(new CustomEvent('seek', { detail: { progress: p, time: m.currentTime } }))
      }
      let dragging = false, moved = false
      this.panel.addEventListener('pointerdown', e => {
        if (!this.hasAttribute('controls')) return
        dragging = true; moved = false
        this.panel.setPointerCapture(e.pointerId)
      })
      this.panel.addEventListener('pointermove', e => { if (dragging) { moved = true; seekTo(e) } })
      this.panel.addEventListener('pointerup', e => {
        if (!dragging) return
        dragging = false
        // a tap on the bars seeks there and plays; a drag only seeks
        seekTo(e)
        if (!moved && this.media && this.media.paused) this.play()
      })
      this.panel.tabIndex = 0
      this.panel.addEventListener('keydown', e => {
        const m = this.media
        if (!this.hasAttribute('controls') || !m) return
        if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); m.paused ? this.play() : this.pause() }
        if (e.key === 'ArrowRight') { m.currentTime = Math.min(m.duration, m.currentTime + 5) }
        if (e.key === 'ArrowLeft') { m.currentTime = Math.max(0, m.currentTime - 5) }
      })
    }

    play() { return this.media && this.media.play() }
    pause() { if (this.media) this.media.pause() }

    // Live: the microphone, drawn with the scroll, spectrum or level style.
    async startMic() {
      this.stopLive()
      if (this.wf.o.mode === 'progress') this.wf.set({ mode: 'scroll' })
      this.live = await fromMic(this.wf)
      this.dispatchEvent(new CustomEvent('live', { detail: { source: 'mic' } }))
      return this.live
    }

    // Live from the playing media element (spectrum or scroll while a file plays).
    listenToMedia() {
      this.stopLive()
      const m = this.media
      if (!m) return null
      const ctx = audioCtx()
      if (!m._dgSource) {
        m._dgSource = ctx.createMediaElementSource(m)
        m._dgSource.connect(ctx.destination)
      }
      if (ctx.state === 'suspended') ctx.resume()
      this.live = attachAnalyser(this.wf, m._dgSource)
      this.dispatchEvent(new CustomEvent('live', { detail: { source: 'media' } }))
      return this.live
    }

    stopLive() { if (this.live) { this.live.stop(); this.live = null } }

    get waveform() { return this.wf }
  }

  function fmt(s) {
    s = Math.max(0, Math.floor(s || 0))
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
  }

  if (!root.customElements.get('dg-waveform')) root.customElements.define('dg-waveform', DGWaveformElement)
  root.DGWaveform = DGWaveform
  root.DGWaveformElement = DGWaveformElement
})(typeof window !== 'undefined' ? window : globalThis)
