// waveform-chip lower third: a frosted glass chip with a calm speaking meter in a round well
// beside the name. Shared by index.html (16:9) and vertical.html (9:16).
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  const n = Math.max(3, Math.min(9, Number(v.bars) || 5))
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="lt" class="abs">
      <div class="pane glass tint"></div>
      <div id="meter">${'<i></i>'.repeat(n)}</div>
      <div id="txt">
        <div id="label" class="ln"><span><i class="dot" data-bg="accent"></i><span id="labelt"></span></span></div>
        <div id="l1" class="ln display"><span></span></div>
        <div id="l2" class="ln"><span></span></div>
      </div>
    </div>`)
  const lt = K.$('#lt')
  lt.style.left = v.x + 'px'
  // more than five bars need a narrower stroke to stay inside the round well
  if (n > 5) K.$$('#meter i').forEach(b => { b.style.width = '7px' })
  K.$('#meter').style.gap = (n > 5 ? 6 : 9) + 'px'
  K.text('#labelt', v.label)
  K.text('#l1 > span', v.line1)
  K.text('#l2 > span', v.line2)
  if (!v.label) K.$('#label').remove()
  if (!v.line2) K.$('#l2').remove()
  if (Number(v.mono1) === 1) K.$('#l1').classList.add('mono')
  const maxW = (K.vertical ? K.SAFE.right - Number(v.x) : 1300) - 240
  fitLine('#l1 > span', maxW)
  if (v.line2) fitLine('#l2 > span', maxW)
  K.theme(v)
  // y is the bottom edge, so extra rows grow upward and never leave the safe area
  lt.style.top = (Number(v.y) - lt.offsetHeight) + 'px'

  const T = Number(v.seconds)
  const r = K.rng(v.seed || 5)
  const lines = K.$$('#txt .ln > span')
  const bars = K.$$('#meter i')
  const tl = gsap.timeline({ paused: true })
  tl.fromTo('.pane', { opacity: 0, y: 24, scale: 0.97, transformOrigin: '0% 50%' },
    { opacity: 1, y: 0, scale: 1, duration: 0.8, ease: K.EASE.out }, 0)
  tl.fromTo('#meter', { opacity: 0, scale: 0.85 }, { opacity: 1, scale: 1, duration: 0.8, ease: K.EASE.out }, 0.1)
  tl.fromTo(lines, { yPercent: 110 }, { yPercent: 0, duration: 0.8, ease: K.EASE.out, stagger: 0.1 }, 0.22)
  // the meter talks at speech pace: a new level every 0.18 s, a centre-weighted envelope,
  // deterministic from the seed
  const mid = (n - 1) / 2
  for (let t = 0.3; t < T - 0.6; t += 0.18) {
    const loud = 0.35 + r() * 0.65
    bars.forEach((b, i) => {
      const shape = 1 - Math.abs(i - mid) / (mid + 1) * 0.55
      tl.to(b, { scaleY: Math.max(0.15, loud * shape * (0.7 + r() * 0.3)), duration: 0.18, ease: 'sine.inOut' }, t)
    })
  }
  tl.to(bars, { scaleY: 0.15, duration: 0.25, ease: 'sine.inOut' }, T - 0.6)
  tl.to(lines, { yPercent: -110, duration: 0.35, ease: K.EASE.in, stagger: 0.04 }, T - 0.65)
  tl.to(['.pane', '#meter'], { opacity: 0, y: 18, duration: 0.4, ease: K.EASE.in }, T - 0.45)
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
