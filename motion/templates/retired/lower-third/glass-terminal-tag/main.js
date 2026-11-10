// glass-terminal-tag lower third: a smoked glass tag in Azeret Mono. The prompt and the command rise
// in as one line (never typed letter by letter), the second line prints under it as a comment,
// the cursor holds. Shared by index.html (16:9) and vertical.html (9:16).
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="lt" class="abs">
      <div class="pane glass tint"></div>
      <div id="label" class="ln"><span></span></div>
      <div id="l1row" class="ln"><span><span id="prompt" data-c="accent"></span><span id="l1"></span><span id="cur"></span></span></div>
      <div id="l2" class="ln"><span></span></div>
    </div>`)
  const lt = K.$('#lt')
  lt.style.left = v.x + 'px'
  K.text('#prompt', v.prompt)
  if (!v.prompt) K.$('#prompt').remove()
  K.text('#l1', v.line1)
  K.text('#label > span', v.label ? '# ' + v.label : '')
  K.text('#l2 > span', v.line2 ? '// ' + v.line2 : '')
  if (!v.label) K.$('#label').remove()
  if (!v.line2) K.$('#l2').remove()
  const maxW = (K.vertical ? K.SAFE.right - Number(v.x) : 1300) - 80
  fitLine('#l1row > span', maxW)
  if (v.line2) fitLine('#l2 > span', maxW)
  K.theme(v)
  // y is the bottom edge, so extra rows grow upward and never leave the safe area
  lt.style.top = (Number(v.y) - lt.offsetHeight) + 'px'

  const T = Number(v.seconds)
  const lines = K.$$('#lt > .ln > span')
  const tl = gsap.timeline({ paused: true })
  tl.fromTo('.pane', { opacity: 0, y: 24, scale: 0.97, transformOrigin: '0% 100%' },
    { opacity: 1, y: 0, scale: 1, duration: 0.8, ease: K.EASE.out }, 0)
  tl.fromTo(lines, { yPercent: 110 }, { yPercent: 0, duration: 0.8, ease: K.EASE.out, stagger: 0.12 }, 0.2)
  // a slow, steady cursor: on for 0.6 s, off for 0.4 s
  for (let t = 1.6; t < T - 0.8; t += 1) tl.set('#cur', { opacity: 0 }, t + 0.6).set('#cur', { opacity: 1 }, t + 1)
  tl.to(lines, { yPercent: -110, duration: 0.35, ease: K.EASE.in, stagger: 0.04 }, T - 0.65)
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
