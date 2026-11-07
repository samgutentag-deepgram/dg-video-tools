# motion

HyperFrames compositions for svt (work item W14): HTML and GSAP, rendered to ProRes 4444
with alpha, so Resolve layers them over the picture.

- Pinned: `hyperframes` 0.8.190 (Apache-2.0), `gsap` 3.15.0. `npm install` here once.
  Rendering uses a headless Chrome that HyperFrames downloads on first use.
- Telemetry is off: `npx hyperframes telemetry disable`, or `HYPERFRAMES_NO_TELEMETRY=1`.
- Fonts and GSAP load from `assets/` symlinks, so renders work offline.

| Composition | What | Variables |
|---|---|---|
| `code-popover/` | 9:16 code card that pops over a short, lines reveal, highlighted lines sweep in | `filename`, `code`, `highlight` (`5-6`), `seconds`, `center_y` |

```
cd motion/code-popover
npx hyperframes render --format mov --fps 30000/1001 -o ../renders/x.mov \
  --variables '{"code":"...","highlight":"2-3","seconds":5}'
```

Docs: https://hyperframes.heygen.com/introduction

## Next for the code pop-over (Sam, 2026-11-06)

- The card covers the face on purpose. Center it in the frame and blur the talking head
  behind it while it is up.
- Captions move below the card while it is up. The card has to stay short enough that
  the captions still sit above y 1248 (the bottom of the Reels/Shorts safe area).
- Blur options to try: Resolve ResolveFX blur on a split of the face clip (if the
  scripting API can add it), or render the blurred stretch with ffmpeg, or render the
  face stretch inside HyperFrames as a blurred video under the card.
