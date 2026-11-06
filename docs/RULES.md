# Look and format rules

Every video this tool builds follows these rules. The numbers live in
`brand/brand.toml`, which the renderer and the Resolve builder read. This file explains
them. When a rule changes, change `brand.toml` first, then this file.

Source: the Deepgram brand starter kit 2026 (palette p13, type p12, logo p9, voice
p18-19), with the Deepgram decks skill as the model for how strictly to hold the line.

## 1. Formats

| Cut | Frame | Rate | Where it goes |
|---|---|---|---|
| Landscape master | 3840x2160 (16:9) | 29.97 | YouTube |
| Vertical shorts | 1080x1920 (9:16) | 29.97 | YouTube Shorts, Instagram Reels |

- 29.97 matches what OBS records today. Bumpers at 30 fps are fine, Resolve conforms them.
- Screen capture is recorded at 4K or better. A 9:16 crop out of a 16:9 frame is only
  0.5625 times the height wide, so 4K is the only source that fills 1080x1920 without
  upscaling (`tts-video-series/capture-setup.md` has the math).
- The vertical timeline uses `scaleToCrop`: the clip fills the frame and the sides are cut.
  What survives is the center 9:16 column, the dashed lines on every placeholder card.

## 1b. Shorts

The vertical deliverables are **shorts cut from the video**, not the whole video at 9:16.

- **20 to 45 seconds, aim for about 30.** `svt shorts` flags anything outside that.
- **Stands alone.** Someone who never sees the long video gets one complete idea.
- **Ends with a reason to keep watching**, an open question or the next step left
  hanging, so viewers go to the full video or the channel. No spoken or on-screen call
  to action.
- **The hook comes first.** Pieces play in the order listed, so a short can open on its
  strongest line from later in the section.
- **Captions burned in**, from the real transcript, 1 to 3 words at a time, in the middle
  band (60% down). Work Sans SemiBold, off-white on an off-black box.
- **Optional headline** in the top band (13% down): sentence case, off-black on a fuchsia
  box, the frame's one fuchsia moment. It names the idea; it is not clickbait.
- No bumpers. An `.srt` is written next to each short for platforms that take one.

## 2. Angles

One letter per camera or source. The letter is in every file name, track name and card.

| Letter | Angle | Card and clip color | 9:16 |
|---|---|---|---|
| A | Face cam | Fuchsia / Pink | fill |
| S | Screen | Glass / Blue | fill |
| W | Wide | Brass / Yellow | skip |
| B | B-roll | Phosphor / Lime | per shot list |
| G | Graphics | LED / Violet | per shot list |

- One angle per video carries audio (`audio = true`, normally A). The scratch read rides
  on it, and the real mic replaces it.
- Every angle is recorded for every beat when OBS Branch Output is running. The shot
  list marks one **primary** per beat. Alternates sit on their own tracks, disabled, so
  switching angle in the edit is a click, not a re-import.

## 3. Names: the swap contract

```
<video id>_<beat id>_<angle letter>.<ext>       01_B03_S.mov
```

- The placeholder and the real take share the stem. `svt conform` matches on it.
- Anything after the stem is ignored, so `01_B03_S take 4.mov` works. The newest file wins.
- Beat ids come from the script: `P` for a prompter piece read verbatim, `B` for a
  beat spoken from bullets, numbered in script order. They never get renumbered once
  takes exist. Add a beat with a new number at the end, or with a suffix (`B03b`).

## 4. Timeline layout

Landscape:

| Track | Holds |
|---|---|
| V1, V2, V3 ... | One per angle, in shot-list order. The primary angle per beat is enabled |
| top V | `GFX titles`, empty, for lower thirds and callouts |
| A1 | `Dialog`: the audio angle, scratch read now, real mic later |
| A2 | `Music` |

Shorts (`<id> <slug> short <short id>`): V1 `Picture` (the section's primary angle if it
fills 9:16, else the first angle that does, framed by each take's `focus_x`), V2
`Captions` (one alpha overlay with the captions and headline), A1 `Dialog`.
`--full-vertical` on build or assemble also makes the whole video at 9:16, only for
checking the crop.

Markers, one per beat at its first frame and one per cue inside it:

| Color | Marks |
|---|---|
| Fuchsia | `[P]` piece, read verbatim |
| Sky | `[B]` beat |
| Mint | `[PLAY]`: something runs or plays on screen |
| Lemon | `[CUE]`: direction changes |
| Cream | Bumper |

Timelines are named `<id> <slug> <16x9|9x16> <version>`. `v1` is placeholders,
`v2-conformed` is the first pass with real takes. A rebuild never overwrites a version
unless `--replace` is passed.

## 5. Color

- Off-black `#1D1D1D` is the default ground. Off-white `#FCFAF8` is the default text.
- Fuchsia `#E042FF` is the hero color: one strong use per frame, not a fill for
  everything.
- The six supporting colors (brass, bakelite, clay, LED, glass, phosphor) are accents.
  Here they code the angles, and that's their only job on a card.
- Light gray `#C4C4C4` is for secondary text. Never put body text in a supporting color.

## 6. Type

| Role | Face | Card size at 1080p |
|---|---|---|
| Headline | Work Sans Medium (stands in for Perfektta, which is design-team only) | 66 px |
| Body | Work Sans Regular | 27 px |
| Labels, code, timecode, file names | Azeret Mono Medium or Bold | 17 to 33 px |

- Sentence case, always. Labels in mono caps are the exception.
- On-screen code is 16 pt or larger at capture, and as large as a phone can read in the
  9:16 column.

## 7. Logo

- Only the two kit files: off-white wordmark on dark, off-black wordmark on light.
- Never locked up with another element: no icon, no D, no artifact next to it. On cards
  it sits alone in the top right corner, with clear space.

## 8. Safe areas

- Action safe: 5% in from every edge. Corner labels sit on this line.
- Title safe: 10%. Anything a viewer must read in the landscape cut sits inside it.
- Anything a viewer must read in **both** cuts sits inside the center 9:16 column.
- Vertical platforms cover the bottom fifth and the right edge with their own UI. Keep
  vertical captions in the middle band.

## 9. Words on screen

From the kit's voice rules (p18-19) and the decks skill:

- No exclamation points. Swap them for a period.
- Oxford comma.
- Hyphenate speech-to-text and text-to-speech.
- First mention of a product uses the full name: Deepgram Flux TTS.
- Every number on screen traces to a claim in the script's Claims table.
- No rhetorical questions, no voice puns for their own sake.

## 10. Scratch audio

- Flux TTS, voice `flux-haley-en` unless the shot list sets `voice`.
- Each `[PLAY]` leaves `demo_gap_seconds` of silence (default 6), or the beat's
  `demo_seconds` if set, so the placeholder runs at roughly the real pace.
- Conform trims each real take to its speech plus `handle_seconds` (0.25 s) at each end,
  measured on the audio angle and applied to every angle of that beat.
