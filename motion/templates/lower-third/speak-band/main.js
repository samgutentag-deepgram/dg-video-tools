// speak-band lower third, Mac's Speak 2026 direction: a full-width band of Voice Texture rises from
// the bottom, the props settle into it a beat later, the name and the mono line rise out of their
// masks as whole lines, then everything reverses out. Shared by index.html (16:9) and vertical.html (9:16).
//
// Prop positions come from Figma (node 3980:764), relative to the band's top-left corner: the rock and
// the sound bar from their rotated boxes' centers (the bar 22 px higher, matched to Figma's render),
// the globe from its box. The 9:16
// frame is narrower, so its props move right to clear the name; Figma has no 9:16 version.
const LAYOUT = {
  wide: { rock: [1288.33, -49], slab: [767, -239], globe: [1288, 51], textMax: 640 },
  tall: { rock: [600, -49], slab: [500, -239], globe: [862, 51], textMax: 450 },
}

function build(v) {
  if (K.vertical) K.root.classList.add('v')
  const L = K.vertical ? LAYOUT.tall : LAYOUT.wide
  const bottom = Number(v.y)
  const top = bottom - 182
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="band" class="abs">
      <div id="fill"></div>
      <div id="rock"><div class="turn"><div class="crop"><img alt="" src="assets/official/paper/paper-shape-rock-sheet-a.png"></div></div></div>
      <div id="slab"><img alt=""></div>
      <div id="text">
        <div id="name" class="ln"><span></span></div>
        <div id="meta" class="ln"><span><span id="title"></span><span class="sep">•</span><span id="company"></span></span></div>
      </div>
    </div>
    <div id="globeclip" class="abs"><img id="globe" class="abs" alt=""></div>`)
  const band = K.$('#band')
  band.style.top = top + 'px'
  K.$('#fill').style.backgroundImage = `url("assets/textures/${v.texture || 'd-pink'}-wide.png")`
  const place = (sel, [x, y]) => { const el = K.$(sel); el.style.left = x + 'px'; el.style.top = y + 'px'; return el }
  place('#rock', L.rock)
  place('#slab', L.slab)
  // rock: 1 = the Figma rock (a crop of the paper-shape sheet), 0 or empty = none, or any official
  // paper shape or prop by name (rock-a6, column-02 ...), multiplied over the fill the same way
  const rockv = String(v.rock == null ? '1' : v.rock).trim()
  if (rockv === '0' || rockv === '' || rockv === 'none') K.$('#rock').remove()
  else if (rockv !== '1') {
    const src = K.prop(rockv === 'auto' ? 'auto:rock' : rockv, v.prop_seed, 3)
    K.$('#rock').innerHTML = `<div class="turn"><img alt="" src="${src}" style="width: 560px; max-width: none;"></div>`
  }
  // props by name (soundbar-stone, globe-copper ...), a path, or auto (auto picks a sound bar for the
  // slab and a globe for the globe, by prop_seed); empty for none
  const slab = K.prop(v.slab === 'auto' ? 'auto:soundbar' : v.slab, v.prop_seed, 1)
  const globe = K.prop(v.globe === 'auto' ? 'auto:globe' : v.globe, v.prop_seed, 2)
  if (slab) K.$('#slab img').src = slab
  else K.$('#slab').remove()

  // the globe is not part of the band, so the band does not crop it; the clip box ends at the band's
  // bottom edge the way the frame's bottom edge crops it in Figma
  const clip = K.$('#globeclip')
  clip.style.left = '0px'
  clip.style.width = K.W + 'px'
  clip.style.top = (top - 400) + 'px'
  clip.style.height = (400 + 182) + 'px'
  clip.style.overflow = 'hidden'
  if (globe) { K.$('#globe').src = globe; place('#globe', [L.globe[0], 400 + L.globe[1]]) }
  else clip.remove()

  K.text('#name > span', v.name)
  K.text('#title', v.title)
  K.text('#company', v.company)
  if (!v.title || !v.company) K.$('#meta .sep').remove()
  if (!v.title) K.$('#title').remove()
  if (!v.company) K.$('#company').remove()
  if (!v.title && !v.company) K.$('#meta').remove()
  // Long text: shrink to a floor first, then wrap onto a second line (balanced) inside the column
  const maxW = Number(v.width) > 0 ? Math.min(Number(v.width), L.textMax) : L.textMax
  const fitOrWrap = (sel, floor) => {
    const el = K.$(sel)
    K.fit(el, maxW, 0, floor)
    if (el.getBoundingClientRect().width > maxW + 1) {
      // two lines: a normal line height and no cap trim, so the lines and the next row don't overlap
      Object.assign(el.style, { whiteSpace: 'normal', width: maxW + 'px', lineHeight: '1', textBox: 'none' })
      Object.assign(el.parentElement.style, { paddingBottom: '0.06em', marginBottom: '0.12em' })
    }
  }
  fitOrWrap('#name > span', K.vertical ? 46 : 50)
  if (K.$('#meta')) fitOrWrap('#meta > span', 20)
  // two-line text needs a taller band: grow it upward from the bottom edge
  const need = K.$('#text').offsetHeight + 70
  if (need > 182) {
    const extra = need - 182
    band.style.height = need + 'px'
    band.style.top = (top - extra) + 'px'
    K.$('#fill').style.top = (-461 + extra / 2) + 'px'
    clip.style.top = (top - extra - 400) + 'px'
    clip.style.height = (400 + 182 + extra) + 'px'
    for (const sel of ['#rock', '#slab']) { const el = K.$(sel); if (el) el.style.top = (parseFloat(el.style.top) + extra) + 'px' }
    if (globe) K.$('#globe').style.top = (400 + L.globe[1]) + 'px'
  }

  const T = Number(v.seconds)
  const lines = K.$$('#text > .ln > span')
  const props = ['#slab', '#globe'].filter(s => K.$(s))
  const bandH = band.offsetHeight
  const tl = gsap.timeline({ paused: true })
  // in: the band rises from below its bottom edge, the props settle a beat later, the lines follow
  tl.fromTo(band, { y: bandH }, { y: 0, duration: 0.8, ease: K.EASE.out }, 0)
  tl.fromTo('#fill', { scale: 1.06 }, { scale: 1, duration: T, ease: 'none' }, 0)
  if (K.$('#rock')) tl.fromTo('#rock', { y: 60, opacity: 0 }, { y: 0, opacity: 1, duration: 0.9, ease: K.EASE.out }, 0.15)
  if (props.length) tl.fromTo(props, { y: 120 }, { y: 0, duration: 0.9, ease: K.EASE.soft, stagger: 0.08 }, 0.3)
  tl.fromTo(lines, { yPercent: 115 }, { yPercent: 0, duration: 0.7, ease: K.EASE.out, stagger: 0.1 }, 0.35)
  // out: the same moves in reverse, lines first, then the props, then the band
  tl.to(lines, { yPercent: 115, duration: 0.35, ease: K.EASE.in, stagger: 0.05 }, T - 0.8)
  if (props.length) tl.to(props, { y: 240, duration: 0.45, ease: K.EASE.in, stagger: 0.05 }, T - 0.7)
  tl.to(band, { y: bandH, duration: 0.45, ease: K.EASE.in }, T - 0.5)
  return tl
}
