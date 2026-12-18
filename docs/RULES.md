# Look, format and editing rules

Every video this tool builds follows these rules. This file says what each rule is and
why. The numbers dgvt uses live once, in `brand/brand.toml`: where a rule here names a
setting like `[cuts] pause`, open `brand.toml` to see or change the value. One video can
override some of them in its shot list's `[video]` table. Layout and type specs in
sections 1 to 9 still quote pixels and sizes from the brand kit.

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
Most pieces come from the transcript after the shoot. The rest are short-only sections (below).

- **Short enough to finish.** `dgvt shorts` flags anything outside `min_seconds` to
  `hard_max_seconds`; aim inside `target_seconds` (all in `[shorts]`).
- **Stands alone.** Someone who never sees the long video gets one complete idea.
- **Ends with a reason to keep watching**, an open question or the next step left
  hanging, so viewers go to the full video or the channel. No spoken or on-screen call
  to action.
- **One shape per short.** Each `[[short]]` in `shorts.toml` names the one move it makes:
  `shape = "problem/fix"`, `"claim/proof"`, `"before/after"`, `"myth/reality"` or
  `"question/answer"`. Other spellings like `Problem / Fix` are read as the same shape, and an unknown
  shape stops `dgvt shorts`. A short with no shape still builds, and `dgvt shorts` names the gap.
