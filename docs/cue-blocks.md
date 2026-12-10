# Cue blocks

A cue block asks for one motion graphic in a script and spells out every setting it uses. The
words you say decide when it plays; the block decides what plays and how it looks.

````markdown
> hi, I'm Sam. I make developer videos at Deepgram.
```cue lower-third
type: glass-card
kind: tag
title: This video
text: Every graphic, one video
```
````

The quickest way to write one is the builder: run `svt cues` (after `svt setup` once per
machine), pick a template and a style, set it with the dropdowns and sliders while it plays live,
drag it into place, and copy the block. Every block the builder writes is
one svt reads back exactly. The rest of this page is for writing blocks by hand.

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
  `title-card`, `outro` to `brand-card` and `lower-third` to `glass-card` (the card from Mac's design review;
  `speak-band` is the Speak event's own lower third, by name). A `transition` with no
  type takes turns between `felt-wipe` and `stone-fall`, like the one-line cue does.
- Every other line is `field: value`, and the fields are the template's own (the full list is at
  the end of this page). Leave a field out and it uses the template default, or the value svt
  fills for that template (see below).
- Two shortcuts: `text` sets the template's first text field (the name on a lower third, the
  message on a tip), and `color` sets `texture` on templates that have no `color` field.
- Values are plain text. Write `\n` for a line break. Put a value in double quotes to keep spaces
  at either end, or to set it empty on purpose: `company: ""`.
- Lines starting with `#` are notes and are skipped.
- A misspelled field or a value that isn't a number where one is needed stops `svt plan` with the
  script line number, so a typo never renders the wrong thing quietly.

## Placement: `side`

Without `side`, every card sits where Mac's design review puts it: bottom-left for lower thirds,
tip and warning, link, docs, the quote card and before and after; top-right for the terminal, the
stat and the voice card. Cards that share a spot take turns. `side` moves a pop-over or a before
and after to the narrow band beside your face instead:

| You write | It goes to |
|---|---|
| `right` or `screen right` | the right side of the frame, as the viewer sees it |
| `left` or `screen left` | the left side of the frame |
| `my right` | your right hand, which is screen **left** (the camera is not mirrored, see `obs-setup.md`) |
| `my left` | screen right |
| `centered` | the middle of the frame |

When the side you named is busy, the graphic waits for it rather than switching sides. Other
templates ignore `side`, and so do shorts: every card in a 9:16 short is centered. `svt shorts`
says so once per cue when a block names `left` or `right`. Shorts do honor `at`.

## What svt fills

A few templates get values from the video rather than the template default, when the block
leaves them out:

| Template | Left out, svt uses |
|---|---|
| `intro` `title-card` | the video title; music and the logo sting off |
| `outro` `brand-card` | the presenter's name, role and links; music off |
| `lower-third` `glass-card` and `speak-band` | the presenter's name, title and company |
| `extra` `thumbnail` | the video title (no photo: RULES 12) |
| `extra` `waveform` and `waveform-captions` | the data, length and position from the `[PLAY]` clip after the block |

svt also picks a texture per video for full-frame graphics, and a prop per graphic for templates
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
A wrong field or value stops `svt plan` with the script line number. `svt plan` writes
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

