// bold-blocks lower third: two solid blocks wipe in with a skewed leading edge.
// Shared by index.html (16:9) and vertical.html (9:16).
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="lt" class="abs">
      <div class="row" id="r0"><div class="blk" data-bg="panel"></div><div class="t" id="label" data-c="ink"></div></div>
      <div class="row" id="r1"><div class="blk" data-bg="block1"></div><div class="t" id="l1" data-c="text1"></div></div>
      <div class="row" id="r2"><div class="blk" data-bg="accent"></div><div class="t" id="l2" data-c="text2"></div></div>
    </div>`)
  const lt = K.$('#lt')
  lt.style.left = v.x + 'px'
  K.text('#label', v.label)
  K.text('#l1', v.line1)
  K.text('#l2', v.line2)
  if (!v.label) K.$('#r0').remove()
  if (!v.line2) K.$('#r2').remove()
  if (Number(v.mono1) === 1) K.$('#l1').classList.add('mono')
  const maxW = (K.vertical ? 960 - Number(v.x) : 1300) - 70
  K.fit('#l1', maxW)
  if (v.line2) K.fit('#l2', maxW)
  K.theme(v)
  // y is the bottom edge, so extra rows grow upward and never leave the safe area
  lt.style.top = (Number(v.y) - lt.offsetHeight) + 'px'

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  const rows = K.$$('.row')
  rows.forEach((r, i) => {
    const t = 0.05 + i * 0.1
    tl.fromTo(r.querySelector('.blk'), { scaleX: 0, skewX: -20 }, { scaleX: 1, skewX: 0, duration: 0.4, ease: 'power4.out' }, t)
    tl.fromTo(r.querySelector('.t'), { x: -40, opacity: 0 }, { x: 0, opacity: 1, duration: 0.35, ease: 'power3.out' }, t + 0.12)
  })
  rows.slice().reverse().forEach((r, i) => {
    const t = T - 0.5 + i * 0.07
    tl.to(r.querySelector('.t'), { opacity: 0, duration: 0.15 }, t)
    tl.to(r.querySelector('.blk'), { scaleX: 0, transformOrigin: '100% 50%', duration: 0.3, ease: 'power3.in' }, t)
  })
  return tl
}
