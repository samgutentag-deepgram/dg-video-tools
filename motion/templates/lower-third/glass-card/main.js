// glass-card lower third, from Mac's design review (DevRel video asset review Figma, 2026-12-04):
// one glass card bottom-left for the three lower thirds svt makes. The card fades in, then its text
// sweeps in left to right; everything fades out together. Shared by index.html (16:9) and vertical.html (9:16).
//
//   kind name (frame 03): the name 80 px in the accent, then title and company in Work Sans Medium 45
//   kind tag  (frame 06): an eyebrow (RUN THIS) over the command as an 80 px headline
//   kind link (frame 27): an icon and a label (Link below), then the link in mono caps
//
// Figma trims each text box to cap height and baseline, so its paddings and gaps are measured
// between caps; text-box trim does the same in Chrome.
const KINDS = {
  name: { x: 95, width: 803, vwidth: 895 },
  tag: { x: 73, width: 605, vwidth: 760 },
  link: { x: 88, width: 547, vwidth: 680 },
}

// Words as no-wrap spans, so a line only breaks at a space: never inside deepgram-sdk at its hyphen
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

// An icon by name; empty picks one from the link: discord for a Discord link, else the link icon
function iconFor(name, link) {
  const n = String(name || '').trim()
  if (n) return n
  return /discord\.(gg|com)/i.test(String(link || '')) ? 'discord' : 'link'
}

function build(v) {
  if (K.vertical) K.root.classList.add('v')
  const kind = KINDS[String(v.kind || 'name').toLowerCase()] ? String(v.kind || 'name').toLowerCase() : 'name'
  const spec = KINDS[kind]
  K.root.insertAdjacentHTML('afterbegin', `<div id="card" class="dg-card k-${kind}"></div>`)
  const card = K.$('#card')
  const width = Number(v.width) > 0 ? Number(v.width) : K.vertical ? spec.vwidth : spec.width
  card.style.width = Math.min(width, K.vertical ? 895 : K.W - 2 * 64) + 'px'

  if (kind === 'name') {
    card.innerHTML = '<div id="head" class="dg-title" data-c="accent"></div><div id="sub"></div>'
    words(K.$('#head'), v.name)
    const sub = [v.title, v.company].map(s => String(s || '').trim()).filter(Boolean).join(', ')
    if (sub) words(K.$('#sub'), sub)
    else K.$('#sub').remove()
  } else if (kind === 'tag') {
    card.innerHTML = '<div id="eyebrow" class="dg-eyebrow" data-c="accent"></div><div id="head" class="dg-title"></div>'
    K.text('#eyebrow', v.title)
    if (!v.title) K.$('#eyebrow').remove()
    words(K.$('#head'), v.name)
  } else {
    const icon = K.icon(iconFor(v.icon, v.name))
    card.innerHTML = `<div id="row">${icon ? `<span id="icon">${icon}</span>` : ''}<span id="label"></span></div>
      <div id="url" class="dg-link"></div>`
    K.text('#label', v.title)
    K.text('#url', v.name)
    if (!v.title && !icon) K.$('#row').remove()
    if (!v.name) K.$('#url').remove()
  }

  // a command (tag) or a link widens the card so it stays on one line, uncut
  if (kind === 'tag' && K.$('#head') && !(Number(v.width) > 0)) K.grow(card, '#head')
  if (kind === 'link' && K.$('#url')) K.oneLine(card, '#url', 14)
  // long text: the headline wraps to two balanced lines, then shrinks; the rest shrinks to one line
  const inner = card.clientWidth - 90
  const head = K.$('#head')
  if (head) K.fit(head, inner, 2.45 * parseFloat(getComputedStyle(head).fontSize), 44)
  if (K.$('#sub')) K.fit('#sub', inner, 2.6 * 45, 28)
  if (K.$('#label')) {
    K.$('#label').style.whiteSpace = 'nowrap'
    K.fit('#label', inner - (K.$('#icon') ? 63 : 0), 0, 28)
  }
  if (K.$('#url')) {
    K.$('#url').style.whiteSpace = 'nowrap'
    K.fit('#url', inner, 0, 14)
  }
  K.theme(v)

  // the bottom edge stays put (y), so a taller card grows upward
  const x = K.vertical ? K.SAFE.left : Number(v.x) > 0 ? Number(v.x) : spec.x
  card.style.left = x + 'px'
  card.style.top = (Number(v.y) - card.offsetHeight) + 'px'

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  tl.fromTo(card, { opacity: 0, x: -24 }, { opacity: 1, x: 0, duration: 0.7, ease: K.EASE.out }, 0)
  K.sweep(tl, Array.from(card.children), 0.2)
  tl.to(card, { opacity: 0, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}
