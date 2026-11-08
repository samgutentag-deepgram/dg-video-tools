# Motion templates: progress

Running log for the template library build (2026-11-08). Gallery:
`motion/renders/templates/index.html` (renders are gitignored; rebuild with
`python3 motion/templates/tools/render_all.py`).

## Done

| Category | Styles | Formats | Rendered and checked |
|---|---|---|---|
| intro | waveform-sweep, kinetic-type, terminal-boot, brand-shapes, editorial-collage, minimal-line | 16:9, 3 to 4 s, music in the MOV | yes |
| outro | waveform-fade, kinetic-stack, terminal-exit, shape-frame, collage-board, minimal-card | 16:9 short + 20 s end-screen mode | yes |
| lower-third | clean-bar, bold-blocks, terminal-tag, waveform-chip, photo-circle, paper-label | 16:9 + 9:16, name / topic / link | yes |
| popover | stat-count, quote-card, link-card, terminal-oneliner, tip-warning, docs-callout | 16:9 + 9:16 | yes |
| transition | bar-wipe, glitch-cut, shape-iris, whip-streak, waveform-rise, paper-tear | 16:9, full cover at the midpoint (tools/coverage.py) | yes |
| extra | chapter-card (both), shorts-progress (9:16), follow-nudge (16:9), kinetic-number, before-after, caption-styles (9:16), thumbnail (1280x720 still) | mixed | yes |

## Findings

- **Colors set through CSS custom properties at runtime do not reach the rendered frames**
  (HyperFrames 0.8.190): text came out black. Every template paints colors with `K.theme(v)`,
  which writes inline styles onto elements tagged `data-c`, `data-bg`, `data-bd`,
  `data-fill`, `data-stroke`. Static CSS colors in a stylesheet work.
- **A static `data-duration` on the root wins over the one the script sets**, so a `seconds`
  override was ignored. Templates carry no static duration; `K.done` sets it.
- **Text fits ran before the fonts loaded**: `document.fonts.ready` resolves before an
  @font-face file even starts loading. `K.ready` loads every brand weight explicitly, then
  builds; HyperFrames waits for the late timeline registration. All previews were re-rendered
  after this fix.
- `hyperframes lint` reads only inline scripts, so each template registers
  `window.__timelines['root']` inline.
- `K.fit` measures the text with a Range, not the element box, because a full-width block
  always reports the parent's width. Anything with hidden overflow (odometer strips) is fit
  on plain text first.
- Lower thirds anchor on their bottom edge (`y`), so a label row or second line grows upward
  and never drops out of the safe area.
- The Instagram reel (DfeSBs5iqYj) could not be read: Instagram served only a login wall to
  WebFetch and to the web-fetch agent. Built on the brand rules and the earlier reel notes
  (collage cutouts, HyperFrames title cards) alone.

## Failed or rough

- (see the final report)
