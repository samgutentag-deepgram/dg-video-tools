// terminal-tag lower third: a dark mono pill types the main line after a prompt,
// the second line prints under it as a comment. Shared by index.html and vertical.html.
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="lt" class="abs" data-bg="panel">
      <div id="label" data-c="muted"></div>
      <div id="l1row"><span id="prompt" data-c="accent"></span><span id="l1" data-c="ink"></span><span id="cur" data-bg="accent"></span></div>
      <div id="l2" data-c="muted"></div>
    </div>`)
  const lt = K.$('#lt')
  lt.style.left = v.x + 'px'
  K.text('#prompt', v.prompt + ' ')
  K.text('#label', v.label ? '# ' + v.label : '')
  K.text('#l2', v.line2 ? '// ' + v.line2 : '')
  if (!v.label) K.$('#label').remove()
  if (!v.line2) K.$('#l2').remove()
  const full = String(v.line1)
  // size for the full line before typing starts, so the pill never grows mid-type
  K.text('#l1', full)
  const maxW = (K.vertical ? 960 - Number(v.x) : 1300) - 120
  K.fit('#l1row', maxW)
  lt.style.width = lt.offsetWidth + 'px'
  K.text('#l1', '')
  K.theme(v)
  // y is the bottom edge, so extra rows grow upward and never leave the safe area
  lt.style.top = (Number(v.y) - lt.offsetHeight) + 'px'

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  tl.fromTo(lt, { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.25, ease: 'power2.out' }, 0)
  if (v.label) tl.fromTo('#label', { opacity: 0 }, { opacity: 1, duration: 0.01 }, 0.15)
  const st = { n: 0 }
  const typeDur = Math.min(1.1, full.length * 0.04)
  tl.to(st, { n: full.length, duration: typeDur, ease: 'none', onUpdate: () => { K.$('#l1').textContent = full.slice(0, Math.round(st.n)) } }, 0.25)
  if (v.line2) tl.fromTo('#l2', { opacity: 0 }, { opacity: 1, duration: 0.01 }, 0.4 + typeDur)
  for (let t = 0.5 + typeDur; t < T - 0.6; t += 0.5) tl.set('#cur', { opacity: 0 }, t).set('#cur', { opacity: 1 }, t + 0.25)
  // out: clear the line like ctrl+u, then the pill drops
  tl.to(st, { n: 0, duration: 0.2, ease: 'none', onUpdate: () => { K.$('#l1').textContent = full.slice(0, Math.round(st.n)) } }, T - 0.5)
  tl.to(lt, { opacity: 0, y: 20, duration: 0.25, ease: 'power2.in' }, T - 0.28)
  return tl
}
