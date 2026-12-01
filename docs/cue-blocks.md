# Cue blocks

A cue block asks for one motion graphic in a script and spells out every setting it uses. The
words you say decide when it plays; the block decides what plays and how it looks.

````markdown
> hi, I'm Sam. I make developer videos at Deepgram.
```cue lower-third
type: speak-band
color: amber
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
- `type` names the template in that folder, like `type: tip-warning`. `intro` defaults to
  `title-card`, `outro` to `brand-card` and `lower-third` to `speak-band`. A `transition` with no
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

Pop-overs and before and after sit in the clear band beside your face. svt picks a free side,
right first. `side` picks it for you:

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
| `lower-third` `speak-band` | the presenter's name, title and company |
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
| `pop-over: tip, "..."` | `cue popover`, `type: tip-warning`, `kind: tip`, `message: ...` |
| `pop-over: stat, 20, "..."` | `cue popover`, `type: stat-count`, `value: 20`, `label: ...` |
| `transition` | `cue transition` |
| `before and after, centered: "a", "b"` | `cue extra`, `type: before-after`, `side: centered`, `before_value: a`, `after_value: b` |

## Every template and field

Generated from the templates by `python3 motion/templates/tools/cue_reference.py`. "Takes" is
what the builder offers; any value the template accepts works in a block.

<!-- FIELDS START -->

### Intro (`cue intro`)

**`type: title-card`** (16:9). Left out, svt fills title with the video title and turns music and the logo sting off.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `title` | Title | words on screen | Title, centered, up to 3 lines: wraps on its own, or break with \n. Best under 30 characters |
| `kicker` | Kicker | words on screen | Small mono line above the title, like Episode 03; empty to hide |
| `accent` | off_white | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Kicker dot color (brand name or hex) |
| `title_seconds` | 2.6 | number, 0 to 30 in the builder | How long the title holds before the logo, seconds |
| `logo` | 1 | 1 = end on the official logo animation, 0 = title only | 1 = end on the official logo animation, 0 = title only |
| `logo_seconds` | 3 | number, 0 to 30 in the builder | How much of the logo animation to play, seconds (it builds in 1.2 s, then holds) |
| `logo_sting` | 0 | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) |
| `texture` | d-pink | (empty), a-pink, a-teal, a-amber, a-green, a-rose and 15 more | Voice Texture: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name; empty for transparent |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off) |
| `wobble` | 0.35 | number, 0 to 1 in the builder | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `music` | (empty) | text | Music file, empty for none (default: picture only, no audio track; svt or a person can set one) |
| `music_offset` | 0 | number, 0 to 30 in the builder | Start this far into the track, seconds |
| `music_volume` | 0.9 | number, 0 to 2 in the builder | Music gain (1 = as is) |

### Outro (`cue outro`)

**`type: brand-card`** (16:9). Left out, svt fills headline, name, role, links and next_label with the presenter, and turns music off.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `look` | plain | plain, props | plain (type alone on the texture) or props (official props drift in at the sides). Old names: glass and paper = plain, stone = props |
| `headline` | Headline | words on screen | Headline, one line per \n |
| `name` | Name | words on screen | Name |
| `role` | Role | words on screen | Role |
| `links` | Link one\nLink two | words on screen | Link lines, one per \n (mono) |
| `next_label` | Next label | words on screen | End screen: label over the video boxes |
| `shapes` | auto,auto,auto | text | Up to 3 props: in the props look at the sides, on the end screen in the gaps. auto picks by prop_seed (auto:globe for a globe), or name them (column-04,globe-copper ...), or a set (stones, copper, glass, warm, objects, columns, mixed) |
| `endscreen` | 0 | 1 = end-screen layout, 0 = short outro | 1 = end-screen layout, 0 = short outro |
| `es_props` | 1 | 1 = official props in the gaps around the type and the YouTube boxes (never over them), 0 = none | End screen only: 1 = official props in the gaps around the type and the YouTube boxes (never over them), 0 = none |
| `prop` | (empty) | an official prop name (Props tab), auto, or auto:<pool> | Same as shapes (the name the other templates use); when set it wins over shapes |
| `guides` | 0 | 1 = draw the end-screen boxes (placement check only), 0 = off | 1 = draw the end-screen boxes (placement check only) |
| `text_seconds` | 3 | number, 0 to 30 in the builder | Short outro: how long the text holds before the logo, seconds |
| `logo_seconds` | 3 | number, 0 to 30 in the builder | Short outro: how much of the logo animation to play, seconds (0 = no logo) |
| `logo_sting` | 0 | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which props auto picks: any whole number, the same number always gives the same props |
| `wobble` | 0 | 1 = strong, 0 = off | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `seconds` | 20 | number, 0 to 40 in the builder | End screen only: length, seconds |
| `texture` | d-pink | (empty), a-pink, a-teal, a-amber, a-green, a-rose and 15 more | Voice Texture: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name; empty for transparent |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | text | End screen: static wordmark file (dark version = off-white wordmark) |
| `music` | (empty) | text | Music file, empty for none (default: picture only, no audio track; svt or a person can set one) |
| `music_offset` | 40 | number, 0 to 80 in the builder | Start this far into the track, seconds |
| `music_volume` | 0.8 | number, 0 to 2 in the builder | Music gain (1 = as is) |

### Lower thirds (`cue lower-third`)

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

**`type: docs-callout`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `look` | glass | text | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Accent color, used sparingly (brand name or hex) |
| `x` | 920 | number, 0 to 1920 in the builder | 16:9 only: left edge, px |
| `y` | 210 | number, 0 to 1080 in the builder | 16:9 only: top edge, px |
| `center_y` | 731 | number, 0 to 1920 in the builder | 9:16 only: card center, px (between headline and captions) |
| `breadcrumb` | Breadcrumb / Path | words on screen | Breadcrumb, parts split by / |
| `heading` | Heading | words on screen | Heading |
| `excerpt` | Excerpt with a highlight inside it | words on screen | One or two lines from the page |
| `highlight` | highlight | text | Phrase in the excerpt to mark, empty for none |
| `url` | url | words on screen | Page URL |
| `width` | 780 | number, 0 to 1920 in the builder | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `prop` | auto | an official prop name (Props tab), auto, or auto:<pool> | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which prop auto picks: any whole number, the same number always gives the same prop |

**`type: link-card`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `look` | glass | text | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Accent color, used sparingly (brand name or hex) |
| `x` | 920 | number, 0 to 1920 in the builder | 16:9 only: left edge, px |
| `y` | 250 | number, 0 to 1080 in the builder | 16:9 only: top edge, px |
| `center_y` | 731 | number, 0 to 1920 in the builder | 9:16 only: card center, px (between headline and captions) |
| `url` | url | words on screen | URL |
| `site` | Site | words on screen | Site name above the title, empty to hide |
| `title` | Title | words on screen | Page title |
| `description` | Description | words on screen | One line about it, empty to hide |
| `width` | 760 | number, 0 to 1920 in the builder | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `prop` | auto | an official prop name (Props tab), auto, or auto:<pool> | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which prop auto picks: any whole number, the same number always gives the same prop |

**`type: quote-card`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `look` | glass | text | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Accent color, used sparingly (brand name or hex) |
| `x` | 900 | number, 0 to 1920 in the builder | 16:9 only: left edge, px |
| `y` | 230 | number, 0 to 1080 in the builder | 16:9 only: top edge, px |
| `center_y` | 731 | number, 0 to 1920 in the builder | 9:16 only: card center, px (between headline and captions) |
| `quote` | Quote | words on screen | The quote |
| `attribution` | Attribution | words on screen | Who said it |
| `shape` | auto | an official prop name (Props tab), auto, or auto:<pool> | Official prop behind the corner, by name (globe-copper, column-03, speaker-clay ...), auto to pick by prop_seed, auto:globe to pick a globe, empty for none |
| `width` | 760 | number, 0 to 1920 in the builder | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `prop` | (empty) | an official prop name (Props tab), auto, or auto:<pool> | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none (overrides shape) |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which prop auto picks: any whole number, the same number always gives the same prop |

**`type: stat-count`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `look` | glass | text | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Accent color, used sparingly (brand name or hex) |
| `x` | 1000 | number, 0 to 1920 in the builder | 16:9 only: left edge, px |
| `y` | 220 | number, 0 to 1080 in the builder | 16:9 only: top edge, px |
| `center_y` | 731 | number, 0 to 1920 in the builder | 9:16 only: card center, px (between headline and captions) |
| `value` | 123 | number, 0 to 369 in the builder | The number |
| `prefix` | (empty) | words on screen | Before the number, like $ or ~ |
| `suffix` | Suffix | words on screen | After the number, like ms or % |
| `decimals` | 0 | number, 0 to 4 in the builder | Decimal places |
| `label` | Label | words on screen | What the number is |
| `source` | Source | words on screen | Where it comes from (claims table), empty to hide |
| `fill` | 0.62 | number, 0 to 1 in the builder | How far the accent line draws, 0 to 1 |
| `count_seconds` | 1.2 | number, 0 to 30 in the builder | Count-up time, seconds |
| `width` | 680 | number, 0 to 1920 in the builder | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `prop` | auto | an official prop name (Props tab), auto, or auto:<pool> | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which prop auto picks: any whole number, the same number always gives the same prop |

**`type: terminal-oneliner`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `look` | glass | text | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Accent color, used sparingly (brand name or hex) |
| `x` | 410 | number, 0 to 1920 in the builder | 16:9 only: left edge, px |
| `y` | 170 | number, 0 to 1080 in the builder | 16:9 only: top edge, px |
| `center_y` | 731 | number, 0 to 1920 in the builder | 9:16 only: card center, px (between headline and captions) |
| `command` | command | words on screen | The command |
| `output` | Output | words on screen | One result line, empty to hide |
| `prompt` | $ | words on screen | Prompt |
| `window_title` | Window title | words on screen | Window title |
| `chip` | Chip | words on screen | Chip text, empty to hide |
| `ok_color` | (empty) | (empty), fuchsia, off_white, off_black, brass, bakelite and 7 more | Result line color, empty for the material default |
| `width` | 1100 | number, 0 to 1920 in the builder | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `prop` | auto | an official prop name (Props tab), auto, or auto:<pool> | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which prop auto picks: any whole number, the same number always gives the same prop |

**`type: tip-warning`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `look` | glass | text | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Accent color, used sparingly (brand name or hex) |
| `x` | 900 | number, 0 to 1920 in the builder | 16:9 only: left edge, px |
| `y` | 230 | number, 0 to 1080 in the builder | 16:9 only: top edge, px |
| `center_y` | 731 | number, 0 to 1920 in the builder | 9:16 only: card center, px (between headline and captions) |
| `kind` | warning | tip, warning, note | tip, warning, or note |
| `label` | (empty) | words on screen | Label, empty for the kind default (Tip, Heads up, Note) |
| `message` | Message | words on screen | The message |
| `kind_color` | (empty) | (empty), fuchsia, off_white, off_black, brass, bakelite and 7 more | Override the kind dot color, empty for default |
| `width` | 800 | number, 0 to 1920 in the builder | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `prop` | auto | an official prop name (Props tab), auto, or auto:<pool> | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which prop auto picks: any whole number, the same number always gives the same prop |

**`type: voice-card`** (16:9 and 9:16). Takes `side`.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `voice` | kai | colin, alexis, haley, kai, meena, cole and 11 more | Voice: colin, alexis, haley, kai, meena, cole, gemma, hannah, miles, kit, sean, cliff, bree, sienna, brittany, brooke or heather (picks the avatar and tile color) |
| `name` | (empty) | words on screen | Name on the card, empty for the voice name |
| `descriptor` | Descriptor | words on screen | Mono line: the first word shows at full white, the rest at 50% |
| `color` | (empty) | (empty), fuchsia, off_white, off_black, brass, bakelite and 7 more | Tile color, empty for the voice color from Figma (brand name or hex) |
| `avatar` | (empty) | text | Avatar image, empty for the official one for the voice |
| `progress` | 1 | 1 = the progress fill plays along the track, 0 = a still player | 1 = the progress fill plays along the track, 0 = a still player |
| `scale` | 0.8 | number, 0 to 3 in the builder | Card size (1 = Figma master size, 644x813) |
| `x` | 1180 | number, 0 to 1920 in the builder | 16:9 only: left edge, px |
| `y` | 215 | number, 0 to 1080 in the builder | 16:9 only: top edge, px |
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
| `before_label` | Before label | words on screen | Left kicker |
| `before_value` | Before value | words on screen | Left headline (\n for a line break) |
| `before_note` | Before note | words on screen | Left note (mono), empty to hide |
| `after_label` | After label | words on screen | Right kicker |
| `after_value` | After value | words on screen | Right headline (\n for a line break) |
| `after_note` | After note | words on screen | Right note (mono), empty to hide |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | After kicker dot color |
| `seconds` | 5 | number, 0 to 30 in the builder | On screen, seconds |
| `width` | 0 | number, 0 to 1920 in the builder | Width of the whole piece, px; 0 = the default pair across the middle. Under 900 the cards stack, before above after, so the piece fits a side band beside a face (svt uses 440) |
| `x` | -1 | number, -1 to 1920 in the builder | Left edge, px; -1 = centered (the side bands start at 96 and 1384) |
| `y` | -1 | number, -1 to 1080 in the builder | Top edge, px; -1 = centered vertically |
| `bottom` | 0 | number, 0 to 1080 in the builder | With y -1: bottom edge, px, so the piece sits above the player controls (svt uses 960); 0 = centered |
| `texture` | (empty) | (empty), a-pink, a-teal, a-amber, a-green, a-rose and 15 more | Voice Texture backdrop: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name; empty to sit over footage |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off; only with a texture backdrop) |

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
| `number` | 00 | words on screen | Chapter number, in the kicker after the label, empty to hide |
| `label` | Label | words on screen | Mono kicker word, shown before the number (CHAPTER 02), empty to hide |
| `title` | Title | words on screen | Chapter title, one line per \n |
| `accent` | off_white | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Kicker dot color (brand name or hex) |
| `center_y` | 760 | number, 0 to 1920 in the builder | 9:16 only: center of the type block, px |
| `seconds` | 3 | number, 0 to 30 in the builder | On screen, seconds |
| `texture` | b-teal | (empty), a-pink, a-teal, a-amber, a-green, a-rose and 15 more | Voice Texture: a to d with pink, teal, amber, green or rose (b-teal), or an old felt name; empty for transparent |
| `wobble` | 0.35 | number, 0 to 1 in the builder | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `fade_in` | 0 | number, 0 to 10 in the builder | Seconds the whole card fades in over what is under it, 0 for a cut. svt sets it when the card follows a transition |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off) |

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

**`type: kinetic-number`** (16:9).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `value` | 123 | words on screen | The number as shown (commas, dots, % and the like stay as typed) |
| `suffix` | Suffix | words on screen | After the number, empty for none |
| `label` | Label | words on screen | Line under it |
| `source` | (empty) | words on screen | Source (claims table), empty to hide |
| `count` | 1 | 1 = the number counts up as it lifts in, 0 = it lifts in as is | 1 = the number counts up as it lifts in, 0 = it lifts in as is |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Source dot color |
| `seconds` | 4 | number, 0 to 30 in the builder | On screen, seconds |
| `texture` | b-teal | (empty), a-pink, a-teal, a-amber, a-green, a-rose and 15 more | Voice Texture: a to d with pink, teal, amber, green or rose (b-teal), or an old felt name, empty for transparent |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off) |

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
| `fit` | contain | contain, cover | Media fit in its box: contain (whole picture, letterboxed) or cover (fill and crop) |
| `aspect` | 16:9 | 16:9, 4:3, 1:1, 9:16 | Media box shape, like 16:9, 4:3, 1:1 or 9:16 |
| `media_width` | 1280 | number, 0 to 1920 in the builder | 16:9 only: media box width, px (the height follows aspect, capped at 740) |
| `label` | Label | words on screen | Mono dot kicker above, empty to hide |
| `caption` | Caption | words on screen | Mono line under the media, empty to hide |
| `quote` | Quote | words on screen | Quote mode: the quote (wraps and shrinks to fit) |
| `attribution` | Attribution | words on screen | Quote mode: who said it, empty to hide |
| `backdrop` | (empty) | text | The talking-head clip (or a still) to blur behind the frame; empty renders alpha over footage with a smoked layer (blur the face clip in Resolve for the same span) |
| `backdrop_start` | 0 | number, 0 to 30 in the builder | Backdrop clip in-point, seconds |
| `blur` | 36 | number, 0 to 100 in the builder | Backdrop blur, px |
| `dim` | 0.55 | number, 0 to 1 in the builder | Smoked layer strength 0 to 1 when there is no backdrop |
| `texture` | (empty) | (empty), a-pink, a-teal, a-amber, a-green, a-rose and 15 more | Voice Texture background instead of footage (a to d with pink, teal, amber, green or rose), empty for none; ignored when backdrop is set |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (with a texture background) |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Kicker dot and quote mark color |
| `prop` | (empty) | an official prop name (Props tab), auto, or auto:<pool> | Official prop behind a corner of the frame, by name, auto to pick by prop_seed, auto:<pool>, empty for none |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which prop auto picks |
| `center_y` | 900 | number, 0 to 1920 in the builder | 9:16 only: frame center, px |
| `seconds` | 8 | number, 0 to 30 in the builder | On screen, seconds (blur in and out included) |

**`type: thumbnail`** (16:9). Left out, svt fills headline with the video title and leaves photo empty (no cutout of you in a video, RULES 12).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `headline` | Headline with Hero | words on screen | Headline, 2 to 5 words (\n for a line break) |
| `hero` | Hero | words on screen | Word or phrase in the headline set in the accent color, the official tagline look (one line of it) |
| `tag` | Tag | words on screen | Small mono tag, empty to hide |
| `photo` | (empty) | text | Cutout photo (transparent PNG), empty for none (a placeholder figure shows with glass or no shape) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | text | Logo file (dark version = off-white wordmark) |
| `layout` | left | left, right | Text side: left or right |
| `texture` | d-pink | a-pink, a-teal, a-amber, a-green, a-rose, b-pink and 14 more | Voice Texture: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name |
| `shape` | column-03 | an official prop name (Props tab), auto, or auto:<pool> | Official prop beside the headline, by name (column-03, globe-copper, speaker-clay ...), auto to pick by prop_seed, auto:<pool> for one pool, glass for a glass pane instead, empty for none |
| `accent` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Accent: the hero phrase and the tag dot (brand name or hex) |
| `grain` | 0.35 | number, 0 to 1 in the builder | Grain strength 0 to 1 (0 = off) |
| `prop_seed` | 1 | number, 0 to 999 in the builder | Which prop auto picks: any whole number, the same number always gives the same prop |
| `seconds` | 0.5 | number, 0 to 30 in the builder | Length (a still: keep it short) |

**`type: voice-pill`** (16:9 and 9:16).

| Field | Default | Takes | What it does |
|---|---|---|---|
| `voice` | colin | colin, alexis, haley, kai, meena, cole and 11 more | Voice: colin, alexis, haley, kai, meena, cole, gemma, hannah, miles, kit, sean, cliff, bree, sienna, brittany, brooke or heather (picks the avatar and icon color) |
| `label` | (empty) | words on screen | Text in the pill, empty for the voice name |
| `color` | (empty) | (empty), fuchsia, off_white, off_black, brass, bakelite and 7 more | Icon color, empty for the voice color from Figma (brand name or hex) |
| `avatar` | (empty) | text | Avatar image, empty for the official one for the voice |
| `scale` | 1.5 | number, 0 to 3 in the builder | Pill size (1 = Figma size, 77 px tall) |
| `x` | 192 | number, 0 to 1920 in the builder | 16:9 only: left edge, px |
| `y` | 840 | number, 0 to 1080 in the builder | 16:9 only: top edge, px |
| `center_y` | 1150 | number, 0 to 1920 in the builder | 9:16 only: pill center, px |
| `seconds` | 4 | number, 0 to 30 in the builder | On screen, seconds |

**`type: waveform`** (16:9 and 9:16). svt fills data, seconds and the position from the [PLAY] clip after the block.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `data` | media/sample.json | text | Waveform data from tools/waveform.py peaks |
| `audio` | media/sample.mp3 | text | Audio to carry in the MOV, empty for silent |
| `style` | progress | progress, scroll, spectrum, level | progress (whole clip, fills as it plays), scroll, spectrum, level |
| `material` | glass | glass, paper, clay, stone, bakelite, vinyl, copper, aluminum | glass paper clay stone bakelite vinyl copper aluminum |
| `unplayed` | auto | auto, outline, flat, ghost, glass, same, hidden | Bars not yet played: auto, outline, flat, ghost, glass, same, hidden |
| `brick` | (empty) | text | Slab behind the bars: empty for none, match (same material as the bars), or a material name; use panel none and a taller height |
| `depth` | -1 | number, -1 to 1 in the builder | How far bars stand out, fraction of bar width; -1 = auto (raised on a brick) |
| `panel` | frost | frost, none | Panel behind the bars: frost or none |
| `bars` | 28 | number, 4 to 96 in the builder | Number of bars |
| `gap` | 0.16 | number, 0 to 1 in the builder | Gap between bars, fraction of each slot |
| `radius` | 0.24 | number, 0 to 1 in the builder | Bar corner radius, fraction of bar width (0.5 = pill) |
| `min_height` | 0.07 | number, 0 to 1 in the builder | Shortest bar, fraction of full height, so silence still shows |
| `shadow` | 1 | 1 = soft drop shadow under each bar, 0 = off | 1 = soft drop shadow under each bar |
| `align` | center | center, bottom, top | center, bottom, top |
| `scale` | linear | linear, sqrt, db | Loudness to height: linear, sqrt, db |
| `gain` | 1 | number, 0 to 4 in the builder | Height multiplier |
| `pulse` | 0.8 | number, 0 to 2 in the builder | Progress style: how much bars near the play point bounce with the voice, 0 = still |
| `pulse_width` | 4 | number, 0 to 20 in the builder | Bars either side of the play point that bounce |
| `playhead` | 0 | 1 = thin line at the play point, 0 = off | 1 = thin line at the play point |
| `tint` | (empty) | (empty), fuchsia, off_white, off_black, brass, bakelite and 7 more | Color washed over glass bars, hex, empty for none |
| `width` | 1100 | number, 0 to 1920 in the builder | Panel width, px |
| `height` | 300 | number, 0 to 1080 in the builder | Panel height, px |
| `cx` | 960 | number, 0 to 1920 in the builder | Panel center x, px |
| `cy` | 540 | number, 0 to 1080 in the builder | Panel center y, px |
| `entrance` | 1 | 1 = rise in and fade out, 0 = on for the whole clip | 1 = rise in and fade out, 0 = on for the whole clip |
| `seconds` | 0 | number, 0 to 30 in the builder | Length, seconds; 0 = the audio length |

**`type: waveform-captions`** (16:9). svt fills data, words, seconds and the position from the [PLAY] clip after the block.

| Field | Default | Takes | What it does |
|---|---|---|---|
| `data` | media/sample.json | text | Waveform data from tools/waveform.py peaks |
| `words` | media/sample.transcript.json | text | Transcript from tools/transcript.py (Deepgram word timings) |
| `audio` | media/sample.mp3 | text | Audio to carry in the MOV, empty for silent |
| `style` | progress | progress, scroll, spectrum, level | Waveform: progress, scroll, spectrum, level |
| `material` | glass | text | Waveform material (placeholder looks until design sends real textures) |
| `unplayed` | auto | auto, outline, flat, ghost, glass, same, hidden | Bars not yet played: auto, outline, flat, ghost, glass, same, hidden |
| `panel` | frost | frost, none | Panels behind waveform and captions: frost or none |
| `bars` | 28 | number, 4 to 96 in the builder | Number of bars |
| `gap` | 0.16 | number, 0 to 1 in the builder | Gap between bars, fraction of each slot |
| `radius` | 0.24 | number, 0 to 1 in the builder | Bar corner radius, fraction of bar width |
| `min_height` | 0.07 | number, 0 to 1 in the builder | Shortest bar, fraction of full height, so silence still shows |
| `shadow` | 1 | 1 = soft drop shadow under each bar, 0 = off | 1 = soft drop shadow under each bar |
| `playhead` | 0 | 1 = thin line at the play point, 0 = off | 1 = thin line at the play point |
| `pulse` | 0.8 | number, 0 to 2 in the builder | Progress style: bounce near the play point, 0 = still |
| `width` | 1100 | number, 0 to 1920 in the builder | Width of both panels, px |
| `height` | 260 | number, 0 to 1080 in the builder | Waveform panel height, px |
| `cx` | 960 | number, 0 to 1920 in the builder | Center x, px |
| `cy` | 430 | number, 0 to 1080 in the builder | Waveform center y, px |
| `caption_y` | 720 | number, 0 to 1080 in the builder | Caption center y, px |
| `size` | 56 | number, 12 to 200 in the builder | Caption font size, px |
| `max_chars` | 36 | number, 4 to 80 in the builder | Longest caption line, characters |
| `active` | fuchsia | fuchsia, off_white, off_black, brass, bakelite, clay, led, glass, phosphor, light_gray, pure_black, pure_white | Color of the word being spoken |
| `entrance` | 1 | 1 = rise in and fade out, 0 = on for the whole clip | 1 = rise in and fade out, 0 = on for the whole clip |
| `seconds` | 0 | number, 0 to 30 in the builder | Length, seconds; 0 = the audio length |

<!-- FIELDS END -->
