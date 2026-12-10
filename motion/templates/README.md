# Motion templates

Editable HyperFrames compositions for Sam's videos: intro and outro bumpers, lower thirds,
pop-overs, transitions, and extras. Each one is pieces to assemble, not a finished edit. Every
word, color, logo or image path, music track, and timing is a variable you can change without
touching the code. Everything renders with a transparent background (ProRes 4444 with alpha) so
it stacks over footage in DaVinci Resolve.

Gallery of every style, with looping previews: `motion/renders/templates/index.html`
(renders are gitignored; rebuild them with `render_all.py`, below). One tab per category.
To look at it from a phone on the same network, run `python3 motion/templates/tools/serve.py`
and open the address it prints. PNGs in `motion/renders/templates/stills/` show up in a Stills tab.

## Layout

```
motion/templates/
  assets/            shared, one copy: kit.js, kit.css, and links to brand fonts, logos, gsap, music
  <category>/<style>/
    assets -> ../../assets
    index.html       16:9 (1920x1080), or the only format for that template
    vertical.html    9:16 (1080x1920), when there is one
    main.js, style.css   markup and motion shared by both formats (lower thirds, pop-overs, chapter card)
  previews.json      every preview the gallery shows, with the variables used
  tools/             render.py, render_all.py, gallery.py, catalog.py, sheet.py, new.sh
```

Categories: `intro`, `outro`, `lower-third`, `popover`, `transition`, `extra`.

## Brand materials

Templates are rebuilt from the official Speak 2026 assets (`~/VideoContent/brand-official/`: Mac's
Figma library and videos). The look: type straight on a Voice Texture with no panel, official props
around it, and the Deepgram wordmark centered and alone as the last beat. Panels stay only where
text sits over footage (pop-overs, the lower-third band). Retired styles are in `retired/`.
The shared pieces live in `assets/kit.css` and `assets/kit.js`:

- **Felt** (`.felt`, `K.felt`): an official Voice Texture behind everything, pushed in slowly. The
  `texture` variable picks it: an official name, `<image>-<color>` with image a to d and color
  pink, teal, amber, green or rose (`d-pink` is the lower-third band), or one of the old names
  (purple, violet, green, mint, teal, magenta, dusk, amber), each mapped to the nearest official
  texture. Empty leaves the frame transparent. The felt is never still: it sways a few pixels, breathes a
  little brighter and back every few seconds, and a soft pool of light wanders across it.
  Pass `felt_motion` in `--vars` to scale that (0 = still, 1 = default, 2 = twice as much).
- **Glass**: two official glasses from the Speak 2026 Figma, in `kit.css`. `.card-glass` is the voice
  agent card's (white 5%, radius 26, no stroke); every pop-over, the end-screen frames and the
  before-after cards use it. `.pill-glass` is the voice name pill's (white 20%, white stroke 18% at
  0.5 px, fully rounded); the follow nudge, the shorts progress bar, caption pills and the terminal
  chip use it. Figma's Glass effect refracts what is behind it, but an alpha render has nothing behind
  it, so both carry a smoked off-black under-layer to keep the type legible over footage. The old
  deepgram.com `.glass` stays in `kit.css` for retired templates only.
- **Paper is retired.** The limestone `.paper` stock was our own texture, not an official material.
  Any `look = paper` now falls back to glass, and the caption style `paper` (old name `pop`) is now
  `pill`.
- **Props** (`.shape`, `K.shape(name)`): the official props and paper shapes, cut tight into
  `assets/official/shapes/`: `column-01` to `column-04`, `rock-a1` to `rock-b10`,
  `globe-<material>`, `block-<material>`, `soundbar-<material>` (materials: aluminium, bakelite,
  clay, copper, glass, paper, stone, vinyl) and `speaker-clay`, `trophy-vinyl`, `megaphone-copper`,
  `bulb-stone`, `player-bakelite`, `sand-clock-aluminium`, `key-paper`. The old site names
  (`rock_06`, `globe_paper`, ...) still work and map to the nearest official piece (`K.SHAPES`).
- **Voice avatars**: the 17 official voice agent avatars in `assets/official/avatars/<voice>.png`,
  with each voice's tile color from the Figma variables. `popover/voice-card` and `extra/voice-pill`
  pick them by `voice`.
- **Official clips**: Mac's finished clips, used as is, are listed in `official-clips.json`. Today that
  is the two Speak intro bumpers. They were made for the Speak event and have a different feel, so
  they are the **Official Speak bumper, use only when asked for by name** (svt cue: `intro: official
  bumper`). The gallery shows them after the templates in their category and links the ProRes masters.
  `intro/title-card` is the default intro.
- **Logo animation** (`K.logoEnd`): Mac's logo animation (white wordmark with alpha, played as
  `assets/official/logo/logo-white.webm`) and its sting (`logo-sting.wav`). Intros and outros end on it.
- **Grain** (`.grain`, `K.grain`): film grain that moves 12 times a second; `grain` 0 turns it off.
- **Type**: headlines in Work Sans SemiBold (`.display`: 90% leading, -3% tracking), body in
  Work Sans, code and labels in Azeret Mono. Design sets headlines in Perfektta, which is
  design-team only; we keep its metrics in Work Sans. Motion uses the site's fast-out, long-settle easing
  (`K.EASE.out`). Text moves by whole lines or words, never single letters.

The Voice Textures come from the Speak 2026 Figma library: `python3 motion/templates/tools/official_textures.py`
copies them from `brand-official/08-figma-assets/` into `brand/textures/`, under both the official and
the old names. `python3 -m svt textures` still writes the older brand-kit PDF cuts over the old names,
so rerun the script after it. `python3 motion/templates/tools/official_assets.py` copies the props,
paper shapes and voice avatars, cuts each one tight, and converts the logo animation into `brand/official/` (needs
ffmpeg with libvpx-vp9). Everything lands in gitignored folders under `brand/`, because these are
Deepgram's files.

## Edit words, colors, and timing

Each template lists its variables at the top of its HTML, in `data-composition-variables`. Change
them per render with `--variables` (or `--variables-file` with a JSON file); anything you leave out
keeps its default:

```
cd motion
npx hyperframes render templates/lower-third/speak-band --format mov --fps 30000/1001 \
  -o renders/templates/lower-third/my-name.mov \
  --variables '{"name":"Sam Gutentag","title":"Developer Advocate","company":"Deepgram","seconds":6}'
```

- **Text slots** default to their own names, so a render with no text shows which slot is which
  (speak-band says Name and Title • Company; quote-card says Quote and Attribution). Each
  template's slots are listed in the catalog below; the gallery has a `<style>-slots` preview of each.
