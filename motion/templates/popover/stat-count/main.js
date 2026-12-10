// stat-count pop-over, from Mac's design review (frame 21): the review card top-right, a big number
// counts up centered, the label sweeps in under it. Every number traces to the claims table.

function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="dg-card">
      <div id="num" class="display"><span id="pre"></span><span id="val"></span><span id="suf"></span></div>
      <div id="label"></div>
      <div id="source" class="dg-eyebrow"></div>
    </div>`)
  const card = K.$('#card')
  card.style.width = (K.vertical ? 640 : Number(v.width) || 425) + 'px'
  const inner = card.clientWidth - 90
  const value = Number(v.value) || 0
  const dec = Number(v.decimals) || 0
  const fmt = n => n.toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec })
  K.text('#pre', v.prefix)
  K.text('#suf', v.suffix)
  K.text('#label', v.label)
  K.text('#source', v.source)
  if (!v.label) K.$('#label').remove()
  if (!v.source) K.$('#source').remove()
  // size the number for its widest value (the start when it counts down) so it never reflows
  const from = Number(v.from) || 0
  K.text('#val', fmt(Math.abs(from) > Math.abs(value) ? from : value))
  K.fit('#num', inner)
  if (v.label) K.fit('#label', inner, K.vertical ? 260 : 180, 24)
  if (v.source) K.fit('#source', inner, 0, 14)
  K.text('#val', fmt(from))
  // the card is square (Mac's frame 21 card is 425x430): a long label or source shrinks the type
  // until everything fits inside the square, instead of the card growing taller
  const side = card.offsetWidth
  const shrink = ['#num', '#label', '#source'].map(s => K.$(s)).filter(Boolean)
  for (let i = 0; i < 30 && card.scrollHeight > side; i++) {
    shrink.forEach(el => { el.style.fontSize = (parseFloat(getComputedStyle(el).fontSize) * 0.95) + 'px' })
  }
  card.style.height = side + 'px'
  K.place(card, v)

  const T = Number(v.seconds)
  const cs = Number(v.count_seconds) || 1.2
  const st = { n: from }
  const val = K.$('#val')
  const tl = gsap.timeline({ paused: true })
  tl.fromTo(card, { opacity: 0 }, { opacity: 1, duration: 0.5, ease: 'power1.out' }, 0)
  K.sweep(tl, '#num', 0.15, { duration: 0.6 })
  tl.to(st, { n: value, duration: cs, ease: K.EASE.out, onUpdate: () => { val.textContent = fmt(st.n) } }, 0.2)
  if (v.label) K.sweep(tl, '#label', 0.45)
  if (v.source) K.sweep(tl, '#source', 0.7)
  tl.to(card, { opacity: 0, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}
