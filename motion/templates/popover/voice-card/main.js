// voice-card pop-over: the deepgram.com agent card, from Mac's design review (frame 16). The tile
// fades in with the voice color, the avatar settles a beat later, the name and the accent line sweep
// in, then the play button. Avatars and tile colors come from brand/official/avatars (official_assets.py).
// A voice with no official avatar gets an official artifact instead, picked by its name, so the same
// voice always shows the same one. With clip_seconds set, the timeline bar fills over exactly the
// played clip, starting clip_start into the card.

const VOICES = {
  colin: K.color('bakelite'), gemma: K.color('bakelite'), alexis: K.color('led'), brittany: K.color('led'),
  haley: K.color('brass'), kit: K.color('brass'), sean: K.color('brass'), sienna: K.color('brass'),
  kai: K.color('glass'), miles: K.color('glass'), cliff: K.color('glass'), brooke: K.color('glass'),
  meena: K.color('fuchsia'), bree: K.color('fuchsia'), cole: K.color('clay'), hannah: K.color('clay'), heather: K.color('phosphor'),
}

// the card at the website's size (432 wide), placed and scaled; returns the timeline
const AVATARS = ['alexis', 'bree', 'brittany', 'brooke', 'cliff', 'cole', 'colin', 'gemma', 'haley', 'hannah',
  'heather', 'kai', 'kit', 'meena', 'miles', 'sean', 'sienna']
const ARTIFACTS = ['globe', 'block', 'soundbar'].flatMap(s =>
  ['aluminium', 'bakelite', 'clay', 'copper', 'glass', 'paper', 'stone', 'vinyl'].map(m => `artifact-${s}-${m}`))

// the official avatar, or an artifact picked by the voice name (the same name, the same artifact)
function avatarFor(voice) {
  if (AVATARS.includes(voice)) return `assets/official/avatars/${voice}.png`
  let h = 0
  for (const c of voice) h = (h * 31 + c.charCodeAt(0)) >>> 0
  return `assets/official/artifacts/${ARTIFACTS[h % ARTIFACTS.length]}.png`
}

function voiceCard(v, opts) {
  const voice = String(v.voice || opts.voice).trim().toLowerCase()
  const color = v.color ? K.color(v.color) : (VOICES[voice] || K.color('glass'))
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="dg-card">
      <div id="tile"><div class="grad"></div><img id="obj" alt=""><div class="noise"></div></div>
      <div id="words"><div id="name" class="display"></div><div id="desc"><b id="d1"></b> <span id="d2"></span></div></div>
      <div id="player"><div id="play">${K.icon('play')}</div><div id="track"><div id="fill"></div></div></div>
    </div>`)
  const card = K.$('#card')
  K.$('#tile .grad').style.background = `linear-gradient(180deg, ${color} 0%, ${color} 55%, ${K.color('off_white')} 100%)`
  K.$('#obj').src = v.avatar || avatarFor(voice)
  if (!v.avatar && !AVATARS.includes(voice)) K.$('#obj').classList.add('artifact')
  K.text('#name', opts.name || voice.charAt(0).toUpperCase() + voice.slice(1))
  const words = String(opts.descriptor || '').trim().split(/\s+/)
  K.text('#d1', words[0] || '')
  K.text('#d2', words.slice(1).join(' '))
  if (!opts.descriptor) K.$('#desc').remove()
  K.fit('#name', 384)
  if (opts.descriptor) K.fit('#desc', 384)
  const timeline = Number(v.timeline) === 1
  if (!timeline) K.$('#track').remove()

  const scale = Number(v.scale) > 0 ? Number(v.scale) : 1
  card.style.transform = `scale(${scale})`
  const w = 432 * scale, h = card.offsetHeight * scale
  if (K.vertical) {
    const s = K.SAFE
    card.style.left = (s.left + (s.right - s.left - w) / 2) + 'px'
    card.style.top = K.cardTop(v, h) + 'px'
  } else {
    card.style.left = v.x + 'px'
    card.style.top = v.y + 'px'
  }

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  tl.fromTo(card, { opacity: 0 }, { opacity: 1, duration: 0.5, ease: 'power1.out' }, 0)
  tl.fromTo('#tile .grad', { opacity: 0 }, { opacity: 1, duration: 0.6, ease: K.EASE.soft }, 0.1)
  tl.fromTo('#obj', { opacity: 0, y: 16, scale: 0.95 }, { opacity: 1, y: 0, scale: 1, duration: 0.9, ease: K.EASE.out }, 0.3)
  K.sweep(tl, ['#name', '#desc'].filter(s => K.$(s)), 0.45)
  tl.fromTo('#player', { opacity: 0 }, { opacity: 1, duration: 0.4, ease: 'power1.out' }, 0.75)
  if (timeline) {
    // with a clip: exactly its length from when it starts; without: while the card holds
    const clip = Number(v.clip_seconds) || 0
    const t0 = clip > 0 ? Number(v.clip_start) || 1.0 : 1.0
    const t1 = clip > 0 ? t0 + clip : Math.max(t0 + 0.5, T - 0.7)
    tl.fromTo('#fill', { scaleX: 0 }, { scaleX: 1, duration: t1 - t0, ease: 'none' }, t0)
  }
  tl.to(card, { opacity: 0, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}

function build(v) {
  return voiceCard(v, { voice: 'kai', name: v.name, descriptor: v.descriptor })
}
