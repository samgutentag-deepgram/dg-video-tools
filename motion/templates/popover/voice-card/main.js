// voice-card pop-over: the Speak 2026 voice agent card. The tile fades in with the voice color, the
// avatar settles a beat later, the name and descriptor rise as whole lines, then the progress fill
// plays along the track. Avatars and tile colors come from brand/official/avatars (official_assets.py).

const VOICES = {
  colin: K.color('bakelite'), gemma: K.color('bakelite'), alexis: K.color('led'), brittany: K.color('led'),
  haley: K.color('brass'), kit: K.color('brass'), sean: K.color('brass'), sienna: K.color('brass'),
  kai: K.color('glass'), miles: K.color('glass'), cliff: K.color('glass'), brooke: K.color('glass'),
  meena: K.color('fuchsia'), bree: K.color('fuchsia'), cole: K.color('clay'), hannah: K.color('clay'), heather: K.color('phosphor'),
}

function mask(el) {
  const s = document.createElement('span')
  while (el.firstChild) s.appendChild(el.firstChild)
  const ln = document.createElement('div')
  ln.className = 'ln'
  ln.appendChild(s)
  el.appendChild(ln)
  return s
}

function build(v) {
  const voice = String(v.voice || 'kai').trim().toLowerCase()
  const color = v.color ? K.color(v.color) : (VOICES[voice] || K.color('glass'))
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="card-glass">
      <div id="tile"><div class="grad"></div><img id="obj" alt=""><div class="noise"></div></div>
      <div id="name"></div>
      <div id="desc"><b id="d1"></b> <span id="d2"></span></div>
      <div id="player">
        <div id="play"><svg viewBox="0 0 22 22"><path d="M3 1.5 L20 11 L3 20.5 Z" style="fill: var(--off-black)"/></svg></div>
        <div id="track"><div id="fill"></div><div id="head"></div></div>
      </div>
    </div>`)
  const card = K.$('#card')
  K.$('#tile .grad').style.background = `linear-gradient(180deg, ${color} 0%, ${color} 55%, ${K.color('off_white')} 100%)`
  K.$('#fill').style.background = color
  K.$('#head').style.background = color
  K.$('#obj').src = v.avatar || `assets/official/avatars/${voice}.png`
  const name = v.name || voice.charAt(0).toUpperCase() + voice.slice(1)
  K.text('#name', name)
  const words = String(v.descriptor || '').trim().split(/\s+/)
  K.text('#d1', words[0] || '')
  K.text('#d2', words.slice(1).join(' '))
  if (!v.descriptor) K.$('#desc').remove()
  K.fit('#name', 556)
  if (v.descriptor) K.fit('#desc', 556)
  const nameLine = mask(K.$('#name'))
  const descLine = v.descriptor ? mask(K.$('#desc')) : null

  // size and place: the card is built at Figma's master size and scaled
  const scale = Number(v.scale) > 0 ? Number(v.scale) : 1
  card.style.transform = `scale(${scale})`
  const w = 644 * scale, h = card.offsetHeight * scale
  if (K.vertical) {
    const s = K.SAFE
    card.style.left = (s.left + (s.right - s.left - w) / 2) + 'px'
    card.style.top = K.cardTop(v, h) + 'px'
  } else {
    card.style.left = v.x + 'px'
    card.style.top = (v.y === '' || v.y == null ? (1080 - h) / 2 : Number(v.y)) + 'px'
  }

  const T = Number(v.seconds)
  const track = 473
  const tl = gsap.timeline({ paused: true })
  tl.fromTo(card, { opacity: 0, y: 60 }, { opacity: 1, y: 0, duration: 0.8, ease: K.EASE.out }, 0)
  tl.fromTo('#tile .grad', { opacity: 0 }, { opacity: 1, duration: 0.6, ease: K.EASE.soft }, 0.15)
  tl.fromTo('#obj', { opacity: 0, y: 26, scale: 0.94 }, { opacity: 1, y: 0, scale: 1, duration: 0.9, ease: K.EASE.out }, 0.35)
  tl.fromTo(nameLine, { yPercent: 110 }, { yPercent: 0, duration: 0.7, ease: K.EASE.out }, 0.5)
  if (descLine) tl.fromTo(descLine, { yPercent: 110 }, { yPercent: 0, duration: 0.6, ease: K.EASE.out }, 0.62)
  tl.fromTo('#player', { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.5, ease: K.EASE.out }, 0.75)
  // Active=On: the progress fill and playhead move along the track while the card holds
  const play = Number(v.progress) !== 0
  if (play) {
    const t0 = 1.0, t1 = Math.max(t0 + 0.5, T - 0.7)
    tl.fromTo('#fill', { width: 0 }, { width: track, duration: t1 - t0, ease: 'none' }, t0)
    tl.fromTo('#head', { left: 0, opacity: 1 }, { left: track, duration: t1 - t0, ease: 'none' }, t0)
  } else {
    K.$('#fill').remove(); K.$('#head').remove()
  }
  tl.to(card, { opacity: 0, y: -20, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}
