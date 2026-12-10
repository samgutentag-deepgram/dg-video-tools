// quote-card: the full-frame quote from Mac's design review (frame 13, 2026-12-04). A black layer at
// 75% over the footage, the quote centered in big display type with curly quotes, "- source" under
// it, each line sweeping in left to right. Wrap words in *asterisks* to set them in the accent
// (Deepgram pink by default). The short quote on a card is popover/callout, the quote marks in its message.

// curly quotes around the text, replacing any straight or curly ones it already has at the ends
function curly(text) {
  const t = String(text == null ? '' : text).replace(/\\n/g, '\n').trim().replace(/^["“”']+|["“”']+$/g, '')
  return t ? `“${t}”` : ''
}

// Words as spans; words inside *...* get the accent. Then group the spans into their laid-out
// lines, one div per line, so each line can sweep in on its own. Call once the width and font
// size are final.
function lines(el, text) {
  el.textContent = ''
  const spans = []
  let hot = false
  text.split('\n').forEach((p, n) => {
    if (n) el.appendChild(document.createElement('br'))
    p.split(/\s+/).filter(Boolean).forEach((w, i) => {
      if (i) el.appendChild(document.createTextNode(' '))
      const opens = /^[“"]?\*/.test(w)
      if (opens) hot = true
      const closes = /\*[”".,;:!?]*$/.test(w)
      const s = document.createElement('span')
      s.textContent = w.replace(/\*/g, '')
      if (hot) { s.className = 'hl'; s.dataset.c = 'accent' }
      if (closes) hot = false
      el.appendChild(s)
      spans.push(s)
    })
  })
  return spans
}

function rows(el, spans) {
  const out = []
  spans.forEach(s => {
    const r = out[out.length - 1]
    if (r && Math.abs(r.top - s.offsetTop) < 4) r.words.push(s)
    else out.push({ top: s.offsetTop, words: [s] })
  })
  el.textContent = ''
  return out.map(r => {
    const ln = document.createElement('div')
    ln.className = 'ln'
    r.words.forEach((s, i) => { if (i) ln.appendChild(document.createTextNode(' ')); ln.appendChild(s) })
    el.appendChild(ln)
    return ln
  })
}

function build(v) {
  if (K.vertical) K.root.classList.add('v')
  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="shade"></div>
    <div id="block">
      <div id="quote" class="display"></div>
      <div id="attr"></div>
    </div>`)
  const block = K.$('#block')
  const maxW = K.vertical ? 895 : 1600
  block.style.width = maxW + 'px'
  const quote = K.$('#quote')
  const text = curly(v.quote)
  // fit on the plain text, then lay the marked words over it
  quote.textContent = text.replace(/\*/g, '')
  if (v.attribution) K.text('#attr', `- ${String(v.attribution).replace(/^[-–—\s]+/, '')}`)
  else K.$('#attr').remove()
  K.fit('#quote', maxW, K.vertical ? 900 : 640, K.vertical ? 56 : 80)
  if (v.attribution) K.fit('#attr', maxW, 0, 20)
  const lns = rows(quote, lines(quote, text))
  K.theme(v)
  const h = block.offsetHeight
  const cy = K.vertical ? Number(v.center_y) : 540
  block.style.left = ((K.W - maxW) / 2) + 'px'
  block.style.top = Math.round(cy - h / 2) + 'px'

  tl.fromTo('#shade', { opacity: 0 }, { opacity: 1, duration: 0.5, ease: 'power1.out' }, 0)
  K.sweep(tl, lns, 0.25, { stagger: 0.16 })
  if (v.attribution) K.sweep(tl, '#attr', 0.45 + lns.length * 0.16)
  tl.to(['#block', '#shade'], { opacity: 0, duration: 0.45, ease: K.EASE.in }, T - 0.5)
  return tl
}
