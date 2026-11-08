// stat-count pop-over: a big number counts up, a bar fills, the label and source follow.
// Every number on screen traces to the script's claims table (RULES 9): fill in source.
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="abs" data-bg="panel">
      <div id="num" data-c="ink"><span id="pre"></span><span id="val"></span><span id="suf" data-c="accent"></span></div>
      <div id="track"><div id="fill" data-bg="accent"></div></div>
      <div id="label" data-c="ink"></div>
      <div id="source" data-c="muted"></div>
    </div>`)
  const card = K.$('#card')
  card.style.width = (K.vertical ? 895 : Number(v.width)) + 'px'
  const value = Number(v.value)
  const dec = Number(v.decimals) || 0
  const fmt = n => n.toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec })
  K.text('#pre', v.prefix)
  K.text('#suf', v.suffix)
  K.text('#label', v.label)
  K.text('#source', v.source)
  if (!v.source) K.$('#source').remove()
  // size the number for its final width so it never reflows while counting
  K.text('#val', fmt(value))
  K.fit('#num', card.clientWidth - 100)
  K.fit('#label', card.clientWidth - 100, 140)
  K.text('#val', fmt(0))
  K.theme(v)
  K.place(card, v)

  const T = Number(v.seconds)
  const pct = Math.max(0, Math.min(1, Number(v.fill)))
  const st = { n: 0 }
  const tl = gsap.timeline({ paused: true })
  tl.fromTo(card, { opacity: 0, scale: 0.86, y: 40 }, { opacity: 1, scale: 1, y: 0, duration: 0.4, ease: 'back.out(1.6)' }, 0)
  tl.to(st, { n: value, duration: Number(v.count_seconds), ease: 'power3.out', onUpdate: () => { K.$('#val').textContent = fmt(st.n) } }, 0.25)
  tl.fromTo('#fill', { scaleX: 0 }, { scaleX: pct, duration: Number(v.count_seconds), ease: 'power3.out' }, 0.25)
  tl.fromTo('#label', { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.35, ease: 'power2.out' }, 0.5)
  if (v.source) tl.fromTo('#source', { opacity: 0 }, { opacity: 1, duration: 0.3 }, 0.8)
  tl.to(card, { opacity: 0, scale: 0.94, y: 24, duration: 0.25, ease: 'power2.in' }, T - 0.28)
  return tl
}
