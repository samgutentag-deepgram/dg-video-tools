// clean-bar lower third. Shared by index.html (16:9) and vertical.html (9:16).
// The layout differences live in style.css under .v (vertical).
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="lt" class="abs">
      <div id="plate"></div>
      <div id="bar" data-bg="accent"></div>
      <div id="txt"><div id="inner">
        <div id="label" data-c="accent"></div>
        <div id="l1" data-c="ink"></div>
        <div id="l2" data-c="muted"></div>
      </div></div>
    </div>`)
  const lt = K.$('#lt')
  lt.style.left = v.x + 'px'
  K.text('#label', v.label)
  K.text('#l1', v.line1)
  K.text('#l2', v.line2)
  if (!v.label) K.$('#label').remove()
  if (!v.line2) K.$('#l2').remove()
  if (Number(v.mono1) === 1) K.$('#l1').classList.add('mono')
  const maxW = K.vertical ? 960 - Number(v.x) - 40 : 1200
  K.fit('#l1', maxW)
  K.fit('#l2', maxW)
  K.$('#plate').style.opacity = v.plate
  K.theme(v)
  // y is the bottom edge, so extra rows grow upward and never leave the safe area
  lt.style.top = (Number(v.y) - lt.offsetHeight) + 'px'

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  tl.fromTo('#plate', { scaleX: 0 }, { scaleX: 1, duration: 0.5, ease: 'power3.out' }, 0)
  tl.fromTo('#bar', { scaleY: 0 }, { scaleY: 1, duration: 0.35, ease: 'power3.out' }, 0.05)
  tl.fromTo('#inner', { xPercent: -105 }, { xPercent: 0, duration: 0.55, ease: 'power3.out' }, 0.2)
  tl.to('#inner', { xPercent: -105, duration: 0.35, ease: 'power3.in' }, T - 0.55)
  tl.to('#bar', { scaleY: 0, duration: 0.25, ease: 'power3.in' }, T - 0.3)
  tl.to('#plate', { opacity: 0, duration: 0.3 }, T - 0.35)
  return tl
}
