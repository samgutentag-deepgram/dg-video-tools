// tip-warning pop-over: a colored icon tile pops and turns, the message card slides out of it.
// kind picks the color, icon and default label: tip, warning, or note.
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  const KINDS = {
    tip: { color: 'phosphor', label: 'Tip', icon: '<path d="M32 8 L38 26 L56 32 L38 38 L32 56 L26 38 L8 32 L26 26 Z"/>' },
    warning: { color: 'brass', label: 'Heads up', icon: '<path d="M32 8 L58 54 H6 Z"/><rect x="29" y="24" width="6" height="16" rx="3" class="cut"/><circle cx="32" cy="46" r="3.5" class="cut"/>' },
    note: { color: 'glass', label: 'Note', icon: '<circle cx="32" cy="32" r="24"/><rect x="29" y="28" width="6" height="18" rx="3" class="cut"/><circle cx="32" cy="20" r="3.5" class="cut"/>' },
  }
  const kind = KINDS[String(v.kind).toLowerCase()] || KINDS.tip
  const col = K.color(v.kind_color || kind.color)
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="abs">
      <div id="tile"><svg viewBox="0 0 64 64">${kind.icon}</svg></div>
      <div id="msgwrap"><div id="msg" data-bg="panel">
        <div id="label"></div>
        <div id="body" data-c="ink"></div>
      </div></div>
    </div>`)
  const card = K.$('#card')
  const w = K.vertical ? 895 : Number(v.width)
  card.style.width = w + 'px'
  K.$('#tile').style.background = col
  K.$$('#tile svg > *').forEach(el => el.setAttribute('fill', el.classList.contains('cut') ? col : '#1D1D1D'))
  K.$('#label').style.color = col
  K.text('#label', v.label || kind.label)
  K.text('#body', v.message)
  K.fit('#body', w - 200, K.vertical ? 420 : 260)
  K.theme(v)
  K.place(card, v)

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  tl.fromTo('#tile', { scale: 0, rotation: -90 }, { scale: 1, rotation: 0, duration: 0.4, ease: 'back.out(2)' }, 0)
  tl.fromTo('#msg', { xPercent: -100 }, { xPercent: 0, duration: 0.45, ease: 'power3.out' }, 0.2)
  tl.fromTo(['#label', '#body'], { opacity: 0 }, { opacity: 1, duration: 0.3, stagger: 0.08 }, 0.4)
  if (String(v.kind).toLowerCase() === 'warning') {
    tl.to('#tile svg', { rotation: 8, duration: 0.06, yoyo: true, repeat: 5, ease: 'none', transformOrigin: '50% 50%' }, 0.7)
  } else {
    tl.to('#tile', { rotation: 360, duration: 0.6, ease: 'power3.inOut' }, 1.0)
  }
  tl.to('#msg', { xPercent: -100, duration: 0.3, ease: 'power3.in' }, T - 0.5)
  tl.to('#tile', { scale: 0, duration: 0.25, ease: 'back.in(2)' }, T - 0.28)
  return tl
}
