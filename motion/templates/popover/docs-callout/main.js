// docs-callout pop-over: a slice of a docs page. Breadcrumb, heading, one excerpt line with a
// marker sweep behind the key phrase, and the page URL at the foot.
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="abs" data-bg="panel" data-bd="accent">
      <div id="crumb" data-c="muted"></div>
      <div id="heading" data-c="ink"></div>
      <div id="excerpt" data-c="ink"></div>
      <div id="foot"><svg id="page" viewBox="0 0 24 30"><path d="M2 2 H15 L22 9 V28 H2 Z M15 2 V9 H22" fill="none" stroke-width="2.4" stroke-linejoin="round" data-stroke="accent"/></svg><span id="url" data-c="muted"></span></div>
    </div>`)
  const card = K.$('#card')
  card.style.width = (K.vertical ? 895 : Number(v.width)) + 'px'
  K.text('#crumb', String(v.breadcrumb).split('/').map(s => s.trim()).join('  /  '))
  K.text('#heading', v.heading)
  K.text('#url', v.url)
  // excerpt with the highlight phrase wrapped in a marker span
  const ex = String(v.excerpt)
  const hi = String(v.highlight || '')
  const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;')
  const i = hi ? ex.indexOf(hi) : -1
  K.$('#excerpt').innerHTML = i < 0 ? esc(ex)
    : `${esc(ex.slice(0, i))}<span class="mark"><span class="mbg" data-bg="accent"></span><span class="mtx">${esc(hi)}</span></span>${esc(ex.slice(i + hi.length))}`
  K.fit('#heading', card.clientWidth - 110, K.vertical ? 240 : 140)
  K.fit('#url', card.clientWidth - 150)
  K.theme(v)
  K.place(card, v)

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  tl.fromTo(card, { clipPath: 'inset(0 0 100% 0 round 18px)', y: -20 }, { clipPath: 'inset(0 0 0% 0 round 18px)', y: 0, duration: 0.5, ease: 'power3.out' }, 0)
  tl.fromTo(['#crumb', '#heading', '#excerpt', '#foot'], { opacity: 0, x: -16 }, { opacity: 1, x: 0, duration: 0.3, stagger: 0.1, ease: 'power2.out' }, 0.2)
  if (i >= 0) tl.fromTo('.mbg', { scaleX: 0 }, { scaleX: 1, duration: 0.45, ease: 'power2.inOut' }, 0.85)
  tl.to(card, { clipPath: 'inset(0 0 100% 0 round 18px)', duration: 0.35, ease: 'power3.in' }, T - 0.38)
  return tl
}
