// showcase: a full-screen insert for a screenshot, an inset video or a longer quote, as Mac drew it
// (design review 2026-12-04, frame 28): a color gradient into off-white, the picture in a plain
// rounded frame, the label above it and the caption below it in mono caps. Copy never sits on the
// picture. `background: blur` keeps the older look, the talking head blurred behind the frame.

const IMAGE = /\.(png|jpe?g|webp|gif|svg)$/i
const VIDEO = /\.(mp4|mov|webm|m4v)$/i
// Figma: the color holds to 55 percent of the height, then fades to off-white at the bottom
const SOLID = 0.55
const ALIASES = { purple: 'led', blue: 'glass' }

// the design frame: 1522x856 centered in 16:9, label top 53 and caption top 1002 (Figma)
const LAYOUT = K.vertical
  ? { maxW: 950, maxH: 1150, cx: 540 }
  : { maxW: 1522, maxH: 856, cx: 960, cy: 540, labelY: 44, captionY: 1002 }

// break an element's text into laid-out lines (one .ln each) so each line can sweep in
function lines(el) {
  const paras = String(el.textContent).split('\n')
  el.textContent = ''
  const spans = []
  paras.forEach((p, n) => {
    if (n) el.appendChild(document.createElement('br'))
    p.split(/\s+/).filter(Boolean).forEach((w, i) => {
      if (i) el.appendChild(document.createTextNode(' '))
      const s = document.createElement('span')
      s.textContent = w
      el.appendChild(s)
      spans.push(s)
    })
  })
  const rows = []
  spans.forEach(s => {
    const r = rows[rows.length - 1]
    if (r && Math.abs(r.top - s.offsetTop) < 4) r.words.push(s.textContent)
    else rows.push({ top: s.offsetTop, words: [s.textContent] })
  })
  el.textContent = ''
  return rows.map(r => {
    const ln = document.createElement('div')
    ln.className = 'ln'
    ln.textContent = r.words.join(' ')
    el.appendChild(ln)
    return ln
  })
}

function ratio(a) {
  const m = String(a || '16:9').match(/^(\d+(?:\.\d+)?)\s*[:x/]\s*(\d+(?:\.\d+)?)$/)
  return m ? Number(m[1]) / Number(m[2]) : 16 / 9
}

function curly(q) {
  const t = String(q || '').trim().replace(/^["“]+|["”]+$/g, '')
  return t ? `“${t}”` : ''
}

