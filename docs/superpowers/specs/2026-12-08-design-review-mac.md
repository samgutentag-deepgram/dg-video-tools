# Design review from Mac: template changes

Source: Mac's Figma "DevRel video asset review", page "Deepgram_EveryGraphicOneVideo_StoryboardReview_261102"
(file `xcgtEH8lyd7GLTID4Y2lwn`, node `3:26`), sent in Slack on 2026-12-04. Row "Original video" is frame
5:88, row "Updated designs" is frame 7:389: 35 frames from the "Every graphic, one video" demo, each with
a note. Every number below was read from the Figma layers (fills, fonts, sizes, positions), not from
screenshots. Positions are on the 1920x1080 frame.

Figma sets headlines in Perfektta SemiBold. That stays design-only: card titles (`.dg-title`) use
Work Sans Medium at Perfektta's size and -3% tracking, because Medium matches SemiBold Perfektta's stroke
weight by eye. Work Sans is a wider face, so a title runs about 15% longer than in the Figma.

## Shared rules (all in `motion/templates/assets/kit.css` and `kit.js`)

- **Card** (`.dg-card`): Figma Glass "On dark", white 5% with a 20 px glass blur, radius 12, padding
  45 top, 45 sides, 35 bottom. We keep a smoked off-black under-layer (an alpha render has nothing behind
  it to blur). No drop shadows on cards or type.
- **Eyebrow** (`.dg-eyebrow`): Azeret Mono Regular 20, caps, 3% tracking, line height 1.75, fuchsia.
  On a "before" card the eyebrow and title are white at 70%.
- **Card title** (`.dg-title`): 80 px Work Sans Medium, line height 1.0, -3% tracking. **Body** (`.dg-body`): Work Sans Regular 45,
  line height 1.1. Eyebrow to title gap 35 px.
- **Link row** (`.dg-link`): Azeret Mono 20 caps, fuchsia, the URL alone. Frames 07 and 09 put an arrow
  button and a copy icon after it; both are dropped (2026-12-09) because nobody can click them in a video.
- **Icons** (`K.icon(name)`): discord, arrow-outward, copy, play, link, from the Figma icon set, drawn in
  currentColor.
- **Text reveal** (`K.sweep(tl, targets, at)`): a minimal left-to-right sweep with a fade, replacing lines
  rising through a mask (Mac: "it should be a l/r sweep/fade. Very minimal").
- **Placement**: cards over footage sit bottom-left (left edge about 73 to 95, bottom edge about 1000),
  except the voice card, stat and waveform, which sit top-right.
- **Props behind cards are gone** from every card in the "after" row. Rocks and paper shapes only appear
  on full-frame textured slides, with multiply blending (paper textures as a multiply transparency, Mac).
- **Backgrounds**: fuchsia texture `c-pink` (Image C, Style 1) leads the intro and ends the outro;
  chapter cards use the higher-contrast `d-green` (Image D, Style 4); the callout slide uses `d-pink`.

## Frame by frame

