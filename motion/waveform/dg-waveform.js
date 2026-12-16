// dg-waveform: Mac's sound visualizer card (DevRel design review 2026-12-04) as a website element,
// the same look as the extra/waveform video template.
//
//   <dg-waveform src="talk.mp3" controls></dg-waveform>                          pre-recorded audio
//   <dg-waveform preset="visualizer-live" src="talk.mp3" controls></dg-waveform>  live and streaming
//
// Two looks for two stories. visualizer (the default) is for pre-recorded or batch audio: 20 bars
// in the shape of the whole clip, filling white as it plays. visualizer-live is for live text and
// streaming: the bars are the spectrum at each moment and move with the voice, from a playing file,
// startMic() or listenToMedia().
//
// Attributes:
//   src         audio (or video) to play and analyze
//   peaks       optional: tools/waveform.py peaks JSON, so the bars match the rendered video exactly
//               and long files skip decoding
//   for         id of an <audio> or <video> on the page to follow instead of src
//   preset      visualizer (default) or visualizer-live
//   controls    click to play or pause, click or drag on the bars to seek, arrow keys seek 5 s
// Methods: play(), pause(), startMic(), listenToMedia(), stopLive(). Events: ready, error, seek, live.
(function (root) {
  'use strict'

  const clamp = (x, a, b) => Math.min(b, Math.max(a, x))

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
  // The signal the bars are painted from: the loaded clip's data, and the current spectrum (bands)
  // from the clip's data at the play time, or from live input.
  class Signal {
    constructor() {
      this.data = null
      this.bands = null
      this.level = 0
      this.o = { attack: 0.6, release: 0.18 }
    }

    // data: the analyzed or peaks JSON object
    load(data) {
      const s = data.scale || 1
      const norm = a => a ? a.map(v => v / s) : null
      this.data = { ...data, overview: norm(data.overview), levels: norm(data.levels), bands: data.bands ? data.bands.map(norm) : null }
      return this
    }

    // the clip's spectrum at time t while it plays; settles to rest when it stops
    followTime(t, playing) {
      const d = this.data
      const b = playing && d && d.bands && d.rate ? d.bands[clamp(Math.floor(t * d.rate), 0, d.bands.length - 1)] : null
      const nb = (d && d.bands && d.bands[0] && d.bands[0].length) || (this.bands && this.bands.length) || 0
      if (nb) this.setBands(b || new Float32Array(nb))
      return this
    }

    // live input: smoothed toward each new value with attack (louder) and release (quieter)
    setBands(bands) {
      if (!this.bands || this.bands.length !== bands.length) this.bands = Array.from(bands)
      for (let i = 0; i < bands.length; i++) {
        const p = this.bands[i], v = bands[i]
        this.bands[i] = p + (v - p) * (v > p ? this.o.attack : this.o.release)
      }
      return this
    }

    get settling() { return this.bands ? this.bands.some(v => v > 0.002) : false }
  }

  // ---------------------------------------------------------------------------------------------
  // Audio in: one shared context, live analysers, decoding.
  let sharedCtx = null
  const audioCtx = () => (sharedCtx = sharedCtx || new (root.AudioContext || root.webkitAudioContext)())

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

  // Feed a signal from any audio node: a spectrum per frame, the same 32 bands as the peaks data.
  function attachAnalyser(wf, node) {
    const ctx = node.context
    const an = ctx.createAnalyser()
    an.fftSize = 2048
    an.smoothingTimeConstant = 0.5
    node.connect(an)
    const freq = new Uint8Array(an.frequencyBinCount)
    let raf = 0, live = true
    const tick = () => {
      if (!live) return
      raf = root.requestAnimationFrame(tick)
      wf.setBands(readBands(an, freq, 32))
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

  // ---------------------------------------------------------------------------------------------
  // <dg-waveform>: the drop-in element.
  if (typeof HTMLElement === 'undefined' || !root.customElements) {
    root.DGWaveform = { analyze, decode, attachAnalyser, fromMic, audioContext: audioCtx }
    return
  }

  // The card: the .dg-card rule from motion/templates/assets/kit.css plus
  // motion/templates/extra/waveform/style.css; the bar helpers below are copied from
  // extra/waveform/main.js. Keep them in step with the templates (tests check).
  const VIS_CSS = `
    :host { display: block; height: auto; width: max-content; }
    :host([hidden]) { display: none; }
    .wf-card { display: block; position: relative; border-radius: 12px; padding: 40px; color: #FCFAF8;
      background: linear-gradient(rgba(255,255,255,0.05), rgba(255,255,255,0.05)), rgba(29,29,29,0.72);
      box-shadow: inset 0 0 0 1px rgba(255,255,255,0.06); outline: none; }
    :host([controls]) .wf-card { cursor: pointer; }
    .wf-card:focus-visible { box-shadow: inset 0 0 0 1px rgba(255,255,255,0.06), 0 0 0 3px rgba(224,66,255,0.7); }
    .wf-bars { display: flex; align-items: center; justify-content: center; }
    .wf-bar { position: relative; flex: none; border-radius: 4px; overflow: hidden;
      background: rgba(255,255,255,0.05); box-shadow: inset 0 0 0 1px rgba(255,255,255,0.16); }
    .wf-fill { position: absolute; left: 0; top: 0; bottom: 0; width: 0; background: rgba(255,255,255,0.8); }
  `
  const VIS = { bars: 20, barWidth: 20, minHeight: 20, maxHeight: 105 }

  function barHeights(data, n, lo, hi) {
    const src = (data && (data.overview || data.levels)) || []
    if (!src.length) return Array.from({ length: n }, (_, i) => lo + (hi - lo) * (0.3 + 0.3 * Math.abs(Math.sin(i * 1.7))))
    const raw = Array.from({ length: n }, (_, i) => {
      const a = Math.floor(i * src.length / n), b = Math.max(a + 1, Math.floor((i + 1) * src.length / n))
      const slice = src.slice(a, b).map(Number)
      return slice.reduce((t, x) => t + x, 0) / slice.length
    })
    const top = Math.max(...raw), bottom = Math.min(...raw)
    const ease = x => x * x * (3 - 2 * x)
    return raw.map(x => Math.round(lo + (hi - lo) * ease(Math.pow((x - bottom) / Math.max(1, top - bottom), 1.5))))
  }

  function buildBars(row, heights, barW) {
    row.style.height = Math.max(...heights, 1) + 'px'
    return heights.map(h => {
      const bar = document.createElement('div')
      bar.className = 'wf-bar'
      Object.assign(bar.style, { width: barW + 'px', height: h + 'px' })
      const fill = document.createElement('div')
      fill.className = 'wf-fill'
      bar.appendChild(fill)
      row.appendChild(bar)
      return fill
    })
  }

  function paintBars(fills, p) {
    const x = Math.min(1, Math.max(0, p)) * fills.length
    fills.forEach((f, i) => { f.style.width = (Math.min(1, Math.max(0, x - i)) * 100).toFixed(2) + '%' })
  }

  // Live (streaming) look: the bars are the spectrum at this moment, mirrored around the middle (low
  // frequencies in the center, highs at both ends, dg-waveform's spectrum layout), eased like
  // barHeights. bands: one spectrum frame, 0..1 per band, any number of bands, log-spaced from 90 Hz to
  // 7 kHz. The lowest eighth (under about 150 Hz) is left out: it sits under most speech, so the middle
  // bars would never move.
  function liveHeights(bands, n, lo, hi) {
    const all = Array.from(bands || [], Number)
    const src = all.slice(Math.floor(all.length / 8))
    const half = Math.ceil(n / 2)
    const one = Array.from({ length: half }, (_, i) => {
      const a = Math.floor(i * src.length / half), b = Math.max(a + 1, Math.floor((i + 1) * src.length / half))
      const slice = src.slice(a, b)
      return slice.length ? Math.max(...slice) : 0
    })
    const ease = x => x * x * (3 - 2 * x)
    return Array.from({ length: n }, (_, i) => {
      const v = Math.min(1, Math.max(0, one[Math.min(half - 1, Math.floor(Math.abs(i - (n - 1) / 2)))]))
      return Math.round(lo + (hi - lo) * ease(Math.pow(v, 1.5)))
    })
  }

  class DGWaveformElement extends HTMLElement {
    static get observedAttributes() { return ['src', 'peaks', 'for', 'preset', 'controls'] }

    constructor() {
      super()
      const sh = this.attachShadow({ mode: 'open' })
      sh.innerHTML = `<style>${VIS_CSS}</style>` +
        `<div class="wf-card" part="card"><div class="wf-bars" part="bars"></div></div>`
      this.card = sh.querySelector('.wf-card')
      this.fills = []
      this.wf = new Signal()
      this.media = null
      this.live = null
      this._raf = 0
      this._liveRaf = 0
    }

    connectedCallback() {
      const c = this.card
      c.setAttribute('role', 'slider')
      c.setAttribute('aria-label', this.getAttribute('aria-label') || 'Audio waveform')
      c.setAttribute('aria-valuemin', '0')
      c.setAttribute('aria-valuemax', '100')
      this._bindControls()
      this._buildVisualizer()
      this._load()
    }

    disconnectedCallback() {
      this.stopLive()
      root.cancelAnimationFrame(this._raf)
      root.cancelAnimationFrame(this._liveRaf)
    }

    attributeChangedCallback(name, oldV, newV) {
      if (oldV === newV || !this.isConnected) return
      if (name === 'src' || name === 'peaks' || name === 'for') this._load()
      else if (name === 'preset') this._buildVisualizer()
    }

    get liveBars() { return this.getAttribute('preset') === 'visualizer-live' }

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
        this._buildVisualizer()
        this.dispatchEvent(new CustomEvent('ready', { detail: this.wf.data }))
      } catch (err) {
        console.error('[dg-waveform]', err)
        this.dispatchEvent(new CustomEvent('error', { detail: err }))
      }
    }

    // The bars from the loaded data; rebuilt when the data or the preset changes.
    _buildVisualizer() {
      const row = this.card.querySelector('.wf-bars')
      row.textContent = ''
      if (this.liveBars) {
        // at rest every bar is a stub; the row keeps its full height so the card never changes size
        this.fills = buildBars(row, liveHeights(null, VIS.bars, VIS.minHeight, VIS.maxHeight), VIS.barWidth)
        row.style.height = VIS.maxHeight + 'px'
        paintBars(this.fills, 1)
        this._paintLive()
      } else {
        // barHeights wants the peaks file's 0..255 scale (it floors the loud-to-quiet range at 1); wf.data is 0..1
        const d = this.wf.data, scaled = d && d.overview ? { overview: d.overview.map(v => v * 255) } : null
        this.fills = buildBars(row, barHeights(scaled, VIS.bars, VIS.minHeight, VIS.maxHeight), VIS.barWidth)
        const m = this.media
        paintBars(this.fills, m && m.duration ? m.currentTime / m.duration : 0)
      }
    }

    // visualizer-live: the bars from the current spectrum
    _paintLive() {
      if (!this.liveBars || !this.fills.length) return
      const hs = liveHeights(this.wf.bands, VIS.bars, VIS.minHeight, VIS.maxHeight)
      this.fills.forEach((f, i) => { f.parentElement.style.height = hs[i] + 'px' })
    }

    // Keep the bars in step with a media element while it plays.
    _follow(m) {
      const sync = () => {
        const d = m.duration
        if (!d || !isFinite(d)) return
        if (!this.live) this.wf.followTime(m.currentTime, !m.paused)
        if (this.liveBars) this._paintLive()
        else if (this.fills.length) paintBars(this.fills, m.currentTime / d)
        this.card.setAttribute('aria-valuenow', String(Math.round(m.currentTime / d * 100)))
        this.card.setAttribute('aria-valuetext', `${fmt(m.currentTime)} of ${fmt(d)}`)
      }
      // keep painting while playing, and a moment after a pause so live bars settle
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
      const c = this.card, track = () => c.querySelector('.wf-bars')
      const seekTo = e => {
        const m = this.media
        if (!m || !m.duration) return
        const r = track().getBoundingClientRect()
        const p = clamp((e.clientX - r.left) / r.width, 0, 1)
        m.currentTime = p * m.duration
        if (this.fills.length && !this.liveBars) paintBars(this.fills, p)
        this.dispatchEvent(new CustomEvent('seek', { detail: { progress: p, time: m.currentTime } }))
      }
      let dragging = false, moved = false
      c.addEventListener('pointerdown', e => {
        if (!this.hasAttribute('controls')) return
        dragging = true; moved = false
        c.setPointerCapture(e.pointerId)
      })
      c.addEventListener('pointermove', e => { if (dragging) { moved = true; seekTo(e) } })
      c.addEventListener('pointerup', e => {
        if (!dragging) return
        dragging = false
        // a tap on the bars seeks there and plays; a drag only seeks
        seekTo(e)
        if (!moved && this.media && this.media.paused) this.play()
      })
      c.tabIndex = 0
      c.addEventListener('keydown', e => {
        const m = this.media
        if (!this.hasAttribute('controls') || !m) return
        if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); m.paused ? this.play() : this.pause() }
        if (e.key === 'ArrowRight') { m.currentTime = Math.min(m.duration, m.currentTime + 5) }
        if (e.key === 'ArrowLeft') { m.currentTime = Math.max(0, m.currentTime - 5) }
      })
    }

    play() { return this.media && this.media.play() }
    pause() { if (this.media) this.media.pause() }

    // Live from the microphone (visualizer-live).
    async startMic() {
      this.stopLive()
      this.live = await fromMic(this.wf)
      this._liveLoop()
      this.dispatchEvent(new CustomEvent('live', { detail: { source: 'mic' } }))
      return this.live
    }

    // Live from the playing media element, through the Web Audio graph (visualizer-live).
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
      this._liveLoop()
      this.dispatchEvent(new CustomEvent('live', { detail: { source: 'media' } }))
      return this.live
    }

    stopLive() { if (this.live) { this.live.stop(); this.live = null } }

    // with live input: repaint every frame, then let the bars settle to stubs
    _liveLoop() {
      root.cancelAnimationFrame(this._liveRaf)
      const tick = () => {
        if (!this.live) this.wf.followTime(0, false)
        this._paintLive()
        if (this.live || this.wf.settling) this._liveRaf = root.requestAnimationFrame(tick)
      }
      tick()
    }

    get signal() { return this.wf }
  }

  function fmt(s) {
    s = Math.max(0, Math.floor(s || 0))
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
  }

  if (!root.customElements.get('dg-waveform')) root.customElements.define('dg-waveform', DGWaveformElement)
  root.DGWaveform = { analyze, decode, attachAnalyser, fromMic, audioContext: audioCtx }
  root.DGWaveformElement = DGWaveformElement
})(typeof window !== 'undefined' ? window : globalThis)
