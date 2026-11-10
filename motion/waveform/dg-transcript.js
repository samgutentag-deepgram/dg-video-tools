// dg-transcript: captions from a Deepgram transcript, the spoken word highlighted as audio plays.
//
// Two ways in:
//   1. <dg-transcript src="talk.transcript.json" for="wave"></dg-transcript>   (websites)
//      `for` names a <dg-waveform> (it follows that element's audio) or an <audio>/<video>.
//   2. new DGTranscript(container, options).load(data).setTime(t)               (your own code, video)
//
// Data: what tools/transcript.py writes, { duration, text, words: [{ w, start, end }] }, or a raw
// Deepgram /v1/listen response (results.channels[0].alternatives[0].words), or a plain words array.
//
// Lines change whole: the line in view swaps for the next one; only the current word's color
// changes inside a line. No per-letter motion.
(function (root) {
  'use strict'

  const DEFAULTS = {
    mode: 'line',        // line: one caption line at a time; page: the whole transcript, current line in view
    maxChars: 42,        // longest caption line
    maxGap: 0.9,         // a pause longer than this, in seconds, starts a new line
    hold: 1.2,           // keep a finished line up this long into a pause, then clear (line mode)
    lead: 0.05,          // highlight a word this many seconds before Deepgram's start time
  }

  const clamp = (x, a, b) => Math.min(b, Math.max(a, x))

  // Accept any of the three data shapes; return [{ w, start, end }].
  function wordsOf(data) {
    if (!data) return []
    if (Array.isArray(data)) return data.map(norm)
    if (data.words) return data.words.map(norm)
    try { return data.results.channels[0].alternatives[0].words.map(norm) } catch (e) { return [] }
  }
  function norm(w) {
    return { w: w.w || w.punctuated_word || w.word || '', start: Number(w.start) || 0, end: Number(w.end) || 0 }
  }

  // Group words into caption lines. First into phrases, which end at a sentence (once the phrase
  // has some length) or a long pause; then a phrase too long for one line is split into lines of
  // even length, so it never leaves one word dangling on the last line.
  function toLines(words, { maxChars = 42, maxGap = 0.9 } = {}) {
    const phrases = []
    let cur = null
    words.forEach((w, i) => {
      const prev = words[i - 1]
      const gap = prev ? w.start - prev.end : 0
      const chars = cur ? cur.reduce((n, x) => n + x.w.length + 1, -1) : 0
      const sentence = prev && /[.!?]["')\]]?$/.test(prev.w) && chars >= maxChars * 0.35
      if (!cur || gap > maxGap || sentence) { cur = []; phrases.push(cur) }
      cur.push({ ...w, i })
    })
    const lines = []
    for (const ph of phrases) {
      const total = ph.reduce((n, x) => n + x.w.length + 1, -1)
      const target = total / Math.ceil(total / maxChars)
      let ln = []
      let len = -1
      ph.forEach((w, k) => {
        const next = len + 1 + w.w.length
        // close the line at the word boundary nearest the target length, never past maxChars
        if (ln.length && (next > maxChars || (next > target && next - target > target - len && ph.length - k > 1))) {
          lines.push(ln); ln = []; len = -1
        }
        ln.push(w)
        len += 1 + w.w.length
      })
      if (ln.length) lines.push(ln)
    }
    return lines.map(ws => ({ words: ws, text: ws.map(x => x.w).join(' '), start: ws[0].start, end: ws[ws.length - 1].end }))
  }

  // ---------------------------------------------------------------------------------------------
  class DGTranscript {
    constructor(container, options = {}) {
      this.el = container
      this.o = { ...DEFAULTS }
      this.words = []
      this.lines = []
      this.spans = []
      this.lineEls = []
      this.line = -1
      this.word = -1
      this.t = 0
      this.set(options)
    }

    set(opts = {}) {
      for (const k of Object.keys(opts)) {
        if (!(k in DEFAULTS) || opts[k] === undefined || opts[k] === null || opts[k] === '') continue
        this.o[k] = typeof DEFAULTS[k] === 'number' ? Number(opts[k]) : String(opts[k])
      }
      if (this.words.length) this.build()
      return this
    }

    load(data) {
      this.words = wordsOf(data)
      this.duration = (data && data.duration) || (this.words.length ? this.words[this.words.length - 1].end : 0)
      this.build()
      return this
    }

    // Lay every line out once; time only toggles classes, so nothing reflows while it plays.
    build() {
      const el = this.el
      el.textContent = ''
      this.lines = toLines(this.words, this.o)
      this.spans = []
      this.lineEls = this.lines.map((ln, li) => {
        const p = root.document.createElement('p')
        p.className = 'dgt-line'
        p.dataset.line = li
        ln.words.forEach((w, k) => {
          const s = root.document.createElement('span')
          s.className = 'dgt-w'
          s.textContent = w.w
          s.dataset.i = w.i
          p.appendChild(s)
          if (k < ln.words.length - 1) p.appendChild(root.document.createTextNode(' '))
          this.spans[w.i] = s
        })
        el.appendChild(p)
        return p
      })
      el.dataset.mode = this.o.mode
      this.line = -2
      this.word = -2
      this.setTime(this.t)
    }

    // Which line is on screen and which word is being spoken at time t.
    at(t) {
      t += this.o.lead
      const L = this.lines
      let line = -1
      for (let i = 0; i < L.length; i++) {
        if (L[i].start <= t) line = i
        else break
      }
      // in a pause, a finished line stays up for `hold`, then clears (line mode)
      if (line >= 0 && this.o.mode === 'line' && t > L[line].end + this.o.hold) line = -1
      let word = -1
      for (let i = 0; i < this.words.length; i++) {
        if (this.words[i].start <= t) word = i
        else break
      }
      // between words the last spoken one keeps the highlight until the next starts, unless the pause is long
      if (word >= 0 && t > this.words[word].end + this.o.maxGap) word = -1
      return { line, word }
    }

    setTime(t) {
      this.t = Math.max(0, Number(t) || 0)
      const { line, word } = this.at(this.t)
      if (line !== this.line) {
        this.lineEls.forEach((p, i) => {
          p.classList.toggle('on', i === line)
          p.classList.toggle('done', line >= 0 && i < line)
        })
        if (this.o.mode === 'page' && line >= 0 && this.el.scrollHeight > this.el.clientHeight) {
          const p = this.lineEls[line]
          this.el.scrollTo({ top: p.offsetTop - this.el.clientHeight / 2 + p.offsetHeight / 2, behavior: 'smooth' })
        }
        this.line = line
      }
      if (word !== this.word) {
        // runs only when the spoken word changes, a few times a second
        const t = this.t + this.o.lead
        for (let i = 0; i < this.spans.length; i++) {
          this.spans[i].classList.toggle('now', i === word)
          this.spans[i].classList.toggle('said', i !== word && this.words[i].start <= t)
        }
        this.word = word
      }
      return this
    }

    // Time of word i, for click-to-seek.
    timeOf(i) { return this.words[i] ? this.words[i].start : 0 }
  }

  DGTranscript.DEFAULTS = DEFAULTS
  DGTranscript.toLines = toLines
  DGTranscript.wordsOf = wordsOf

  // Shared look, used inside the element's shadow root and by the video template.
  // Colors come from custom properties so a page can restyle without touching this file.
  DGTranscript.CSS = `
    .dgt { font-family: var(--dg-font, 'Work Sans', system-ui, sans-serif); color: var(--dg-ink, #FCFAF8);
           font-size: var(--dg-size, 28px); font-weight: var(--dg-weight, 600); line-height: 1.25; }
    .dgt .dgt-line { margin: 0; }
    .dgt .dgt-w { color: var(--dg-todo, rgba(252,250,248,0.5)); transition: color 80ms linear; }
    .dgt .dgt-w.said { color: var(--dg-ink, #FCFAF8); }
    .dgt .dgt-w.now { color: var(--dg-active, #E042FF); }
    .dgt[data-mode="line"] { position: relative; text-align: center; }
    .dgt[data-mode="line"] .dgt-line { position: absolute; left: 0; right: 0; top: 50%; transform: translateY(-50%);
           opacity: 0; transition: opacity 140ms ease-out; }
    .dgt[data-mode="line"] .dgt-line.on { opacity: 1; }
    .dgt[data-mode="page"] { overflow-y: auto; scrollbar-width: none; }
    .dgt[data-mode="page"] .dgt-line { padding: 4px 0; opacity: 0.55; }
    .dgt[data-mode="page"] .dgt-line.on { opacity: 1; }
    .dgt[data-mode="page"] .dgt-line.done { opacity: 0.8; }
    .dgt[data-mode="page"] .dgt-w { cursor: pointer; }
  `

  // ---------------------------------------------------------------------------------------------
  // <dg-transcript>: the drop-in element for websites.
  //
  //   src        transcript JSON (tools/transcript.py output, or a raw Deepgram response)
  //   for        id of a <dg-waveform> or an <audio>/<video> to follow
  //   mode       line (captions) or page (whole transcript; click a word to seek there)
  //   max-chars, max-gap, hold, lead    see DEFAULTS
  //
  // Style with --dg-font, --dg-size, --dg-weight, --dg-ink, --dg-todo, --dg-active.
  // Events: ready (detail: the data), error.
  if (!root.customElements) { root.DGTranscript = DGTranscript; return }

  const ATTRS = ['mode', 'max-chars', 'max-gap', 'hold', 'lead']
  const toKey = a => a.replace(/-(\w)/g, (_, c) => c.toUpperCase())

  class DGTranscriptElement extends root.HTMLElement {
    static get observedAttributes() { return ['src', 'for', ...ATTRS] }

    constructor() {
      super()
      const sh = this.attachShadow({ mode: 'open' })
      sh.innerHTML = `<style>:host { display: block; min-height: 2.6em; } .dgt { height: 100%; min-height: inherit; }
        ${DGTranscript.CSS}</style><div class="dgt" part="text" aria-live="off"></div>`
      this.box = sh.querySelector('.dgt')
      this.tr = new DGTranscript(this.box)
      this.box.addEventListener('click', e => {
        const s = e.target.closest('.dgt-w')
        const m = this.media
        if (!s || !m || this.tr.o.mode !== 'page') return
        m.currentTime = this.tr.timeOf(Number(s.dataset.i))
        this.tr.setTime(m.currentTime)
      })
    }

    connectedCallback() { this._opts(); this._load(); this._hook() }
    disconnectedCallback() { this._unhook() }

    attributeChangedCallback(name, oldV, newV) {
      if (oldV === newV || !this.isConnected) return
      if (name === 'src') this._load()
      else if (name === 'for') this._hook()
      else this._opts()
    }

    _opts() {
      const o = {}
      for (const a of ATTRS) if (this.hasAttribute(a)) o[toKey(a)] = this.getAttribute(a)
      this.tr.set(o)
    }

    async _load() {
      const src = this.getAttribute('src')
      if (!src) return
      try {
        const res = await fetch(src)
        if (!res.ok) throw new Error(`could not load transcript: ${src} (${res.status})`)
        const data = await res.json()
        this.tr.load(data)
        if (this.media) this.tr.setTime(this.media.currentTime)
        this.dispatchEvent(new CustomEvent('ready', { detail: data }))
      } catch (err) {
        console.error('[dg-transcript]', err)
        this.dispatchEvent(new CustomEvent('error', { detail: err }))
      }
    }

    // Follow a media element directly, or the one a <dg-waveform> creates once it loads.
    _hook() {
      this._unhook()
      const id = this.getAttribute('for')
      const target = id && root.document.getElementById(id)
      if (!target) return
      if (target.localName === 'dg-waveform') {
        this._wave = target
        this._onWaveReady = () => this.follow(target.media)
        target.addEventListener('ready', this._onWaveReady)
        if (target.media) this.follow(target.media)
      } else {
        this.follow(target)
      }
    }

    _unhook() {
      if (this._wave && this._onWaveReady) this._wave.removeEventListener('ready', this._onWaveReady)
      this._wave = null
      if (this._stop) this._stop()
    }

    // Public: follow any media element.
    follow(m) {
      if (!m || m === this.media) return
      if (this._stop) this._stop()
      this.media = m
      let raf = 0
      const sync = () => this.tr.setTime(m.currentTime)
      const loop = () => { sync(); if (!m.paused) raf = root.requestAnimationFrame(loop) }
      const onPlay = () => { root.cancelAnimationFrame(raf); loop() }
      const evs = { play: onPlay, pause: sync, seeked: sync, timeupdate: sync, loadedmetadata: sync }
      for (const [k, f] of Object.entries(evs)) m.addEventListener(k, f)
      this._stop = () => { root.cancelAnimationFrame(raf); for (const [k, f] of Object.entries(evs)) m.removeEventListener(k, f); this.media = null }
      sync()
      if (!m.paused) loop()
    }

    get transcript() { return this.tr }
  }

  if (!root.customElements.get('dg-transcript')) root.customElements.define('dg-transcript', DGTranscriptElement)
  root.DGTranscript = DGTranscript
  root.DGTranscriptElement = DGTranscriptElement
})(typeof window !== 'undefined' ? window : globalThis)
