// terminal-oneliner pop-over: a glass terminal window lifts in, types one command (the only typed
// text in the category, as intro/glass-terminal does), prints one result, and a glass pill settles.

// Shared by the pop-overs (copied into each main.js so a template stands alone).
// material: every card is the official card glass now. The old paper look was our own limestone,
// not an official material, so look = paper falls back to glass and old settings keep working.
function material(card, v, def) {
  card.classList.add('glass')
  return 'glass'
}
// Break an element's text into its laid-out lines, one .ln > span per line, so whole lines
// can rise through a mask. Call after the element has its final width and font size.
function lines(el) {
  // a line break in the text (\n) starts a new row; the rest wraps as before
  const paras = String(el.textContent).split('\n')
  el.textContent = ''
  const spans = []
  paras.forEach((p, n) => {
    if (n) el.appendChild(document.createElement('br'))
    p.split(/\s+/).filter(Boolean).forEach((w, i) => {
      if (i) el.appendChild(document.createTextNode(' '))
      const s = document.createElement('span')
      s.textContent = w
      el.appendChild(s)
      spans.push(s)
    })
  })
  const rows = []
  spans.forEach(s => {
    const r = rows[rows.length - 1]
    if (r && Math.abs(r.top - s.offsetTop) < 4) r.words.push(s.textContent)
    else rows.push({ top: s.offsetTop, words: [s.textContent] })
  })
  el.textContent = ''
  return rows.map(r => {
    const ln = document.createElement('div')
    ln.className = 'ln'
    const s = document.createElement('span')
    s.textContent = r.words.join(' ')
    ln.appendChild(s)
    el.appendChild(ln)
    return s
  })
}

function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="abs">
      <div id="head"><span class="d"></span><span class="d"></span><span class="d"></span><span id="ttl" class="sub"></span>
        <span id="chip"></span></div>
      <div id="line"><span id="prompt"></span><span id="cmd"></span><span id="cur"></span></div>
      <div id="out" class="sub" data-c="ok_color"></div>
    </div>`)
  const card = K.$('#card')
  material(card, v, 'glass')
  card.style.width = (K.vertical ? 895 : Number(v.width)) + 'px'
  const inner = card.clientWidth - 100
  let cmd = String(v.command)
  K.text('#prompt', v.prompt)
  if (!v.prompt) K.$('#prompt').remove()
  K.text('#ttl', v.window_title)
  K.text('#chip', v.chip)
  K.text('#out', v.output)
  if (!v.output) K.$('#out').remove()
  if (!v.chip) K.$('#chip').remove()
  K.text('#cmd', cmd)
  const line = K.$('#line')
  let size = K.fit(line, inner - 40)  // room for the cursor
  if (size < 30) {
    // too long for one line at a readable size: wrap it instead
    size = 30
    cmd = wrapAtSpaces(line, cmd, inner - 40)
  }
  if (v.output) {
    const out = K.$('#out')
    out.style.fontSize = Math.min(30, Math.round(size * 0.68)) + 'px'
    K.fit(out, inner, 0, 18)
    // still too long at the floor: wrap it rather than shrink it out of reach
    if (out.getBoundingClientRect().width > inner + 1) Object.assign(out.style, { whiteSpace: 'pre-wrap', wordBreak: 'break-all' })
  }
  // hold the full height, so the card does not grow while the command types
  card.style.height = card.offsetHeight + 'px'
  K.text('#cmd', '')
  K.theme(v)
  K.place(card, v)

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  // an official prop behind the corner: v.prop by name, `auto` picks by v.prop_seed, '' for none
  K.cornerProp(card, v, tl)
  tl.fromTo(card, { opacity: 0, y: 60, scale: 0.97 }, { opacity: 1, y: 0, scale: 1, duration: 0.8, ease: K.EASE.out }, 0)
  // type the command, a character every 35 ms, capped at 1.2 s for long commands
  const t0 = 0.5
  const typeDur = Math.min(1.2, cmd.length * 0.035)
  const st = { n: 0 }
  const typed = K.$('#cmd')
  tl.to(st, { n: cmd.length, duration: typeDur, ease: 'none', onUpdate: () => { typed.textContent = cmd.slice(0, Math.round(st.n)) } }, t0)
  const t1 = t0 + typeDur + 0.25
  if (v.output) tl.fromTo('#out', { opacity: 0, y: 8 }, { opacity: 1, y: 0, duration: 0.5, ease: K.EASE.out }, t1)
  if (v.chip) tl.fromTo('#chip', { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.7, ease: K.EASE.out }, t1 + 0.35)
  // the cursor blinks while it waits, holds steady while typing
  for (let t = 0; t < T - 0.5; t += 0.5) {
    const typing = t >= t0 && t < t0 + typeDur
    tl.set('#cur', { opacity: typing || Math.round(t * 2) % 2 === 0 ? 1 : 0 }, t)
  }
  tl.to(card, { opacity: 0, y: -20, duration: 0.4, ease: K.EASE.in }, T - 0.45)
  return tl
}

// Break a long command only at its spaces, so a flag like --version never splits at its
// hyphens: the line breaks are written into the text and the line stops wrapping on its own.
// A single word wider than the card still falls back to breaking anywhere.
function wrapAtSpaces(line, cmd, maxW) {
  line.style.fontSize = '30px'
  line.style.whiteSpace = 'pre'
  const range = document.createRange()
  const width = () => { range.selectNodeContents(line); return range.getBoundingClientRect().width }
  const lines = []
  let cur = ''
  for (const word of cmd.split(' ')) {
    const trial = cur ? cur + ' ' + word : word
    K.text('#cmd', [...lines, trial].join('\n'))
    if (cur && width() > maxW + 1) { lines.push(cur); cur = word } else cur = trial
  }
  const wrapped = [...lines, cur].join('\n')
  K.text('#cmd', wrapped)
  if (width() <= maxW + 1) return wrapped
  Object.assign(line.style, { whiteSpace: 'pre-wrap', wordBreak: 'break-all' })
  K.text('#cmd', cmd)
  return cmd
}
