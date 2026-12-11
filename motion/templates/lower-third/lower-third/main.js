// lower third (the glass card), from Mac's design review (DevRel video asset review Figma, 2026-12-04):
// one glass card bottom-left for the two lower thirds dgvt makes. The card fades in, then its text
// sweeps in left to right; everything fades out together. Shared by index.html (16:9) and vertical.html (9:16).
//
//   kind name (frame 03): the name 80 px in the accent, then title and company in Work Sans Medium 45,
//     then an optional handle row: the site's logo and the handle (the follow nudge, folded in 2026-12-09)
//   kind tag  (frame 06): an eyebrow (THIS VIDEO) over a headline at 80 px
//
// The link kind (frame 27) is retired: a link is popover/callout. A command to run is
// popover/terminal-oneliner.
//
// Figma trims each text box to cap height and baseline, so its paddings and gaps are measured
// between caps; text-box trim does the same in Chrome.
// the logos for the handle row, drawn in the text color; 24 px boxes (discord is Mac's, from the Figma)
const SITES = {
  x: '<svg viewBox="0 0 24 24"><path d="M18.901 1.153h3.68l-8.04 9.19L24 22.846h-7.406l-5.8-7.584-6.638 7.584H.474l8.6-9.83L0 1.154h7.594l5.243 6.932ZM17.61 20.644h2.039L6.486 3.24H4.298Z"/></svg>',
  github: '<svg viewBox="0 0 24 24"><path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"/></svg>',
  youtube: '<svg viewBox="0 0 24 24"><path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/></svg>',
  linkedin: '<svg viewBox="0 0 24 24"><path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.928 1.637-1.902 3.37-1.902 3.601 0 4.267 2.37 4.267 5.455v6.338zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/></svg>',
  discord: '<img src="assets/icons/discord.svg" alt="">',
}

const KINDS = {
  name: { x: 95, width: 803, vwidth: 895 },
  tag: { x: 73, width: 605, vwidth: 760 },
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
    // the handle row: the site's logo, then the handle as written
    const handle = String(v.handle || '').trim()
    if (handle) {
      const row = document.createElement('div')
      row.id = 'handle'
      const logo = SITES[String(v.site || '').trim().toLowerCase()]
      if (logo) row.insertAdjacentHTML('beforeend', `<span class="logo">${logo}</span>`)
      const text = document.createElement('span')
      text.className = 'text'
      text.textContent = handle
      row.appendChild(text)
      card.appendChild(row)
    }
  } else {
    card.innerHTML = '<div id="eyebrow" class="dg-eyebrow" data-c="accent"></div><div id="head" class="dg-title"></div>'
    K.text('#eyebrow', v.title)
    if (!v.title) K.$('#eyebrow').remove()
    words(K.$('#head'), v.name)
  }

  // a tag widens the card so its headline stays on one line, uncut
  if (kind === 'tag' && K.$('#head') && !(Number(v.width) > 0)) K.grow(card, '#head')
  // long text: the headline wraps to two balanced lines, then shrinks; the rest shrinks to one line
  const inner = card.clientWidth - 90
  const head = K.$('#head')
  if (head) K.fit(head, inner, 2.45 * parseFloat(getComputedStyle(head).fontSize), 44)
  if (K.$('#sub')) K.fit('#sub', inner, 2.6 * 45, 28)
  if (K.$('#handle .text')) K.fit('#handle .text', inner - 64, 0, 28)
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
