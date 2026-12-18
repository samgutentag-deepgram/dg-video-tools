# Cue blocks

A cue block asks for one motion graphic in a script and spells out every setting it uses. The
words you say decide when it plays; the block decides what plays and how it looks.

````markdown
> hi, I'm Sam. I make developer videos at Deepgram.
```cue lower-third
type: lower-third
kind: tag
title: This video
text: Every graphic, one video
```
````

The quickest way to write one is the builder: run `dgvt cues` (after `dgvt setup` once per
machine), pick a template and a style, set it with the dropdowns and sliders while it plays live,
drag it into place, and copy the block. Every block the builder writes is
one dgvt reads back exactly. The rest of this page is for writing blocks by hand.

## Where a block goes

Put the block on its own lines, right after the line it goes with, in the section's spoken or
prompter text. It can sit inside the blockquote (every line starting with `>`) or outside it.

When it plays:

- **After a line:** it lands when the last word of the line before it is heard in the take.
- **First thing in a section,** before any words: it lands at the start of the section.
- **Last thing in a section:** it lands when its own line starts, so it is up while you say that
  line. Full-screen inserts (`showcase`, `thumbnail`, the official intro) wait for the last word
  instead, so they get the screen to themselves.
- **`at`** moves it later by that many seconds (`at: +0.5`), or earlier with a minus sign.

## How a block is written

- The first line is ` ```cue ` and a category: `intro`, `outro`, `lower-third`, `popover`,
  `transition` or `extra`. The category is a folder in `motion/templates/`.
- `type` names the template in that folder, like `type: callout`. `intro` defaults to
  `title-card`, `outro` to `brand-card` and `lower-third` to `lower-third` (the card from Mac's design review;
  an old `speak-band` block lands on it). A `transition` with no
  type takes turns between `felt-wipe` and `stone-fall`, like the one-line cue does.
- Every other line is `field: value`, and the fields are the template's own (the full list is at
  the end of this page). Leave a field out and it uses the template default, or the value dgvt
  fills for that template (see below).
- Two shortcuts: `text` sets the template's first text field (the name on a lower third, the
  message on a tip), and `color` sets `texture` on templates that have no `color` field.
- Values are plain text. Write `\n` for a line break. Put a value in double quotes to keep spaces
  at either end, or to set it empty on purpose: `company: ""`.
- Lines starting with `#` are notes and are skipped.
- A misspelled field or a value that isn't a number where one is needed stops `dgvt plan` with the
  script line number, so a typo never renders the wrong thing quietly.

## Placement: `side`

Without `side`, every card sits where Mac's design review puts it: bottom-left for lower thirds,
the callout; top-right for the terminal, the stat and the voice card. Cards that share a spot
take turns. `side` moves a pop-over, or steps (stacked top to bottom), to the narrow band beside
your face instead:

| You write | It goes to |
|---|---|
| `right` or `screen right` | the right side of the frame, as the viewer sees it |
| `left` or `screen left` | the left side of the frame |
| `my right` | your right hand, which is screen **left** (the camera is not mirrored, see `obs-setup.md`) |
| `my left` | screen right |
| `centered` | the middle of the frame |

When the side you named is busy, the graphic waits for it rather than switching sides. Other
templates ignore `side`, and so do shorts: every card in a 9:16 short is centered. `dgvt shorts`
says so once per cue when a block names `left` or `right`. Shorts do honor `at`.

## What dgvt fills

A few templates get values from the video rather than the template default, when the block
leaves them out:

| Template | Left out, dgvt uses |
|---|---|
| `intro` `title-card` | the video title; music and the logo sting off |
| `outro` `brand-card` | the presenter's name, role and links; music off |
| `lower-third` `lower-third` | the presenter's name, title and company |
| `extra` `thumbnail` | the video title (no photo: RULES 12) |
| `extra` `waveform` | the data, length and position from the `[PLAY]` clip after the block |

dgvt also picks a texture per video for full-frame graphics, and a prop per graphic for templates
with props. A block that sets `texture` or `prop_seed` keeps its own.

## Section settings: `cue section`