- **Wrapping**: text wraps at word boundaries with balanced lines (never one lonely word on the last
  line), shrinks only when the wrapped block is too tall, and stops shrinking at a readable floor;
  past that the card grows. Pop-overs and before-after take `width`: 440 to 600 makes a narrow
  version for the side band beside a face when a 4K talking head is cropped in.
- **Colors** (`texture`): any of the 20 official Voice Textures, `a` to `d` with `pink`, `teal`,
  `amber`, `green` or `rose`, like `b-teal`. The gallery's Colors tab shows all 20. Old felt names
  (purple, teal, magenta ...) still work.
- **Props** (`prop`, `shape`, `shapes`, `slab`, `globe`): any official prop by name, like
  `globe-copper` or `speaker-clay`; `auto` picks one by `prop_seed`, `auto:globe` picks a globe.
  `shapes` also takes a set: stones, copper, glass, warm, objects, columns, mixed. Pass a different
  `prop_seed` per use and the props vary. The gallery's Props tab shows every name.
- **Wobble** (`wobble`, 0 to 1): the texture warps and drifts like the haze in the official logo
  animation. title-card and chapter-card default to a subtle 0.35; brand-card and the transitions
  default to 0.
- **Accent colors** take a brand name from `brand/brand.toml` (`fuchsia`, `off_white`, `off_black`,
  `brass`, `bakelite`, `clay`, `led`, `glass`, `phosphor`, `light_gray`) or any hex.
  Brand rule: fuchsia is the one strong color per frame.
- **Line breaks**: `\n` inside a text variable forces one. Some templates split on `|` instead (it
  says so in the variable label).
- **Timing**: `seconds` sets the length; entrances and exits are timed from it, so a longer
  `seconds` holds longer.
- **Audio**: our generated intros and outros are picture only. `music` defaults to empty and
  `logo_sting` to 0, so the MOV has no audio track; set either by hand (svt passes `music`) to add
  sound. The official Speak bumpers keep their own audio.
- To change a default for good, edit the `default` in the HTML. To change the look, edit the
  `<style>` block (or `style.css`).
- To start a new style from an old one: `sh motion/templates/tools/new.sh outro/my-style`, then
  copy the old style's files into it.

## Ask Claude for one

Name the template and fill its slots in plain words. Claude turns it into one `render.py` call
(add `--name` so it doesn't overwrite the gallery preview):

| You say | Claude runs |
|---|---|
| Make a speak band lower third, name John Smith, title Head Yapper, company Deepgram | `python3 motion/templates/tools/render.py lower-third/speak-band --name john-smith --vars '{"name":"John Smith","title":"Head Yapper","company":"Deepgram"}'` |
| Same, vertical, for a short | `python3 motion/templates/tools/render.py lower-third/speak-band/vertical.html --name john-smith-vertical --vars '{"name":"John Smith","title":"Head Yapper","company":"Deepgram"}'` |
| A quote card, quote "Latency is a feature", by Ada Lovelace, narrow on the right | `python3 motion/templates/tools/render.py popover/quote-card --name ada --vars '{"quote":"Latency is a feature","attribution":"Ada Lovelace","width":460,"x":1360}'` |
| A title card, "Stream TTS in 10 lines", episode 3, teal | `python3 motion/templates/tools/render.py intro/title-card --name ep3 --vars '{"title":"Stream TTS in 10 lines","kicker":"Episode 03","texture":"b-teal"}'` |
| A stone-fall transition with copper props on amber | `python3 motion/templates/tools/render.py transition/stone-fall --name copper-cut --vars '{"shapes":"copper","texture":"a-amber"}'` |
| A stat pop-over, 186 ms to first byte, with a globe | `python3 motion/templates/tools/render.py popover/stat-count --name ttfb --vars '{"value":186,"suffix":"ms","label":"to the first byte of audio","prop":"auto:globe"}'` |

The finished MOV lands in `motion/renders/templates/<category>/<name>.mov`.

## Swap assets

- **Logo**: intros and outros end on Mac's logo animation, centered and alone (`logo_seconds`
  sets how much of it plays; `logo_sting` 1 adds its sound, off by default). The end screen and the thumbnail
  use the static wordmark, `assets/logo/deepgram-logo-2026-dark.svg` (off-white) or
  `-light.svg` (off-black). The logo is never locked up with another element (RULES 7).
- **Photos**: `photo` (`extra/follow-nudge`, `extra/thumbnail`). Props: `shapes` and `shape`
  (`outro/brand-card` props look, `transition/stone-fall`, `popover/quote-card`, `extra/thumbnail`)
  take the official names above. Put photo files inside `motion/templates/` (for example
  `motion/templates/assets/photos/sam.png`, gitignore it if it is large) and pass the path
  relative to the template folder, like `assets/photos/sam.png`. Or pass an absolute or `~` path:
  `render.py` links any outside file into the template's gitignored `media/` folder first, because
  the renderer only serves the template folder. (`npx hyperframes render` run directly does not do
  this, so link the file in yourself.)
- **Music**: `music`, `music_offset` (where to start in the track), `music_volume`. Off by
  default: title-card and brand-card render picture only, with no audio track. Set `music` (for
  example `assets/music/prettyjohn1-no-copyright-music-591301.mp3` at `music_offset` 5.15, where
  the beat lands) to carry a track inside the MOV. `assets/music` links to `~/VideoContent/music`
  (an absolute link: it works on this Mac only).

## Render

One template, with previews (alpha MOV, MP4 over a dark and a light test background, transparent
PNG still, and a check PNG with the safe area drawn in):

```
python3 motion/templates/tools/render.py intro/title-card
python3 motion/templates/tools/render.py lower-third/speak-band/vertical.html
python3 motion/templates/tools/render.py outro/brand-card --name brand-card-endscreen \
  --vars '{"endscreen":1,"seconds":20}' --still 8
```

Everything in `previews.json`, then the gallery (about 20 minutes):

```
python3 motion/templates/tools/render_all.py            # or: render_all.py popover/
```

Output lands in `motion/renders/templates/<category>/`. Run `npm install` in `motion/` once first.
Telemetry stays off (`HYPERFRAMES_NO_TELEMETRY=1`). `tools/sheet.py` makes a contact sheet of a
preview MP4 for a quick motion check.

## Drop it into Resolve

1. Import the `.mov`. ProRes 4444 carries alpha; Resolve picks it up. If edges look dark or
   haloed, set Clip Attributes > Video > Alpha Mode to Premultiplied (or Straight) and compare.
2. Put it on a video track **above** the footage (the `GFX titles` track in svt timelines).
3. **Transitions**: center the clip on the cut. Each one covers the full frame at its midpoint,
   so the cut underneath is hidden.
4. **Intros and outros** bring their music on the MOV's audio. Unlink and delete it to use the
   picture only, or keep it on A2 `Music`.
