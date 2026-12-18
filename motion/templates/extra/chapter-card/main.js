// chapter-card: a Voice Texture full frame with the chapter straight on it, no panel, centered:
// a mono eyebrow (CHAPTER 02) and the title, sweeping in left to right. 9:16 centers the same block
// on center_y inside the shorts safe rectangle. Shared by index.html and vertical.html.
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div class="felt"></div>
    <div id="block">
      <div id="kicker" data-c="accent"></div>
      <div id="title" class="display"></div>
    </div>
    <div class="grain"></div>`)
  const kick = [v.label, v.number].filter(Boolean).join(' ')
  K.text('#kicker', kick)
  if (!kick) K.$('#kicker').remove()
  const title = K.$('#title')
  const room = K.vertical ? K.SAFE.right - K.SAFE.left - 40 : 1600
  const lines = K.wrapLines(v.title, title, room, 3).slice(0, 3).map(t => {
    const line = document.createElement('div')
    line.className = 'line'
    line.textContent = t
    title.appendChild(line)
    return line
  })
  const block = K.$('#block')
  const size = Math.min(...lines.map(s => K.fit(s, room)))
  title.style.fontSize = size + 'px'
  lines.forEach(s => { s.style.fontSize = '' })
  K.theme(v)
  // 16:9: Figma sets a one-line chapter with the eyebrow's caps at y 292 and the title's at y 499,
  // which centers that block on y 478; longer titles keep the same center. With no eyebrow the title
  // sits alone, centered on the frame (Mac, brand review frame 10, 2026-12-17)
  const cy = K.vertical ? Number(v.center_y) : (kick ? 478 : K.H / 2)
  block.style.top = Math.round(cy - block.offsetHeight / 2) + 'px'

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  K.felt(tl, v, T)
  K.wobble(tl, v, T, 0.35)
  K.grain(tl, v, T)
  // after a transition: dissolve in over the wipe, so its felt and this one never cut
  if (Number(v.fade_in) > 0) tl.fromTo(K.root, { opacity: 0 }, { opacity: 1, duration: Number(v.fade_in), ease: 'none' }, 0)
  const type = [K.$('#kicker'), ...lines].filter(Boolean)
  K.sweep(tl, type, 0.2)
  // out: the type fades; the texture holds to the last frame
  tl.to(type, { opacity: 0, duration: 0.35, ease: K.EASE.in }, T - 0.5)
  return tl
}
