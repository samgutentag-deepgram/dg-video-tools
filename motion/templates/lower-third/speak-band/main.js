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
  if (Number(v.rock) !== 1) K.$('#rock').remove()
  if (v.slab) K.$('#slab img').src = v.slab
  else K.$('#slab').remove()

  // the globe is not part of the band, so the band does not crop it; the clip box ends at the band's
  // bottom edge the way the frame's bottom edge crops it in Figma
  const clip = K.$('#globeclip')
  clip.style.left = '0px'
  clip.style.width = K.W + 'px'
  clip.style.top = (top - 400) + 'px'
  clip.style.height = (400 + 182) + 'px'
  clip.style.overflow = 'hidden'
  if (v.globe) { K.$('#globe').src = v.globe; place('#globe', [L.globe[0], 400 + L.globe[1]]) }
  else clip.remove()

  K.text('#name > span', v.name)
  K.text('#title', v.title)
  K.text('#company', v.company)
  if (!v.title || !v.company) K.$('#meta .sep').remove()
  if (!v.title) K.$('#title').remove()
  if (!v.company) K.$('#company').remove()
  if (!v.title && !v.company) K.$('#meta').remove()
  K.fit('#name > span', L.textMax)
  if (K.$('#meta')) K.fit('#meta > span', L.textMax)

  const T = Number(v.seconds)
  const lines = K.$$('#text > .ln > span')
  const props = ['#slab', '#globe'].filter(s => K.$(s))
  const tl = gsap.timeline({ paused: true })
  // in: the band rises from below its bottom edge, the props settle a beat later, the lines follow
  tl.fromTo(band, { y: 182 }, { y: 0, duration: 0.8, ease: K.EASE.out }, 0)
  tl.fromTo('#fill', { scale: 1.06 }, { scale: 1, duration: T, ease: 'none' }, 0)
  if (K.$('#rock')) tl.fromTo('#rock', { y: 60, opacity: 0 }, { y: 0, opacity: 1, duration: 0.9, ease: K.EASE.out }, 0.15)
  if (props.length) tl.fromTo(props, { y: 120 }, { y: 0, duration: 0.9, ease: K.EASE.soft, stagger: 0.08 }, 0.3)
  tl.fromTo(lines, { yPercent: 115 }, { yPercent: 0, duration: 0.7, ease: K.EASE.out, stagger: 0.1 }, 0.35)
  // out: the same moves in reverse, lines first, then the props, then the band
  tl.to(lines, { yPercent: 115, duration: 0.35, ease: K.EASE.in, stagger: 0.05 }, T - 0.8)
  if (props.length) tl.to(props, { y: 240, duration: 0.45, ease: K.EASE.in, stagger: 0.05 }, T - 0.7)
  tl.to(band, { y: 182, duration: 0.45, ease: K.EASE.in }, T - 0.5)
  return tl
}
