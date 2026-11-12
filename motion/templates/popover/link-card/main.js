// link-card pop-over: the official card glass. Site kicker in mono, the page title rises line by line in
// Work Sans, a one-line description, then the URL row settles with an arrow that nudges.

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
      <div id="site" class="kick"><span id="dot" data-bg="accent"></span><span id="sitet"></span></div>
      <div id="title" class="display"></div>
      <div id="desc" class="sub"></div>
      <div id="row"><span id="url"></span>
        <svg id="arrow" viewBox="0 0 48 48"><path d="M12 36 L36 12 M17 12 H36 V31" fill="none" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" data-stroke="accent"/></svg></div>
    </div>`)
  const card = K.$('#card')
  material(card, v, 'glass')
  card.style.width = (K.vertical ? 895 : Number(v.width)) + 'px'
  const inner = card.clientWidth - 100
  K.text('#sitet', v.site)
  K.text('#title', v.title)
  K.text('#desc', v.description)
  K.text('#url', v.url)
  if (!v.site) K.$('#site').remove()
  if (!v.description) K.$('#desc').remove()
  K.fit('#title', inner, K.vertical ? 320 : 200, 34)
  if (v.description) K.fit('#desc', inner, K.vertical ? 160 : 90, 22)
  const urlSize = K.fit('#url', inner - 44 - 58)  // row padding and the arrow
  if (urlSize < 22) Object.assign(K.$('#url').style, { fontSize: '22px', textOverflow: 'ellipsis' })
  const rows = lines(K.$('#title'))
  K.theme(v)
  K.place(card, v)

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  // an official prop behind the corner: v.prop by name, `auto` picks by v.prop_seed, '' for none
  K.cornerProp(card, v, tl)
  tl.fromTo(card, { opacity: 0, y: 60, scale: 0.97 }, { opacity: 1, y: 0, scale: 1, duration: 0.8, ease: K.EASE.out }, 0)
  if (v.site) tl.fromTo('#site', { opacity: 0, x: -14 }, { opacity: 1, x: 0, duration: 0.6, ease: K.EASE.out }, 0.25)
  tl.fromTo(rows, { yPercent: 110 }, { yPercent: 0, duration: 0.8, ease: K.EASE.out, stagger: 0.12 }, 0.3)
  const t1 = 0.45 + rows.length * 0.12
  if (v.description) tl.fromTo('#desc', { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.6, ease: K.EASE.out }, t1)
  tl.fromTo('#row', { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.7, ease: K.EASE.out }, t1 + 0.15)
  tl.fromTo('#arrow', { opacity: 0, x: -10, y: 10 }, { opacity: 1, x: 0, y: 0, duration: 0.6, ease: K.EASE.out }, t1 + 0.4)
  // a calm nudge every 1.6 s, a hint that it is a link
  for (let t = t1 + 1.4; t < T - 1.0; t += 1.6) {
    tl.to('#arrow', { x: 5, y: -5, duration: 0.35, ease: K.EASE.soft }, t)
    tl.to('#arrow', { x: 0, y: 0, duration: 0.5, ease: 'power2.inOut' }, t + 0.35)
  }
  tl.to(card, { opacity: 0, y: -20, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}
