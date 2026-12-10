// Callout card, from Mac's design review (frames 10 to 12): the review's glass card (.dg-card) with
// a mono eyebrow (TIP, HEADS UP, NOTE, QUOTE, LINK) in the accent over the message as an 80 px
// headline, and an optional link row under it (the link card folded in, 2026-12-09).
// kind = tip, warning, note, quote or link. A warning is filled solid in Deepgram pink with a warning
// triangle before its eyebrow, so it reads without color; use it sparingly. A quote gets curly quotes.
// The card fades in, the text sweeps in left to right. Shared by index.html (16:9) and vertical.html (9:16).

// Words as no-wrap spans, so a line only breaks at a space, never at a hyphen
function words(el, text) {
  el.textContent = ''
  String(text == null ? '' : text).replace(/\\n/g, '\n').split('\n').forEach((line, n) => {
    if (n) el.appendChild(document.createElement('br'))
    line.split(/\s+/).filter(Boolean).forEach((w, i) => {
      if (i) el.appendChild(document.createTextNode(' '))
      const s = document.createElement('span')
      s.className = 'w'
      s.textContent = w
      el.appendChild(s)
    })
  })
  return el
}

// 16:9: a card with a bottom edge grows upward from it, so a longer message never runs off the frame
function placeCard(card, v) {
  K.place(card, v)
  if (!K.vertical && Number(v.bottom) > 0) card.style.top = (Number(v.bottom) - card.offsetHeight) + 'px'
}

function build(v) {
  if (K.vertical) K.root.classList.add('v')
  const LABELS = { tip: 'Tip', warning: 'Heads up', note: 'Note', quote: 'Quote', link: 'Link' }
  const kind = LABELS[String(v.kind).toLowerCase()] ? String(v.kind).toLowerCase() : 'tip'
  const label = v.label || LABELS[kind]
  if (kind === 'warning') K.root.classList.add('warn')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="dg-card">
      <div id="eyebrow" class="dg-eyebrow" ${kind === 'warning' ? '' : `data-c="${v.kind_color ? 'kind_color' : 'accent'}"`}></div>
      <div id="body" class="dg-title"></div>
      <div id="row" class="dg-link"><span id="url" ${kind === 'warning' ? '' : 'data-c="accent"'}></span></div>
    </div>`)
  const card = K.$('#card')
  card.style.width = (K.vertical ? 895 : Number(v.width)) + 'px'
  // the link is optional: with one, the URL shows whole and large under the message, and the card
  // widens for it (past half the frame if it has to) rather than cutting it off
  const url = String(v.url || '').trim()
  if (url) {
    K.text('#url', url)
    K.oneLine(card, '#url', 22)
  } else K.$('#row').remove()
  const w = card.offsetWidth
  K.text('#eyebrow', label)
  if (kind === 'warning') K.$('#eyebrow').insertAdjacentHTML('afterbegin',
    '<svg class="mark" viewBox="0 0 24 22"><path d="M12 1 23 21H1Z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M12 8v6M12 16.6v1.6" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>')
  const message = String(v.message == null ? '' : v.message).trim()
  words(K.$('#body'), kind === 'quote' ? `\u201C${message.replace(/^["\u201C]+|["\u201D]+$/g, '')}\u201D` : message)
  // Work Sans runs wider than Figma's Perfektta, so a message Figma sets on two lines would wrap to
  // three: shrink a little to keep two lines, and only past that floor take a third line (four in 9:16)
  const body = K.$('#body')
  const size = parseFloat(getComputedStyle(body).fontSize)
  K.fit(body, w - 90, size * 2.45, size * 0.8)
  if (body.getBoundingClientRect().height > parseFloat(body.style.fontSize || size) * 2.45) {
    body.style.fontSize = size + 'px'
    K.fit(body, w - 90, size * (K.vertical ? 4.4 : 3.4), 36)
  }
  K.theme(v)
  placeCard(card, v)

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  // an official prop behind the corner, only when v.prop names one (Mac: no props behind cards)
  K.cornerProp(card, v, tl)
  tl.fromTo(card, { opacity: 0, x: -24 }, { opacity: 1, x: 0, duration: 0.7, ease: K.EASE.out }, 0)
  K.sweep(tl, ['#eyebrow', '#body', '#row'].filter(s => K.$(s)), 0.2)
  tl.to(card, { opacity: 0, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}
