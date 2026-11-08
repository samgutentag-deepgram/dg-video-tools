// quote-card pop-over: an off-white editorial card, a big fuchsia quote mark, the quote
// arrives word by word, the attribution follows in mono.
function build(v) {
  if (K.vertical) K.root.classList.add('v')
  K.root.insertAdjacentHTML('afterbegin', `
    <div id="card" class="abs" data-bg="paper">
      <div id="mark" data-c="accent">“</div>
      <div id="quote" data-c="paper_ink"></div>
      <div id="who"><span id="rule" data-bg="accent"></span><span id="attr" data-c="paper_ink"></span></div>
    </div>`)
  const card = K.$('#card')
  card.style.width = (K.vertical ? 895 : Number(v.width)) + 'px'
  K.text('#quote', v.quote)
  K.text('#attr', v.attribution)
  K.fit('#quote', card.clientWidth - 110, K.vertical ? 620 : 420)
  const words = K.split('#quote', 'words')
  K.theme(v)
  K.place(card, v)

  const T = Number(v.seconds)
  const tl = gsap.timeline({ paused: true })
  tl.fromTo(card, { opacity: 0, rotation: 4, y: 50 }, { opacity: 1, rotation: -1.5, y: 0, duration: 0.45, ease: 'back.out(1.5)' }, 0)
  tl.fromTo('#mark', { scale: 0, rotation: -30 }, { scale: 1, rotation: 0, duration: 0.4, ease: 'back.out(2.2)' }, 0.15)
  const per = Math.min(0.08, 1.2 / Math.max(1, words.length))
  tl.fromTo(words, { opacity: 0, y: 14 }, { opacity: 1, y: 0, duration: 0.25, ease: 'power2.out', stagger: per }, 0.3)
  const after = 0.3 + words.length * per + 0.15
  tl.fromTo('#rule', { scaleX: 0 }, { scaleX: 1, duration: 0.3, ease: 'power2.out' }, after)
  tl.fromTo('#attr', { opacity: 0 }, { opacity: 1, duration: 0.3 }, after + 0.1)
  tl.to(card, { opacity: 0, y: 30, rotation: 1, duration: 0.3, ease: 'power2.in' }, T - 0.32)
  return tl
}
