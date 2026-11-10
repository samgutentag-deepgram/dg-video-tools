// glass-bar lower third: a frosted pane lifts in, the name rises out of a mask in Work Sans,
// a thin rule draws, the role rises under it. Shared by index.html (16:9) and vertical.html (9:16).
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="lt" class="abs">
      <div class="pane glass tint"></div>
      <div id="label" class="ln"><span><i class="dot" data-bg="accent"></i><span id="labelt"></span></span></div>
      <div id="l1" class="ln display"><span></span></div>
      <div id="rule"><i data-bg="accent"></i></div>
      <div id="l2" class="ln"><span></span></div>
    </div>`)
  const lt = K.$('#lt')
  lt.style.left = v.x + 'px'
  K.text('#labelt', v.label)
  K.text('#l1 > span', v.line1)
  K.text('#l2 > span', v.line2)
  if (!v.label) K.$('#label').remove()
  if (!v.line2) { K.$('#l2').remove(); K.$('#rule').remove() }
  if (Number(v.mono1) === 1) K.$('#l1').classList.add('mono')
  // the text column: up to 1300 px wide in 16:9, inside the shorts safe area in 9:16
  const maxW = (K.vertical ? K.SAFE.right - Number(v.x) : 1300) - 92
  fitLine('#l1 > span', maxW)
  if (v.line2) {
    fitLine('#l2 > span', maxW)
    K.$('#rule').style.width = Math.max(K.$('#l1 > span').offsetWidth, K.$('#l2 > span').offsetWidth) + 'px'
  }
  K.theme(v)
  // y is the bottom edge, so extra rows grow upward and never leave the safe area
  lt.style.top = (Number(v.y) - lt.offsetHeight) + 'px'

  const T = Number(v.seconds)
  const lines = K.$$('#lt > .ln > span')
  const tl = gsap.timeline({ paused: true })
  tl.fromTo('.pane', { opacity: 0, y: 28, scale: 0.97, transformOrigin: '0% 100%' },
    { opacity: 1, y: 0, scale: 1, duration: 0.8, ease: K.EASE.out }, 0)
  tl.fromTo(lines, { yPercent: 110 }, { yPercent: 0, duration: 0.8, ease: K.EASE.out, stagger: 0.1 }, 0.2)
  if (v.line2) tl.fromTo('#rule', { scaleX: 0 }, { scaleX: 1, duration: 0.9, ease: K.EASE.out }, 0.35)
  // out: the lines leave upward, the pane settles down and fades
  tl.to(lines, { yPercent: -110, duration: 0.35, ease: K.EASE.in, stagger: 0.04 }, T - 0.65)
  if (v.line2) tl.to('#rule', { scaleX: 0, transformOrigin: '100% 50%', duration: 0.3, ease: K.EASE.in }, T - 0.55)
  tl.to('.pane', { opacity: 0, y: 18, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}

// fit a masked line, then move the fitted size up to its mask row so the row's line box
// shrinks with the text and a long line leaves no gap above it. Two passes: the row's em
// letter-spacing resolves at the row's size, so the spacing changes once the size moves up.
function fitLine(sel, maxW) {
  const s = K.$(sel)
  let size
  for (let i = 0; i < 2; i++) {
    size = K.fit(s, maxW)
    s.parentElement.style.fontSize = size + 'px'
    s.style.fontSize = ''
  }
  return size
}