- **Short-only sections.** One script holds everything; there is no separate shorts
  script. A section only meant for a short goes at the end of the script with a
  ` ```cue section ` block holding `short-only: yes` (docs/cue-blocks.md). It is recorded in the same
  session, so it gets a shoot sheet row (marked Short only) and a prompter entry. It never plays
  in the long video: `dgvt build` and `dgvt assemble` leave it out of both full timelines, and the
  long-form transcript skips it. `dgvt tighten` holds its pauses for 9:16 cards, and a short uses
  it like any section. `dgvt shorts` lists any short-only section no short uses yet.
- **The hook comes first.** Pieces play in the order listed, so a short can open on its
  strongest line from later in the section.
- **Hook in 2 seconds, on your face.** The first frame is you on camera saying the
  hook (RULES 1d), never a greeting. With a screen take, the stacked layout shows the
  problem or the payoff under your face from the first frame.
- **Punch in to make a point.** A full-frame face punches in only on a line that lands
  something, never on a timer. Name the line in the piece's `punch` list in `shorts.toml`;
  dgvt punches in on its first word and back out on the word after it, each shot at least
  `punch_min_seconds`, zoomed to `punch_tight` (both in `[shorts]`). Overuse it and it stops meaning anything.
- **One safe rectangle for both platforms:** x 65-960, y 270-1248 on 1080x1920. It is
  where Instagram's Reels zone (14% top, 35% bottom, 6% sides) and YouTube's Shorts zone
  (10% top, 25% bottom, 10% right) overlap. Anything that must be read sits inside it.
- **Captions burned in** on both platforms, from the real transcript: 2 to 4 words at a
  time, at most 2 lines of about 20 characters, Work Sans ExtraBold 74 px, centered at
  y 1100, or y 1150 over a full-frame face so they sit under the chin. The word being said is fuchsia, the rest off-white. Over a face: a 7 px
  off-black outline. Over a screen: an 80% off-black box. Upload the `.srt` to YouTube
  too; turn Instagram's auto captions off so they don't double up.
- **Headline, optional, at most 7 words**, sentence case, off-black on an off-white box.
  Centered at y 330 in every layout, clear of the progress bar above it. Fuchsia is kept for
  the active caption word.
- **Captions step out while a card is up.** While any card is on screen, the burned-in captions
  are hidden, and they come back between cards. A gap under 0.5 s between two cards stays
  empty, so the captions never flash on for a moment. The code pop-over is the exception: it
  moves the captions under itself instead (see Script pass for vertical).
- **Cards sit low on the chest**: a pop-over's top edge is at y 1010, just under the chin,
  so it never covers the face. A card too tall to fit starts higher, so it ends 40 px above
  the bottom of the frame. That is inside the area Instagram covers with its own text,
  a trade made on purpose.
- **Set the Related video** on every YouTube Short. It is the only official link from a
  short to the full video.
- No bumpers. Every value above lives in `brand.toml` `[shorts]`.

### Layouts

| Layout | Frame | When |
|---|---|---|
| `face_full` | face fills the frame, punch-ins on the `punch` lines | a section with only the face recorded |
| `screen_full` | screen 1080x1500 below a 420 px band for the progress bar and headline | only the screen recorded, or a dense demo |
| `stacked_face_top` | face 1080x640 on top, screen 1080x1280 below | face and screen both recorded (the default) |
| `stacked_screen_top` | screen 1080x780 under the headline band, face 1080x720 below at the camera's full height | code that needs the height; Instagram's UI covers part of the face |

`dgvt shorts` picks the layout from what was recorded; a piece can set its own.

## 1c. Recording for vertical

The screen region in a short is about 1080 px wide or narrower, so code must be large
in the recording. Glyphs need to be at least 36 px tall in the final frame (a derived
figure, not a published one: check on a phone at arm's length).

1. Record at 1920x1080 or 2560x1440. Keep the active code in a column of 45 characters
   or fewer.
2. Editor: font 20-24 px, line height 1.4, high-contrast theme; minimap, sidebar and
   breadcrumbs off.
3. Terminal: font 22-26 px, a short prompt, about 45 columns used.
4. Browser: 125-150% zoom, the demo in a window about 1000 px wide, centered.
5. Keep each step's action in one quadrant of the screen, so one crop holds it.
6. Big cursor with a highlight. Hold about 1 s after each result appears.
7. 30 fps for UI work; 60 if scrolling judders.
8. Face cam fills the OBS canvas (no inset on the desktop, and not mirrored), face
   centered horizontally, whole head inside the stacked face band. `dgvt guide` writes
   `brand/obs/face-safe-area.png` (setup steps: `docs/obs-setup.md`): add it in OBS as an image source over the camera,
   visible in the preview only. Keep your whole head in its fuchsia box, eyes on its
   line: that keeps the face clear of the headline and the captions, even on a punch-in.
   Away from the desk, frame wider than you need, with room above the head and below
   the chin, so the crop has space. A take shot too close (anything before the guide)
   gets `shrink = 0.65` on its clip in `takes.toml`: in a full-frame short the picture
   shrinks and lifts so the chin clears the captions, framed with rounded corners on a
   brand felt texture (`[shorts.look]` in brand.toml), and punch-ins grow upward from
   the bottom edge.
9. Mic on in every pass.
10. Say the result out loud as it appears; that line becomes a caption and a cut point.
11. The cold open is to camera, in the face pass: every cut and every short opens on it
    (1d).

The shoot sheet (work item W2) carries this list for each pass.

### Script pass for vertical

Every script gets a vertical pass before the shoot. For each section a short might use,
decide what fills the frame at 9:16. A terminal or a full editor cropped to a column
wastes the frame: show the lines that matter as a code pop-over (an animated card
with the snippet, W14) over the face or the screen, and keep the full screen for the
16:9 cut. Mark those sections `vertical = "snippet"` in the shot list with the lines to
show.

In the short, the piece gets a `[short.piece.popover]` in `shorts.toml`, with the lines pasted
into `code` or read from a file with `code_file` (and `lines = "12-30"` to pick some). The card centers
on the frame, the picture behind it blurs, the captions move under it and the headline
moves to the top. Snippets are 8 lines or fewer, about 33 characters wide.

## 1d. Open on the talking head, never on an AI voice

Every format, every cut: the long video, every short, every version.

- **The first thing a viewer sees and hears is you, on camera, in your own voice.**
  Videos that open on an AI voice get skipped.
- **The AI-voiced title card comes after the intro.** In a 16:9 cut the opener bumper
  (the Flux TTS read of the title) plays after the first section, not before it. Set
  `opener_after = "<section id>"` under `[bumpers]` to hold it for a later section;
  the default is the first one.
- **The first section is on camera.** Its primary angle is `face` (or a composite with
  the camera inset), and it has a real take. `dgvt assemble` warns and drops a red
  `OPENS WITHOUT YOUR FACE` marker when it does not, for example when the scratch read
  still stands in for it. A placeholder template opens on the scratch read until the
  take lands; that is fine to watch, not to publish.
- **Shorts open on a layout that shows your face**, and never use the scratch read at
  all. A short whose first piece has no face take is refused: start it on a section you
  recorded on camera. Footage with only a camera inset (tts01) opens stacked, with the
  inset in the top band, then goes to full-screen code.
- **Shoot for it:** script the cold open as a to-camera line, and record it first in
  the face pass.

## 2. Angles

Angles are named with words, never letter codes. The name is in every file name, and
its display name is on every track, bin and card.

| Name | Display name | Card and clip color | 9:16 |
|---|---|---|---|
| `face` | Face cam | Fuchsia / Pink | fill |
| `screen` | Screen | Glass / Blue | fill |
| `terminal` | Terminal | Glass / Teal | fill |
| `editor` | Editor | LED / Violet | fill |
| `browser` | Browser | Bakelite / Apricot | fill |
| `wide` | Wide | Brass / Yellow | skip |
| `broll` | B-roll | Phosphor / Lime | fill |

- Use `screen` when one screen pass covers everything, or `terminal`, `editor` and
  `browser` when each app gets its own pass.
- One angle per video carries audio (`audio = true`, normally `face`). The scratch read
  rides on it, and the real mic replaces it. Screen passes are recorded with the mic on
  too, but only to line them up; their audio stays off the cut.
- Sam records one pass per angle: the face cam reading everything, then each screen
  pass. The shot list marks one **primary** per section. Alternates sit on their own
  tracks, disabled, so switching angle in the edit is a click, not a re-import.

## 3. Names: the swap contract

```
<video id>_<section id>_<angle>.<ext>       01_B03_screen.mov
```

- The placeholder and the real take share the stem. `dgvt conform` matches on it.
- The video id is the project folder name (`2026-11-kit-sampler`) unless `dgvt plan --id`
  sets a shorter one. A script outside a project falls back to its folder's `NN` prefix.
- Anything after the stem is ignored, so `01_B03_screen take 4.mov` works. The newest file wins.
- One long recording per pass is fine too: `dgvt ingest` finds each section in it by
  matching the transcript to the script, and `takes.toml` records the in and out points.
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
| Cream | Bumper. The opener (AI title card) sits after the first section (1d) |
| Red | Missing take, or `OPENS WITHOUT YOUR FACE` |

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
| Headline | Perfektta SemiBold in motion graphics and shorts (cleared 2026-12-17); Work Sans Medium on placeholder cards | 66 px |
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
- Each `[PLAY]` leaves `[audio] demo_gap_seconds` of silence, or the beat's
  `demo_seconds` if set, so the placeholder runs at roughly the real pace.
- Conform trims each real take to its speech plus `[audio] handle_seconds` at each end,
  measured on the audio angle and applied to every angle of that beat.

## 11. Music

- Library: `~/VideoContent/music/music.toml`, tracks downloaded by hand (Pixabay forbids
  scripted downloads). Each track has a `use` tag: `default` (upbeat, not over the top),
  `montage`, `fast`, `broll` (lofi, heavier bass), `intro` (establishing setup shots,
  like walking over to the desk, at the top of a video). Its Pixabay page URL is the license record.
- Every 16:9 cut and every short gets a bed on A2 `Music`: the track looped to length,
  faded in and out (`music_fade_in_seconds`, `music_fade_out_seconds`), leveled
  `music_offset_db` under the measured loudness of the narration (all in `[audio]`).
  The research range for that offset is 15 to 20 dB.
- Pick per video with `music = "<tag>"` in the shot list's `[video]`, per short with
  `music = "<tag>"` in `shorts.toml`, or `--music none`.
- `<project>/music-used.json` records which track went into which timeline, with its URL.
- Final master on export: `[audio] master_lufs` integrated, `master_true_peak` true peak.
- Takes recorded by OBS carry several audio tracks. dgvt maps each take to its mic track
  only, so nothing but the voice lands on A1.


## 12. Cuts

Editing rules for every cut, landscape and shorts alike.

- **Every jump cut is covered.** A cut between two takes of the same angle sits under
  B-roll or a transition (`transition/felt-wipe`, `transition/stone-fall`). The cover
  starts at least `[cuts] cover_margin_seconds` before the cut and ends that far after it, so the cut never
  lands at the edge of the cover. That leaves voice edits free to drop flubs without
  worrying about the face jumping.
- **A punch-in is the last resort.** A scale change of 15% or more at the cut also hides
  it, but use it only where no B-roll or transition fits, such as a face-only short, and
  never twice in a row. The emphasis punch-ins in section 1b are separate: they make a
  point, they do not cover cuts. `dgvt assemble` warns about every jump cut with no
  transition or full-frame card over it and marks it UNCOVERED JUMP CUT (dark brown) on the 16:9 timeline; B-roll
  laid by hand covers it too, dgvt just can't see that.
- **Voice cuts land in silence.** Cut on a breath or a pause, never inside a word. Every
  audio cut gets a 2 to 4 frame crossfade so it doesn't click. `dgvt tighten` cuts a
  pause between sentences to `[cuts] pause`. Tune it per video in a review pass with `pause` under
  `[video]` in the shot list (half a second read fast, as tested 2026-11-16).
- **Split the audio at section changes.** Use a J-cut or an L-cut: the next section's
  audio starts about 0.5 s before its picture, or the last section's audio runs about
  0.5 s over the new picture. A section change should never be a hard stop on both
  tracks at once.
- **Don't cut before the result lands.** In screen takes, hold about 1 s after a result
  appears. A long wait, like an install, is cut out or sped up, and a speed-up stays
  visible on screen.
- **No clip under 1 s.** No clip shorter than 1 s unless it's a deliberate flash, no
  gaps between clips, and B-roll used as cover stays up for at least 1.5 s.
- **Never a cutout of you in the video.** A machine cutout of your face over a texture
  reads as a fake green screen. The `thumbnail` cue shows the headline and a prop, no
  photo, and dgvt has no command that makes a cutout.
