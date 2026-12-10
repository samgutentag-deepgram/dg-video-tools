// link-card pop-over, from Mac's design review (frame 07, the left card): the review's glass card
// (.dg-card) with an icon, the page title as an 80 px headline, a description in Work Sans 45, then
// the link row: the URL in mono caps in the accent, at 32 px, never cut off. The card fades in, the
// rows sweep in left to right. Shared by index.html (16:9) and vertical.html (9:16).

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

// 16:9: a card with a bottom edge grows upward from it, so a longer title never runs off the frame
function placeCard(card, v) {
  K.place(card, v)
  if (!K.vertical && Number(v.bottom) > 0) card.style.top = (Number(v.bottom) - card.offsetHeight) + 'px'
}

// An icon by name; empty picks one from the URL. The set has no GitHub mark, so GitHub gets link.
function iconFor(name, url) {
  const n = String(name || '').trim()
  if (n === 'none') return ''
  if (n) return n
  return /discord\.(gg|com)/i.test(String(url || '')) ? 'discord' : 'link'
}

function build(v) {
  if (K.vertical) K.root.classList.add('v')
  const icon = K.icon(iconFor(v.icon, v.url))
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="dg-card">
      ${icon ? `<div id="icon">${icon}</div>` : ''}
      <div id="title" class="dg-title"></div>
      <div id="desc" class="dg-body"></div>
      <div id="row" class="dg-link"><span id="url" data-c="accent"></span></div>
    </div>`)
  const card = K.$('#card')
  card.style.width = (K.vertical ? 895 : Number(v.width)) + 'px'
  K.text('#url', v.url)
  // the whole URL shows, large: the card widens for it (to half the frame and past it when it has
  // to) rather than cutting it off; only past that does the URL shrink, then wrap
  if (v.url) K.oneLine(card, '#url', 22)
  const inner = card.clientWidth - 90
  words(K.$('#title'), v.title)
  words(K.$('#desc'), v.description)
  if (!v.description) K.$('#desc').remove()
  if (!v.url) K.$('#row').remove()
  // the title wraps to two balanced lines, then shrinks; the description to three
  const ts = parseFloat(getComputedStyle(K.$('#title')).fontSize)
  K.fit('#title', inner, ts * 2.45, 40)
  if (v.description) {
    const ds = parseFloat(getComputedStyle(K.$('#desc')).fontSize)
    K.fit('#desc', inner, ds * 1.1 * 3 + ds * 0.3, 26)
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
