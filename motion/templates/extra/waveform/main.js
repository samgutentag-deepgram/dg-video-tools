// Waveform card, Mac's Sound Visualizer (design review 2026-12-04): a glass card of bars for the
// whole clip, played bars white 80%, the rest white 5% glass. captions = 1 adds a caption line under
// the bars from a Deepgram transcript, the spoken word in pink, then white once said (the old
// waveform-captions template, folded in 2026-12-09). Everything runs off the timeline clock so
// every frame is the same on every render. Data: tools/waveform.py peaks and tools/transcript.py.
// live = 1, the default since Mac's brand review (2026-12-17, "use soundwave that moves"): the bars
// move with the voice from the spectrum, as dg-waveform's live mode does. live = 0 keeps the filling shape.

// One height per bar from the peaks overview: the average loudness of its slice of the clip, placed
// between the quietest and loudest slice, then eased (power 1.5 into an S-curve) so quiet slices
// drop to stubs and loud ones reach full height, as in Mac's design.
// Averages, not peaks: speech peaks are all near full scale, so bars cut from peaks come out one height.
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

// the spectrum frame at clip time t from tools/waveform.py peaks data, 0..1
function bandsAt(data, t) {
  if (!data || !data.bands || !data.bands.length || !data.rate) return null
  const f = Math.min(data.bands.length - 1, Math.max(0, Math.floor(t * data.rate)))
  const s = data.scale || 1
  return data.bands[f].map(x => x / s)
}

K.ready(async () => {
  const v = K.vars()
  const card = document.querySelector('.wf-card')
  const row = card.querySelector('.wf-bars')
  const showCaps = Number(v.captions) === 1 && Boolean(v.words)
  if (showCaps) {
    card.classList.add('cap')
    card.insertAdjacentHTML('beforeend', '<div class="wf-cap"><div class="dgt"></div></div>')
  }
  const cap = card.querySelector('.wf-cap')
  const box = cap && cap.querySelector('.dgt')

  // the shared caption layout (one absolutely placed line at a time), from dg-transcript.js;
  // style.css overrides its colors and type
  if (showCaps) {
    const css = document.createElement('style')
    css.textContent = DGTranscript.CSS
    document.head.insertBefore(css, document.head.firstChild)
  }

  const load = async url => {
    try {
      const res = await fetch(url)
      if (!res.ok) throw new Error(res.status)
      return await res.json()
    } catch (e) {
      console.error('waveform: could not load', url, e)
      return null
    }
  }
  const [data, words] = await Promise.all([load(v.data), showCaps ? load(v.words) : null])

  const n = Math.max(4, Math.round(Number(v.bars) || 20))
  const lo = Number(v.min_height), hi = Number(v.max_height)
  const live = Number(v.live) === 1 && !!bandsAt(data, 0)
  const fills = buildBars(row, live ? liveHeights(bandsAt(data, 0), n, lo, lo) : barHeights(data, n, lo, hi), Number(v.bar_width))
  const bars = fills.map(f => f.parentElement)
  // live: the row keeps its full height so the card doesn't change size as the bars move
  if (live) row.style.height = hi + 'px'
  const paint = t => {
    if (tr) tr.setTime(Math.max(0, t - lead))
    if (!live) return paintBars(fills, (t - lead) / clip)
    paintBars(fills, 1)
    const hs = liveHeights(bandsAt(data, Math.max(0, t - lead)), n, lo, hi)
    bars.forEach((b, i) => { b.style.height = hs[i] + 'px' })
  }

  let tr = null
  if (showCaps && words) {
    tr = new DGTranscript(box, { maxChars: v.max_chars, mode: 'line' })
    tr.load(words)
    // one size for every line: the design size, or smaller so the longest line fits the card
    const inner = row.offsetWidth || n * Number(v.bar_width)
    const ctx = document.createElement('canvas').getContext('2d')
    let size = Number(v.size)
    ctx.font = `500 ${size}px "Work Sans"`
    const widest = Math.max(1, ...tr.lines.map(l => ctx.measureText(l.text).width))
    if (widest > inner) size = Math.max(32, Math.floor(size * inner / widest))
    box.style.fontSize = size + 'px'
    cap.style.height = Math.round(Number(v.size) * 1.2) + 'px'
  } else if (cap) {
    card.classList.remove('cap')
    cap.remove()
  }

  // x -1 centers the card; y -1 sets its bottom edge at 930, low and in front of the speaker
  const sc = Number(v.scale) || 1
  const cx = Number(v.x) >= 0 ? Number(v.x) : Math.round(K.W / 2 - card.offsetWidth * sc / 2)
  const cy = Number(v.y) >= 0 ? Number(v.y) : Math.round(930 - card.offsetHeight * sc)
  Object.assign(card.style, { left: cx + 'px', top: cy + 'px' })
  gsap.set(card, { scale: sc, transformOrigin: '0 0' })

  const lead = Math.max(0, Number(v.lead_seconds) || 0)
  const clip = (data && data.duration) || (words && words.duration) || 5
  const seconds = Number(v.seconds) > 0 ? Number(v.seconds) : clip + lead
  const a = document.getElementById('music')
  if (v.audio) { a.setAttribute('src', v.audio); a.setAttribute('data-start', String(lead)) }
  else a.remove()

  const tl = gsap.timeline({ paused: true })
  // a setter, not a callback: it runs on every seek, whatever the renderer suppresses
  const clock = { _t: 0 }
  Object.defineProperty(clock, 't', { get() { return this._t }, set(t) { this._t = t; paint(t) } })
  tl.fromTo(clock, { t: 0 }, { t: seconds, duration: seconds, ease: 'none' }, 0)

  if (Number(v.entrance) === 1) {
    tl.fromTo(card, { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.5, ease: K.EASE.out }, 0)
    tl.to(card, { opacity: 0, y: 8, duration: 0.35, ease: K.EASE.in }, Math.max(0.6, seconds - 0.35))
  }
  paint(0)
  K.done(tl, seconds)
})
