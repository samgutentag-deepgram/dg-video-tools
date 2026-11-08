// paper-label lower third: a torn paper strip with the name, a sticker with the second line,
// a strip of tape, all slapped down in stop-motion steps. Shared by index.html and vertical.html.
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="lt" class="abs">
      <div id="strip"><div id="paper" data-bg="paper"></div>
        <div id="label" data-c="accent"></div>
        <div id="l1" data-c="paper_ink"></div>
      </div>
      <div id="sticker" data-bg="sticker_color"><span id="l2" data-c="off_black"></span></div>
      <div id="tape"></div>
    </div>`)
  const lt = K.$('#lt')
  lt.style.left = v.x + 'px'
  K.text('#label', v.label)
  K.text('#l1', v.line1)
  K.text('#l2', v.line2)
  if (!v.label) K.$('#label').remove()
  if (!v.line2) K.$('#sticker').remove()
  if (Number(v.mono1) === 1) K.$('#l1').classList.add('mono')
  const maxW = (K.vertical ? 960 - Number(v.x) : 1300) - 90
  K.fit('#l1', maxW)
  if (v.line2) K.fit('#l2', maxW - 40)
  const r = K.rng(v.seed || 3)
  const p = []
  for (let x = 0; x <= 100; x += 3) p.push(`${x}% ${(r() * 6).toFixed(1)}%`)
  for (let x = 100; x >= 0; x -= 3) p.push(`${x}% ${(100 - r() * 7).toFixed(1)}%`)
  K.$('#paper').style.clipPath = `polygon(${p.join(',')})`
  K.theme(v)
  // y is the bottom edge, so extra rows grow upward and never leave the safe area
  lt.style.top = (Number(v.y) - lt.offsetHeight) + 'px'

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  const slap = (el, t, r0, r1) => tl.fromTo(el, { opacity: 0, scale: 1.2, rotation: r0 }, { opacity: 1, scale: 1, rotation: r1, duration: 0.2, ease: 'steps(3)' }, t)
  slap('#strip', 0, 4, -1.5)
  slap('#tape', 0.2, -30, -12)
  if (v.line2) slap('#sticker', 0.32, 12, 2)
  for (let t = 0.6; t < T - 0.4; t += 0.125) {
    tl.set('#strip', { rotation: -1.5 + (r() - 0.5) * 0.4 }, t)
    if (v.line2) tl.set('#sticker', { rotation: 2 + (r() - 0.5) * 1.2 }, t)
  }
  tl.to(['#tape', '#sticker'], { opacity: 0, y: -20, duration: 0.12, ease: 'steps(2)' }, T - 0.4)
  tl.to('#strip', { opacity: 0, y: 30, duration: 0.18, ease: 'steps(3)' }, T - 0.28)
  return tl
}
