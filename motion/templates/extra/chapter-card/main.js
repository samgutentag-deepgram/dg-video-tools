// chapter-card: a Voice Texture full frame with the chapter straight on it, no panel, centered:
// a mono kicker ("● CHAPTER 02") and the title lines rising as whole lines. 9:16 centers the same
// block on center_y inside the shorts safe rectangle. Shared by index.html and vertical.html.
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div class="felt"></div>
    <div id="block">
      <div id="kicker"><div id="dot" data-bg="accent"></div><span id="kick"></span></div>
      <div id="title" class="display"></div>
    </div>
    <div class="grain"></div>`)
  const kick = [v.label, v.number].filter(Boolean).join(' ')
  K.text('#kick', kick)
  if (!kick) K.$('#kicker').remove()
  const title = K.$('#title')
  const room0 = K.vertical ? K.SAFE.right - K.SAFE.left - 40 : 1500
  const lines = K.wrapLines(v.title, title, room0, 3).slice(0, 3).map(t => {
    const line = document.createElement('div')
    line.className = 'mask'
    const s = document.createElement('span')
    s.textContent = t
    line.appendChild(s)
    title.appendChild(line)
    return s
  })
  const block = K.$('#block')
  const room = K.vertical ? K.SAFE.right - K.SAFE.left - 40 : 1500
  const size = Math.min(...lines.map(s => K.fit(s, room)))
  title.style.fontSize = size + 'px'
  lines.forEach(s => { s.style.fontSize = '' })
  K.theme(v)
  const cy = K.vertical ? Number(v.center_y) : 540
  block.style.top = Math.round(cy - block.offsetHeight / 2) + 'px'

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  K.felt(tl, v, T)
  K.wobble(tl, v, T, 0.35)
  K.grain(tl, v, T)
  // after a transition: dissolve in over the wipe, so its felt and this one never cut
  if (Number(v.fade_in) > 0) tl.fromTo(K.root, { opacity: 0 }, { opacity: 1, duration: Number(v.fade_in), ease: 'none' }, 0)
  tl.fromTo('#kicker', { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.6, ease: K.EASE.out }, 0.2)
  tl.fromTo(lines, { yPercent: 110 }, { yPercent: 0, duration: 0.8, ease: K.EASE.out, stagger: 0.12 }, 0.3)
  // out: lines lift away and the kicker fades; the texture holds to the last frame
  tl.to(lines, { yPercent: -110, opacity: 0, duration: 0.35, ease: K.EASE.in, stagger: 0.04 }, T - 0.55)
  tl.to('#kicker', { opacity: 0, duration: 0.3 }, T - 0.5)
  return tl
}
