// docs-callout pop-over, from Mac's design review (frame 09): the review's glass card (.dg-card)
// with the breadcrumb as a mono eyebrow in off-white, the heading as an 80 px headline, the excerpt
// in Work Sans 40, then the URL in mono caps in the accent. No highlight bar: the
// highlight phrase is set in white. The card fades in, the rows sweep in left to right. Shared by
// index.html (16:9) and vertical.html (9:16).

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

// 16:9: a card with a bottom edge grows upward from it, so a longer excerpt never runs off the frame
function placeCard(card, v) {
  K.place(card, v)
  if (!K.vertical && Number(v.bottom) > 0) card.style.top = (Number(v.bottom) - card.offsetHeight) + 'px'
}

function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="dg-card">
      <div id="crumb" class="dg-eyebrow"></div>
      <div id="heading" class="dg-title"></div>
      <div id="excerpt"></div>
      <div id="foot" class="dg-link"><span id="url" data-c="accent"></span></div>
    </div>`)
  const card = K.$('#card')
  card.style.width = (K.vertical ? 895 : Number(v.width)) + 'px'
  K.text('#url', v.url)
  if (!v.url) K.$('#foot').remove()
  // the whole URL shows: the card widens for it rather than cutting it off
  else K.oneLine(card, '#url')
  const inner = card.clientWidth - 78
  K.text('#crumb', String(v.breadcrumb).split('/').map(s => s.trim()).filter(Boolean).join(' / '))
  if (!v.breadcrumb) K.$('#crumb').remove()
  words(K.$('#heading'), v.heading)
  // the highlight phrase, if any, in white: no marker bar in the design review
  const ex = String(v.excerpt)
  const hi = String(v.highlight || '')
  const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/\\n|\r?\n/g, '<br>')
  const i = hi ? ex.indexOf(hi) : -1
  K.$('#excerpt').innerHTML = i < 0 ? esc(ex)
    : `${esc(ex.slice(0, i))}<span class="mark">${esc(hi)}</span>${esc(ex.slice(i + hi.length))}`
  if (!ex) K.$('#excerpt').remove()
  if (v.breadcrumb) {
    K.$('#crumb').style.whiteSpace = 'nowrap'
    K.fit('#crumb', inner, 0, 14)
  }
  // the heading wraps to two lines, then shrinks; the excerpt to four
  const hs = parseFloat(getComputedStyle(K.$('#heading')).fontSize)
  K.fit('#heading', inner, hs * 0.9 * 2 + hs * 0.35, 40)
  if (ex) {
    const es = parseFloat(getComputedStyle(K.$('#excerpt')).fontSize)
    K.fit('#excerpt', inner, es * 1.1 * 4 + es * 0.3, 24)
  }
  K.theme(v)
  placeCard(card, v)

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  // an official prop behind the corner, only when v.prop names one (Mac: no props behind cards)
  K.cornerProp(card, v, tl)
  tl.fromTo(card, { opacity: 0, x: -24 }, { opacity: 1, x: 0, duration: 0.7, ease: K.EASE.out }, 0)
  K.sweep(tl, Array.from(card.children), 0.2)
  tl.to(card, { opacity: 0, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}