5. **End screens**: put the `endscreen` render on the last 20 s of the video. Render once with
   `"guides":1` to see where the YouTube elements go, then render the final with `"guides":0`. In
   YouTube Studio, place two video elements over the right column and the subscribe element in
   the circle, bottom left (boxes in `assets/kit.js`, `ENDSCREEN`).
6. **Shorts (9:16)**: text stays inside the safe rectangle x 65 to 960, y 270 to 1248. Pop-overs
   center on `center_y` (default 731, between the headline and the captions, like the code
   pop-over). Lower thirds sit on their bottom edge `y` (default 1000), above the captions.
   Shorts carry no bumpers and no on-screen call to action (RULES 1b), which is why the
   subscribe nudge is 16:9 only.

## How the templates are built

- `assets/kit.js` (`K`): reads variables, resolves brand color names, fits text to a box,
  splits text into words, seeds random numbers (so renders repeat exactly), places cards in the
  shorts safe area, draws end-screen guides, and registers the timeline.
- **Colors go on elements, not CSS variables.** HyperFrames 0.8.190 did not carry CSS custom
  properties changed at runtime into the rendered frames (text came out black). Elements opt in
  with `data-c="ink"` (text color), `data-bg`, `data-bd` (border), `data-fill`, `data-stroke`,
  naming a variable or a brand color, and `K.theme(v)` paints them.
- **Every template builds inside `K.ready(() => { ... })`**, which waits for the brand fonts.
  Without it, text was measured in a fallback font and the real glyphs overflowed their box.
- Each timeline is a paused GSAP timeline registered as `window.__timelines['root']`, with
  `data-duration` set from `seconds` at load. Do not add a static `data-duration` to the root:
  it overrides the script, so a `seconds` change is ignored.
- `npx hyperframes lint` flags the two-format templates (index.html plus vertical.html, with the
  timeline built in main.js) as missing a duration and as two roots. Both are expected here:
  each file renders on its own with `-c`, and the duration is set at load. Text that changes over time (typing, counters)
  updates from a tween's `onUpdate`, so any frame renders the same when seeked.

## Catalog

Generated from each template's HTML by `python3 motion/templates/tools/catalog.py`.

<!-- CATALOG START -->

### Intro bumpers

**`intro/title-card`** (16:9 `index.html`). The default intro, as Mac's design review draws it: the fuchsia Voice Texture with two paper columns bleeding off the left and right edges, the small Deepgram wordmark over a 190 px centered title that sweeps in left to right, then Mac's logo animation large in the center on the same background. Picture only by default (no music, no sting).

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `title` | Title | a few words; wraps to 3 balanced lines, then shrinks |
| `kicker` | (empty) | one short line |

| Variable | Default | What it does |
|---|---|---|
| `title` | Title | Title, centered, up to 3 lines: wraps on its own, or break with \n. Best under 30 characters |
| `kicker` |  | Small mono line above the title, like Episode 03; empty to hide (the design review shows none) |
| `accent` | off_white | Kicker color (brand name or hex) |
| `wordmark` | 1 | 1 = the small Deepgram wordmark above the title, 0 = title only |
| `columns` | 1 | 1 = the two paper columns at the left and right edges (multiply), 0 = the texture alone |
| `title_seconds` | 2.6 | How long the title holds before the logo, seconds |
| `logo` | 1 | 1 = end on the official logo animation, 0 = title only |
| `logo_seconds` | 3 | How much of the logo animation to play, seconds (it builds in 1.2 s, then holds) |
| `logo_sting` | 0 | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) |
| `texture` | c-pink | Voice Texture: a to d with pink, teal, amber, green or rose (c-pink, the fuchsia the design review leads with), or an old felt name; empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `wobble` | 0.35 | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `music` |  | Music file, empty for none (default: picture only, no audio track; svt or a person can set one) |
| `music_offset` | 0 | Start this far into the track, seconds |
| `music_volume` | 0.9 | Music gain (1 = as is) |

### Outro bumpers

**`outro/brand-card`** (16:9 `index.html`). Sign-off on the fuchsia Voice Texture, no drop shadows. End-screen mode is Mac's design review layout: Thanks for watching, name, role and links at the left, the wordmark bottom left, and two off-black boxes at the right where YouTube's end-screen videos go, under a WATCH NEXT eyebrow; it holds 20 s. The short outro centers the same type, then plays Mac's logo animation large in the center. Picture only by default (no music, no sting).

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `headline` | Headline | a few words; wraps to 3 lines |
| `name` | Name | a name; shrinks, then wraps to 2 lines |
| `role` | Role | one line |
| `links` | Link one\nLink two | one link per \n |
| `next_label` | Next label | a short line |

| Variable | Default | What it does |
|---|---|---|
| `look` | plain | Retired: the design review drops the props, so plain and props render the same. Kept so old settings still render |
| `headline` | Headline | Headline, one line per \n |
| `name` | Name | Name |
| `role` | Role | Role |
| `links` | Link one\nLink two | Link lines, one per \n (mono caps) |
| `next_label` | Next label | End screen: mono eyebrow over the video boxes, empty to hide |
| `shapes` | auto,auto,auto | Retired: the design review drops the props. Kept so old settings still render |
| `endscreen` | 0 | 1 = end-screen layout (type at the left, two video boxes at the right, logo bottom left), 0 = short outro |
| `es_props` | 0 | Retired: the design review drops the props. Kept so old settings still render |
| `prop` |  | Retired: same as shapes. Kept so old settings still render |
| `guides` | 0 | 1 = draw the end-screen boxes (placement check only) |
| `text_seconds` | 3 | Short outro: how long the text holds before the logo, seconds |
| `logo_seconds` | 3 | Short outro: how much of the logo animation to play, seconds (0 = no logo) |
| `logo_sting` | 0 | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) |
| `prop_seed` | 1 | Retired with the props. Kept so old settings still render |
| `wobble` | 0 | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `seconds` | 20 | End screen only: length, seconds |
| `texture` | c-pink | Voice Texture: a to d with pink, teal, amber, green or rose (c-pink: the design review ends on fuchsia), or an old felt name; empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | End screen: static wordmark file at the bottom left (dark version = off-white wordmark) |
| `music` |  | Music file, empty for none (default: picture only, no audio track; svt or a person can set one) |
| `music_offset` | 40 | Start this far into the track, seconds |
| `music_volume` | 0.8 | Music gain (1 = as is) |

### Lower thirds

