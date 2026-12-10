// terminal-oneliner pop-over, from Mac's design review (frame 07, the right card): the review's glass
// card (.dg-card) with the window title as a mono eyebrow in the accent, then the command in Azeret
// Mono 40, typed (the only typed text in the category). No window dots. One result line and a chip
// are optional. Shared by index.html (16:9) and vertical.html (9:16).

function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="dg-card">
      <div id="head"><span id="ttl" class="dg-eyebrow" data-c="accent"></span><span id="chip"></span></div>
      <div id="line"><span id="prompt"></span><span id="cmd"></span><span id="cur"></span></div>
      <div id="out" data-c="ok_color"></div>
    </div>`)
  const card = K.$('#card')
  card.style.width = (K.vertical ? 895 : Number(v.width)) + 'px'
  const baseWidth = card.offsetWidth
  let cmd = String(v.command)
  K.text('#prompt', v.prompt ? v.prompt + ' ' : '')
  if (!v.prompt) K.$('#prompt').remove()
  // the card widens for the command (and its cursor), so it reads on one line; it keeps its right
  // edge in the top-right spot and grows to the left. Past the widest card it wraps at spaces.
  K.text('#cmd', cmd)
  const lineSize = parseFloat(getComputedStyle(K.$('#line')).fontSize)
  K.grow(card, '#line', 0, lineSize * 0.55 + 4)
  if (v.output) K.grow(card, (K.text('#out', v.output), '#out'))
  const shift = card.offsetWidth - baseWidth
  const inner = card.clientWidth - 90
  K.text('#ttl', v.window_title)
  K.text('#chip', v.chip)
  K.text('#out', v.output)
  if (!v.output) K.$('#out').remove()
  if (!v.chip) K.$('#chip').remove()
  if (!v.window_title && !v.chip) K.$('#head').remove()
  K.text('#cmd', cmd)
  const line = K.$('#line')
  const size = parseFloat(getComputedStyle(line).fontSize)
  // the cursor hangs past the text once typing is done, so it does not count toward the width
  K.$('#cur').style.display = 'none'
  // the design wraps a long command rather than shrinking it: break at spaces, keep the size
  if (textWidth(line) > inner + 1) cmd = wrapAtSpaces(line, cmd, inner, size)
  K.$('#cur').style.display = ''
  if (v.output) {
    const out = K.$('#out')
    K.fit(out, inner, 0, 18)
    // still too long at the floor: wrap it rather than shrink it out of reach
    if (textWidth(out) > inner + 1) Object.assign(out.style, { whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' })
  }
  // hold the full height, so the card does not grow while the command types
  card.style.height = card.offsetHeight + 'px'
  K.text('#cmd', '')
  K.theme(v)
  K.place(card, v)
  if (shift > 0 && !K.vertical) card.style.left = Math.max(64, parseFloat(card.style.left) - shift) + 'px'

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  // an official prop behind the corner, only when v.prop names one (Mac: no props behind cards)
  K.cornerProp(card, v, tl)
  tl.fromTo(card, { opacity: 0, x: -24 }, { opacity: 1, x: 0, duration: 0.7, ease: K.EASE.out }, 0)
  K.sweep(tl, ['#head', '#prompt'].filter(s => K.$(s)), 0.2)
  // type the command, a character every 35 ms, capped at 1.2 s for long commands
  const t0 = 0.5
  const typeDur = Math.min(1.2, cmd.length * 0.035)
  const st = { n: 0 }
  const typed = K.$('#cmd')
  tl.to(st, { n: cmd.length, duration: typeDur, ease: 'none', onUpdate: () => { typed.textContent = cmd.slice(0, Math.round(st.n)) } }, t0)
  const t1 = t0 + typeDur + 0.25
  if (v.output) K.sweep(tl, ['#out'], t1)
  if (v.chip) tl.fromTo('#chip', { opacity: 0 }, { opacity: 1, duration: 0.6, ease: K.EASE.out }, t1 + 0.3)
  // the cursor shows while the command types, then blinks twice and goes, so the still is the design
  tl.set('#cur', { opacity: 0 }, 0)
  tl.set('#cur', { opacity: 1 }, t0)
  ;[0, 1, 2, 3].forEach(i => tl.set('#cur', { opacity: i % 2 ? 1 : 0 }, t0 + typeDur + 0.25 * (i + 1)))
  tl.set('#cur', { opacity: 0 }, t0 + typeDur + 1.25)
  tl.to(card, { opacity: 0, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}

function textWidth(el) {
  const range = document.createRange()
  range.selectNodeContents(el)
  return range.getBoundingClientRect().width
}

// Break a long command only at its spaces, so a flag like --version never splits at its
// hyphens: the line breaks are written into the text and the line stops wrapping on its own.
// A single word wider than the card shrinks to a floor, then breaks anywhere.
function wrapAtSpaces(line, cmd, maxW, size) {
  line.style.whiteSpace = 'pre'
  const lines = []
  let cur = ''
  for (const word of cmd.split(' ')) {
    const trial = cur ? cur + ' ' + word : word
    K.text('#cmd', [...lines, trial].join('\n'))
    if (cur && textWidth(line) > maxW + 1) { lines.push(cur); cur = word } else cur = trial
  }
  const wrapped = [...lines, cur].join('\n')
  K.text('#cmd', wrapped)
  if (textWidth(line) <= maxW + 1) return wrapped
  K.fit(line, maxW, 0, Math.max(24, size * 0.7))
  if (textWidth(line) <= maxW + 1) return wrapped
  Object.assign(line.style, { whiteSpace: 'pre-wrap', wordBreak: 'break-all' })
  K.text('#cmd', cmd)
  return cmd
}
