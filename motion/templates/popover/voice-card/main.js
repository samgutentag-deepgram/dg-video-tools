// voice-card pop-over: the Speak 2026 voice agent card. The tile fades in with the voice color, the
// avatar settles a beat later, the name and descriptor rise as whole lines, then the progress fill
// plays along the track. Avatars and tile colors come from brand/official/avatars (official_assets.py).

const VOICES = {
  colin: '#FA8100', gemma: '#FA8100', alexis: '#7F39FF', brittany: '#7F39FF',
  haley: '#F7F300', kit: '#F7F300', sean: '#F7F300', sienna: '#F7F300',
  kai: '#00B2FF', miles: '#00B2FF', cliff: '#00B2FF', brooke: '#00B2FF',
  meena: '#E042FF', bree: '#E042FF', cole: '#EB2A2E', hannah: '#EB2A2E', heather: '#7CD941',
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
  const color = v.color ? K.color(v.color) : (VOICES[voice] || '#00B2FF')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="card-glass">
      <div id="tile"><div class="grad"></div><img id="obj" alt=""><div class="noise"></div></div>
      <div id="name"></div>
      <div id="desc"><b id="d1"></b> <span id="d2"></span></div>
      <div id="player">
        <div id="play"><svg viewBox="0 0 22 22"><path d="M3 1.5 L20 11 L3 20.5 Z" fill="#1D1D1D"/></svg></div>
        <div id="track"><div id="fill"></div><div id="head"></div></div>
      </div>
    </div>`)
  const card = K.$('#card')
  K.$('#tile .grad').style.background = `linear-gradient(180deg, ${color} 0%, ${color} 55%, #FCFAF8 100%)`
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
    card.style.top = (Number(v.top_y) > 0 ? Number(v.top_y) : Number(v.center_y) - h / 2) + 'px'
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