One block is not a graphic. ` ```cue section ` sets something about the section it sits in:
whether it is short-only, and the shots to record for it.

### Short-only

````markdown
## [B] Bonus: the one-flag fix · 0:00-0:20

```cue section
short-only: yes
```
````

`short-only: yes` marks a section that is recorded with the rest and can be cut into a short,
but never plays in the long video. Put these sections at the end of the script. The block can go
anywhere in the section, under its heading. It takes `yes` or `no` (also `true`, `false`, `on`, `off`).
A wrong field or value stops `dgvt plan` with the script line number. `dgvt plan` writes
`short_only = true` on the section in the shot list, and you can also set it there by hand.
docs/RULES.md (Shorts) says what each command does with the section.

### Shots to record

A field named after an angle (`face`, `screen`, `terminal`, `editor`, `browser`, `wide`, `broll`)
describes a shot to record for this section. Give an angle more than once for more than one
shot, and start the text with `must` (the cut needs it) or `nice` (better with it):

````markdown
## [B] The setup broke · 0:30-0:55

```cue section
broll: must Zoom PodTrak P4next, close-up, levels moving while you talk
broll: nice the SD card going in
screen: must Elgato Studio crashing, then OBS recording fine
```
````

`dgvt plan` copies them into the shot list as `shots = { broll = [...], screen = [...] }` on the
section, and adds that angle to the section's angles when the video has it (pass it with
`--angles` if not; plan says so). The shoot sheet lists them under "What to record" in that
angle's pass, with must or nice up front. A section with no shot for an angle shows its cue line,
as before. Notes for a whole pass, like "hold 5 s, slow push" or "2560x1440, big fonts", go in
`source/sheet-notes.md` instead.

## One-line cues still work

`> [CUE · lower third: name]` and the other one-line cues build exactly as before. Use them when
the defaults are what you want, and a block when you want to set something. To turn a whole
script into blocks:

```
python3 -m dgvt.convert_cues script.md > script-blocks.md
```

It checks that every block renders the same graphic as the cue it replaces, and leaves cues dgvt
doesn't render as a template (shorts-only cues like `headline` and `captions`) as they are.
`examples/test-scripts/everything-blocks.md` is `everything.md` converted this way.

| One-line cue | Block |
|---|---|
| `intro bumper` | `cue intro` |
| `intro: official bumper` | `cue intro`, `type: official` |
| `outro` | `cue outro` (the end screen) |
| `outro, centered` | `cue outro`, `centered: 1`, `seconds: 6` |
| `lower third: name` | `cue lower-third` |
| `lower third: topic, "..."` | `cue lower-third`, `name: ...`, `title: This video`, `company: ""` |
| `chapter card: 02 Advice` | `cue extra`, `type: chapter-card`, `number: 02`, `label: Chapter`, `title: Advice` |
| `pop-over: tip, "..."` (also `note`) | `cue popover`, `type: callout`, `title: Tip`, `message: ...` |
| `pop-over: warning, "..."` | `cue popover`, `type: callout`, `title: Heads up`, `highlight: 1`, `message: ...` |
| `pop-over: docs callout, "url", "heading"` | `cue popover`, `type: callout`, `title: Docs`, `url: ...`, `message: heading` |
| `pop-over: quote, "...", "who"` | `cue popover`, `type: callout`, `message: "..."` (with the quote marks), `title: who` |
| `showcase: quote, "...", "who"` | `cue popover`, `type: quote-card`, `quote: ...`, `attribution: who` (wrap words in `*asterisks*` for pink) |
| `pop-over: voice card, kai` | `cue popover`, `type: voice-card`, `voice: kai` |
| `pop-over: stat, 20, "..."` | `cue popover`, `type: stat-count`, `value: 20`, `label: ...` |
| `transition` | `cue transition` |
| `before and after: "a", "b"` | `cue extra`, `type: steps`, `direction: horizontal`, `steps: a\|b`, `labels: Before\|After` |
| `steps: "a", "b", "c"` (two to four) | `cue extra`, `type: steps`, `steps: a\|b\|c` |
| `flowchart: "problem", "a", "b", "a result", "b result"` | `cue extra`, `type: flowchart`, `problem: ...`, `left: ...`, `right: ...` |
| `comparison: "Before: x \| y", "After: z \| w"` | `cue extra`, `type: comparison`, `left_title: Before`, `left_items: x\|y`, ... |
| `big text, "One take", "start to finish."` | `cue extra`, `type: big-text`, `value: One take`, `label: ...` |

## After the 2026-12-17 brand review

What changed on every graphic, from Mac's notes on the November recap:

- **Headlines are Perfektta**, the design system's display face: headlines, bullets, chapter
  titles, callout messages, the stat label and the end card headline. Body text stays Work Sans;
  code and labels stay Azeret Mono. `dgvt site` saves the font into `brand/site/fonts`; without it
  the graphics fall back to Work Sans.
- **The logo bug:** the small off-white Deepgram wordmark sits at the bottom right of the whole
  16:9 cut, on its own top track (`Logo bug`), not only while a graphic is up (Sam, 2026-12-17).
  `dgvt assemble` leaves a gap wherever a logo is already on screen: the title card, the official
  intro, the end card, and the showcase, which draws the off-black wordmark on its light edge.
  The graphics under the track leave their own bug off. `logo_bug = false` in the shot list's
  `[video]` table leaves the track out. A graphic rendered on its own (the builder, `render.py`)
  still draws its bug, and `logo_bug: 0` turns that off. Every 9:16 graphic has none.
- **Mono caps keep code as written.** Eyebrows, links and other mono caps labels uppercase their
  words but leave code alone: `dg`, a `--flag` or `-f`, and anything with `_ = ( ) { } < > $` in
  it. Put any other code in backticks (`` title: `dg mcp` changes ``): the backticks are dropped
  and the words keep their case.
- **A chapter card with no `label`** centers its title on the frame.
- **Showcase pictures** have no drop shadow, only the thin dark rim.

### Over a screen capture: the cursor

A callout over a `dgvt capture` recording (the x402 changelog entry in the November recap) can show
a pointer that moves onto the thing being talked about, with the highlight box turning on as it
lands. The cursor belongs to the capture, because the box is drawn there: add `cursor = true` to the
plan's `highlight` step.

```toml
[[step]]
highlight = "#2026-11-20-deepgram-on-aws-marketplace-with-x402"
padding = 10
cursor = true          # or [x, y]: where it starts, in CSS px (default: low on the right)
cursor_seconds = 1.0   # how long it moves (default 1.0); the box then fades in over `fade`
```

The step takes `cursor_seconds` plus `fade` (1.4 s by default), and the cursor stays on the target
until an `unhighlight` step fades it out with the box. Leave `cursor` out and nothing changes.
Re-run `dgvt capture` on the plan to get the new take.

## The set, after the 2026-12-09 review

One template per job, so there is one obvious pick:

- **A name:** the lower third (`lower third: name`): the name, the title, and an optional row
  with a site logo and your handle (`handle`, `site`: x, github, youtube, linkedin or discord).
  dgvt fills the handle from the presenter's `handle` setting; write `github:samgutentag` there for
  another site's logo. A topic tag (`lower third: topic`) is its second kind.
- **A command or one line of code:** the terminal one-liner.
- **Advice, a quote or a link:** the callout card, bottom-left. It has an optional `title` (Tip,
  Heads up, Docs, a site), the message, and an optional `url`, shown whole in large mono caps.
  `highlight: 1` fills it in Deepgram pink with a warning mark, so keep that for the one thing
  that must not be missed. A quote is just quote marks in the message.
- **The outro:** Mac's end card: Thanks for watching large at the left, a glass speaker card with
  your headshot, name, role and links, and the wordmark bottom right. By default it holds as the
  end screen (space for YouTube's end-screen videos, which YouTube draws itself); `centered: 1` is
  the sign-off, the same card for `text_seconds` and then the logo animation. dgvt fills the
  headshot from the presenter's `photo` setting (`dgvt init --photo <png>`).
- **A voice:** the voice card. Followed by a `[PLAY]`, it holds for the clip and its bar fills
  over exactly the clip. A voice with no official avatar gets an official artifact, picked by its
  name.
- **A voice clip's sound:** the waveform card (`waveform`), the bars only by default. The bars
  move with the voice (`live: 1`, the default since the 2026-12-17 brand review); `live: 0` shows
  the whole clip's shape filling white instead. `captions: 1` (or the cue `waveform with captions`) adds a caption line under the bars, each
  word turning white as it is spoken. It needs a `[PLAY]` right after it.
- **A number:** the stat, a square card top-right (counts up, or down with `from`).
- **Full screens:** big text (any words), the quote (`*marked*` words in pink), and the showcase
  frame for a screenshot or a clip quoted from another video, with a progress bar.
- **A flow:** steps (2 to 4, top to bottom, or `direction: horizontal` for a row; before and after
  is two steps in a row with `labels: Before|After`), the flowchart (a problem branching to two
  options; `path` lights the cells you are on), and comparison columns.

Retired, and what they became (the old cue still works and builds the new template):

| Old | Now |
|---|---|
| `lower third: terminal tag` | the terminal one-liner |
| `lower third: link` (the lower-third link kind) | the callout card, with `url` |
| `pop-over: link card` (`popover/link-card`) | the callout card, with `url` |
| `pop-over: docs callout` (`popover/docs-callout`) | the callout card titled Docs, with `url` |
| the follow nudge (`lower-third/follow-nudge`) | the lower third's handle row |
| `waveform with captions` (`extra/waveform-captions`) | the waveform card, `captions: 1` |
| `before and after` (`extra/before-after`) | steps in a row, `labels: Before\|After` |
| the callout's `kind` and `label` | `title`, and `highlight: 1` for a warning |
| the outro's `endscreen` | the default; `centered: 1` for the old full card |
| `voice pill` (`extra/voice-pill`) | the voice card |
| `popover/tip-warning` | `popover/callout` |
| the quote card's `layout: card` | `popover/callout`, the quote marks in the message |
| `big number` (`extra/kinetic-number`) | `big text` (`extra/big-text`) |

## Every template and field

Generated from the templates by `python3 motion/templates/tools/cue_reference.py`. "Takes" is
what the builder offers; any value the template accepts works in a block.

<!-- FIELDS START -->

### Intro (`cue intro`)

**`type: title-card`** (16:9). Left out, dgvt fills title with the video title and turns music and the logo sting off.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `title` | Title | words on screen | Title, centered, up to 3 lines: wraps on its own, or break with \n. Best under 30 characters |
| `kicker` | (empty) | words on screen | Small mono line above the title, like Episode 03; empty to hide (the design review shows none) |
| `accent` | off_white | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Kicker color (brand name or hex) |
| `wordmark` | 1 | 1 = the small Deepgram wordmark above the title when logo_bug is 0 (the bug replaces it otherwise), 0 = title only | 1 = the small Deepgram wordmark above the title when logo_bug is 0 (the bug replaces it otherwise), 0 = title only |
| `columns` | 1 | 1 = the two paper columns at the left and right edges (multiply), 0 = the texture alone | 1 = the two paper columns at the left and right edges (multiply), 0 = the texture alone |
| `title_seconds` | 2.6 | number, 0 to 30 in the builder | How long the title holds before the logo, seconds |
| `logo` | 1 | 1 = end on the official logo animation, 0 = title only | 1 = end on the official logo animation, 0 = title only |
| `logo_seconds` | 3 | number, 0 to 30 in the builder | How much of the logo animation to play, seconds (it builds in 1.2 s, then holds) |
| `logo_sting` | 0 | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) |
| `texture` | c-pink | (empty), a-pink, a-teal, a-amber, a-green, a-rose and 15 more | Voice Texture: a to d with pink, teal, amber, green or rose (c-pink, the fuchsia the design review leads with), or an old felt name; empty for transparent |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off) |
| `wobble` | 0.35 | number, 0 to 1 in the builder | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `music` | (empty) | text | Music file, empty for none (default: picture only, no audio track; dgvt or a person can set one) |
| `music_offset` | 0 | number, 0 to 30 in the builder | Start this far into the track, seconds |
| `music_volume` | 0.9 | number, 0 to 2 in the builder | Music gain (1 = as is) |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

### Outro (`cue outro`)

**`type: brand-card`** (16:9). Left out, dgvt fills headline, name, role, links and next_label with the presenter, and turns music off.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `headline` | Headline | words on screen | Headline, one line per \n |
| `name` | Name | words on screen | Name |
| `role` | Role | words on screen | Role |
| `links` | Link one\nLink two | words on screen | Link lines, one per \n (mono caps) |
| `photo` | (empty) | text | End screen: headshot on the speaker card, a portrait with a clear background (it sits on a fuchsia to off-white tile); empty for the tile alone. dgvt fills it from the presenter photo setting |
| `next_label` | Next label | words on screen | End screen: mono eyebrow over where YouTube puts its end-screen videos, empty to hide |
| `centered` | 0 | 1 = the sign-off: the same card for text_seconds, 0 = off | 0 = the end screen: Mac’s end card (Thanks for watching large at the left, the glass speaker card under it, logo bottom right) held for seconds, the right side left clear for YouTube end-screen videos; 1 = the sign-off: the same card for text_seconds, then the logo animation |
| `guides` | 0 | 1 = draw where the end-screen videos go, 0 = off | 1 = draw where the end-screen videos go, dashed (placement check only, never for a real render) |
| `text_seconds` | 3 | number, 0 to 30 in the builder | Sign-off (centered 1): how long the card holds before the logo, seconds |
| `logo_seconds` | 3 | number, 0 to 30 in the builder | Sign-off (centered 1): how much of the logo animation to play, seconds (0 = no logo) |
| `logo_sting` | 0 | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) |
| `wobble` | 0 | 1 = strong, 0 = off | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `seconds` | 20 | number, 0 to 40 in the builder | End screen only: length, seconds |
| `texture` | c-pink | (empty), a-pink, a-teal, a-amber, a-green, a-rose and 15 more | Voice Texture: a to d with pink, teal, amber, green or rose (c-pink: the design review ends on fuchsia), or an old felt name; empty for transparent |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | text | End screen: the wordmark file at the bottom right, where the logo bug sits (dark version = off-white wordmark); logo_bug 0 hides it |
| `music` | (empty) | text | Music file, empty for none (default: picture only, no audio track; dgvt or a person can set one) |
| `music_offset` | 40 | number, 0 to 80 in the builder | Start this far into the track, seconds |
| `music_volume` | 0.8 | number, 0 to 2 in the builder | Music gain (1 = as is) |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

### Lower thirds (`cue lower-third`)

**`type: lower-third`** (16:9 and 9:16). Left out, dgvt fills name, title and company with the presenter.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `kind` | name | name, tag | name (name over title and company) or tag (an eyebrow over a headline, as This video). A link is popover/callout |
| `name` | Name | words on screen | The name (name) or the headline (tag) |
| `title` | Title | words on screen | Job title (name) or the eyebrow (tag); empty to hide |
| `company` | Company | words on screen | Company, after the title with a comma (name only); empty to hide |
| `handle` | (empty) | words on screen | Name only: a social handle on its own row under the title, after the site logo (@samgutentag); empty to hide |
| `site` | x | words on screen | x, github, youtube, linkedin or discord: the logo before the handle; none for no logo |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Accent color for the name and the eyebrow (brand name or hex) |
| `x` | 0 | number, 0 to 1920 in the builder | 16:9 only: card left edge, px; 0 = the Figma spot for the kind (95 name, 73 tag) |
| `y` | 1000 | number, 0 to 1080 in the builder | Card bottom edge, px; a taller card grows upward |
| `width` | 0 | number, 0 to 1920 in the builder | Card width, px; 0 = the Figma width for the kind (16:9: 803 name, 605 tag). Longer text wraps to two lines, then shrinks |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

### Pop-overs (`cue popover`)

**`type: callout`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `look` | glass | text | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Accent color, used sparingly (brand name or hex) |
| `x` | 73 | number, 0 to 1920 in the builder | 16:9 only: left edge, px |
| `y` | 718 | number, 0 to 1080 in the builder | 16:9 only: top edge, px, used when bottom is 0 |
| `bottom` | 1000 | number, 0 to 1080 in the builder | 16:9 only: card bottom edge, px; the card grows upward from it. 0 places it by its top edge (y) instead |
| `center_y` | 731 | number, 0 to 1920 in the builder | 9:16 only: card center, px (between headline and captions) |
| `title` | Tip | words on screen | Title over the message in mono caps (Tip, Heads up, Docs, a site name ...). Empty for none |
| `highlight` | 0 | 1 = pink highlight, 0 = glass card | 1 = pink highlight; 0 = glass card. The highlight fills the card in Deepgram pink with a warning mark before the title, so keep it rare |
| `message` | Message | words on screen | The message |
| `url` | (empty) | words on screen | Optional link, shown whole in large mono caps under the message; the card widens for it. Empty for none |
| `kind_color` | (empty) | (empty), fuchsia, off_white, off_black, brass, bakelite and 7 more | Title color, empty for the accent |
| `width` | 827 | number, 0 to 1920 in the builder | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

**`type: quote-card`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `quote` | Quote with a *key phrase* | words on screen | The quote (curly quotes are added). Wrap words in *asterisks* to set them in the accent |
| `attribution` | Attribution | words on screen | Who said it, under the quote after a dash; empty to hide |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Color of the *marked* words (brand name or hex) |
| `center_y` | 731 | number, 0 to 1920 in the builder | 9:16 only: center of the quote, px |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

**`type: stat-count`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `x` | 1422 | number, 0 to 1920 in the builder | 16:9 only: left edge, px |
| `y` | 80 | number, 0 to 1080 in the builder | 16:9 only: top edge, px |
| `center_y` | 731 | number, 0 to 1920 in the builder | 9:16 only: card center, px (between headline and captions) |
| `value` | 123 | number, 0 to 369 in the builder | The number |
| `from` | 0 | number, 0 to 1 in the builder | Where the count starts: 0 counts up; above the number counts down (500 to 120) |
| `prefix` | (empty) | words on screen | Before the number, like $ or ~ |
| `suffix` | Suffix | words on screen | After the number, like ms or % |
| `decimals` | 0 | number, 0 to 4 in the builder | Decimal places |
| `label` | Label | words on screen | What the number is |
| `source` | (empty) | words on screen | Where it comes from (claims table), in small mono under the label; empty to hide |
| `count_seconds` | 1.2 | number, 0 to 30 in the builder | Count time, seconds |
| `width` | 425 | number, 0 to 1920 in the builder | 16:9 only: card width, px (the review card is 425) |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

**`type: terminal-oneliner`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `look` | glass | text | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Accent color, used sparingly (brand name or hex) |
| `x` | 1465 | number, 0 to 1920 in the builder | 16:9 only: left edge, px |
| `y` | 66 | number, 0 to 1080 in the builder | 16:9 only: top edge, px |
| `center_y` | 731 | number, 0 to 1920 in the builder | 9:16 only: card center, px (between headline and captions) |
| `command` | command | words on screen | The command |
| `output` | Output | words on screen | One result line, empty to hide |
| `prompt` | $ | words on screen | Prompt |
| `window_title` | Window title | words on screen | Window title, shown as the eyebrow in the accent; empty to hide |
| `chip` | Chip | words on screen | Chip text beside the eyebrow, empty to hide |
| `ok_color` | (empty) | (empty), fuchsia, off_white, off_black, brass, bakelite and 7 more | Result line color, empty for off-white 70% |
| `width` | 387 | number, 0 to 1920 in the builder | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; a long command wraps at its spaces |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

**`type: voice-card`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `voice` | kai | colin, alexis, haley, kai, meena, cole and 11 more | Voice: colin, alexis, haley, kai, meena, cole, gemma, hannah, miles, kit, sean, cliff, bree, sienna, brittany, brooke or heather (picks the avatar and tile color) |
| `name` | (empty) | words on screen | Name on the card, empty for the voice name |
| `descriptor` | Descriptor | words on screen | Accent line in mono caps: the first word shows at full white, the rest at 50% (Singaporean clear & professional) |
| `color` | (empty) | (empty), fuchsia, off_white, off_black, brass, bakelite and 7 more | Tile color, empty for the voice color from Figma (brand name or hex) |
| `avatar` | (empty) | text | Avatar image, empty for the official one for the voice (a voice with none gets an official artifact picked by its name) |
| `timeline` | 1 | 1 = a thin timeline bar beside the play button that fills while the card holds, 0 = off | 1 = a thin timeline bar beside the play button that fills while the card holds, or over the clip when clip_seconds is set (the frame 16 note in the design review); 0 = the play button alone |
| `clip_seconds` | 0 | number, 0 to 30 in the builder | Length of the voice clip it plays, seconds; the bar fills over exactly that. 0 = fill while the card holds (dgvt sets it from the [PLAY] after the cue) |
| `clip_start` | 1 | number, 0 to 10 in the builder | When the clip starts, seconds into the card |
| `scale` | 1 | 1 = the website card, 0 = off | Card size (1 = the website card, 432 wide) |
| `x` | 1422 | number, 0 to 1920 in the builder | 16:9 only: left edge, px |
| `y` | 55 | number, 0 to 1080 in the builder | 16:9 only: top edge, px |
| `center_y` | 731 | number, 0 to 1920 in the builder | 9:16 only: card center, px (between headline and captions) |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

### Transitions (`cue transition`)

**`type: felt-wipe`** (16:9).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `texture` | c-pink | a-pink, a-teal, a-amber, a-green, a-rose, b-pink and 14 more | Voice Texture: a to d with pink, teal, amber, green or rose (c-pink), or an old felt name |
| `direction` | right | right, left, down, up | Travel direction: right, left, down, up |
| `seconds` | 1.2 | number, 0 to 30 in the builder | Length, seconds (full cover at the midpoint) |
| `wobble` | 0 | 1 = strong, 0 = off | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off) |

**`type: stone-fall`** (16:9).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `texture` | d-green | a-pink, a-teal, a-amber, a-green, a-rose, b-pink and 14 more | Voice Texture: a to d with pink, teal, amber, green or rose (d-green), or an old felt name |
| `shapes` | stones | text | Props along the curtain edges: a set (stones, copper, glass, warm, objects, columns, mixed), or official props by name, comma separated (rock-a2,globe-copper,speaker-clay ...); auto picks one by prop_seed |
| `direction` | down | down, up | Travel direction: down or up |
| `seed` | 4 | number, 0 to 999 in the builder | Placement and tumble seed |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which props auto picks: any whole number, the same number always gives the same props |
| `wobble` | 0 | 1 = strong, 0 = off | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `seconds` | 1.3 | number, 0 to 30 in the builder | Length, seconds (full cover at the midpoint) |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off) |

### Extras (`cue extra`)

**`type: big-text`** (16:9).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `value` | 123 | words on screen | The number or opening words, as shown (commas, dots, % and the like stay as typed) |
| `suffix` | Suffix | words on screen | Right after the value (a unit like ms), empty for none |
| `label` | Label | words on screen | The rest of the line: callout sets it after the value in one sentence, number sets it under the number |
| `source` | (empty) | words on screen | Source (claims table), small mono line under the callout, empty to hide |
| `layout` | callout | text | callout = value, suffix and label as one big centered line, the design review look (1 take, start to finish); number = the old huge number with a rule and the label under it |
| `count` | 1 | 1 = the number counts up as it lifts in, 0 = it lifts in as is | number layout only: 1 = the number counts up as it lifts in, 0 = it lifts in as is |
| `rocks` | 1 | 1 = two paper rocks at the top-right and bottom-left edges (80%, 0 = off | 1 = two paper rocks at the top-right and bottom-left edges (80%, multiply), 0 = the texture alone |
| `accent` | off_white | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Source line color (brand name or hex) |
| `seconds` | 4 | number, 0 to 30 in the builder | On screen, seconds |
| `texture` | d-pink | (empty), a-pink, a-teal, a-amber, a-green, a-rose and 15 more | Voice Texture: a to d with pink, teal, amber, green or rose (d-pink, the design review callout), or an old felt name, empty for transparent |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off) |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

**`type: caption-styles`** (9:16).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `text` | These are the caption words, shown a few at a time | words on screen | What is said |
| `style` | outline | outline, glass, pill | outline (over a face), glass (over a screen), or pill (active word on a glass pill). Old names stroke, box, pop and paper still work |
| `words_per_chunk` | 3 | number, 1 to 8 in the builder | Words on screen at a time (brand: 2 to 4) |
| `word_seconds` | 0.3 | number, 0 to 30 in the builder | Seconds per word (even timing for the sample) |
| `center_y` | 1100 | number, 0 to 1920 in the builder | Caption center, px (brand: 1100, or 1150 over a face) |
| `size` | 80 | number, 12 to 200 in the builder | Font size, px |
| `active` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | outline: active word color; glass: marker under the active word |
| `seconds` | 0 | number, 0 to 30 in the builder | Length, seconds; 0 = fit the text |

**`type: chapter-card`** (16:9 and 9:16).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `number` | 00 | words on screen | Chapter number, in the eyebrow after the label, empty to hide |
| `label` | Label | words on screen | Mono eyebrow word, shown before the number (CHAPTER 02), empty to hide |
| `title` | Title | words on screen | Chapter title, one line per \n |
| `accent` | off_white | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Eyebrow color (brand name or hex) |
| `center_y` | 760 | number, 0 to 1920 in the builder | 9:16 only: center of the type block, px |
| `seconds` | 3 | number, 0 to 30 in the builder | On screen, seconds |
| `texture` | d-green | (empty), a-pink, a-teal, a-amber, a-green, a-rose and 15 more | Voice Texture: a to d with pink, teal, amber, green or rose (d-green, the higher-contrast texture the design review uses for chapters), or an old felt name; empty for transparent |
| `wobble` | 0.35 | number, 0 to 1 in the builder | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `fade_in` | 0 | number, 0 to 10 in the builder | Seconds the whole card fades in over what is under it, 0 for a cut. dgvt sets it when the card follows a transition |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off) |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

**`type: comparison`** (16:9).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `left_title` | Before | words on screen | Left column heading |
| `left_items` | Three takes\|Cut by hand\|An afternoon in the edit | words on screen | Left column bullets, separated by \|, two to six |
| `right_title` | After | words on screen | Right column heading |
| `right_items` | One take\|dgvt finds the cuts\|Done before lunch | words on screen | Right column bullets, separated by \|, two to six |
| `eyebrow` | (empty) | words on screen | Mono caps line above both columns; empty to hide |
| `pick` | none | words on screen | none, left or right: the picked column keeps its accent and the other dims to 70% |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Heading rule and bullet color (brand name or hex) |
| `shade` | 0.75 | number, 0 to 1 in the builder | Black layer over the footage, 0 to 1 (0.75 is the quote card dimming; 0 for none) |
| `seconds` | 7 | number, 0 to 30 in the builder | On screen, seconds |
| `top` | 64 | number, 0 to 192 in the builder | Top of the area the columns are centered in, px |
| `bottom` | 960 | number, 0 to 1080 in the builder | Bottom of that area, px (960 keeps it above the player controls) |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

**`type: flowchart`** (16:9).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `problem` | Audio arrives in chunks | words on screen | The problem, in the top card (\n for a line break) |
| `problem_eyebrow` | Problem | words on screen | Eyebrow over the problem; empty to hide |
| `left` | Stream it | words on screen | The left branch: the first option |
| `left_eyebrow` | Need it live | words on screen | Eyebrow over the left option, like the condition that leads there; empty to hide |
| `left_result` | WebSocket API | words on screen | Where the left option ends up, in a card under it; empty for no third row |
| `right` | Send the file | words on screen | The right branch: the second option |
| `right_eyebrow` | Can wait | words on screen | Eyebrow over the right option; empty to hide |
| `right_result` | REST API | words on screen | Where the right option ends up; empty for no third row |
| `result_eyebrow` | Use | words on screen | Eyebrow over each result card; empty to hide |
| `path` | (empty) | words on screen | The cells to light, comma separated, from problem, left, right, left_result and right_result (problem,left for where you are now). Lit cells get an accent outline and the rest dim to 70%; empty lights everything |
| `pick` | none | words on screen | Shortcut for a whole branch: left or right lights the problem and that side, none for no pick. path wins when both are set |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Arrow and eyebrow color (brand name or hex) |
| `shade` | 0.75 | number, 0 to 1 in the builder | Black layer over the footage, 0 to 1 (0.75 is the quote card dimming; 0 for none) |
| `seconds` | 7 | number, 0 to 30 in the builder | On screen, seconds |
| `top` | 64 | number, 0 to 192 in the builder | Top of the area the chart is centered in, px |
| `bottom` | 960 | number, 0 to 1080 in the builder | Bottom of that area, px (960 keeps it above the player controls) |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

**`type: handoff-chip`** (16:9).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `source_label` | Voice agent | words on screen | Left card kicker |
| `source_value` | Takes the order | words on screen | Left card headline (\n for a line break) |
| `chip` | transcript | words on screen | Text on the chip that travels, short |
| `targets` | Order system\|Kitchen screen | words on screen | Right cards, split with \| |
| `notes` | wants digits\|wants shorthand | words on screen | One mono note per right card, split with \|, empty to hide |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Arrow and kicker dot color (brand name or hex) |
| `seconds` | 6 | number, 0 to 30 in the builder | On screen, seconds |
| `texture` | (empty) | (empty), a-pink, a-teal, a-amber, a-green, a-rose and 15 more | Voice Texture backdrop (d-pink etc.); empty to sit over footage |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (only with a texture backdrop) |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

**`type: showcase`** (16:9 and 9:16).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `mode` | auto | (empty), auto, image, video | What the frame holds: auto (from the media file: image or video), image or video. With no media and no mode, it shows an empty Media placeholder |
| `media` | (empty) | text | Screenshot or inset video: a file path, empty for the placeholder. A relative path is looked up in the project folder, then next to the script, then in the repo |
| `media_start` | 0 | number, 0 to 30 in the builder | Inset video: start this far into the clip, seconds |
| `media_audio` | 0 | number, 0 to 10 in the builder | Inset video: 1 keeps its sound, 0 mutes it |
| `progress` | 1 | 1 = a thin progress bar along the bottom of the clip that fills as it plays, 0 = none | Inset video: 1 = a thin progress bar along the bottom of the clip that fills as it plays, 0 = none |
| `fit` | contain | contain, cover | Media fit in its box: contain (whole picture, letterboxed) or cover (fill and crop) |
| `aspect` | 16:9 | 16:9, 4:3, 1:1, 9:16 | Media box shape, like 16:9, 4:3, 1:1 or 9:16 (fits inside the design frame, 1522x856 in 16:9) |
| `label` | Label | words on screen | Mono caps line above the frame, empty to hide |
| `caption` | Caption | words on screen | Mono caps line under the frame, empty to hide |
| `background` | gradient | words on screen | gradient (the design: color into off-white) or blur (the talking head from backdrop, blurred and darkened) |
| `color` | purple | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Gradient color, solid to 55 percent: purple, blue, a brand name or a hex |
| `backdrop` | (empty) | text | Blur background only: the talking-head clip (or a still) to blur; empty renders a smoked layer over footage |
| `backdrop_start` | 0 | number, 0 to 30 in the builder | Backdrop clip in-point, seconds |
| `blur` | 36 | number, 0 to 100 in the builder | Backdrop blur, px |
| `dim` | 0.55 | number, 0 to 1 in the builder | Blur background: smoked layer strength 0 to 1 when there is no backdrop |
| `seconds` | 8 | number, 0 to 30 in the builder | On screen, seconds (fade in and out included) |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

**`type: steps`** (16:9). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `style` | steps | steps, list | steps (cards with arrows between) or list (one card of bullets, no arrows, for a set rather than a progression) |
| `direction` | vertical | vertical, horizontal | vertical or horizontal: a stack top to bottom with down arrows, or a row left to right with right arrows (before and after is two steps in a row) |
| `steps` | Record\|Transcribe\|Cut\|Export | words on screen | Two to four steps, separated by \|, in order (\n inside a step for a line break). More than four keeps the first four |
| `notes` | (empty) | words on screen | A note under each step, separated by \| in the same order; empty to hide |
| `eyebrow` | Step {n} | words on screen | Eyebrow over each card; {n} is the step number. Empty to hide |
| `labels` | (empty) | words on screen | Eyebrows card by card, separated by \| (Before\|After); a blank one falls back to eyebrow |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Last eyebrow and arrow color (brand name or hex) |
| `seconds` | 6 | number, 0 to 30 in the builder | On screen, seconds |
| `width` | 600 | number, 0 to 1920 in the builder | Card width, px; a horizontal row narrows its cards to fit the frame |
| `x` | 96 | number, 0 to 1920 in the builder | Vertical only: left edge, px; -1 = centered. A horizontal row is always centered |
| `top` | 64 | number, 0 to 192 in the builder | Top of the area the cards are centered in, px |
| `bottom` | 960 | number, 0 to 1080 in the builder | Bottom of that area, px (960 keeps it above the player controls) |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

**`type: thumbnail`** (16:9). Left out, dgvt fills headline with the video title and leaves photo empty (no cutout of you in a video, RULES 12).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `headline` | Headline with Hero | words on screen | Headline, 2 to 5 words, centered (\n for a line break) |
| `hero` | (empty) | words on screen | Word or phrase in the headline set in the accent color (one line of it); empty for all white, as the design review draws it |
| `tag` | (empty) | words on screen | Small mono tag above the headline, empty to hide |
| `photo` | (empty) | text | Cutout photo (transparent PNG) at the bottom of the text side, empty for none |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | text | Logo file (dark version = off-white wordmark), empty for none. Centered layout: above the headline where the intro has it (frame 01); left or right: the bottom corner. On by default: Mac asked for the Deepgram logo on DevRel thumbnails |
| `layout` | center | center, left, right | Headline alignment: center (the design review), left or right |
| `texture` | c-pink | a-pink, a-teal, a-amber, a-green, a-rose, b-pink and 14 more | Voice Texture: a to d with pink, teal, amber, green or rose (c-pink, the fuchsia the design review leads with), or an old felt name |
| `shape` | column-01 | an official prop name (Props tab), auto, or auto:<pool> | Paper shape bleeding off both edges, multiplied onto the texture: column-01 (the design review), another shape by name (column-03, rock-b9 ...), auto to pick by prop_seed, empty for none |
| `accent` | off_white | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Accent: the hero phrase (brand name or hex). Off-white by default: fuchsia type disappears on the fuchsia texture |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off) |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which shape auto picks: any whole number, the same number always gives the same shape |
| `seconds` | 0.5 | number, 0 to 30 in the builder | Length (a still: keep it short) |

**`type: waveform`** (16:9 and 9:16). dgvt fills data, seconds and lead_seconds (and words, with captions on) from the [PLAY] clip after the block.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `data` | media/sample.json | text | Waveform data from tools/waveform.py peaks |
| `captions` | 0 | 1 = captions under the bars, 0 = off | 1 = captions under the bars, the spoken word in pink, then white once said; 0 = the waveform only |
| `words` | media/sample.transcript.json | text | Captions: transcript from tools/transcript.py (Deepgram word timings) |
| `audio` | media/sample.mp3 | text | Audio to carry in the MOV, empty for silent |
| `bars` | 20 | number, 4 to 96 in the builder | Number of bars across the whole clip |
| `bar_width` | 20 | number, 0 to 60 in the builder | Bar width, px (bars touch, no gap) |
| `min_height` | 20 | number, 0 to 60 in the builder | Shortest bar, px, so silence still shows |
| `max_height` | 105 | number, 0 to 315 in the builder | Tallest bar, px |
| `size` | 60 | number, 12 to 200 in the builder | Captions: size, px (a long line shrinks to fit the card) |
| `max_chars` | 14 | number, 4 to 80 in the builder | Captions: longest line, characters |
| `live` | 1 | 1 = bars move with the voice, 0 = off | 1 = bars move with the voice, all white, like dg-waveform’s live mode (the default since Mac’s brand review, 2026-12-17); 0 = the shape of the whole clip, filling white as it plays |
| `x` | -1 | number, -1 to 1920 in the builder | Card left edge, px; -1 = centered |
| `y` | -1 | number, -1 to 1080 in the builder | Card top edge, px; -1 = low and centered in front of the speaker (bottom edge at 930) |
| `scale` | 1 | 1 = the design size (480 px wide), 0 = off | Card size, 1 = the design size (480 px wide) |
| `lead_seconds` | 0 | number, 0 to 30 in the builder | Seconds before the clip starts playing (dgvt passes 0.4, so the card is in before the voice) |
| `entrance` | 1 | 1 = rise in and fade out, 0 = on for the whole clip | 1 = rise in and fade out, 0 = on for the whole clip |
| `seconds` | 0 | number, 0 to 30 in the builder | Length, seconds; 0 = the audio length plus lead_seconds |
| `logo_bug` | 1 | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic, 0 = off | 1 = the logo bug: the small Deepgram wordmark at the bottom right that Mac asked for on every 16:9 graphic; 0 = off |

<!-- FIELDS END -->