function build(v) {
  const T = Number(v.seconds)
  const media = String(v.media || '').trim()
  let mode = String(v.mode || 'auto').toLowerCase()
  if (mode === 'auto') mode = !media ? 'placeholder' : VIDEO.test(media) ? 'video' : 'image'
  const gradient = String(v.background || 'gradient').toLowerCase() !== 'blur'
  const backdrop = gradient ? '' : String(v.backdrop || '').trim()
  const tl = gsap.timeline({ paused: true })

  K.root.insertAdjacentHTML('afterbegin', `<div id="bg"></div><div id="bd"></div><div id="smoke"></div>
    <div id="label" class="mono-caps"></div><div id="frame"></div><div id="cap" class="mono-caps"></div>`)
  const bg = K.$('#bg'), bd = K.$('#bd'), smoke = K.$('#smoke')

  // the background: the gradient, or the blurred talking head (or a smoked layer over footage)
  let bdEl = null
  if (gradient) {
    const top = K.color(ALIASES[String(v.color).trim().toLowerCase()] || v.color, K.PALETTE.led)
    // a plain string, not a custom property: runtime custom properties do not reach rendered frames
    bg.style.background = `linear-gradient(180deg, ${top} 0%, ${top} ${SOLID * 100}%, ${K.PALETTE.off_white} 100%)`
    bd.remove(); smoke.remove()
  } else {
    bg.remove()
    if (backdrop) {
      bdEl = document.createElement(VIDEO.test(backdrop) ? 'video' : 'img')
      bdEl.setAttribute('src', backdrop)
      if (bdEl.tagName === 'VIDEO') {
        bdEl.setAttribute('muted', '')
        bdEl.muted = true
        bdEl.setAttribute('playsinline', '')
        bdEl.setAttribute('data-start', '0')
        bdEl.setAttribute('data-duration', String(T))
        bdEl.setAttribute('data-playback-start', String(Number(v.backdrop_start) || 0))
      }
      bd.appendChild(bdEl)
    } else bd.remove()
    smoke.style.background = `rgba(29,29,29,${Number(v.dim)})`
  }

  // the frame: the media (or the quote), sized inside the design frame
  const frame = K.$('#frame')
  const r = ratio(v.aspect)
  let mw = LAYOUT.maxW, mh = Math.round(LAYOUT.maxW / r)
  if (mh > LAYOUT.maxH) { mh = LAYOUT.maxH; mw = Math.round(LAYOUT.maxH * r) }
  const cy = K.vertical ? Number(v.center_y) : LAYOUT.cy
  let quoteRows = []
  if (mode === 'quote') {
    frame.className = 'quote display'
    const qw = LAYOUT.maxW, qh = K.vertical ? 1000 : 600
    Object.assign(frame.style, { width: qw + 'px', left: Math.round(LAYOUT.cx - qw / 2) + 'px' })
    frame.textContent = curly(v.quote)
    K.fit(frame, qw, qh, 48)
    quoteRows = lines(frame)
    // the quote sits in the solid color, clear of the light end of the gradient
    const qcy = K.vertical ? cy - 60 : 410
    frame.style.top = Math.round(qcy - frame.offsetHeight / 2) + 'px'
  } else {
    frame.className = 'media'
    Object.assign(frame.style, { width: mw + 'px', height: mh + 'px', left: Math.round(LAYOUT.cx - mw / 2) + 'px',
      top: Math.round(cy - mh / 2) + 'px' })
    if (mode === 'image') {
      const img = document.createElement('img')
      img.setAttribute('src', media)
      img.style.objectFit = v.fit === 'cover' ? 'cover' : 'contain'
      frame.appendChild(img)
    } else if (mode === 'video') {
      const vid = document.createElement('video')
      vid.setAttribute('src', media)
      vid.setAttribute('playsinline', '')
      if (Number(v.media_audio) !== 1) { vid.setAttribute('muted', ''); vid.muted = true }
      vid.setAttribute('data-start', '0.5')
      vid.setAttribute('data-duration', String(Math.max(0.5, T - 1.1)))
      vid.setAttribute('data-playback-start', String(Number(v.media_start) || 0))
      vid.style.objectFit = v.fit === 'cover' ? 'cover' : 'contain'
      frame.appendChild(vid)
      // a player-style progress bar along the bottom of the clip: how far into it the viewer is
      if (Number(v.progress) !== 0) frame.insertAdjacentHTML('beforeend', '<div id="bar"><div id="barfill"></div></div>')
    } else {
      frame.insertAdjacentHTML('beforeend', '<div class="ph">Media</div>')
    }
  }

  // label above the frame, caption (or the attribution) below it, both outside the picture
  const label = K.$('#label'), cap = K.$('#cap')
  const under = mode === 'quote' ? v.attribution : v.caption
  if (v.label) K.text(label, v.label); else label.remove()
  if (under) K.text(cap, under); else cap.remove()
  const textW = K.vertical ? 950 : LAYOUT.maxW
  for (const el of [label, cap]) {
    if (!el.isConnected) continue
    el.style.width = textW + 'px'
    el.style.left = Math.round(LAYOUT.cx - textW / 2) + 'px'
    K.fit(el, textW, 0, 14)
  }
  const fTop = frame.offsetTop, fBottom = frame.offsetTop + frame.offsetHeight
  if (label.isConnected) label.style.top = (K.vertical ? fTop - 70 : LAYOUT.labelY) + 'px'
  if (cap.isConnected) cap.style.top = (K.vertical ? fBottom + 34 : LAYOUT.captionY) + 'px'
  // type on the gradient takes off-white over the color and off-black once it is mostly off-white
  const ink = el => {
    if (!gradient) return K.PALETTE.off_white
    const mid = (el.offsetTop + el.offsetHeight / 2) / K.H
    return (mid - SOLID) / (1 - SOLID) > 0.5 ? K.PALETTE.off_black : K.PALETTE.off_white
  }
  for (const el of [label, cap]) if (el.isConnected) el.style.color = ink(el)

  // motion, kept quiet: the background fades up, the frame settles in, the copy sweeps left to
  // right; at the end it all fades so the cut back to the face is clean
  const inT = 0.6, outT = 0.6
  const back = [bg, smoke].filter(el => el.isConnected)
  if (back.length) {
    tl.fromTo(back, { opacity: 0 }, { opacity: 1, duration: inT, ease: K.EASE.soft }, 0)
    tl.to(back, { opacity: 0, duration: outT, ease: K.EASE.inOut }, T - outT)
  }
  if (bdEl) {
    tl.fromTo(bdEl, { filter: 'blur(0px) brightness(1) saturate(1)' }, { filter: `blur(${Number(v.blur)}px) brightness(0.62) saturate(1.1)`, duration: inT, ease: K.EASE.soft }, 0)
    tl.to(bdEl, { filter: 'blur(0px) brightness(1) saturate(1)', duration: outT, ease: K.EASE.inOut }, T - outT)
  }
  if (mode === 'quote') {
    K.sweep(tl, quoteRows, 0.35, { stagger: 0.16 })
  } else {
    tl.fromTo(frame, { opacity: 0, y: 30, scale: 0.985 }, { opacity: 1, y: 0, scale: 1, duration: 0.9, ease: K.EASE.out }, 0.2)
  }
  if (K.$('#barfill')) {
    const vid = frame.querySelector('video')
    const start = Number(vid.getAttribute('data-start')), len = Number(vid.getAttribute('data-duration'))
    tl.fromTo('#barfill', { scaleX: 0 }, { scaleX: 1, duration: len, ease: 'none' }, start)
  }
  const copy = [label, cap].filter(el => el.isConnected)
  if (copy.length) K.sweep(tl, copy, mode === 'quote' ? 0.35 + quoteRows.length * 0.16 : 0.5, { stagger: 0.15 })
  tl.to([frame, ...copy], { opacity: 0, duration: 0.45, ease: K.EASE.in }, T - outT)
  return tl
}
