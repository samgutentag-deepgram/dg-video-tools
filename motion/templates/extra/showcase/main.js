// showcase: a full-screen insert for a screenshot, an inset video or a longer quote. The talking
// head behind it blurs out: pass `backdrop` (the face clip and its in-point) and the template blurs
// it itself, or leave it empty for an alpha render whose smoked layer sits over the face track
// (blur that clip in Resolve for the same span). A Voice Texture can stand in as the background.

const IMAGE = /\.(png|jpe?g|webp|gif|svg)$/i
const VIDEO = /\.(mp4|mov|webm|m4v)$/i

// break an element's text into laid-out lines (one .ln > span each) so whole lines rise in
function lines(el) {
  // a line break in the text (\n) starts a new row; the rest wraps as before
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
    const s = document.createElement('span')
    s.textContent = r.words.join(' ')
    ln.appendChild(s)
    el.appendChild(ln)
    return s
  })
}

function ratio(a) {
  const m = String(a || '16:9').match(/^(\d+(?:\.\d+)?)\s*[:x/]\s*(\d+(?:\.\d+)?)$/)
  return m ? Number(m[1]) / Number(m[2]) : 16 / 9
}

function build(v) {
  const T = Number(v.seconds)
  const media = String(v.media || '').trim()
  let mode = String(v.mode || 'auto').toLowerCase()
  if (mode === 'auto') mode = !media ? 'placeholder' : VIDEO.test(media) ? 'video' : 'image'
  const backdrop = String(v.backdrop || '').trim()
  const blur = Number(v.blur)

  // the background: the blurred talking head, a Voice Texture, or a smoked layer over footage
  K.root.insertAdjacentHTML('afterbegin', `<div id="bd"></div><div class="felt"></div><div id="smoke"></div><div id="frame"></div><div class="grain"></div>`)
  const bd = K.$('#bd')
  let bdEl = null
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
  const tl = gsap.timeline({ paused: true })
  if (backdrop || !v.texture) K.$('.felt').remove(); else K.felt(tl, v, T)
  if (v.texture && !backdrop) K.grain(tl, v, T); else K.$('.grain').remove()
  const smoke = K.$('#smoke')
  smoke.style.background = `rgba(29,29,29,${Number(v.dim)})`
  if (v.texture && !backdrop) smoke.remove()

  // the frame: kicker, then the media (or the quote), then a caption
  const frame = K.$('#frame')
  const maxW = K.vertical ? 950 : Number(v.media_width)
  const maxH = K.vertical ? 1150 : 740
  const r = ratio(v.aspect)
  let mw = maxW, mh = Math.round(maxW / r)
  if (mh > maxH) { mh = maxH; mw = Math.round(maxH * r) }
  const kicker = v.label ? `<div id="top" class="kick"><div class="dot" data-bg="accent"></div><span id="lbl"></span></div>` : ''
  if (mode === 'quote') {
    frame.classList.add('quote')
    frame.innerHTML = `${kicker}<div id="mark" class="display" data-c="accent">“</div><div id="quote" class="display"></div>
      <div id="who"><span id="rule" data-bg="accent"></span><span id="attr"></span></div>`
    frame.style.width = (K.vertical ? 960 : Math.min(1240, Number(v.media_width))) + 'px'
    K.text('#quote', v.quote)
    K.text('#attr', v.attribution)
    if (!v.attribution) K.$('#who').remove()
    const inner = frame.clientWidth - (K.vertical ? 180 : 180)
    K.fit('#quote', inner, K.vertical ? 1000 : 560, 40)
  } else {
    frame.innerHTML = `${kicker}<div id="media"></div>${v.caption ? '<div id="cap"></div>' : ''}`
    const box = K.$('#media')
    Object.assign(box.style, { width: mw + 'px', height: mh + 'px' })
    if (mode === 'image') {
      const img = document.createElement('img')
      img.setAttribute('src', media)
      box.appendChild(img)
    } else if (mode === 'video') {
      const vid = document.createElement('video')
      vid.setAttribute('src', media)
      vid.setAttribute('playsinline', '')
      if (Number(v.media_audio) !== 1) { vid.setAttribute('muted', ''); vid.muted = true }
      vid.setAttribute('data-start', '0.5')
      vid.setAttribute('data-duration', String(Math.max(0.5, T - 1.1)))
      vid.setAttribute('data-playback-start', String(Number(v.media_start) || 0))
      vid.style.objectFit = v.fit === 'cover' ? 'cover' : 'contain'
      box.appendChild(vid)
    } else {
      box.insertAdjacentHTML('beforeend', '<div class="ph">Media</div>')
    }
    if (v.caption) { K.text('#cap', v.caption); K.fit('#cap', mw - 12, 0, 18) }
  }
  if (v.label) { K.text('#lbl', v.label); K.fit('#lbl', (frame.clientWidth || mw) - 80, 0, 16) }
  K.theme(v)
  // center the frame (9:16: inside the shorts safe column, centered on center_y)
  const fw = frame.offsetWidth, fh = frame.offsetHeight
  frame.style.left = Math.round((K.vertical ? 540 : 960) - fw / 2) + 'px'
  frame.style.top = Math.round((K.vertical ? Number(v.center_y) : 540) - fh / 2) + 'px'

  // motion: the background blurs and darkens, the frame lifts in, contents follow in whole lines;
  // at the end it all reverses so the cut back to the face is clean
  const inT = 0.7, outT = 0.7
  if (bdEl) {
    tl.fromTo(bdEl, { filter: 'blur(0px) brightness(1) saturate(1)' }, { filter: `blur(${blur}px) brightness(0.62) saturate(1.1)`, duration: inT, ease: K.EASE.soft }, 0)
    tl.to(bdEl, { filter: 'blur(0px) brightness(1) saturate(1)', duration: outT, ease: K.EASE.inOut }, T - outT)
  }
  if (K.$('#smoke')) {
    tl.fromTo('#smoke', { opacity: 0 }, { opacity: 1, duration: inT, ease: K.EASE.soft }, 0)
    tl.to('#smoke', { opacity: 0, duration: outT, ease: K.EASE.inOut }, T - outT)
  }
  if (K.$('.felt')) {
    tl.fromTo('.felt', { opacity: 0 }, { opacity: 1, duration: inT, ease: K.EASE.soft }, 0)
    tl.to('.felt', { opacity: 0, duration: outT, ease: K.EASE.inOut }, T - outT)
  }
  K.cornerProp(frame, v, tl, { at: 0.35 })
  tl.fromTo(frame, { opacity: 0, y: 70, scale: 0.97 }, { opacity: 1, y: 0, scale: 1, duration: 0.9, ease: K.EASE.out }, 0.2)
  if (K.$('#top')) tl.fromTo('#top', { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.6, ease: K.EASE.out }, 0.45)
  if (mode === 'quote') {
    const rows = lines(K.$('#quote'))
    tl.fromTo('#mark', { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.7, ease: K.EASE.out }, 0.45)
    tl.fromTo(rows, { yPercent: 110 }, { yPercent: 0, duration: 0.8, ease: K.EASE.out, stagger: 0.14 }, 0.55)
    const after = 0.55 + rows.length * 0.14 + 0.35
    if (v.attribution) {
      tl.fromTo('#rule', { scaleX: 0 }, { scaleX: 1, duration: 0.7, ease: K.EASE.out }, after)
      tl.fromTo('#attr', { opacity: 0, x: -10 }, { opacity: 1, x: 0, duration: 0.6, ease: K.EASE.out }, after + 0.1)
    }
  } else {
    tl.fromTo('#media', { opacity: 0, scale: 0.985 }, { opacity: 1, scale: 1, duration: 0.8, ease: K.EASE.out }, 0.4)
    if (K.$('#cap')) tl.fromTo('#cap', { opacity: 0, y: 10 }, { opacity: 1, y: 0, duration: 0.6, ease: K.EASE.out }, 0.75)
  }
  tl.to(frame, { opacity: 0, y: -24, duration: 0.5, ease: K.EASE.in }, T - outT)
  return tl
}
