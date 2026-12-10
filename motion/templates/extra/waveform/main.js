// Waveform template, Mac's "Sound Visualizer" (design review 2026-12-04): a glass card of 20 bars
// for the whole clip, played bars white 80%, the rest white 5% glass. Data is tools/waveform.py
// peaks; the timeline clock drives the fill so every frame is the same on every render.

// One height per bar from the peaks overview: the average loudness of its slice of the clip, as a
// share of the loudest bar, to the power 1.6 so loud and quiet read apart as in the design.
// Averages, not peaks: speech peaks are all near full scale, so bars cut from peaks come out one height.
function barHeights(data, n, lo, hi) {
  const src = (data && (data.overview || data.levels)) || []
  if (!src.length) return Array.from({ length: n }, (_, i) => lo + (hi - lo) * (0.3 + 0.3 * Math.abs(Math.sin(i * 1.7))))
  const raw = Array.from({ length: n }, (_, i) => {
    const a = Math.floor(i * src.length / n), b = Math.max(a + 1, Math.floor((i + 1) * src.length / n))
    const slice = src.slice(a, b).map(Number)
    return slice.reduce((t, x) => t + x, 0) / slice.length
  })
  const top = Math.max(1, ...raw)
  return raw.map(x => Math.round(lo + (hi - lo) * Math.pow(x / top, 1.6)))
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

// fill bars left to right with the play point; the bar under it fills partway, so it never jumps
function paintBars(fills, p) {
  const x = Math.min(1, Math.max(0, p)) * fills.length
  fills.forEach((f, i) => { f.style.width = (Math.min(1, Math.max(0, x - i)) * 100).toFixed(2) + '%' })
}

K.ready(async () => {
  const v = K.vars()
  const card = document.querySelector('.wf-card')
  const row = card.querySelector('.wf-bars')

  let data = null
  try {
    const res = await fetch(v.data)
    if (!res.ok) throw new Error(res.status)
    data = await res.json()
  } catch (e) {
    console.error('waveform: could not load data', v.data, e)
  }

  const n = Math.max(4, Math.round(Number(v.bars) || 20))
  const fills = buildBars(row, barHeights(data, n, Number(v.min_height), Number(v.max_height)), Number(v.bar_width))
  // x -1 centers the card; y -1 sets its bottom edge at 930, low and in front of the speaker
  const sc = Number(v.scale) || 1
  const cx = Number(v.x) >= 0 ? Number(v.x) : Math.round(K.W / 2 - card.offsetWidth * sc / 2)
  const cy = Number(v.y) >= 0 ? Number(v.y) : Math.round(930 - card.offsetHeight * sc)
  Object.assign(card.style, { left: cx + 'px', top: cy + 'px' })
  gsap.set(card, { scale: sc, transformOrigin: '0 0' })

  const lead = Math.max(0, Number(v.lead_seconds) || 0)
  const clip = (data && data.duration) || 5
  const seconds = Number(v.seconds) > 0 ? Number(v.seconds) : clip + lead
  const a = document.getElementById('music')
  if (v.audio) { a.setAttribute('src', v.audio); a.setAttribute('data-start', String(lead)) }
  else a.remove()

  const tl = gsap.timeline({ paused: true })
  // a setter, not a callback: it runs on every seek, whatever the renderer suppresses
  const clock = { _t: 0 }
  Object.defineProperty(clock, 't', { get() { return this._t }, set(t) { this._t = t; paintBars(fills, (t - lead) / clip) } })
  tl.fromTo(clock, { t: 0 }, { t: seconds, duration: seconds, ease: 'none' }, 0)

  if (Number(v.entrance) === 1) {
    tl.fromTo(card, { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.5, ease: K.EASE.out }, 0)
    tl.to(card, { opacity: 0, y: 8, duration: 0.35, ease: K.EASE.in }, Math.max(0.6, seconds - 0.35))
  }
  paintBars(fills, -1)
  K.done(tl, seconds)
})
