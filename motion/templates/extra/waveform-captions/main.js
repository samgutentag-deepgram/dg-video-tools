// Waveform plus Deepgram captions, both driven by the timeline clock so every frame is the
// same on every render. Data: tools/waveform.py peaks and tools/transcript.py.
K.ready(async () => {
  const v = K.vars()
  const panel = document.querySelector('.wf-panel')
  const canvas = document.querySelector('.wf-canvas')
  const cap = document.querySelector('.cap-panel')
  const box = cap.querySelector('.dgt')

  const W = Number(v.width), H = Number(v.height), size = Number(v.size)
  Object.assign(panel.style, { width: W + 'px', height: H + 'px', left: (v.cx - W / 2) + 'px', top: (v.cy - H / 2) + 'px' })
  const capH = Math.round(size * 1.25 + 44)
  Object.assign(cap.style, { width: W + 'px', height: capH + 'px', left: (v.cx - W / 2) + 'px', top: (v.caption_y - capH / 2) + 'px' })
  box.style.setProperty('--dg-size', size + 'px')
  box.style.setProperty('--dg-active', K.color(v.active))
  if (v.panel === 'none') { panel.classList.add('none'); cap.classList.add('none') }
  if (v.material === 'paper') panel.classList.add('paper')
  // the shared caption look, from dg-transcript.js
  const css = document.createElement('style')
  css.textContent = DGTranscript.CSS
  document.head.appendChild(css)
  box.classList.add('dgt')

  const load = async url => {
    try {
      const res = await fetch(url)
      if (!res.ok) throw new Error(res.status)
      return await res.json()
    } catch (e) {
      console.error('waveform-captions: could not load', url, e)
      return null
    }
  }
  const [data, words] = await Promise.all([load(v.data), v.words ? load(v.words) : null])

  const wf = new DGWaveform(canvas, {
    mode: v.style, material: v.material, unplayed: v.unplayed, bars: v.bars, gap: v.gap,
    radius: v.radius, pulse: v.pulse, minHeight: v.min_height, shadow: Number(v.shadow) !== 0,
    playhead: Number(v.playhead) === 1,
  })
  wf.fit(1)
  if (data) wf.load(data)
  await wf.ready()

  const tr = new DGTranscript(box, { maxChars: v.max_chars, mode: 'line' })
  if (words) tr.load(words)
  else cap.remove()

  const seconds = Number(v.seconds) > 0 ? Number(v.seconds)
    : (data && data.duration) || (words && words.duration) || 5
  const a = document.getElementById('music')
  if (v.audio) a.setAttribute('src', v.audio)
  else a.remove()

  const tl = gsap.timeline({ paused: true })
  // a setter, not a callback: it runs on every seek, whatever the renderer suppresses
  const clock = { _t: 0 }
  Object.defineProperty(clock, 't', { get() { return this._t }, set(t) { this._t = t; wf.setTime(t); tr.setTime(t) } })
  tl.fromTo(clock, { t: 0 }, { t: seconds, duration: seconds, ease: 'none' }, 0)

  if (Number(v.entrance) === 1) {
    tl.fromTo([panel, cap], { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 0.5, ease: K.EASE.out, stagger: 0.08 }, 0)
    tl.to([panel, cap], { opacity: 0, y: 12, duration: 0.35, ease: K.EASE.in }, Math.max(0.6, seconds - 0.35))
  }
  wf.setTime(0)
  tr.setTime(0)
  K.done(tl, seconds)
})
