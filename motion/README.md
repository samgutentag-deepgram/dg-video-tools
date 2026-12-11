# motion

HyperFrames compositions for dgvt (work item W14): HTML and GSAP, rendered to ProRes 4444
with alpha, so Resolve layers them over the picture.

- Pinned: `hyperframes` 0.8.190 (Apache-2.0), `gsap` 3.15.0. `npm install` here once.
  Rendering uses a headless Chrome that HyperFrames downloads on first use.
- Telemetry is off: `npx hyperframes telemetry disable`, or `HYPERFRAMES_NO_TELEMETRY=1`.
- Fonts and GSAP load from `assets/` symlinks, so renders work offline.

| Composition | What | Variables |
|---|---|---|
| `collage/` | 16:9 word-board B-roll (Mac's design review): a purple or blue gradient with noise, one glass panel with the section's phrases, one highlighted, and props of its material at the sides. Calm motion. The phrases stay in the center 9:16 column | `words` (one phrase per line), `hero`, `caption`, `label`, `images`, `shapes`, `texture` or `color`, `grain`, `seconds`, `seed` |
| `code-popover/` | 9:16 code card that pops over a short, lines reveal, highlighted lines sweep in | `filename`, `code`, `highlight` (`5-6`), `seconds`, `top`, `font_px`, `style` (`glass` or `dark`) |

```
cd motion/code-popover
npx hyperframes render --format mov --fps 30000/1001 -o ../renders/x.mov \
  --variables '{"code":"...","highlight":"2-3","seconds":5}'
```

Docs: https://hyperframes.heygen.com/introduction

## The code pop-over in a short

`dgvt shorts` renders it when a piece in `shorts.toml` has a `[short.piece.popover]` table
(format in `dgvt/popover.py`). While the card is up:

- It sits centered on the frame (x 120-960) and as close to y 960 as the captions allow:
  the captions hang 36 px under it and must end above y 1248, so a taller card rises.
- The picture behind it is blurred: ffmpeg renders a blurred copy of the same source
  frames, with alpha fading in and out with the card, and Resolve lays it on the `Blur`
  track with the sharp clip's framing. No punch-ins within a second of it.
- The headline moves to y 330. Code sizes down from 38 px to fit the longest line and
  refuses below 28 px (about 33 characters); more than 8 lines is refused too.

The numbers live in `brand/brand.toml` `[shorts.popover]`; the card's fixed heights in
`index.html` have to match them.

## The brand-material look

Shorts use the 2026 kit's materials (p14), set in `brand/brand.toml` `[shorts.look]`:

- **Backdrop:** behind a shrunk face, a kit felt texture with a rounded hole the face shows
  through and a drop shadow. Textures rotate per short in `shorts.toml` order (purple first);
  a short's own `texture = "teal"` wins. `backdrop = "blur"` brings back the blurred face.
- **Headline:** paper chips with grain and rough edges (`headline = "flat"` for plain boxes).
- **Code card:** frosted glass (`card = "dark"` for the old card).
- **Grain:** `grain = 8` on textures and paper, 0 for none.

The textures are page images from the kit PDF, cut to 9:16 by `python3 -m dgvt textures`
into `brand/textures/` (not in git). Add one by naming its `pdfimages -list -p` number in
`[shorts.look.sources]`.

In Resolve each part is its own track, bottom to top: Screen, Face, Blur, Backdrop,
Headline, Captions, Pop-over. Mute a track, or drop another texture on Backdrop, to try
a change by hand; change `brand.toml` to make it stick.

## Collage B-roll

`python3 -m dgvt collage SHOTLIST` renders one for every section with a `broll` angle (or
`--sections B05,B06`) into `<project>/broll/`, named like a take, so
`dgvt assemble SHOTLIST --takes <project>/broll` puts it on the broll angle. Words, the
highlighted phrase, caption, label, length, color and seed go in a `[beat.collage]` table
(format in `dgvt/collage.py`). The highlighted phrase picks the props when it names a material
("Glass": the glass globe and bowl; otherwise paper: key, globe, sound bar and a rock).
Screenshots or photos in `<project>/broll/images/<section id>/` are mounted on paper at the
sides instead. Renders are 4K H.264, about two minutes for ten seconds. To try a look
without a project, render the composition directly:

```
cd motion
npx hyperframes render collage --format mp4 --fps 30000/1001 -o renders/collage.mp4 \
  --variables '{"words":"Felt\nGlass\nPaper","hero":2,"caption":"B-roll from four words","texture":"purple"}'
```
