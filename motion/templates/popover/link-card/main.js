// link-card pop-over: a small browser-style card. The URL types into the address bar,
// then the page title and a one-line description appear, with an arrow that nudges out.
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="abs" data-bg="panel">
      <div id="bar"><span id="dot" data-bg="accent"></span><span id="url" data-c="ink"></span></div>
      <div id="page">
        <div id="site" data-c="muted"></div>
        <div id="title" data-c="ink"></div>
        <div id="desc" data-c="muted"></div>
        <svg id="arrow" viewBox="0 0 48 48"><path d="M14 34 L34 14 M18 14 H34 V30" fill="none" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" data-stroke="accent"/></svg>
      </div>
    </div>`)
  const card = K.$('#card')
  card.style.width = (K.vertical ? 895 : Number(v.width)) + 'px'
  const url = String(v.url)
  K.text('#url', url)
  K.text('#site', v.site)
  K.text('#title', v.title)
  K.text('#desc', v.description)
  if (!v.site) K.$('#site').remove()
  if (!v.description) K.$('#desc').remove()
  K.fit('#url', card.clientWidth - 200)  // bar margins, padding and the dot
  K.fit('#title', card.clientWidth - 160, K.vertical ? 260 : 180)
  K.text('#url', '')
  K.theme(v)
  K.place(card, v)

  const T = Number(v.seconds)
  const st = { n: 0 }
  const typeDur = Math.min(0.9, url.length * 0.025)
  const tl = gsap.timeline({ paused: true })
  tl.fromTo(card, { opacity: 0, y: 40, scale: 0.92 }, { opacity: 1, y: 0, scale: 1, duration: 0.4, ease: 'back.out(1.5)' }, 0)
  tl.to(st, { n: url.length, duration: typeDur, ease: 'none', onUpdate: () => { K.$('#url').textContent = url.slice(0, Math.round(st.n)) } }, 0.25)
  const t1 = 0.3 + typeDur
  tl.fromTo('#page > div', { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.3, stagger: 0.1, ease: 'power2.out' }, t1)
  tl.fromTo('#arrow', { opacity: 0, x: -14, y: 14 }, { opacity: 1, x: 0, y: 0, duration: 0.35, ease: 'back.out(2)' }, t1 + 0.3)
  // the arrow nudges every 1.2 s, a hint that it is a link
  for (let t = t1 + 1.2; t < T - 0.8; t += 1.2) tl.to('#arrow', { x: 6, y: -6, duration: 0.15, yoyo: true, repeat: 1, ease: 'power1.out' }, t)
  tl.to(card, { opacity: 0, y: 24, scale: 0.96, duration: 0.25, ease: 'power2.in' }, T - 0.28)
  return tl
}