**`lower-third/glass-card`** (16:9 `index.html`, 9:16 `vertical.html`). Glass card lower third (Mac's design review): one glass card bottom-left, for a name and title or a tag (an eyebrow over a headline, as This video). The text sweeps in left to right. No props, no shadows. Links are popover/link-card; commands are popover/terminal-oneliner.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `name` | Name | a name or a tag headline; wraps to 2 lines, then shrinks |
| `title` | Title | a job title or an eyebrow; one short line |
| `company` | Company | one or two words |

| Variable | Default | What it does |
|---|---|---|
| `kind` | name | name (name over title and company) or tag (an eyebrow over a headline, as This video). A link is popover/link-card |
| `name` | Name | The name (name) or the headline (tag) |
| `title` | Title | Job title (name) or the eyebrow (tag); empty to hide |
| `company` | Company | Company, after the title with a comma (name only); empty to hide |
| `accent` | fuchsia | Accent color for the name and the eyebrow (brand name or hex) |
| `x` | 0 | 16:9 only: card left edge, px; 0 = the Figma spot for the kind (95 name, 73 tag) |
| `y` | 1000 | Card bottom edge, px; a taller card grows upward |
| `width` | 0 | Card width, px; 0 = the Figma width for the kind (16:9: 803 name, 605 tag). Longer text wraps to two lines, then shrinks |
| `seconds` | 5 | On screen, seconds |

**`lower-third/speak-band`** (16:9 `index.html`, 9:16 `vertical.html`). Speak 2026 lower third (Figma: Speak26_Lower thirds direction): a full-width band of Voice Texture rises from the bottom edge, a stone sound bar and a chrome globe break its top edge, the name in Work Sans over a mono caps title and company. Built to Mac's Figma spec.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `name` | Name | a name; shrinks, then wraps to 2 lines |
| `title` | Title | a job title; shrinks, then wraps to 2 lines |
| `company` | Company | one or two words |
| `rock` | 1 | a short line |

| Variable | Default | What it does |
|---|---|---|
| `name` | Name | Name |
| `title` | Title | Job title (mono caps), empty to hide |
| `company` | Company | Company, after the dot; empty to hide |
| `texture` | d-pink | Band fill: an official Voice Texture, a to d with pink, teal, amber, green or rose (d-pink); old felt names work too |
| `slab` | soundbar-stone | Prop the band top edge cuts off: an official prop by name (soundbar-stone, block-copper ...), a path, auto to pick a sound bar by prop_seed, empty for none |
| `globe` | globe-aluminium | Prop sitting on the band top edge: an official prop by name (globe-aluminium, globe-copper ...), a path, auto to pick a globe by prop_seed, empty for none |
| `rock` | 1 | Paper shape at the right end, multiplied over the fill: 1 = the Figma rock, a paper shape or prop by name (rock-a6, column-02 ...), auto to pick a rock by prop_seed, 0 for none |
| `y` | 1080 | Band bottom edge, px (16:9 default 1080, the frame bottom) |
| `prop_seed` | 1 | Which props auto picks: any whole number, the same number always gives the same props |
| `width` | 0 | Widest the name and title may run, px; 0 = up to the props. Longer text shrinks, then wraps onto a second line and the band grows |
| `seconds` | 5 | On screen, seconds |

### Pop-overs

**`popover/callout`** (16:9 `index.html`, 9:16 `vertical.html`). Callout card on the design review glass: a mono eyebrow (Tip, Heads up, Note, Quote) over the message as an 80 px headline, swept in left to right. kind = tip, warning, note or quote. A warning is filled in Deepgram pink with a warning mark, for the rare thing that must not be missed.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `label` | (empty) | one short line |
| `message` | Message | one or two sentences |

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 73 | 16:9 only: left edge, px |
| `y` | 718 | 16:9 only: top edge, px, used when bottom is 0 |
| `bottom` | 1000 | 16:9 only: card bottom edge, px; the card grows upward from it. 0 places it by its top edge (y) instead |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `kind` | tip | tip, warning, note or quote. warning fills the card in Deepgram pink with a warning mark; keep it rare |
| `label` |  | Label, empty for the kind default (Tip, Heads up, Note, Quote); for a quote, who said it |
| `message` | Message | The message |
| `kind_color` |  | Eyebrow color, empty for the accent |
| `width` | 827 | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | On screen, seconds |
| `prop` |  | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none (Mac: no props behind cards) |
| `prop_seed` | 1 | Which prop auto picks: any whole number, the same number always gives the same prop |

**`popover/docs-callout`** (16:9 `index.html`, 9:16 `vertical.html`). Docs callout on the design review glass card: the breadcrumb as an off-white mono eyebrow, the heading as an 80 px headline, the excerpt, then the URL in mono caps, swept in left to right.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `breadcrumb` | Breadcrumb / Path | parts split by / |
| `heading` | Heading | a short line |
| `excerpt` | Excerpt with a highlight inside it | one or two sentences |
| `url` | url | a URL; shrinks to fit |

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 64 | 16:9 only: left edge, px |
| `y` | 487 | 16:9 only: top edge, px, used when bottom is 0 |
| `bottom` | 1000 | 16:9 only: card bottom edge, px; the card grows upward from it. 0 places it by its top edge (y) instead |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `breadcrumb` | Breadcrumb / Path | Breadcrumb, parts split by /, shown as the eyebrow in off-white |
| `heading` | Heading | Heading |
| `excerpt` | Excerpt with a highlight inside it | One to three lines from the page |
| `highlight` | highlight | Phrase in the excerpt to set in white (no marker bar in the design review), empty for none |
| `url` | url | Page URL, in mono caps; empty to hide |
| `width` | 650 | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | On screen, seconds |
| `prop` |  | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none (Mac: no props behind cards) |
| `prop_seed` | 1 | Which prop auto picks: any whole number, the same number always gives the same prop |

**`popover/link-card`** (16:9 `index.html`, 9:16 `vertical.html`). Link on the design review glass card: an icon, the page title as an 80 px headline, a description, then the URL in mono caps, swept in left to right.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `url` | url | a URL; shrinks to fit |
| `site` | Site | a short line |
| `title` | Title | a page title; wraps, then shrinks |
| `description` | Description | one line |

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 82 | 16:9 only: left edge, px |
| `y` | 579 | 16:9 only: top edge, px, used when bottom is 0 |
| `bottom` | 1000 | 16:9 only: card bottom edge, px; the card grows upward from it. 0 places it by its top edge (y) instead |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `url` | url | URL |
| `site` | Site | Site name: not shown on the design review card, kept so older cues still render |
| `icon` |  | Icon above the title: discord, link, play, copy or arrow-outward, none for no icon; empty picks from the URL (discord for a Discord link, else link: the set has no GitHub mark) |
| `title` | Title | Page title |
| `description` | Description | A line or two about it, empty to hide |
| `width` | 605 | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | On screen, seconds |
| `prop` |  | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none (Mac: no props behind cards) |
| `prop_seed` | 1 | Which prop auto picks: any whole number, the same number always gives the same prop |

**`popover/quote-card`** (16:9 `index.html`, 9:16 `vertical.html`). The full-frame quote from Mac's design review: the footage dims under a black layer at 75%, the quote sweeps in centered at 154 px with curly quotes, the attribution follows as - source. Words wrapped in *asterisks* are set in Deepgram pink. A short quote on a card is popover/callout, kind quote.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `quote` | Quote with a *key phrase* | one or two sentences |
| `attribution` | Attribution | a name and a few words |

| Variable | Default | What it does |
|---|---|---|
| `quote` | Quote with a *key phrase* | The quote (curly quotes are added). Wrap words in *asterisks* to set them in the accent |
| `attribution` | Attribution | Who said it, under the quote after a dash; empty to hide |
| `accent` | fuchsia | Color of the *marked* words (brand name or hex) |
| `center_y` | 731 | 9:16 only: center of the quote, px |
| `seconds` | 5 | On screen, seconds |
| `prop_seed` | 1 | Not used: cards carry no props since the design review (svt still sends it) |

**`popover/stat-count`** (16:9 `index.html`, 9:16 `vertical.html`). Stat on the review card, from Mac's design review: a big centered number counts up (or down, from a higher from value), the label sweeps in under it. Top-right by default.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `prefix` | (empty) | a short line |
| `suffix` | Suffix | a short line |
| `label` | Label | one short line |
| `source` | (empty) | a short line |

| Variable | Default | What it does |
|---|---|---|
| `x` | 1422 | 16:9 only: left edge, px |
| `y` | 80 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `value` | 123 | The number |
| `from` | 0 | Where the count starts: 0 counts up; above the number counts down (500 to 120) |
| `prefix` |  | Before the number, like $ or ~ |
| `suffix` | Suffix | After the number, like ms or % |
| `decimals` | 0 | Decimal places |
| `label` | Label | What the number is |
| `source` |  | Where it comes from (claims table), in small mono under the label; empty to hide |
| `count_seconds` | 1.2 | Count time, seconds |
| `width` | 425 | 16:9 only: card width, px (the review card is 425) |
| `seconds` | 5 | On screen, seconds |
| `prop_seed` | 1 | Not used: cards carry no props since the design review (svt still sends it) |

**`popover/terminal-oneliner`** (16:9 `index.html`, 9:16 `vertical.html`). Terminal one-liner on the design review glass card: the window title as a mono eyebrow in the accent, the command typed in Azeret Mono 40, wrapped at its spaces. An optional result line and chip.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `command` | command | one command; shrinks to fit, never wraps |
| `output` | Output | one line |
| `prompt` | $ | a short line |
| `window_title` | Window title | a short line |
| `chip` | Chip | a short line |

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 1465 | 16:9 only: left edge, px |
| `y` | 66 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `command` | command | The command |
| `output` | Output | One result line, empty to hide |
| `prompt` | $ | Prompt |
| `window_title` | Window title | Window title, shown as the eyebrow in the accent; empty to hide |
| `chip` | Chip | Chip text beside the eyebrow, empty to hide |
| `ok_color` |  | Result line color, empty for off-white 70% |
| `width` | 387 | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; a long command wraps at its spaces |
| `seconds` | 5 | On screen, seconds |
| `prop` |  | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none (Mac: no props behind cards) |
| `prop_seed` | 1 | Which prop auto picks: any whole number, the same number always gives the same prop |

**`popover/voice-card`** (16:9 `index.html`, 9:16 `vertical.html`). The deepgram.com voice agent card, from Mac's design review: the official avatar on a tile in the voice color, the name, a mono accent line and a white play button, top-right. An optional timeline bar beside the play button. 17 voices have official avatars; any other voice gets an official artifact picked by its name. The timeline bar fills over the played clip.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `name` | (empty) | a name; shrinks, then wraps to 2 lines |
| `descriptor` | Descriptor | a few words |

| Variable | Default | What it does |
|---|---|---|
| `voice` | kai | Voice: colin, alexis, haley, kai, meena, cole, gemma, hannah, miles, kit, sean, cliff, bree, sienna, brittany, brooke or heather (picks the avatar and tile color) |
| `name` |  | Name on the card, empty for the voice name |
| `descriptor` | Descriptor | Accent line in mono caps: the first word shows at full white, the rest at 50% (Singaporean clear & professional) |
| `color` |  | Tile color, empty for the voice color from Figma (brand name or hex) |
| `avatar` |  | Avatar image, empty for the official one for the voice (a voice with none gets an official artifact picked by its name) |
| `timeline` | 1 | 1 = a thin timeline bar beside the play button that fills while the card holds, or over the clip when clip_seconds is set (the frame 16 note in the design review); 0 = the play button alone |
| `clip_seconds` | 0 | Length of the voice clip it plays, seconds; the bar fills over exactly that. 0 = fill while the card holds (svt sets it from the [PLAY] after the cue) |
| `clip_start` | 1 | When the clip starts, seconds into the card |
| `scale` | 1 | Card size (1 = the website card, 432 wide) |
| `x` | 1422 | 16:9 only: left edge, px |
| `y` | 55 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `seconds` | 5 | On screen, seconds |

### Transitions

**`transition/felt-wipe`** (16:9 `index.html`). A full-frame Voice Texture panel with a soft shadow edge slides across, settles over the cut at the midpoint, and carries on out the far side. Center the clip on the cut.

| Variable | Default | What it does |
|---|---|---|
| `texture` | c-pink | Voice Texture: a to d with pink, teal, amber, green or rose (c-pink), or an old felt name |
| `direction` | right | Travel direction: right, left, down, up |
| `seconds` | 1.2 | Length, seconds (full cover at the midpoint) |
| `wobble` | 0 | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

**`transition/stone-fall`** (16:9 `index.html`). Official stone and paper props tumble down the frame carrying a Voice Texture curtain behind them; the felt covers the cut at the midpoint and a second row of shapes trails it out. Center the clip on the cut.

| Variable | Default | What it does |
|---|---|---|
| `texture` | d-green | Voice Texture: a to d with pink, teal, amber, green or rose (d-green), or an old felt name |
| `shapes` | stones | Props along the curtain edges: a set (stones, copper, glass, warm, objects, columns, mixed), or official props by name, comma separated (rock-a2,globe-copper,speaker-clay ...); auto picks one by prop_seed |
| `direction` | down | Travel direction: down or up |
| `seed` | 4 | Placement and tumble seed |
| `prop_seed` | 1 | Which props auto picks: any whole number, the same number always gives the same props |
| `wobble` | 0 | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `seconds` | 1.3 | Length, seconds (full cover at the midpoint) |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

### Extras

**`extra/before-after`** (16:9 `index.html`). Before and after, from Mac's design review: two review cards with a fuchsia arrow between them. The before card sweeps in dimmed to white 70%, the arrow draws left to right, then the after card sweeps in with a fuchsia eyebrow. Transparent over footage, or on a Voice Texture.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `before_label` | Before label | a short line |
| `before_value` | Before value | a few words |
| `before_note` | Before note | a short line |
| `after_label` | After label | a short line |
| `after_value` | After value | a few words |
| `after_note` | After note | a short line |

| Variable | Default | What it does |
|---|---|---|
| `before_label` | Before label | Before eyebrow (white 70%) |
| `before_value` | Before value | Before title (\n for a line break) |
| `before_note` | Before note | Before note under the title, empty to hide |
| `after_label` | After label | After eyebrow (in the accent) |
| `after_value` | After value | After title (\n for a line break) |
| `after_note` | After note | After note under the title, empty to hide |
| `accent` | fuchsia | After eyebrow and arrow color (brand name or hex) |
| `seconds` | 5 | On screen, seconds |
| `width` | 0 | Width of the whole piece, px; 0 = the review layout (two 491 px cards, 1552 across). Under 900 the cards stack, before above after, so the piece fits a side band beside a face (svt uses 440) |
| `x` | 193 | Left edge, px; -1 = centered (the side bands start at 96 and 1384) |
| `y` | -1 | Top edge, px; -1 = placed by bottom |
| `bottom` | 923 | With y -1: bottom edge, px (923 puts the review layout at y 728; svt uses 960 to sit above the player controls); 0 = centered |
| `texture` |  | Voice Texture backdrop: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name; empty to sit over footage |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off; only with a texture backdrop) |

