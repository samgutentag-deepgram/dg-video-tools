// stat-count pop-over: a big Work Sans number counts up, a fine accent line draws under it,
// the label rises line by line, the source follows. Every number traces to the claims table.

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
      <div id="num" class="display"><span id="pre"></span><span id="val"></span><span id="suf" class="sub"></span></div>
      <div id="track"><div id="fill" data-bg="accent"></div></div>
      <div id="label"></div>
      <div id="source" class="sub"></div>
    </div>`)
  const card = K.$('#card')
  material(card, v, 'glass')
  card.style.width = (K.vertical ? 895 : Number(v.width)) + 'px'
  const inner = card.clientWidth - 108
  const value = Number(v.value) || 0
  const dec = Number(v.decimals) || 0
  const fmt = n => n.toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec })
  K.text('#pre', v.prefix)
  K.text('#suf', v.suffix)
  K.text('#label', v.label)
  K.text('#source', v.source)
  if (!v.source) K.$('#source').remove()
  // size the number for its final width so it never reflows while counting
  K.text('#val', fmt(value))
  K.fit('#num', inner)
  K.fit('#label', inner, K.vertical ? 260 : 160, 22)
  if (v.source) K.fit('#source', inner, 0, 14)
  const rows = lines(K.$('#label'))
  K.text('#val', fmt(0))
  K.theme(v)
  K.place(card, v)

  const T = Number(v.seconds)
  const pct = Math.max(0, Math.min(1, Number(v.fill)))
  const cs = Number(v.count_seconds) || 1.2
  const st = { n: 0 }
  const val = K.$('#val')
  const tl = gsap.timeline({ paused: true })
  // an official prop behind the corner: v.prop by name, `auto` picks by v.prop_seed, '' for none
  K.cornerProp(card, v, tl)
  tl.fromTo(card, { opacity: 0, y: 60, scale: 0.97 }, { opacity: 1, y: 0, scale: 1, duration: 0.8, ease: K.EASE.out }, 0)
  tl.to(st, { n: value, duration: cs, ease: K.EASE.out, onUpdate: () => { val.textContent = fmt(st.n) } }, 0.2)
  tl.fromTo('#fill', { scaleX: 0 }, { scaleX: pct, duration: cs + 0.2, ease: K.EASE.out }, 0.3)
  tl.fromTo(rows, { yPercent: 110 }, { yPercent: 0, duration: 0.7, ease: K.EASE.out, stagger: 0.1 }, 0.45)
  if (v.source) tl.fromTo('#source', { opacity: 0, y: 10 }, { opacity: 1, y: 0, duration: 0.6, ease: K.EASE.out }, 0.8)
  tl.to(card, { opacity: 0, y: -20, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}
