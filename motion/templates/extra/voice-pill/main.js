// voice-pill: the Speak 2026 voice name pill ("Agent", 2717:6140). A round icon in the voice color with
// the official avatar overflowing it, then the voice name in Azeret Mono caps, on the official
// name-pill glass. Built at Figma size (191x77) and scaled.

const VOICES = {
  colin: '#FA8100', gemma: '#FA8100', alexis: '#7F39FF', brittany: '#7F39FF',
  haley: '#F7F300', kit: '#F7F300', sean: '#F7F300', sienna: '#F7F300',
  kai: '#00B2FF', miles: '#00B2FF', cliff: '#00B2FF', brooke: '#00B2FF',
  meena: '#E042FF', bree: '#E042FF', cole: '#EB2A2E', hannah: '#EB2A2E', heather: '#7CD941',
}

function build(v) {
  const voice = String(v.voice || 'colin').trim().toLowerCase()
  const color = v.color ? K.color(v.color) : (VOICES[voice] || '#FA8100')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="pill" class="pill-glass"><div id="icon"><img id="obj" alt=""></div><div id="label"></div></div>`)
  const pill = K.$('#pill')
  K.$('#icon').style.background = `linear-gradient(180deg, ${color} 0%, ${color} 55%, #FCFAF8 100%)`
  K.$('#obj').src = v.avatar || `assets/official/avatars/${voice}.png`
  K.text('#label', v.label || voice)
  const scale = Number(v.scale) > 0 ? Number(v.scale) : 1
  pill.style.transform = `scale(${scale})`
  const w = pill.offsetWidth * scale, h = pill.offsetHeight * scale
  if (K.vertical) {
    const s = K.SAFE
    pill.style.left = (s.left + (s.right - s.left - w) / 2) + 'px'
    pill.style.top = (Number(v.center_y) - h / 2) + 'px'
  } else {
    pill.style.left = v.x + 'px'
    pill.style.top = v.y + 'px'
  }
  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  tl.fromTo(pill, { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 0.7, ease: K.EASE.out }, 0)
  tl.fromTo('#obj', { opacity: 0, scale: 0.8 }, { opacity: 1, scale: 1, duration: 0.7, ease: K.EASE.out }, 0.2)
  tl.fromTo('#label', { opacity: 0, x: -10 }, { opacity: 1, x: 0, duration: 0.6, ease: K.EASE.out }, 0.3)
  tl.to(pill, { opacity: 0, y: -14, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}