**`extra/big-text`** (16:9 `index.html`). Callout on a Voice Texture, full frame 16:9, as the design review draws it: the value and its label set as one 190 px centered line on d-pink, sweeping in left to right, with two paper rocks multiplied in at the edges. The number layout keeps the older huge number with a rule and the label under it.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `value` | 123 | a number |
| `suffix` | Suffix | a short line |
| `label` | Label | one short line |
| `source` | (empty) | a short line |

| Variable | Default | What it does |
|---|---|---|
| `value` | 123 | The number or opening words, as shown (commas, dots, % and the like stay as typed) |
| `suffix` | Suffix | Right after the value (a unit like ms), empty for none |
| `label` | Label | The rest of the line: callout sets it after the value in one sentence, number sets it under the number |
| `source` |  | Source (claims table), small mono line under the callout, empty to hide |
| `layout` | callout | callout = value, suffix and label as one big centered line, the design review look (1 take, start to finish); number = the old huge number with a rule and the label under it |
| `count` | 1 | number layout only: 1 = the number counts up as it lifts in, 0 = it lifts in as is |
| `rocks` | 1 | 1 = two paper rocks at the top-right and bottom-left edges (80%, multiply), 0 = the texture alone |
| `accent` | off_white | Source line color (brand name or hex) |
| `seconds` | 4 | On screen, seconds |
| `texture` | d-pink | Voice Texture: a to d with pink, teal, amber, green or rose (d-pink, the design review callout), or an old felt name, empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

