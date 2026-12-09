// quote-card: two layouts from Mac's design review (2026-12-04).
// full (frame 13): a black layer at 75% over the footage, the quote centered in big display type with
// curly quotes, "- source" under it. card (frame 12's format): the review card bottom-left, an eyebrow
// over the quote at 80 px. Both reveal with the left-to-right sweep.

// curly quotes around the text, replacing any straight or curly ones it already has at the ends
function curly(text) {
  const t = String(text == null ? '' : text).replace(/\\n/g, '\n').trim().replace(/^["“”']+|["“”']+$/g, '')
  return t ? `“${t}”` : ''
}

// Break an element's text into its laid-out lines, one div per line, so each line can sweep in on
// its own. Call after the element has its final width and font size.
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

function full(v, tl, T) {
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="shade"></div>
    <div id="block">
      <div id="quote" class="display"></div>
      <div id="attr"></div>
    </div>`)
  const block = K.$('#block')
  const maxW = K.vertical ? 895 : 1600
  block.style.width = maxW + 'px'
  K.text('#quote', curly(v.quote))
  if (v.attribution) K.text('#attr', `- ${String(v.attribution).replace(/^[-–—\s]+/, '')}`)
  else K.$('#attr').remove()
  K.fit('#quote', maxW, K.vertical ? 900 : 640, K.vertical ? 56 : 80)
  if (v.attribution) K.fit('#attr', maxW, 0, 20)
  const rows = lines(K.$('#quote'))
  const h = block.offsetHeight
  const cy = K.vertical ? Number(v.center_y) : 540
  block.style.left = ((K.W - maxW) / 2) + 'px'
  block.style.top = Math.round(cy - h / 2) + 'px'

  tl.fromTo('#shade', { opacity: 0 }, { opacity: 1, duration: 0.5, ease: 'power1.out' }, 0)
  K.sweep(tl, rows, 0.25, { stagger: 0.16 })
  if (v.attribution) K.sweep(tl, '#attr', 0.45 + rows.length * 0.16)
  tl.to(['#block', '#shade'], { opacity: 0, duration: 0.45, ease: K.EASE.in }, T - 0.5)
}

function card(v, tl, T) {
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="dg-card">
      <div id="eyebrow" class="dg-eyebrow" data-c="accent"></div>
      <div id="quote" class="dg-title"></div>
    </div>`)
  const el = K.$('#card')
  el.style.width = (K.vertical ? 895 : Number(v.width) || 827) + 'px'
  const inner = el.clientWidth - 90
  K.text('#eyebrow', v.eyebrow || v.attribution || 'Quote')
  K.text('#quote', curly(v.quote))
  K.fit('#eyebrow', inner, 0, 14)
  K.fit('#quote', inner, K.vertical ? 520 : 400, 40)
  const rows = lines(K.$('#quote'))
  K.theme(v)
  if (K.vertical) K.place(el, v)
  else {
    // the review's cards sit bottom-left with their bottom edge near y 1000: a taller card moves up
    el.style.left = Number(v.x) + 'px'
    el.style.top = Math.min(Number(v.y), 1000 - el.offsetHeight) + 'px'
  }
  tl.fromTo(el, { opacity: 0 }, { opacity: 1, duration: 0.5, ease: 'power1.out' }, 0)
  K.sweep(tl, '#eyebrow', 0.2)
  K.sweep(tl, rows, 0.35, { stagger: 0.12 })
  tl.to(el, { opacity: 0, duration: 0.4, ease: K.EASE.in }, T - 0.45)
}

function build(v) {
  if (K.vertical) K.root.classList.add('v')
  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  if (String(v.layout).trim().toLowerCase() === 'card') card(v, tl, T)
  else full(v, tl, T)
  return tl
}