`svt plan` copies them into the shot list as `shots = { broll = [...], screen = [...] }` on the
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
python3 -m svt.convert_cues script.md > script-blocks.md
```

It checks that every block renders the same graphic as the cue it replaces, and leaves cues svt
doesn't render as a template (shorts-only cues like `headline` and `captions`) as they are.
`examples/test-scripts/everything-blocks.md` is `everything.md` converted this way.

| One-line cue | Block |
|---|---|
| `intro bumper` | `cue intro` |
| `intro: official bumper` | `cue intro`, `type: official` |
| `outro, end-screen mode` | `cue outro`, `endscreen: 1`, `seconds: 12` |
| `lower third: name` | `cue lower-third` |
| `lower third: topic, "..."` | `cue lower-third`, `name: ...`, `title: This video`, `company: ""` |
| `chapter card: 02 Advice` | `cue extra`, `type: chapter-card`, `number: 02`, `label: Chapter`, `title: Advice` |
| `pop-over: tip, "..."` (also `warning`, `note`) | `cue popover`, `type: callout`, `kind: tip`, `message: ...` |
| `pop-over: quote, "...", "who"` | `cue popover`, `type: callout`, `kind: quote`, `message: ...`, `label: who` |
| `showcase: quote, "...", "who"` | `cue popover`, `type: quote-card`, `quote: ...`, `attribution: who` (wrap words in `*asterisks*` for pink) |
| `pop-over: voice card, kai` | `cue popover`, `type: voice-card`, `voice: kai` |
| `pop-over: stat, 20, "..."` | `cue popover`, `type: stat-count`, `value: 20`, `label: ...` |
| `transition` | `cue transition` |
| `before and after, centered: "a", "b"` | `cue extra`, `type: before-after`, `side: centered`, `before_value: a`, `after_value: b` |
| `steps: "a", "b", "c"` (two to four) | `cue extra`, `type: steps`, `steps: a\|b\|c` |
| `flowchart: "problem", "a", "b", "a result", "b result"` | `cue extra`, `type: flowchart`, `problem: ...`, `left: ...`, `right: ...` |
| `comparison: "Before: x \| y", "After: z \| w"` | `cue extra`, `type: comparison`, `left_title: Before`, `left_items: x\|y`, ... |
| `big text, "One take", "start to finish."` | `cue extra`, `type: big-text`, `value: One take`, `label: ...` |

## The set, after the 2026-12-09 review

One template per job, so there is one obvious pick:

- **A name:** the lower third (`lower third: name`). A topic tag (`lower third: topic`) is its
  second kind.
- **A command:** the terminal one-liner. **A link:** the link card. **A docs page:** the docs
  callout, with its breadcrumb (set `breadcrumb`, or svt makes one from the URL).
- **Advice:** the callout card, `kind` tip, note, warning or quote. A warning is filled in
  Deepgram pink with a warning mark, so keep it for the one thing that must not be missed.
- **A voice:** the voice card. Followed by a `[PLAY]`, it holds for the clip and its bar fills
  over exactly the clip. A voice with no official avatar gets an official artifact, picked by its
  name.
- **A number or a phrase:** the stat (counts up, or down with `from`) and big text (any words).
- **A flow:** steps (2 to 4, top to bottom), the flowchart (a problem branching to two options),
  comparison columns, and before and after.
- **Someone else's words or video:** the full-frame quote (`*marked*` words in pink), and the
  showcase frame for a screenshot or a clip quoted from another video, with a progress bar.

Retired, and what they became (the old cue still works and builds the new template):

| Old | Now |
|---|---|
| `lower third: terminal tag` | the terminal one-liner |
| `lower third: link` (the lower-third link kind) | the link card |
| `voice pill` (`extra/voice-pill`) | the voice card |
| `popover/tip-warning` | `popover/callout` |
| the quote card's `layout: card` | `popover/callout`, `kind: quote` |
| `big number` (`extra/kinetic-number`) | `big text` (`extra/big-text`) |

## Every template and field

Generated from the templates by `python3 motion/templates/tools/cue_reference.py`. "Takes" is
what the builder offers; any value the template accepts works in a block.

<!-- FIELDS START -->

### Intro (`cue intro`)

**`type: title-card`** (16:9). Left out, svt fills title with the video title and turns music and the logo sting off.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `title` | Title | words on screen | Title, centered, up to 3 lines: wraps on its own, or break with \n. Best under 30 characters |
| `kicker` | (empty) | words on screen | Small mono line above the title, like Episode 03; empty to hide (the design review shows none) |
| `accent` | off_white | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Kicker color (brand name or hex) |
| `wordmark` | 1 | 1 = the small Deepgram wordmark above the title, 0 = title only | 1 = the small Deepgram wordmark above the title, 0 = title only |
| `columns` | 1 | 1 = the two paper columns at the left and right edges (multiply), 0 = the texture alone | 1 = the two paper columns at the left and right edges (multiply), 0 = the texture alone |
| `title_seconds` | 2.6 | number, 0 to 30 in the builder | How long the title holds before the logo, seconds |
| `logo` | 1 | 1 = end on the official logo animation, 0 = title only | 1 = end on the official logo animation, 0 = title only |
| `logo_seconds` | 3 | number, 0 to 30 in the builder | How much of the logo animation to play, seconds (it builds in 1.2 s, then holds) |
| `logo_sting` | 0 | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) |
| `texture` | c-pink | (empty), a-pink, a-teal, a-amber, a-green, a-rose and 15 more | Voice Texture: a to d with pink, teal, amber, green or rose (c-pink, the fuchsia the design review leads with), or an old felt name; empty for transparent |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off) |
| `wobble` | 0.35 | number, 0 to 1 in the builder | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `music` | (empty) | text | Music file, empty for none (default: picture only, no audio track; svt or a person can set one) |
| `music_offset` | 0 | number, 0 to 30 in the builder | Start this far into the track, seconds |
| `music_volume` | 0.9 | number, 0 to 2 in the builder | Music gain (1 = as is) |

### Outro (`cue outro`)

**`type: brand-card`** (16:9). Left out, svt fills headline, name, role, links and next_label with the presenter, and turns music off.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `look` | plain | text | Retired: the design review drops the props, so plain and props render the same. Kept so old settings still render |
| `headline` | Headline | words on screen | Headline, one line per \n |
| `name` | Name | words on screen | Name |
| `role` | Role | words on screen | Role |
| `links` | Link one\nLink two | words on screen | Link lines, one per \n (mono caps) |
| `next_label` | Next label | words on screen | End screen: mono eyebrow over the video boxes, empty to hide |
| `shapes` | auto,auto,auto | text | Retired: the design review drops the props. Kept so old settings still render |
| `endscreen` | 0 | 1 = end-screen layout (type at the left, 0 = off | 1 = end-screen layout (type at the left, two video boxes at the right, logo bottom left), 0 = short outro |
| `es_props` | 0 | number, 0 to 10 in the builder | Retired: the design review drops the props. Kept so old settings still render |
| `prop` | (empty) | an official prop name (Props tab), auto, or auto:<pool> | Retired: same as shapes. Kept so old settings still render |
| `guides` | 0 | 1 = draw the end-screen boxes (placement check only), 0 = off | 1 = draw the end-screen boxes (placement check only) |
| `text_seconds` | 3 | number, 0 to 30 in the builder | Short outro: how long the text holds before the logo, seconds |
| `logo_seconds` | 3 | number, 0 to 30 in the builder | Short outro: how much of the logo animation to play, seconds (0 = no logo) |
| `logo_sting` | 0 | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Retired with the props. Kept so old settings still render |
| `wobble` | 0 | 1 = strong, 0 = off | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `seconds` | 20 | number, 0 to 40 in the builder | End screen only: length, seconds |
| `texture` | c-pink | (empty), a-pink, a-teal, a-amber, a-green, a-rose and 15 more | Voice Texture: a to d with pink, teal, amber, green or rose (c-pink: the design review ends on fuchsia), or an old felt name; empty for transparent |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | text | End screen: static wordmark file at the bottom left (dark version = off-white wordmark) |
| `music` | (empty) | text | Music file, empty for none (default: picture only, no audio track; svt or a person can set one) |
| `music_offset` | 40 | number, 0 to 80 in the builder | Start this far into the track, seconds |
| `music_volume` | 0.8 | number, 0 to 2 in the builder | Music gain (1 = as is) |

### Lower thirds (`cue lower-third`)

**`type: glass-card`** (16:9 and 9:16). Left out, svt fills name, title and company with the presenter.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `kind` | name | name, tag | name (name over title and company) or tag (an eyebrow over a headline, as This video). A link is popover/link-card |
| `name` | Name | words on screen | The name (name) or the headline (tag) |
| `title` | Title | words on screen | Job title (name) or the eyebrow (tag); empty to hide |
| `company` | Company | words on screen | Company, after the title with a comma (name only); empty to hide |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Accent color for the name and the eyebrow (brand name or hex) |
| `x` | 0 | number, 0 to 1920 in the builder | 16:9 only: card left edge, px; 0 = the Figma spot for the kind (95 name, 73 tag) |
| `y` | 1000 | number, 0 to 1080 in the builder | Card bottom edge, px; a taller card grows upward |
| `width` | 0 | number, 0 to 1920 in the builder | Card width, px; 0 = the Figma width for the kind (16:9: 803 name, 605 tag). Longer text wraps to two lines, then shrinks |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |

**`type: speak-band`** (16:9 and 9:16). Left out, svt fills name, title and company with the presenter.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `name` | Name | words on screen | Name |
| `title` | Title | words on screen | Job title (mono caps), empty to hide |
| `company` | Company | words on screen | Company, after the dot; empty to hide |
| `texture` | d-pink | a-pink, a-teal, a-amber, a-green, a-rose, b-pink and 14 more | Band fill: an official Voice Texture, a to d with pink, teal, amber, green or rose (d-pink); old felt names work too |
| `slab` | soundbar-stone | an official prop name (Props tab), auto, or auto:<pool> | Prop the band top edge cuts off: an official prop by name (soundbar-stone, block-copper ...), a path, auto to pick a sound bar by prop_seed, empty for none |
| `globe` | globe-aluminium | an official prop name (Props tab), auto, or auto:<pool> | Prop sitting on the band top edge: an official prop by name (globe-aluminium, globe-copper ...), a path, auto to pick a globe by prop_seed, empty for none |
| `rock` | 1 | an official prop name (Props tab), auto, or auto:<pool>, 1, 0 | Paper shape at the right end, multiplied over the fill: 1 = the Figma rock, a paper shape or prop by name (rock-a6, column-02 ...), auto to pick a rock by prop_seed, 0 for none |
| `y` | 1080 | number, 0 to 1080 in the builder | Band bottom edge, px (16:9 default 1080, the frame bottom) |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which props auto picks: any whole number, the same number always gives the same props |
| `width` | 0 | number, 0 to 1920 in the builder | Widest the name and title may run, px; 0 = up to the props. Longer text shrinks, then wraps onto a second line and the band grows |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |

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
| `kind` | tip | tip, warning, note, quote | tip, warning, note or quote. warning fills the card in Deepgram pink with a warning mark; keep it rare |
| `label` | (empty) | words on screen | Label, empty for the kind default (Tip, Heads up, Note, Quote); for a quote, who said it |
| `message` | Message | words on screen | The message |
| `kind_color` | (empty) | (empty), fuchsia, off_white, off_black, brass, bakelite and 7 more | Eyebrow color, empty for the accent |
| `width` | 827 | number, 0 to 1920 in the builder | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `prop` | (empty) | an official prop name (Props tab), auto, or auto:<pool> | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none (Mac: no props behind cards) |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which prop auto picks: any whole number, the same number always gives the same prop |

**`type: docs-callout`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `look` | glass | text | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Accent color, used sparingly (brand name or hex) |
| `x` | 64 | number, 0 to 1920 in the builder | 16:9 only: left edge, px |
| `y` | 487 | number, 0 to 1080 in the builder | 16:9 only: top edge, px, used when bottom is 0 |
| `bottom` | 1000 | number, 0 to 1080 in the builder | 16:9 only: card bottom edge, px; the card grows upward from it. 0 places it by its top edge (y) instead |
| `center_y` | 731 | number, 0 to 1920 in the builder | 9:16 only: card center, px (between headline and captions) |
| `breadcrumb` | Breadcrumb / Path | words on screen | Breadcrumb, parts split by /, shown as the eyebrow in off-white |
| `heading` | Heading | words on screen | Heading |
| `excerpt` | Excerpt with a highlight inside it | words on screen | One to three lines from the page |
| `highlight` | highlight | text | Phrase in the excerpt to set in white (no marker bar in the design review), empty for none |
| `url` | url | words on screen | Page URL, in mono caps; empty to hide |
| `width` | 650 | number, 0 to 1920 in the builder | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `prop` | (empty) | an official prop name (Props tab), auto, or auto:<pool> | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none (Mac: no props behind cards) |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which prop auto picks: any whole number, the same number always gives the same prop |

**`type: link-card`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `look` | glass | text | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Accent color, used sparingly (brand name or hex) |
| `x` | 82 | number, 0 to 1920 in the builder | 16:9 only: left edge, px |
| `y` | 579 | number, 0 to 1080 in the builder | 16:9 only: top edge, px, used when bottom is 0 |
| `bottom` | 1000 | number, 0 to 1080 in the builder | 16:9 only: card bottom edge, px; the card grows upward from it. 0 places it by its top edge (y) instead |
| `center_y` | 731 | number, 0 to 1920 in the builder | 9:16 only: card center, px (between headline and captions) |
| `url` | url | words on screen | URL |
| `site` | Site | words on screen | Site name: not shown on the design review card, kept so older cues still render |
| `icon` | (empty) | text | Icon above the title: discord, link, play, copy or arrow-outward, none for no icon; empty picks from the URL (discord for a Discord link, else link: the set has no GitHub mark) |
| `title` | Title | words on screen | Page title |
| `description` | Description | words on screen | A line or two about it, empty to hide |
| `width` | 605 | number, 0 to 1920 in the builder | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `prop` | (empty) | an official prop name (Props tab), auto, or auto:<pool> | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none (Mac: no props behind cards) |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which prop auto picks: any whole number, the same number always gives the same prop |

**`type: quote-card`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `quote` | Quote with a *key phrase* | words on screen | The quote (curly quotes are added). Wrap words in *asterisks* to set them in the accent |
| `attribution` | Attribution | words on screen | Who said it, under the quote after a dash; empty to hide |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Color of the *marked* words (brand name or hex) |
| `center_y` | 731 | number, 0 to 1920 in the builder | 9:16 only: center of the quote, px |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Not used: cards carry no props since the design review (svt still sends it) |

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
| `prop_seed` | 1 | number, 0 to 999 in the builder | Not used: cards carry no props since the design review (svt still sends it) |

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
| `prop` | (empty) | an official prop name (Props tab), auto, or auto:<pool> | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none (Mac: no props behind cards) |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which prop auto picks: any whole number, the same number always gives the same prop |

**`type: voice-card`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `voice` | kai | colin, alexis, haley, kai, meena, cole and 11 more | Voice: colin, alexis, haley, kai, meena, cole, gemma, hannah, miles, kit, sean, cliff, bree, sienna, brittany, brooke or heather (picks the avatar and tile color) |
| `name` | (empty) | words on screen | Name on the card, empty for the voice name |
| `descriptor` | Descriptor | words on screen | Accent line in mono caps: the first word shows at full white, the rest at 50% (Singaporean clear & professional) |
| `color` | (empty) | (empty), fuchsia, off_white, off_black, brass, bakelite and 7 more | Tile color, empty for the voice color from Figma (brand name or hex) |
| `avatar` | (empty) | text | Avatar image, empty for the official one for the voice (a voice with none gets an official artifact picked by its name) |
| `timeline` | 1 | 1 = a thin timeline bar beside the play button that fills while the card holds, 0 = off | 1 = a thin timeline bar beside the play button that fills while the card holds, or over the clip when clip_seconds is set (the frame 16 note in the design review); 0 = the play button alone |
| `clip_seconds` | 0 | number, 0 to 30 in the builder | Length of the voice clip it plays, seconds; the bar fills over exactly that. 0 = fill while the card holds (svt sets it from the [PLAY] after the cue) |
| `clip_start` | 1 | number, 0 to 10 in the builder | When the clip starts, seconds into the card |
| `scale` | 1 | 1 = the website card, 0 = off | Card size (1 = the website card, 432 wide) |
| `x` | 1422 | number, 0 to 1920 in the builder | 16:9 only: left edge, px |
| `y` | 55 | number, 0 to 1080 in the builder | 16:9 only: top edge, px |
| `center_y` | 731 | number, 0 to 1920 in the builder | 9:16 only: card center, px (between headline and captions) |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |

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

**`type: before-after`** (16:9). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `before_label` | Before label | words on screen | Before eyebrow (white 70%) |
| `before_value` | Before value | words on screen | Before title (\n for a line break) |
| `before_note` | Before note | words on screen | Before note under the title, empty to hide |
| `after_label` | After label | words on screen | After eyebrow (in the accent) |
| `after_value` | After value | words on screen | After title (\n for a line break) |
| `after_note` | After note | words on screen | After note under the title, empty to hide |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | After eyebrow and arrow color (brand name or hex) |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `width` | 0 | number, 0 to 1920 in the builder | Width of the whole piece, px; 0 = the review layout (two 491 px cards, 1552 across). Under 900 the cards stack, before above after, so the piece fits a side band beside a face (svt uses 440) |
| `x` | 193 | number, 0 to 1920 in the builder | Left edge, px; -1 = centered (the side bands start at 96 and 1384) |
| `y` | -1 | number, -1 to 1080 in the builder | Top edge, px; -1 = placed by bottom |
| `bottom` | 923 | number, 0 to 1080 in the builder | With y -1: bottom edge, px (923 puts the review layout at y 728; svt uses 960 to sit above the player controls); 0 = centered |
| `texture` | (empty) | (empty), a-pink, a-teal, a-amber, a-green, a-rose and 15 more | Voice Texture backdrop: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name; empty to sit over footage |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off; only with a texture backdrop) |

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
| `fade_in` | 0 | number, 0 to 10 in the builder | Seconds the whole card fades in over what is under it, 0 for a cut. svt sets it when the card follows a transition |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off) |

**`type: comparison`** (16:9).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `left_title` | Before | words on screen | Left column heading |
| `left_items` | Three takes\|Cut by hand\|An afternoon in the edit | words on screen | Left column bullets, separated by \|, two to six |
| `right_title` | After | words on screen | Right column heading |
| `right_items` | One take\|svt finds the cuts\|Done before lunch | words on screen | Right column bullets, separated by \|, two to six |
| `eyebrow` | (empty) | words on screen | Mono caps line above both columns; empty to hide |
| `pick` | none | words on screen | none, left or right: the picked column keeps its accent and the other dims to 70% |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Heading rule and bullet color (brand name or hex) |
| `shade` | 0.75 | number, 0 to 1 in the builder | Black layer over the footage, 0 to 1 (0.75 is the quote card dimming; 0 for none) |
| `seconds` | 7 | number, 0 to 30 in the builder | On screen, seconds |
| `top` | 64 | number, 0 to 192 in the builder | Top of the area the columns are centered in, px |
| `bottom` | 960 | number, 0 to 1080 in the builder | Bottom of that area, px (960 keeps it above the player controls) |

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
| `pick` | none | words on screen | none, left or right: the picked branch stays bright and the other dims to 70% |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Arrow and eyebrow color (brand name or hex) |
| `shade` | 0.75 | number, 0 to 1 in the builder | Black layer over the footage, 0 to 1 (0.75 is the quote card dimming; 0 for none) |
| `seconds` | 7 | number, 0 to 30 in the builder | On screen, seconds |
| `top` | 64 | number, 0 to 192 in the builder | Top of the area the chart is centered in, px |
| `bottom` | 960 | number, 0 to 1080 in the builder | Bottom of that area, px (960 keeps it above the player controls) |

**`type: follow-nudge`** (16:9).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `handle` | @handle | words on screen | Handle |
| `line` | Line | words on screen | Line under the handle |
| `initials` | IN | words on screen | Initials in the circle (when there is no photo) |
| `photo` | (empty) | text | Headshot image path, empty for initials |
| `look` | pill | pill, card | pill (the official name-pill glass) or card (the official card glass, darker, for busy footage). Old names: paper = pill, glass = card |
| `texture` | d-pink | a-pink, a-teal, a-amber, a-green, a-rose, b-pink and 14 more | Voice Texture behind the initials: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Bell dot color |
| `right` | 192 | number, 0 to 1920 in the builder | Gap from the right edge, px |
| `bottom` | 140 | number, 0 to 1080 in the builder | Gap from the bottom edge, px |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |

**`type: handoff-chip`** (16:9).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `source_label` | Voice agent | words on screen | Left card kicker |
| `source_value` | Takes the order | words on screen | Left card headline (\n for a line break) |
| `chip` | transcript | words on screen | Text on the chip that travels, short |
| `targets` | Order system\|Kitchen screen | words on screen | Right cards, split with \| |
| `notes` | wants digits\|wants shorthand | words on screen | One mono note per right card, split with \|, empty to hide |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Chip and kicker dot color |
| `seconds` | 6 | number, 0 to 30 in the builder | On screen, seconds |
| `texture` | (empty) | (empty), a-pink, a-teal, a-amber, a-green, a-rose and 15 more | Voice Texture backdrop (d-pink etc.); empty to sit over footage |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (only with a texture backdrop) |

**`type: shorts-progress`** (9:16).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `seconds` | 30 | number, 0 to 60 in the builder | Length of the short, seconds (the bar fills over this) |
| `chapters` | 9,21 | text | Section breaks at these seconds, comma list, empty for none |
| `labels` | one\|two\|three | words on screen | Optional label per section, \| separated, empty for none |
| `fill` | off_white | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Fill color (brand name or hex) |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Leading dot color |
| `y` | 286 | number, 0 to 1080 in the builder | Bar top, px (the safe rectangle starts at 270) |

**`type: showcase`** (16:9 and 9:16).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `mode` | auto | (empty), auto, image, video, quote | What the frame holds: auto (from the media file: image or video), image, video, or quote. With no media and no mode, it shows an empty Media placeholder |
| `media` | (empty) | text | Screenshot or inset video: a file path (absolute paths are linked in by render.py), empty for the placeholder |
| `media_start` | 0 | number, 0 to 30 in the builder | Inset video: start this far into the clip, seconds |
| `media_audio` | 0 | number, 0 to 10 in the builder | Inset video: 1 keeps its sound, 0 mutes it |
| `progress` | 1 | 1 = a thin progress bar along the bottom of the clip that fills as it plays, 0 = none | Inset video: 1 = a thin progress bar along the bottom of the clip that fills as it plays, 0 = none |
| `fit` | contain | contain, cover | Media fit in its box: contain (whole picture, letterboxed) or cover (fill and crop) |
| `aspect` | 16:9 | 16:9, 4:3, 1:1, 9:16 | Media box shape, like 16:9, 4:3, 1:1 or 9:16 (fits inside the design frame, 1522x856 in 16:9) |
| `label` | Label | words on screen | Mono caps line above the frame, empty to hide |
| `caption` | Caption | words on screen | Mono caps line under the frame, empty to hide |
| `quote` | Quote | words on screen | Quote mode: the quote (wraps and shrinks to fit; curly quotes are added) |
| `attribution` | Attribution | words on screen | Quote mode: who said it, set like the caption, empty to hide |
| `background` | gradient | words on screen | gradient (the design: color into off-white) or blur (the talking head from backdrop, blurred and darkened) |
| `color` | purple | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Gradient color, solid to 55 percent: purple, blue, a brand name or a hex |
| `backdrop` | (empty) | text | Blur background only: the talking-head clip (or a still) to blur; empty renders a smoked layer over footage |
| `backdrop_start` | 0 | number, 0 to 30 in the builder | Backdrop clip in-point, seconds |
| `blur` | 36 | number, 0 to 100 in the builder | Backdrop blur, px |
| `dim` | 0.55 | number, 0 to 1 in the builder | Blur background: smoked layer strength 0 to 1 when there is no backdrop |
| `seconds` | 8 | number, 0 to 30 in the builder | On screen, seconds (fade in and out included) |

**`type: steps`** (16:9).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `steps` | Record\|Transcribe\|Cut\|Export | words on screen | Two to four steps, separated by \|, top to bottom (\n inside a step for a line break). More than four keeps the first four |
| `notes` | (empty) | words on screen | A note under each step, separated by \| in the same order; empty to hide |
| `eyebrow` | Step {n} | words on screen | Eyebrow over each card; {n} is the step number. Empty to hide |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Last eyebrow and arrow color (brand name or hex) |
| `seconds` | 6 | number, 0 to 30 in the builder | On screen, seconds |
| `width` | 600 | number, 0 to 1920 in the builder | Card width, px |
| `x` | 96 | number, 0 to 1920 in the builder | Left edge, px; -1 = centered |
| `top` | 64 | number, 0 to 192 in the builder | Top of the area the stack is centered in, px |
| `bottom` | 960 | number, 0 to 1080 in the builder | Bottom of that area, px (960 keeps it above the player controls) |

**`type: thumbnail`** (16:9). Left out, svt fills headline with the video title and leaves photo empty (no cutout of you in a video, RULES 12).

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

**`type: waveform`** (16:9 and 9:16). svt fills data, seconds and lead_seconds from the [PLAY] clip after the block; the card sits top right.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `data` | media/sample.json | text | Waveform data from tools/waveform.py peaks |
| `audio` | media/sample.mp3 | text | Audio to carry in the MOV, empty for silent |
| `bars` | 20 | number, 4 to 96 in the builder | Number of bars across the whole clip |
| `bar_width` | 20 | number, 0 to 60 in the builder | Bar width, px (bars touch, no gap) |
| `min_height` | 20 | number, 0 to 60 in the builder | Shortest bar, px, so silence still shows |
| `max_height` | 105 | number, 0 to 315 in the builder | Tallest bar, px |
| `x` | -1 | number, -1 to 1920 in the builder | Card left edge, px; -1 = centered |
| `y` | -1 | number, -1 to 1080 in the builder | Card top edge, px; -1 = low and centered in front of the speaker (bottom edge at 930) |
| `scale` | 1 | 1 = the design size (480 px wide), 0 = off | Card size, 1 = the design size (480 px wide) |
| `lead_seconds` | 0 | number, 0 to 30 in the builder | Seconds before the clip starts playing (svt passes 0.4, so the card is in before the voice) |
| `entrance` | 1 | 1 = rise in and fade out, 0 = on for the whole clip | 1 = rise in and fade out, 0 = on for the whole clip |
| `seconds` | 0 | number, 0 to 30 in the builder | Length, seconds; 0 = the audio length plus lead_seconds |

**`type: waveform-captions`** (16:9). svt fills data, words, seconds and lead_seconds from the [PLAY] clip after the block; the card sits top right.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `data` | media/sample.json | text | Waveform data from tools/waveform.py peaks |
| `words` | media/sample.transcript.json | text | Transcript from tools/transcript.py (Deepgram word timings) |
| `audio` | media/sample.mp3 | text | Audio to carry in the MOV, empty for silent |
| `bars` | 20 | number, 4 to 96 in the builder | Number of bars across the whole clip |
| `bar_width` | 20 | number, 0 to 60 in the builder | Bar width, px (bars touch, no gap) |
| `min_height` | 20 | number, 0 to 60 in the builder | Shortest bar, px, so silence still shows |
| `max_height` | 105 | number, 0 to 315 in the builder | Tallest bar, px |
| `size` | 60 | number, 12 to 200 in the builder | Caption size, px (a long line shrinks to fit the card) |
| `max_chars` | 14 | number, 4 to 80 in the builder | Longest caption line, characters |
| `x` | -1 | number, -1 to 1920 in the builder | Card left edge, px; -1 = centered |
| `y` | -1 | number, -1 to 1080 in the builder | Card top edge, px; -1 = low and centered in front of the speaker (bottom edge at 930) |
| `scale` | 1 | 1 = the design size (480 px wide), 0 = off | Card size, 1 = the design size (480 px wide) |
| `lead_seconds` | 0 | number, 0 to 30 in the builder | Seconds before the clip starts playing (svt passes 0.4, so the card is in before the voice) |
| `entrance` | 1 | 1 = rise in and fade out, 0 = on for the whole clip | 1 = rise in and fade out, 0 = on for the whole clip |
| `seconds` | 0 | number, 0 to 30 in the builder | Length, seconds; 0 = the audio length plus lead_seconds |

<!-- FIELDS END -->
