// paper-label lower third: a limestone paper label with a small stone or paper shape from
// deepgram.com tucked behind its top corner. The shape drifts in, the paper lifts and settles,
// the lines rise out of a mask. Shared by index.html (16:9) and vertical.html (9:16).
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="lt" class="abs">
      <img id="shape" class="shape" alt="">
      <div id="card" class="paper">
        <div id="label" class="ln"><span><i class="dot" data-bg="accent"></i><span id="labelt"></span></span></div>
        <div id="l1" class="ln display"><span></span></div>
        <div id="rule"></div>
        <div id="l2" class="ln"><span></span></div>
      </div>
    </div>`)
  const lt = K.$('#lt')
  lt.style.left = v.x + 'px'
  const shape = K.$('#shape')
  if (v.shape) shape.src = `assets/site/shapes/${String(v.shape).trim()}.png`
  else shape.remove()
  K.text('#labelt', v.label)
  K.text('#l1 > span', v.line1)
  K.text('#l2 > span', v.line2)
  if (!v.label) K.$('#label').remove()
  if (!v.line2) { K.$('#l2').remove(); K.$('#rule').remove() }
  if (Number(v.mono1) === 1) K.$('#l1').classList.add('mono')
  // leave room on the right for the corner shape in 9:16, where the safe area is tight
  const maxW = (K.vertical ? K.SAFE.right - Number(v.x) - 50 : 1300) - 94
  fitLine('#l1 > span', maxW)
  if (v.line2) fitLine('#l2 > span', maxW)
  K.theme(v)
  // y is the bottom edge, so extra rows grow upward and never leave the safe area
  lt.style.top = (Number(v.y) - lt.offsetHeight) + 'px'

  const T = Number(v.seconds)
  const lines = K.$$('#card .ln > span')
  const tl = gsap.timeline({ paused: true })
  if (v.shape) tl.fromTo(shape, { opacity: 0, y: 40, x: -20, rotation: -8 }, { opacity: 1, y: 0, x: 0, rotation: 0, duration: 1.1, ease: K.EASE.soft }, 0)
  tl.fromTo('#card', { opacity: 0, y: 34, scale: 0.97, rotation: -1.2, transformOrigin: '0% 100%' },
    { opacity: 1, y: 0, scale: 1, rotation: 0, duration: 0.9, ease: K.EASE.out }, 0.08)
  tl.fromTo(lines, { yPercent: 110 }, { yPercent: 0, duration: 0.8, ease: K.EASE.out, stagger: 0.1 }, 0.28)
  if (v.line2) tl.fromTo('#rule', { scaleX: 0 }, { scaleX: 1, duration: 0.9, ease: K.EASE.out }, 0.4)
  // the shape keeps drifting a few pixels while the label holds, so the frame never freezes
  if (v.shape) tl.to(shape, { y: -8, rotation: 2, duration: T - 1.6, ease: 'sine.inOut' }, 1.1)
  tl.to(lines, { yPercent: -110, duration: 0.35, ease: K.EASE.in, stagger: 0.04 }, T - 0.65)
  tl.to('#card', { opacity: 0, y: 20, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  if (v.shape) tl.to(shape, { opacity: 0, y: 10, duration: 0.4, ease: K.EASE.in }, T - 0.5)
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
