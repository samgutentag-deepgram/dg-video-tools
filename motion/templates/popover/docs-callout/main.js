// docs-callout pop-over: a slice of a docs page on the official card glass. Breadcrumb in mono,
// the heading rises line by line in Work Sans, the excerpt follows with a soft marker on the key
// phrase, the URL sits at the foot.

// Shared by the pop-overs (copied into each main.js so a template stands alone).
// material: every card is the official card glass now. The old paper look was our own limestone,
// not an official material, so look = paper falls back to glass and old settings keep working.
function material(card, v, def) {
  card.classList.add('glass')
  return 'glass'
}
// Break an element's text into its laid-out lines, one .ln > span per line, so whole lines
// can rise through a mask. Call after the element has its final width and font size.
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

function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="abs">
      <div id="crumb" class="kick sub"></div>
      <div id="heading" class="display"></div>
      <div id="excerpt"></div>
      <div id="foot"><svg id="page" viewBox="0 0 24 30"><path d="M2 2 H15 L22 9 V28 H2 Z M15 2 V9 H22" fill="none" stroke-width="2" stroke-linejoin="round" data-stroke="accent"/></svg><span id="url" class="sub"></span></div>
    </div>`)
  const card = K.$('#card')
  material(card, v, 'paper')
  card.style.width = (K.vertical ? 895 : Number(v.width)) + 'px'
  const inner = card.clientWidth - 108
  K.text('#crumb', String(v.breadcrumb).split('/').map(s => s.trim()).filter(Boolean).join('  /  '))
  if (!v.breadcrumb) K.$('#crumb').remove()
  K.text('#heading', v.heading)
  K.text('#url', v.url)
  if (!v.url) K.$('#foot').remove()
  // excerpt with the highlight phrase wrapped in a marker span
  const ex = String(v.excerpt)
  const hi = String(v.highlight || '')
  const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/\r?\n/g, '<br>')
  const i = hi ? ex.indexOf(hi) : -1
  K.$('#excerpt').innerHTML = i < 0 ? esc(ex)
    : `${esc(ex.slice(0, i))}<span class="mark">${esc(hi)}</span>${esc(ex.slice(i + hi.length))}`
  if (v.breadcrumb) K.fit('#crumb', inner, 0, 14)
  K.fit('#heading', inner, K.vertical ? 300 : 200, 34)
  K.fit('#excerpt', inner, K.vertical ? 320 : 200, 22)
  if (v.url) K.fit('#url', inner - 34, 0, 14)
  const rows = lines(K.$('#heading'))
  // the marker is a background on the inline phrase, so it follows the phrase across a line wrap;
  // painted here because runtime colors do not reach the frames through CSS variables
  const mark = K.$('.mark')
  if (mark) {
    const a = K.color(v.accent).replace('#', '')
    const rgb = a.length === 6 ? [0, 2, 4].map(k => parseInt(a.slice(k, k + 2), 16)).join(',') : '224,66,255'
    const alpha = card.classList.contains('glass') ? 0.35 : 0.24
    mark.style.backgroundImage = `linear-gradient(rgba(${rgb},${alpha}), rgba(${rgb},${alpha}))`
  }
  K.theme(v)
  K.place(card, v)

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  // an official prop behind the corner: v.prop by name, `auto` picks by v.prop_seed, '' for none
  K.cornerProp(card, v, tl)
  tl.fromTo(card, { opacity: 0, y: 60, scale: 0.97 }, { opacity: 1, y: 0, scale: 1, duration: 0.8, ease: K.EASE.out }, 0)
  if (v.breadcrumb) tl.fromTo('#crumb', { opacity: 0, x: -14 }, { opacity: 1, x: 0, duration: 0.6, ease: K.EASE.out }, 0.25)
  tl.fromTo(rows, { yPercent: 110 }, { yPercent: 0, duration: 0.8, ease: K.EASE.out, stagger: 0.12 }, 0.3)
  const t1 = 0.45 + rows.length * 0.12
  tl.fromTo('#excerpt', { opacity: 0, y: 14 }, { opacity: 1, y: 0, duration: 0.7, ease: K.EASE.out }, t1)
  if (i >= 0) tl.fromTo('.mark', { backgroundSize: '0% 78%' }, { backgroundSize: '100% 78%', duration: 0.8, ease: K.EASE.out }, t1 + 0.45)
  if (v.url) tl.fromTo('#foot', { opacity: 0, y: 10 }, { opacity: 1, y: 0, duration: 0.6, ease: K.EASE.out }, t1 + 0.3)
  tl.to(card, { opacity: 0, y: -20, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}
