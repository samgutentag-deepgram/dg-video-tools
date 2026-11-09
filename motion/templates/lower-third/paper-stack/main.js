// paper-stack lower third: a limestone paper card carries the name in Perfektta, an off-black tab
// under it carries the role. Both lift in; the lines rise out of a mask.
// Shared by index.html (16:9) and vertical.html (9:16).
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="lt" class="abs">
      <div id="card" class="paper">
        <div id="label" class="ln"><span><i class="dot" data-bg="accent"></i><span id="labelt"></span></span></div>
        <div id="l1" class="ln display"><span></span></div>
      </div>
      <div id="tab"><div id="l2" class="ln"><span></span></div></div>
    </div>`)
  const lt = K.$('#lt')
  lt.style.left = v.x + 'px'
  K.text('#labelt', v.label)
  K.text('#l1 > span', v.line1)
  K.text('#l2 > span', v.line2)
  if (!v.label) K.$('#label').remove()
  if (!v.line2) K.$('#tab').remove()
  if (Number(v.mono1) === 1) K.$('#l1').classList.add('mono')
  const maxW = (K.vertical ? K.SAFE.right - Number(v.x) : 1300) - 90
  fitLine('#l1 > span', maxW)
  if (v.line2) fitLine('#l2 > span', maxW - 100)
  K.theme(v)
  // y is the bottom edge, so extra rows grow upward and never leave the safe area
  lt.style.top = (Number(v.y) - lt.offsetHeight) + 'px'

  const T = Number(v.seconds)
  const top = K.$$('#card .ln > span')
  const tl = gsap.timeline({ paused: true })
  tl.fromTo('#card', { opacity: 0, y: 34, scale: 0.97, transformOrigin: '0% 100%' },
    { opacity: 1, y: 0, scale: 1, duration: 0.8, ease: K.EASE.out }, 0)
  tl.fromTo(top, { yPercent: 110 }, { yPercent: 0, duration: 0.8, ease: K.EASE.out, stagger: 0.1 }, 0.18)
  if (v.line2) {
    tl.fromTo('#tab', { opacity: 0, y: -24 }, { opacity: 1, y: 0, duration: 0.7, ease: K.EASE.out }, 0.38)
    tl.fromTo('#l2 > span', { yPercent: 110 }, { yPercent: 0, duration: 0.7, ease: K.EASE.out }, 0.48)
  }
  // out: the tab tucks back under, the lines leave upward, the card drops and fades
  if (v.line2) tl.to('#tab', { opacity: 0, y: -24, duration: 0.35, ease: K.EASE.in }, T - 0.7)
  tl.to(top, { yPercent: -110, duration: 0.35, ease: K.EASE.in, stagger: 0.04 }, T - 0.6)
  tl.to('#card', { opacity: 0, y: 20, duration: 0.4, ease: K.EASE.in }, T - 0.45)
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
