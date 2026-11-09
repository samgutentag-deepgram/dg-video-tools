// quote-card pop-over: limestone paper (or glass), the quote rises line by line in Perfektta,
// the attribution follows in mono. A site shape can sit behind the top-right corner.

// Shared by the pop-overs (copied into each main.js so a template stands alone).
// material: put the card on glass or paper; look falls back to the style's default.
function material(card, v, def) {
  const look = ['glass', 'paper'].includes(String(v.look)) ? String(v.look) : def
  card.classList.add(look)
  return look
}
// Break an element's text into its laid-out lines, one .ln > span per line, so whole lines
// can rise through a mask. Call after the element has its final width and font size.
function lines(el) {
  const words = String(el.textContent).split(/\s+/).filter(Boolean)
  el.textContent = ''
  const spans = words.map((w, i) => {
    const s = document.createElement('span')
    s.textContent = w
    el.appendChild(s)
    if (i < words.length - 1) el.appendChild(document.createTextNode(' '))
    return s
  })
  const rows = []
  spans.forEach(s => {
    const r = rows[rows.length - 1]
    if (r && Math.abs(r.top - s.offsetTop) < 4) r.words.push(s.textContent)
    else rows.push({ top: s.offsetTop, words: [s.textContent] })
  })
  el.textContent = ''
  return rows.map(r => {
    const ln = document.createElement('div')
    ln.className = 'ln'
    const s = document.createElement('span')
    s.textContent = r.words.join(' ')
    ln.appendChild(s)
    el.appendChild(ln)
    return s
  })
}

function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <img id="shape" class="shape" alt="">
    <div id="card" class="abs">
      <div id="mark" class="display" data-c="accent">“</div>
      <div id="quote" class="display"></div>
      <div id="who"><span id="rule" data-bg="accent"></span><span id="attr" class="sub"></span></div>
    </div>`)
  const card = K.$('#card')
  const look = material(card, v, 'paper')
  card.style.width = (K.vertical ? 895 : Number(v.width)) + 'px'
  const inner = card.clientWidth - 120
  K.text('#quote', v.quote)
  K.text('#attr', v.attribution)
  if (!v.attribution) K.$('#who').remove()
  K.fit('#quote', inner, K.vertical ? 560 : 420)
  if (v.attribution) K.fit('#attr', inner - 60)
  const rows = lines(K.$('#quote'))
  K.theme(v)
  K.place(card, v)
  const shape = K.$('#shape')
  if (v.shape) {
    shape.src = `assets/site/shapes/${v.shape}.png`
    // tucked behind the top-right corner, most of it hidden by the card
    shape.style.left = (card.offsetLeft + card.offsetWidth - (K.vertical ? 270 : 230)) + 'px'
    shape.style.top = (card.offsetTop - 150) + 'px'
  } else shape.remove()

  const T = Number(v.seconds)
  const tilt = look === 'paper' ? -0.8 : 0
  const tl = gsap.timeline({ paused: true })
  if (v.shape) {
    tl.fromTo(shape, { opacity: 0, y: 50, rotation: 10 }, { opacity: 1, y: 0, rotation: 6, duration: 1.0, ease: K.EASE.out }, 0.05)
    tl.to(shape, { y: -10, duration: Math.max(0.5, T - 1.6), ease: 'none' }, 1.05)
  }
  tl.fromTo(card, { opacity: 0, y: 60, scale: 0.97, rotation: tilt }, { opacity: 1, y: 0, scale: 1, rotation: tilt, duration: 0.8, ease: K.EASE.out }, 0)
  tl.fromTo('#mark', { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.7, ease: K.EASE.out }, 0.2)
  tl.fromTo(rows, { yPercent: 110 }, { yPercent: 0, duration: 0.8, ease: K.EASE.out, stagger: 0.12 }, 0.3)
  const after = 0.3 + rows.length * 0.12 + 0.3
  if (v.attribution) {
    tl.fromTo('#rule', { scaleX: 0 }, { scaleX: 1, duration: 0.7, ease: K.EASE.out }, after)
    tl.fromTo('#attr', { opacity: 0, x: -10 }, { opacity: 1, x: 0, duration: 0.6, ease: K.EASE.out }, after + 0.1)
  }
  tl.to([card, shape], { opacity: 0, y: -20, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}
