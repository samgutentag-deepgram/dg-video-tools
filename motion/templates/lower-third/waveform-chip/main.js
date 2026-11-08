// waveform-chip lower third: a rounded chip with a live "speaking" meter beside the name.
// Shared by index.html (16:9) and vertical.html (9:16).
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  const n = Math.max(3, Math.min(9, Number(v.bars) || 5))
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="lt" class="abs" data-bg="panel">
      <div id="meter">${'<i data-bg="accent"></i>'.repeat(n)}</div>
      <div id="txt">
        <div id="label" data-c="accent"></div>
        <div id="l1" data-c="ink"></div>
        <div id="l2" data-c="muted"></div>
      </div>
    </div>`)
  const lt = K.$('#lt')
  lt.style.left = v.x + 'px'
  K.text('#label', v.label)
  K.text('#l1', v.line1)
  K.text('#l2', v.line2)
  if (!v.label) K.$('#label').remove()
  if (!v.line2) K.$('#l2').remove()
  if (Number(v.mono1) === 1) K.$('#l1').classList.add('mono')
  const maxW = (K.vertical ? 960 - Number(v.x) : 1300) - 190
  K.fit('#l1', maxW)
  if (v.line2) K.fit('#l2', maxW)
  K.theme(v)
  // y is the bottom edge, so extra rows grow upward and never leave the safe area
  lt.style.top = (Number(v.y) - lt.offsetHeight) + 'px'

  const T = Number(v.seconds)
  const r = K.rng(v.seed || 5)
  const tl = gsap.timeline({ paused: true })
  tl.fromTo(lt, { clipPath: 'inset(0 100% 0 0 round 60px)' }, { clipPath: 'inset(0 0% 0 0 round 60px)', duration: 0.5, ease: 'power3.out' }, 0)
  tl.fromTo('#txt', { opacity: 0, x: -20 }, { opacity: 1, x: 0, duration: 0.4, ease: 'power2.out' }, 0.2)
  // the meter talks: each bar jumps to a new level every 0.12 s, deterministic from the seed
  const bars = K.$$('#meter i')
  for (let t = 0.1; t < T - 0.4; t += 0.12) {
    bars.forEach(b => tl.to(b, { scaleY: 0.2 + r() * 0.8, duration: 0.1, ease: 'sine.inOut' }, t))
  }
  tl.to(bars, { scaleY: 0.15, duration: 0.15 }, T - 0.45)
  tl.to('#txt', { opacity: 0, duration: 0.2 }, T - 0.45)
  tl.to(lt, { clipPath: 'inset(0 100% 0 0 round 60px)', duration: 0.35, ease: 'power3.in' }, T - 0.38)
  return tl
}
