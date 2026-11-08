// photo-circle lower third: a round photo (or initials) with a ring that draws itself,
// then the name card slides out from behind it. Shared by index.html and vertical.html.
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="lt" class="abs">
      <div id="cardwrap"><div id="card" data-bg="panel">
        <div id="label" data-c="accent"></div>
        <div id="l1" data-c="ink"></div>
        <div id="l2" data-c="muted"></div>
      </div></div>
      <div id="avatar" data-bg="avatar_bg"><span id="initials" data-c="off_black"></span></div>
      <svg id="ring" viewBox="0 0 200 200"><circle cx="100" cy="100" r="94" fill="none" stroke-width="8" data-stroke="accent"/></svg>
    </div>`)
  const lt = K.$('#lt')
  lt.style.left = v.x + 'px'
  K.text('#label', v.label)
  K.text('#l1', v.line1)
  K.text('#l2', v.line2)
  K.text('#initials', v.initials)
  if (v.photo) {
    const img = document.createElement('img')
    img.src = v.photo
    K.$('#avatar').appendChild(img)
  }
  if (!v.label) K.$('#label').remove()
  if (!v.line2) K.$('#l2').remove()
  if (Number(v.mono1) === 1) K.$('#l1').classList.add('mono')
  const maxW = (K.vertical ? 960 - Number(v.x) : 1300) - 230
  K.fit('#l1', maxW)
  if (v.line2) K.fit('#l2', maxW)
  K.theme(v)
  // y is the bottom edge, so extra rows grow upward and never leave the safe area
  lt.style.top = (Number(v.y) - lt.offsetHeight) + 'px'

  const T = Number(v.seconds)
  const ring = K.$('#ring circle')
  const len = 2 * Math.PI * 94
  ring.style.strokeDasharray = len
  const tl = gsap.timeline({ paused: true })
  tl.fromTo('#avatar', { scale: 0 }, { scale: 1, duration: 0.4, ease: 'back.out(1.7)' }, 0)
  tl.fromTo(ring, { strokeDashoffset: len }, { strokeDashoffset: 0, duration: 0.6, ease: 'power2.inOut' }, 0.15)
  tl.fromTo('#card', { xPercent: -100 }, { xPercent: 0, duration: 0.5, ease: 'power3.out' }, 0.3)
  tl.to('#card', { xPercent: -100, duration: 0.35, ease: 'power3.in' }, T - 0.6)
  tl.to(ring, { strokeDashoffset: len, duration: 0.3, ease: 'power2.in' }, T - 0.45)
  tl.to('#avatar', { scale: 0, duration: 0.25, ease: 'back.in(1.7)' }, T - 0.3)
  return tl
}
