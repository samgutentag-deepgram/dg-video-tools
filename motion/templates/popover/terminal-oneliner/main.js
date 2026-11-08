// terminal-oneliner pop-over: a one-line terminal glitches in, types the command,
// prints one result line, and a "copied" chip flashes. Not code: one command to run.
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="abs" data-bg="panel">
      <div id="ghostA" class="ghost"></div><div id="ghostB" class="ghost"></div>
      <div id="head"><span class="d"></span><span class="d"></span><span class="d"></span><span id="ttl" data-c="muted"></span>
        <span id="chip" data-bg="accent" data-c="off_black"></span></div>
      <div id="line"><span id="prompt" data-c="accent"></span><span id="cmd" data-c="ink"></span><span id="cur" data-bg="accent"></span></div>
      <div id="out" data-c="ok_color"></div>
    </div>`)
  const card = K.$('#card')
  card.style.width = (K.vertical ? 895 : Number(v.width)) + 'px'
  const cmd = String(v.command)
  K.text('#prompt', v.prompt + ' ')
  K.text('#ttl', v.window_title)
  K.text('#chip', v.chip)
  K.text('#out', v.output)
  if (!v.output) K.$('#out').remove()
  if (!v.chip) K.$('#chip').remove()
  K.text('#cmd', cmd)
  K.fit('#line', card.clientWidth - 110)
  if (v.output) K.fit('#out', card.clientWidth - 110)
  K.text('#cmd', '')
  K.theme(v)
  K.place(card, v)

  const T = Number(v.seconds)
  const g = Number(v.glitch)
  const r = K.rng(21)
  const tl = gsap.timeline({ paused: true })
  tl.set(card, { opacity: 0 }, 0)
  // glitch in: a few hard frames of offset color ghosts, then it settles
  if (g > 0) {
    for (let k = 0; k < 4; k++) {
      const t = 0.03 + k * 0.04
      tl.set(card, { opacity: 1, x: (r() - 0.5) * 40 * g, skewX: (r() - 0.5) * 10 * g }, t)
      tl.set('#ghostA', { opacity: 0.7, x: -14 * g * r() }, t)
      tl.set('#ghostB', { opacity: 0.7, x: 14 * g * r() }, t)
    }
    tl.set(card, { x: 0, skewX: 0 }, 0.2)
    tl.set(['#ghostA', '#ghostB'], { opacity: 0 }, 0.2)
  } else {
    tl.to(card, { opacity: 1, duration: 0.2 }, 0)
  }
  const st = { n: 0 }
  const typeDur = Math.min(1.0, cmd.length * 0.035)
  tl.to(st, { n: cmd.length, duration: typeDur, ease: 'none', onUpdate: () => { K.$('#cmd').textContent = cmd.slice(0, Math.round(st.n)) } }, 0.3)
  const t1 = 0.4 + typeDur
  if (v.output) tl.fromTo('#out', { opacity: 0 }, { opacity: 1, duration: 0.01 }, t1 + 0.25)
  if (v.chip) tl.fromTo('#chip', { opacity: 0, scale: 0.6 }, { opacity: 1, scale: 1, duration: 0.25, ease: 'back.out(2.5)' }, t1 + 0.6)
  for (let t = t1; t < T - 0.4; t += 0.5) tl.set('#cur', { opacity: 0 }, t).set('#cur', { opacity: 1 }, t + 0.25)
  // glitch out
  tl.set(card, { x: 12 * g, skewX: -6 * g }, T - 0.2)
  tl.set(card, { x: -18 * g, skewX: 4 * g, opacity: 0.6 }, T - 0.13)
  tl.set(card, { opacity: 0 }, T - 0.06)
  return tl
}