**`extra/caption-styles`** (9:16 `index.html`). Brand captions for shorts (9:16), Work Sans, 2 to 4 words at a time, each chunk lifting in whole: outline (off-white with a dark outline, the active word in the accent color, the official tagline look), glass (the chunk on the official card glass, a marker glides under the active word) or pill (a pill in the official name-pill glass glides from word to word).

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `text` | These are the caption words, shown a few at a time | a sentence; shown a few words at a time |

| Variable | Default | What it does |
|---|---|---|
| `text` | These are the caption words, shown a few at a time | What is said |
| `style` | outline | outline (over a face), glass (over a screen), or pill (active word on a glass pill). Old names stroke, box, pop and paper still work |
| `words_per_chunk` | 3 | Words on screen at a time (brand: 2 to 4) |
| `word_seconds` | 0.3 | Seconds per word (even timing for the sample) |
| `center_y` | 1100 | Caption center, px (brand: 1100, or 1150 over a face) |
| `size` | 80 | Font size, px |
| `active` | fuchsia | outline: active word color; glass: marker under the active word |
| `seconds` | 0 | Length, seconds; 0 = fit the text |

**`extra/chapter-card`** (16:9 `index.html`, 9:16 `vertical.html`). Chapter card on a Voice Texture (d-green by default), no panel: a CHAPTER 02 eyebrow in Azeret Mono and a 200 px title, centered, sweeping in left to right. 9:16 centers the same block in the safe area.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `number` | 00 | 1 to 3 characters |
| `label` | Label | one short line |
| `title` | Title | a few words; wraps to 3 balanced lines, then shrinks |

| Variable | Default | What it does |
|---|---|---|
| `number` | 00 | Chapter number, in the eyebrow after the label, empty to hide |
| `label` | Label | Mono eyebrow word, shown before the number (CHAPTER 02), empty to hide |
| `title` | Title | Chapter title, one line per \n |
| `accent` | off_white | Eyebrow color (brand name or hex) |
| `center_y` | 760 | 9:16 only: center of the type block, px |
| `seconds` | 3 | On screen, seconds |
| `texture` | d-green | Voice Texture: a to d with pink, teal, amber, green or rose (d-green, the higher-contrast texture the design review uses for chapters), or an old felt name; empty for transparent |
| `wobble` | 0.35 | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `fade_in` | 0 | Seconds the whole card fades in over what is under it, 0 for a cut. svt sets it when the card follows a transition |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

**`extra/comparison`** (16:9 `index.html`). Comparison columns, full frame: two review cards side by side, each a heading over a bulleted list, over the footage dimmed 75%. Both columns read the same unless pick = left or right dims the other. The heading sweeps in, then the bullets one at a time, left column first.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `left_title` | Before | a short line |
| `left_items` | Three takes\|Cut by hand\|An afternoon in the edit | a short line |
| `right_title` | After | a short line |
| `right_items` | One take\|svt finds the cuts\|Done before lunch | a short line |
| `eyebrow` | (empty) | a short line |
| `pick` | none | a short line |

| Variable | Default | What it does |
|---|---|---|
| `left_title` | Before | Left column heading |
| `left_items` | Three takes\|Cut by hand\|An afternoon in the edit | Left column bullets, separated by \|, two to six |
| `right_title` | After | Right column heading |
| `right_items` | One take\|svt finds the cuts\|Done before lunch | Right column bullets, separated by \|, two to six |
| `eyebrow` |  | Mono caps line above both columns; empty to hide |
| `pick` | none | none, left or right: the picked column keeps its accent and the other dims to 70% |
| `accent` | fuchsia | Heading rule and bullet color (brand name or hex) |
| `shade` | 0.75 | Black layer over the footage, 0 to 1 (0.75 is the quote card dimming; 0 for none) |
| `seconds` | 7 | On screen, seconds |
| `top` | 64 | Top of the area the columns are centered in, px |
| `bottom` | 960 | Bottom of that area, px (960 keeps it above the player controls) |