| Frame | Time | Template | Mac's note | Change |
|---|---|---|---|---|
| 01 | 0:06 | intro/title-card | First slide same as the thumbnail, lead with fuchsia, l/r sweep/fade | `c-pink`, two Column_01 paper shapes (multiply) at the left and right edges, logo 288 wide centered at y 201, title 190 px centered (line height 1.1), sweep reveal |
| 02 | 0:10 | intro/title-card (logo beat) | Lead with fuchsia | Logo beat on `c-pink` with the same columns, logo 775 wide centered |
| 03 | 0:16 | lower-third (new `glass-card`) | Glass box around name and title | Card at 95,759, 803 wide, padding 49/45: name 80 px fuchsia, title Work Sans Medium 45 off-white, gap 40 |
| 04 | 0:18 | lower-third topic ("This video") | Remove slide | Script change: drop the cue (no template change) |
| 05, 08, 15, 20, 26 | | extra/chapter-card | More contrast, slightly larger type | `d-green`, "CHAPTER 01" Azeret Mono Medium 50 caps, no dot, title 200 px, gap 159, block centered at y 283 |
| 06 | 0:25 | lower-third terminal tag ("Run this") | Glass box, same format as the other cards | Card at 73,718, 605 wide: eyebrow RUN THIS, command as an 80 px title |
| 07 | 0:30 | popover/link-card, popover/terminal-oneliner | Links, eyebrows, arrow buttons in the new format | Link card at 82,579, 605 wide: icon 43 px, title 80, body 45, link row. Terminal at 1465,66, 387 wide: eyebrow ZSH, command Azeret Mono 40 line height 1.2, no window dots |
| 09 | 0:42 | popover/docs-callout | Links, eyebrows, copy icon | Card at 64,487, 650 wide: breadcrumb eyebrow in off-white, title 80 (line height 0.9), body Work Sans 40 (1.1), link row with copy icon. No highlight bar |
| 10, 11, 12 | 0:47 to 0:54 | popover/tip-warning (and quote-card's small card) | Eyebrow titles and copy in the new format | Card at 73,718, 827 wide: eyebrow TIP or HEADS UP in fuchsia, message 80 px. No dot, no side bar |
| 13 | 1:01 | popover/quote-card | Quotes in the format below | Full frame: footage under black 75%, quote centered 154 px (line height 1.0, -2%), curly quotes, attribution "- source" Work Sans Medium 34 |
| 14, 19 | 1:03, 1:30 | transition/stone-fall, transition/felt-wipe | Remove slide and transition | Script change: drop the transitions (no template change) |
| 16 | 1:12 | popover/voice-card | Add timeline bar, keep the website format | Website agent card at 1422,55: 432 wide, radius 16, padding 24, image tile 384x288 radius 12, name 40 px, accent line Azeret Mono 12 caps (first word white, rest white 50%), white 40 px play button |
| 17 | 1:19 | extra/voice-pill | Keep the voice agent design | Same card as frame 16 |
| 18, 30 | 1:26, 2:13 | extra/waveform, extra/waveform-captions | Use the sound bar below, white/glass highlight color | Card 480 wide, padding 40: 20 bars, 20 px wide, radius 4; played bars white 80%, unplayed white 5%. Caption Work Sans Medium 60 centered: spoken words white, the rest white 70% |
| 21 | 1:36 | popover/stat-count | Stats in the format below | Card at 1422,80, 425x430: number 206 px centered (-2%), label Work Sans Medium 46 centered (line height 1.3). No rule, no prop |
| 22 | 1:40 | extra/kinetic-number | Scale up the callout copy, add rock elements | `d-pink`, copy 190 px centered (line height 1.1), Rock_02 and Rock_03 paper shapes at 80% with multiply at the bottom-left and bottom-right |
| 23, 31 | 1:44, 2:20 | extra/before-after | "After" should stand out | Two cards 491 wide at y 728: before at x 193 (eyebrow and title white 70%), after at x 1254 (fuchsia eyebrow, off-white title), a 5 px fuchsia arrow from x 778 to 1160 at y 842 |
| 24, 25 | 1:45 | collage B-roll | Remove: assets too close, motion too chaotic, rocks need transparency | Script change, plus the word board rework below |
| 27 | 1:53 | lower-third link ("Link below") | Formatting below for links | Card at 88,826, 547 wide: icon 43 + "Link below" Work Sans 45, then the link in Azeret Mono 20 caps white |
| 28 | 1:57 | extra/showcase | Copy outside the photo frame, all caps | Gradient #7F39FF (to 55%) into off-white, screenshot 1522x856 radius 15 centered, label above in Azeret Mono 20 caps off-white, caption below in Azeret Mono 20 caps #1D1D1D |
| 29, 34 | 2:07, 2:44 | collage word board | Rocks transparent, no highlight bar, asset that matches the highlighted material | Gradient (purple or blue into off-white, noise 25%), glass panel 685x794 radius 18, words 150 px centered, the highlighted word off-white and the others white 70%, caption Work Sans 45. Props match the word: glass globe and glass Bowl of Hygieia for Glass; paper key, paper globe, paper sound bar, rock for Paper |
| 32 | 2:25 | extra/thumbnail | Same as the first slide, lead with fuchsia | Matches frame 01 without the logo. Mac: a DevRel thumbnail system with the logo is in development |
| 33 | 2:32 | (screen recording) | N/A | No change |
| 35 | 3:00 | outro/brand-card | Logo placement below, end on fuchsia, no drop shadows | `c-pink`. "Thanks for watching" 150 px at 102,80, 850 wide, line height 0.9. Name Work Sans SemiBold 48, title Medium 48, links Azeret Mono Medium 25 caps. WATCH NEXT eyebrow at 1114,78; two #1D1D1D boxes 721x405 radius 24 at 1114,136 and 1114,586. Logo 329 wide at 108,921 |

## Comments in the Figma file

- Meghan: the Speak lower third has a lot going on; something simpler. Mac: keep the Speak treatment for
  that event only. Lighter videos may need a transparent glass card, and fuchsia may not suit every
  video: off-white or off-black instead.
- Mac: paper textures are used as a multiply transparency.
- Mac: develop a DevRel thumbnail treatment that includes the Deepgram logo and reads as a DevRel video.
- Meghan, frame 33: the launch-event clip's sun and shell looked off. Mac: it was made by PC with AI
  animation, fine for that treatment.

## New assets

- Glass Bowl of Hygieia ("Artifacts / Subject"), exported from Figma into
  `brand-official/08-figma-assets/artifacts/subject-bowl-glass.png`, cut to `brand/official/shapes/bowl-glass.png`.
- Icons: `motion/templates/assets/icons/*.svg`, inlined in `K.ICONS`.

## Second pass (2026-12-09)

Mac's guidance overrides any earlier decision in this kit. This pass brings the rest of it in:

- **Card spots.** svt no longer moves cards into narrow bands beside the face. Each card keeps
  Mac's spot (the template default): bottom-left for lower thirds, tip and warning, link, docs,
  the quote card and before and after; top-right for the terminal, the stat and the voice card.
  Cards that share a spot take turns. A cue block's `side` still asks for the old band.
- **Quotes.** `pop-over: quote` is the review card with a quote eyebrow (frame 12), and
  `showcase: quote` is the full-frame quote over dimmed footage (frame 13).
- **Voice card timeline bar** is on by default (Mac's note on frame 16).
- **Thumbnail** carries the Deepgram wordmark where the intro has it, from Mac's comment that
  DevRel thumbnails should include the logo.
- **Scripts.** The topic lower third and the transitions are out of every example script. The two
  "take two" scripts give each graphic its own callout line.

Two places still differ from the Figma, for hard reasons:

- Headlines are Work Sans Medium, not Perfektta: Perfektta isn't licensed for this kit.
- Cards keep a smoked off-black layer under the white 5% glass: an alpha render has nothing behind
  it to blur, so the Figma glass alone would read as clear.
