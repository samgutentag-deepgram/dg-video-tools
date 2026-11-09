// chapter-card: felt full frame, a pane of glass rises, the chapter number lifts out of its mask,
// then the kicker and the title lines. 16:9 sets number and title side by side; 9:16 stacks them
// inside the shorts safe rectangle. Shared by index.html and vertical.html.
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div class="felt"></div>
    <div id="pane" class="glass">
      <div id="numbox" class="mask"><div id="num" class="display"></div></div>
      <div id="rule"></div>
      <div id="text">
        <div id="kicker"><div id="dot" data-bg="accent"></div><span id="kick"></span></div>
        <div id="title" class="display"></div>
      </div>
    </div>
    <div class="grain"></div>`)
  K.text('#num', v.number)
  K.text('#kick', v.label)
  if (!v.label) K.$('#kicker').remove()
  if (!v.number) { K.$('#numbox').remove(); K.$('#rule').remove() }
  const title = K.$('#title')
  const lines = String(v.title).replace(/\\n/g, '\n').split('\n').slice(0, 3).map(t => {
    const line = document.createElement('div')
    line.className = 'mask'
    const s = document.createElement('span')
    s.textContent = t
    line.appendChild(s)
    title.appendChild(line)
    return s
  })
  const pane = K.$('#pane')
  // the room the title has: pane width minus padding, minus the number column in 16:9
  if (v.number) K.fit('#num', K.vertical ? 780 : 420, K.vertical ? 360 : 300)
  const numW = K.vertical || !v.number ? 0 : K.$('#numbox').offsetWidth + 2 + 2 * 64
  const room = (K.vertical ? 895 - 2 * 56 : 1440 - 2 * 72) - numW
  const size = Math.min(...lines.map(s => K.fit(s, room)))
  title.style.fontSize = size + 'px'
  lines.forEach(s => { s.style.fontSize = '' })
  K.theme(v)
  if (K.vertical) {
    pane.style.top = Math.round(Number(v.center_y) - pane.offsetHeight / 2) + 'px'
  } else {
    // hug the content: the pane closes in on a short title, never narrower than 1040
    pane.style.width = 'auto'
    const w = Math.max(1040, Math.min(1440, pane.offsetWidth))
    pane.style.width = w + 'px'
    pane.style.left = Math.round((1920 - w) / 2) + 'px'
    pane.style.top = Math.round(540 - pane.offsetHeight / 2) + 'px'
  }

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  K.felt(tl, v, T)
  K.grain(tl, v, T)
  tl.fromTo(pane, { y: 90, opacity: 0, scale: 0.97 }, { y: 0, opacity: 1, scale: 1, duration: 0.9, ease: K.EASE.out }, 0.05)
  tl.fromTo('#num', { yPercent: 110 }, { yPercent: 0, duration: 0.9, ease: K.EASE.out }, 0.3)
  tl.fromTo('#rule', { [K.vertical ? 'scaleX' : 'scaleY']: 0 }, { [K.vertical ? 'scaleX' : 'scaleY']: 1, duration: 0.7, ease: K.EASE.out }, 0.45)
  tl.fromTo('#kicker', { opacity: 0, x: -16 }, { opacity: 1, x: 0, duration: 0.6, ease: K.EASE.out }, 0.5)
  tl.fromTo(lines, { yPercent: 110 }, { yPercent: 0, duration: 0.8, ease: K.EASE.out, stagger: 0.12 }, 0.55)
  // out: lines lift away, the pane drops back; the felt holds to the last frame
  tl.to(['#num', ...lines], { yPercent: -110, duration: 0.35, ease: K.EASE.in, stagger: 0.04 }, T - 0.6)
  tl.to(pane, { y: 40, opacity: 0, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}
