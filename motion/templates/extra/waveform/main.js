// Waveform template: the shared dg-waveform drawing, driven by the timeline clock so every frame
// is the same on every render. Data comes from tools/waveform.py (peaks JSON).
K.ready(async () => {
  const v = K.vars()
  const panel = document.querySelector('.wf-panel')
  const canvas = document.querySelector('.wf-canvas')

  const W = Number(v.width), H = Number(v.height)
  Object.assign(panel.style, { width: W + 'px', height: H + 'px', left: (v.cx - W / 2) + 'px', top: (v.cy - H / 2) + 'px' })
  if (v.panel === 'none' || (v.brick && v.brick !== 'none')) panel.classList.add('none')
  if (v.material === 'paper') panel.classList.add('paper')

  let data = null
  try {
    const res = await fetch(v.data)
    if (!res.ok) throw new Error(res.status)
    data = await res.json()
  } catch (e) {
    console.error('waveform: could not load data', v.data, e)
  }

  const wf = new DGWaveform(canvas, {
    mode: v.style, material: v.material, unplayed: v.unplayed, bars: v.bars, gap: v.gap,
    radius: v.radius, align: v.align, scale: v.scale, gain: v.gain, playhead: Number(v.playhead) === 1,
    tint: v.tint, pulse: v.pulse, pulseWidth: v.pulse_width, brick: v.brick, depth: v.depth,
    minHeight: v.min_height, shadow: Number(v.shadow) !== 0,
  })
  wf.fit(1)
  if (data) wf.load(data)
  await wf.ready()

  const seconds = Number(v.seconds) > 0 ? Number(v.seconds) : (data ? data.duration : 5)
  const a = document.getElementById('music')
  if (v.audio) a.setAttribute('src', v.audio)
  else a.remove()

  const tl = gsap.timeline({ paused: true })
  // a setter, not a callback: it runs on every seek, whatever the renderer suppresses
  const clock = { _t: 0 }
  Object.defineProperty(clock, 't', { get() { return this._t }, set(t) { this._t = t; wf.setTime(t) } })
  tl.fromTo(clock, { t: 0 }, { t: seconds, duration: seconds, ease: 'none' }, 0)

  if (Number(v.entrance) === 1) {
    tl.fromTo(panel, { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 0.5, ease: K.EASE.out }, 0)
    tl.to(panel, { opacity: 0, y: 12, duration: 0.35, ease: K.EASE.in }, Math.max(0.6, seconds - 0.35))
  }
  wf.setTime(0)
  K.done(tl, seconds)
})
