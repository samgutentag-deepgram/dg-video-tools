// chapter-card: a dark band with a big chapter number rolling up and the chapter title
// wiping in beside it (16:9) or under it (9:16). Shared by index.html and vertical.html.
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="band" class="abs" data-bg="panel"></div>
    <div id="wrap" class="abs">
      <div id="numbox"><div id="num" data-c="accent"></div></div>
      <div id="text">
        <div id="label" data-c="muted"></div>
        <div id="titlebox"><div id="title" data-c="ink"></div></div>
        <div id="rule" data-bg="accent"></div>
      </div>
    </div>`)
  K.text('#num', v.number)
  K.text('#label', v.label)
  K.text('#title', v.title)
  if (!v.label) K.$('#label').remove()
  K.fit('#title', K.vertical ? 840 : 1100, K.vertical ? 380 : 240)
  K.$('#band').style.opacity = v.band_opacity
  K.theme(v)
  // center the band on the content
  const wrap = K.$('#wrap')
  const band = K.$('#band')
  if (K.vertical) {
    wrap.style.top = (Number(v.center_y) - wrap.offsetHeight / 2) + 'px'
    band.style.top = (Number(v.center_y) - wrap.offsetHeight / 2 - 70) + 'px'
    band.style.height = (wrap.offsetHeight + 140) + 'px'
  } else {
    wrap.style.top = (540 - wrap.offsetHeight / 2) + 'px'
    band.style.top = (540 - wrap.offsetHeight / 2 - 80) + 'px'
    band.style.height = (wrap.offsetHeight + 160) + 'px'
  }

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  tl.fromTo(band, { scaleY: 0 }, { scaleY: 1, duration: 0.35, ease: 'power3.out' }, 0)
  tl.fromTo('#num', { yPercent: 100 }, { yPercent: 0, duration: 0.55, ease: 'power4.out' }, 0.2)
  tl.fromTo('#label', { opacity: 0, x: -20 }, { opacity: 1, x: 0, duration: 0.3 }, 0.35)
  tl.fromTo('#title', { yPercent: 110 }, { yPercent: 0, duration: 0.5, ease: 'power3.out' }, 0.4)
  tl.fromTo('#rule', { scaleX: 0 }, { scaleX: 1, duration: 0.5, ease: 'power3.inOut' }, 0.6)
  tl.to('#num', { yPercent: -100, duration: 0.35, ease: 'power3.in' }, T - 0.55)
  tl.to('#title', { yPercent: -110, duration: 0.35, ease: 'power3.in' }, T - 0.5)
  tl.to(['#label', '#rule'], { opacity: 0, duration: 0.2 }, T - 0.45)
  tl.to(band, { scaleY: 0, duration: 0.3, ease: 'power3.in' }, T - 0.3)
  return tl
}
