# Motion templates: progress

Running log for the template library build (2026-11-08). Gallery:
`motion/renders/templates/index.html` (renders are gitignored; rebuild with the commands in README).

## Done

| Category | Styles | Notes |
|---|---|---|
| intro | waveform-sweep, kinetic-type, terminal-boot, brand-shapes, editorial-collage, minimal-line | 16:9, 3 to 4 s, music in the MOV |

## Findings

- **Colors set through CSS custom properties at runtime do not reach the rendered frames**
  (HyperFrames 0.8.190): text came out black. Every template paints colors with `K.theme(v)`,
  which writes inline styles onto elements tagged `data-c`, `data-bg`, `data-bd`,
  `data-fill`, `data-stroke`. Static CSS colors in a stylesheet work.
- `hyperframes lint` reads only inline scripts, so each template registers
  `window.__timelines['root']` inline and carries a static `data-duration` (the script
  overwrites it from `seconds`).
- `K.fit` measures the text with a Range, not the element box, because a full-width block
  always reports the parent's width.
- The Instagram reel (DfeSBs5iqYj) could not be read: Instagram served only a login wall to
  WebFetch and to the web-fetch agent. Built on the brand rules alone.

## Failed or rough

- (none yet)
