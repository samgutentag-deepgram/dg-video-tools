// photo-circle lower third: a limestone paper disc (photo or initials) in a glass bezel lifts in,
// then the frosted name card opens from behind it and the lines rise out of a mask.
// Shared by index.html (16:9) and vertical.html (9:16).
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="lt" class="abs">
      <div id="card">
        <div class="pane glass tint"></div>
        <div id="label" class="ln"><span><i class="dot" data-bg="accent"></i><span id="labelt"></span></span></div>
        <div id="l1" class="ln display"><span></span></div>
        <div id="l2" class="ln"><span></span></div>
      </div>
      <div id="bezel" class="glass tint"></div>
      <div id="avatar" class="paper"><span id="initials" class="display"></span></div>
    </div>`)
  const lt = K.$('#lt')
  lt.style.left = v.x + 'px'
  K.text('#labelt', v.label)
  K.text('#l1 > span', v.line1)
  K.text('#l2 > span', v.line2)
  K.text('#initials', v.initials)
  if (v.photo) {
    const img = document.createElement('img')
    img.src = v.photo
    K.$('#avatar').appendChild(img)
  }
  if (!v.label) K.$('#label').remove()
  if (!v.line2) K.$('#l2').remove()
  if (Number(v.mono1) === 1) K.$('#l1').classList.add('mono')
  K.fit('#initials', 130)
  const maxW = (K.vertical ? K.SAFE.right - Number(v.x) : 1300) - 280
  fitLine('#l1 > span', maxW)
  if (v.line2) fitLine('#l2 > span', maxW)
  K.theme(v)
  // y is the bottom edge; a tall card (label + two lines) grows upward past the disc
  const card = K.$('#card')
  const h = Math.max(200, card.offsetHeight + 26)
  if (card.offsetHeight > 148) card.style.top = (h - card.offsetHeight - 26) + 'px'
  lt.style.height = h + 'px'
  K.$('#bezel').style.top = (h - 200) / 2 + 'px'
  K.$('#avatar').style.top = (h - 200) / 2 + 14 + 'px'
  card.style.top = (h - card.offsetHeight) / 2 + 'px'
  lt.style.top = (Number(v.y) - h) + 'px'

  const T = Number(v.seconds)
  const lines = K.$$('#card .ln > span')
  const tl = gsap.timeline({ paused: true })
  tl.fromTo(['#bezel', '#avatar'], { opacity: 0, y: 30, scale: 0.92 }, { opacity: 1, y: 0, scale: 1, duration: 0.8, ease: K.EASE.out, stagger: 0.06 }, 0)
  // the clip keeps a margin past the card so its drop shadow is not cut off
  tl.fromTo('#card', { clipPath: 'inset(-80px 2000px -120px -80px)' }, { clipPath: 'inset(-80px -120px -120px -80px)', duration: 0.9, ease: K.EASE.out }, 0.25)
  tl.fromTo(lines, { yPercent: 110 }, { yPercent: 0, duration: 0.8, ease: K.EASE.out, stagger: 0.1 }, 0.4)
  // out: the lines leave, the card closes back behind the disc, the disc drops and fades
  tl.to(lines, { yPercent: -110, duration: 0.35, ease: K.EASE.in, stagger: 0.04 }, T - 0.75)
  tl.to('#card', { clipPath: 'inset(-80px 2000px -120px -80px)', duration: 0.4, ease: K.EASE.in }, T - 0.55)
  tl.to(['#bezel', '#avatar'], { opacity: 0, y: 20, duration: 0.35, ease: K.EASE.in }, T - 0.38)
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