**`extra/flowchart`** (16:9 `index.html`). Flowchart: a decision tree in the steps card style. A problem card at the top splits with fuchsia arrows into two option cards, each with an optional result card under it. Full frame over the footage dimmed 75%. pick = left or right keeps one branch bright and dims the other. The cards sweep in top to bottom as the arrows draw.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `problem` | Audio arrives in chunks | a short line |
| `problem_eyebrow` | Problem | a short line |
| `left` | Stream it | a short line |
| `left_eyebrow` | Need it live | a short line |
| `left_result` | WebSocket API | a short line |
| `right` | Send the file | a short line |
| `right_eyebrow` | Can wait | a short line |
| `right_result` | REST API | a short line |
| `result_eyebrow` | Use | a short line |
| `pick` | none | a short line |

| Variable | Default | What it does |
|---|---|---|
| `problem` | Audio arrives in chunks | The problem, in the top card (\n for a line break) |
| `problem_eyebrow` | Problem | Eyebrow over the problem; empty to hide |
| `left` | Stream it | The left branch: the first option |
| `left_eyebrow` | Need it live | Eyebrow over the left option, like the condition that leads there; empty to hide |
| `left_result` | WebSocket API | Where the left option ends up, in a card under it; empty for no third row |
| `right` | Send the file | The right branch: the second option |
| `right_eyebrow` | Can wait | Eyebrow over the right option; empty to hide |
| `right_result` | REST API | Where the right option ends up; empty for no third row |
| `result_eyebrow` | Use | Eyebrow over each result card; empty to hide |
| `pick` | none | none, left or right: the picked branch stays bright and the other dims to 70% |
| `accent` | fuchsia | Arrow and eyebrow color (brand name or hex) |
| `shade` | 0.75 | Black layer over the footage, 0 to 1 (0.75 is the quote card dimming; 0 for none) |
| `seconds` | 7 | On screen, seconds |
| `top` | 64 | Top of the area the chart is centered in, px |
| `bottom` | 960 | Bottom of that area, px (960 keeps it above the player controls) |

**`extra/follow-nudge`** (16:9 `index.html`). Subscribe nudge (16:9 only; shorts carry no on-screen call to action, RULES 1b): a pill in the official name-pill glass (or the darker card glass) lifts in at the bottom right with a Voice Texture avatar, the handle in Work Sans and a bell that swings once.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `handle` | @handle | a short line |
| `line` | Line | a short line |
| `initials` | IN | a short line |

| Variable | Default | What it does |
|---|---|---|
| `handle` | @handle | Handle |
| `line` | Line | Line under the handle |
| `initials` | IN | Initials in the circle (when there is no photo) |
| `photo` |  | Headshot image path, empty for initials |
| `look` | pill | pill (the official name-pill glass) or card (the official card glass, darker, for busy footage). Old names: paper = pill, glass = card |
| `texture` | d-pink | Voice Texture behind the initials: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name |
| `accent` | fuchsia | Bell dot color |
| `right` | 192 | Gap from the right edge, px |
| `bottom` | 140 | Gap from the bottom edge, px |
| `seconds` | 5 | On screen, seconds |

**`extra/handoff-chip`** (16:9 `index.html`). Hand-off, 16:9: a source card on the left, one to three system cards on the right, and a glass chip that travels from the source to each system in turn. Transparent over footage, or on a Voice Texture.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `source_label` | Voice agent | a short line |
| `source_value` | Takes the order | a short line |
| `chip` | transcript | a short line |
| `targets` | Order system\|Kitchen screen | a short line |
| `notes` | wants digits\|wants shorthand | a short line |

| Variable | Default | What it does |
|---|---|---|
| `source_label` | Voice agent | Left card kicker |
| `source_value` | Takes the order | Left card headline (\n for a line break) |
| `chip` | transcript | Text on the chip that travels, short |
| `targets` | Order system\|Kitchen screen | Right cards, split with \| |
| `notes` | wants digits\|wants shorthand | One mono note per right card, split with \|, empty to hide |
| `accent` | fuchsia | Chip and kicker dot color |
| `seconds` | 6 | On screen, seconds |
| `texture` |  | Voice Texture backdrop (d-pink etc.); empty to sit over footage |
| `grain` | 0.35 | Grain strength 0 to 1 (only with a texture backdrop) |

**`extra/shorts-progress`** (9:16 `index.html`). Shorts progress (9:16 only): a track in the official name-pill glass along the top of the safe area fills over the whole short, a gap at each section break, and a glass pill names each section as it starts.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `labels` | one\|two\|three | section names split by | |

| Variable | Default | What it does |
|---|---|---|
| `seconds` | 30 | Length of the short, seconds (the bar fills over this) |
| `chapters` | 9,21 | Section breaks at these seconds, comma list, empty for none |
| `labels` | one\|two\|three | Optional label per section, \| separated, empty for none |
| `fill` | off_white | Fill color (brand name or hex) |
| `accent` | fuchsia | Leading dot color |
| `y` | 286 | Bar top, px (the safe rectangle starts at 270) |

**`extra/showcase`** (16:9 `index.html`, 9:16 `vertical.html`). Showcase, 16:9: a full-screen insert for a screenshot, an inset video or a longer quote, on a color into off-white gradient. The picture sits in a plain rounded frame; the label is above it and the caption below, in mono caps, never on the picture.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `label` | Label | one short line |
| `caption` | Caption | one line; shrinks to fit |
| `quote` | Quote | one or two sentences |
| `attribution` | Attribution | a name and a few words |
| `background` | gradient | a short line |

