// quote-card pop-over: the official card glass, the quote rises line by line in Work Sans,
// the attribution follows in mono. A site shape can sit behind the top-right corner.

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
      <div id="mark" class="display" data-c="accent">“</div>
      <div id="quote" class="display"></div>
      <div id="who"><span id="rule" data-bg="accent"></span><span id="attr" class="sub"></span></div>
    </div>`)
  const card = K.$('#card')
  const look = material(card, v, 'paper')
  card.style.width = (K.vertical ? 895 : Number(v.width)) + 'px'
  const inner = card.clientWidth - 120
  K.text('#quote', v.quote)
  K.text('#attr', v.attribution)
  if (!v.attribution) K.$('#who').remove()
  K.fit('#quote', inner, K.vertical ? 560 : 420, 34)
  if (v.attribution) K.fit('#attr', inner - 60, 0, 16)
  const rows = lines(K.$('#quote'))
  K.theme(v)
  K.place(card, v)
  const T = Number(v.seconds)
  const tilt = 0
  const tl = gsap.timeline({ paused: true })
  // an official prop behind the corner: v.prop by name, `auto` picks by v.prop_seed, '' for none
  K.cornerProp(card, v, tl)
  tl.fromTo(card, { opacity: 0, y: 60, scale: 0.97, rotation: tilt }, { opacity: 1, y: 0, scale: 1, rotation: tilt, duration: 0.8, ease: K.EASE.out }, 0)
  tl.fromTo('#mark', { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.7, ease: K.EASE.out }, 0.2)
  tl.fromTo(rows, { yPercent: 110 }, { yPercent: 0, duration: 0.8, ease: K.EASE.out, stagger: 0.12 }, 0.3)
  const after = 0.3 + rows.length * 0.12 + 0.3
  if (v.attribution) {
    tl.fromTo('#rule', { scaleX: 0 }, { scaleX: 1, duration: 0.7, ease: K.EASE.out }, after)
    tl.fromTo('#attr', { opacity: 0, x: -10 }, { opacity: 1, x: 0, duration: 0.6, ease: K.EASE.out }, after + 0.1)
  }
  tl.to(card, { opacity: 0, y: -20, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}
