# Motion templates: progress

Running log for the template library build (2026-11-08). Gallery:
`motion/renders/templates/index.html` (renders are gitignored; rebuild with
`python3 motion/templates/tools/render_all.py`).

## Done

| Category | Styles | Formats | Rendered and checked |
|---|---|---|---|
| intro | glass-title, paper-wave, type-stack, glass-terminal, stone-shapes (brand materials, 2026-11-08 rebuild) | 16:9, 3 to 4 s, music in the MOV | yes |
| outro | brand-card in three looks: glass, paper, stone (brand materials) | 16:9 short + 20 s end-screen mode | yes |
| lower-third | glass-bar, paper-stack, glass-terminal-tag, waveform-chip, photo-circle, paper-label (brand materials, 2026-11-09) | 16:9 + 9:16, name / topic / link | yes |
| popover | stat-count, quote-card, link-card, terminal-oneliner, callout (was tip-warning), docs-callout (brand materials, glass or paper `look`, 2026-11-09) | 16:9 + 9:16 | yes |
| transition | felt-wipe, paper-sheets, stone-fall, glass-sweep, waveform-rise, felt-iris (brand materials, 2026-11-09) | 16:9, full cover at the midpoint (tools/coverage.py) | yes |
| extra (brand materials, 2026-11-09; captions: outline / glass / paper) | chapter-card (both), shorts-progress (9:16), follow-nudge (16:9), kinetic-number, before-after, caption-styles (9:16), thumbnail (1280x720 still) | mixed | yes |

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

- **Glass over footage cannot blur it.** An alpha render has nothing behind the pane, so the
  overlay styles use a smoked tint: the site's white fill over a dark layer, plus a soft text
  shadow. It reads as gray glass on bright footage, but the text stays legible. Full-frame
  pieces on felt get the real blur.
- **Some site shapes are semi-transparent** (`rock_02`, `rock_06`, `rock_06_wide`), so felt or
  footage shows through them over a hard edge.

## Failed or rough

- (see the final report)