| Variable | Default | What it does |
|---|---|---|
| `mode` | auto | What the frame holds: auto (from the media file: image or video), image, video, or quote. With no media and no mode, it shows an empty Media placeholder |
| `media` |  | Screenshot or inset video: a file path (absolute paths are linked in by render.py), empty for the placeholder |
| `media_start` | 0 | Inset video: start this far into the clip, seconds |
| `media_audio` | 0 | Inset video: 1 keeps its sound, 0 mutes it |
| `progress` | 1 | Inset video: 1 = a thin progress bar along the bottom of the clip that fills as it plays, 0 = none |
| `fit` | contain | Media fit in its box: contain (whole picture, letterboxed) or cover (fill and crop) |
| `aspect` | 16:9 | Media box shape, like 16:9, 4:3, 1:1 or 9:16 (fits inside the design frame, 1522x856 in 16:9) |
| `label` | Label | Mono caps line above the frame, empty to hide |
| `caption` | Caption | Mono caps line under the frame, empty to hide |
| `quote` | Quote | Quote mode: the quote (wraps and shrinks to fit; curly quotes are added) |
| `attribution` | Attribution | Quote mode: who said it, set like the caption, empty to hide |
| `background` | gradient | gradient (the design: color into off-white) or blur (the talking head from backdrop, blurred and darkened) |
| `color` | purple | Gradient color, solid to 55 percent: purple, blue, a brand name or a hex |
| `backdrop` |  | Blur background only: the talking-head clip (or a still) to blur; empty renders a smoked layer over footage |
| `backdrop_start` | 0 | Backdrop clip in-point, seconds |
| `blur` | 36 | Backdrop blur, px |
| `dim` | 0.55 | Blur background: smoked layer strength 0 to 1 when there is no backdrop |
| `seconds` | 8 | On screen, seconds (fade in and out included) |

**`extra/steps`** (16:9 `index.html`). Steps: two to four review cards stacked top to bottom with a fuchsia arrow between each, the before and after style for a short flow. Each card sweeps in after the arrow that points to it; earlier steps sit at white 70% and the last one in full.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `steps` | Record\|Transcribe\|Cut\|Export | a short line |
| `notes` | (empty) | a short line |
| `eyebrow` | Step {n} | a short line |

| Variable | Default | What it does |
|---|---|---|
| `steps` | Record\|Transcribe\|Cut\|Export | Two to four steps, separated by \|, top to bottom (\n inside a step for a line break). More than four keeps the first four |
| `notes` |  | A note under each step, separated by \| in the same order; empty to hide |
| `eyebrow` | Step {n} | Eyebrow over each card; {n} is the step number. Empty to hide |
| `accent` | fuchsia | Last eyebrow and arrow color (brand name or hex) |
| `seconds` | 6 | On screen, seconds |
| `width` | 600 | Card width, px |
| `x` | 96 | Left edge, px; -1 = centered |
| `top` | 64 | Top of the area the stack is centered in, px |
| `bottom` | 960 | Bottom of that area, px (960 keeps it above the player controls) |

**`extra/thumbnail`** (1280x720 `index.html`). YouTube thumbnail still (1280x720), the same look as the intro title card without the wordmark: the fuchsia Voice Texture, two paper columns bleeding off the left and right edges, and the headline centered in white Work Sans.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `headline` | Headline with Hero | a few words; break lines with \\n |
| `hero` | (empty) | a phrase from the headline |
| `tag` | (empty) | a short line |

| Variable | Default | What it does |
|---|---|---|
| `headline` | Headline with Hero | Headline, 2 to 5 words, centered (\n for a line break) |
| `hero` |  | Word or phrase in the headline set in the accent color (one line of it); empty for all white, as the design review draws it |
| `tag` |  | Small mono tag above the headline, empty to hide |
| `photo` |  | Cutout photo (transparent PNG) at the bottom of the text side, empty for none |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | Logo file (dark version = off-white wordmark), empty for none. Centered layout: above the headline where the intro has it (frame 01); left or right: the bottom corner. On by default: Mac asked for the Deepgram logo on DevRel thumbnails |
| `layout` | center | Headline alignment: center (the design review), left or right |
| `texture` | c-pink | Voice Texture: a to d with pink, teal, amber, green or rose (c-pink, the fuchsia the design review leads with), or an old felt name |
| `shape` | column-01 | Paper shape bleeding off both edges, multiplied onto the texture: column-01 (the design review), another shape by name (column-03, rock-b9 ...), auto to pick by prop_seed, empty for none |
| `accent` | off_white | Accent: the hero phrase (brand name or hex). Off-white by default: fuchsia type disappears on the fuchsia texture |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `prop_seed` | 1 | Which shape auto picks: any whole number, the same number always gives the same shape |
| `seconds` | 0.5 | Length (a still: keep it short) |

**`extra/waveform`** (16:9 `index.html`, 9:16 `vertical.html`). A real waveform of the clip as a sound visualizer card: 20 glass bars, low and centered, filling white as the clip plays.

| Variable | Default | What it does |
|---|---|---|
| `data` | media/sample.json | Waveform data from tools/waveform.py peaks |
| `audio` | media/sample.mp3 | Audio to carry in the MOV, empty for silent |
| `bars` | 20 | Number of bars across the whole clip |
| `bar_width` | 20 | Bar width, px (bars touch, no gap) |
| `min_height` | 20 | Shortest bar, px, so silence still shows |
| `max_height` | 105 | Tallest bar, px |
| `x` | -1 | Card left edge, px; -1 = centered |
| `y` | -1 | Card top edge, px; -1 = low and centered in front of the speaker (bottom edge at 930) |
| `scale` | 1 | Card size, 1 = the design size (480 px wide) |
| `lead_seconds` | 0 | Seconds before the clip starts playing (svt passes 0.4, so the card is in before the voice) |
| `entrance` | 1 | 1 = rise in and fade out, 0 = on for the whole clip |
| `seconds` | 0 | Length, seconds; 0 = the audio length plus lead_seconds |

**`extra/waveform-captions`** (16:9 `index.html`). The sound visualizer card with captions under the bars from a Deepgram transcript: each line appears whole, spoken words turn white.

| Variable | Default | What it does |
|---|---|---|
| `data` | media/sample.json | Waveform data from tools/waveform.py peaks |
| `words` | media/sample.transcript.json | Transcript from tools/transcript.py (Deepgram word timings) |
| `audio` | media/sample.mp3 | Audio to carry in the MOV, empty for silent |
| `bars` | 20 | Number of bars across the whole clip |
| `bar_width` | 20 | Bar width, px (bars touch, no gap) |
| `min_height` | 20 | Shortest bar, px, so silence still shows |
| `max_height` | 105 | Tallest bar, px |
| `size` | 60 | Caption size, px (a long line shrinks to fit the card) |
| `max_chars` | 14 | Longest caption line, characters |
| `x` | -1 | Card left edge, px; -1 = centered |
| `y` | -1 | Card top edge, px; -1 = low and centered in front of the speaker (bottom edge at 930) |
| `scale` | 1 | Card size, 1 = the design size (480 px wide) |
| `lead_seconds` | 0 | Seconds before the clip starts playing (svt passes 0.4, so the card is in before the voice) |
| `entrance` | 1 | 1 = rise in and fade out, 0 = on for the whole clip |
| `seconds` | 0 | Length, seconds; 0 = the audio length plus lead_seconds |

<!-- CATALOG END -->
