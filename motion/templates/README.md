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

**`intro/title-card`** (16:9 `index.html`). The default intro. Episode title on a Voice Texture, centered white type with no panel, then Mac's logo animation alone in the center. Picture only by default (no music, no sting). The official look: type straight on the texture, the wordmark as the last beat.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `title` | Title | a few words; wraps to 3 balanced lines, then shrinks |
| `kicker` | Kicker | one short line |

| Variable | Default | What it does |
|---|---|---|
| `title` | Title | Title, centered, up to 3 lines: wraps on its own, or break with \n. Best under 30 characters |
| `kicker` | Kicker | Small mono line above the title, like Episode 03; empty to hide |
| `accent` | off_white | Kicker dot color (brand name or hex) |
| `title_seconds` | 2.6 | How long the title holds before the logo, seconds |
| `logo` | 1 | 1 = end on the official logo animation, 0 = title only |
| `logo_seconds` | 3 | How much of the logo animation to play, seconds (it builds in 1.2 s, then holds) |
| `logo_sting` | 0 | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) |
| `texture` | d-pink | Voice Texture: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name; empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `wobble` | 0.35 | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `music` |  | Music file, empty for none (default: picture only, no audio track; svt or a person can set one) |
| `music_offset` | 0 | Start this far into the track, seconds |
| `music_volume` | 0.9 | Music gain (1 = as is) |

### Outro bumpers

**`outro/brand-card`** (16:9 `index.html`). Sign-off on a Voice Texture: headline, name and links centered with no panel, then Mac's logo animation alone in the center. The props look brings official props in at the sides. End-screen mode holds 20 s with the type at the left, frames under the YouTube video boxes, and official props in the gaps (never over the type or the boxes). Picture only by default (no music, no sting).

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
| `look` | plain | plain (type alone on the texture) or props (official props drift in at the sides). Old names: glass and paper = plain, stone = props |
| `headline` | Headline | Headline, one line per \n |
| `name` | Name | Name |
| `role` | Role | Role |
| `links` | Link one\nLink two | Link lines, one per \n (mono) |
| `next_label` | Next label | End screen: label over the video boxes |
| `shapes` | auto,auto,auto | Up to 3 props: in the props look at the sides, on the end screen in the gaps. auto picks by prop_seed (auto:globe for a globe), or name them (column-04,globe-copper ...), or a set (stones, copper, glass, warm, objects, columns, mixed) |
| `endscreen` | 0 | 1 = end-screen layout, 0 = short outro |
| `es_props` | 1 | End screen only: 1 = official props in the gaps around the type and the YouTube boxes (never over them), 0 = none |
| `prop` |  | Same as shapes (the name the other templates use); when set it wins over shapes |
| `guides` | 0 | 1 = draw the end-screen boxes (placement check only) |
| `text_seconds` | 3 | Short outro: how long the text holds before the logo, seconds |
| `logo_seconds` | 3 | Short outro: how much of the logo animation to play, seconds (0 = no logo) |
| `logo_sting` | 0 | 1 = the logo animation sound under the logo, 0 = silent (default: our generated bumpers are picture only) |
| `prop_seed` | 1 | Which props auto picks: any whole number, the same number always gives the same props |
| `wobble` | 0 | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `seconds` | 20 | End screen only: length, seconds |
| `texture` | d-pink | Voice Texture: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name; empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | End screen: static wordmark file (dark version = off-white wordmark) |
| `music` |  | Music file, empty for none (default: picture only, no audio track; svt or a person can set one) |
| `music_offset` | 40 | Start this far into the track, seconds |
| `music_volume` | 0.8 | Music gain (1 = as is) |

### Lower thirds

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

**`popover/docs-callout`** (16:9 `index.html`, 9:16 `vertical.html`). Docs callout on the official card glass: breadcrumb in mono, the heading rises in Work Sans, the excerpt follows with a soft accent marker on the key phrase, the URL at the foot.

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
| `x` | 920 | 16:9 only: left edge, px |
| `y` | 210 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `breadcrumb` | Breadcrumb / Path | Breadcrumb, parts split by / |
| `heading` | Heading | Heading |
| `excerpt` | Excerpt with a highlight inside it | One or two lines from the page |
| `highlight` | highlight | Phrase in the excerpt to mark, empty for none |
| `url` | url | Page URL |
| `width` | 780 | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | On screen, seconds |
| `prop` | auto | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none |
| `prop_seed` | 1 | Which prop auto picks: any whole number, the same number always gives the same prop |

**`popover/link-card`** (16:9 `index.html`, 9:16 `vertical.html`). Link on glass (the Figma card glass over a smoked layer): site kicker in mono, the page title rises in Work Sans, the URL settles in below with an arrow that nudges.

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
| `x` | 920 | 16:9 only: left edge, px |
| `y` | 250 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `url` | url | URL |
| `site` | Site | Site name above the title, empty to hide |
| `title` | Title | Page title |
| `description` | Description | One line about it, empty to hide |
| `width` | 760 | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | On screen, seconds |
| `prop` | auto | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none |
| `prop_seed` | 1 | Which prop auto picks: any whole number, the same number always gives the same prop |

**`popover/quote-card`** (16:9 `index.html`, 9:16 `vertical.html`). Quote on the official card glass: the card lifts in, the quote rises line by line in Work Sans, the attribution follows in mono. An optional official prop sits behind the corner.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `quote` | Quote | one or two sentences |
| `attribution` | Attribution | a name and a few words |

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 900 | 16:9 only: left edge, px |
| `y` | 230 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `quote` | Quote | The quote |
| `attribution` | Attribution | Who said it |
| `shape` | auto | Official prop behind the corner, by name (globe-copper, column-03, speaker-clay ...), auto to pick by prop_seed, auto:globe to pick a globe, empty for none |
| `width` | 760 | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | On screen, seconds |
| `prop` |  | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none (overrides shape) |
| `prop_seed` | 1 | Which prop auto picks: any whole number, the same number always gives the same prop |

**`popover/stat-count`** (16:9 `index.html`, 9:16 `vertical.html`). Stat callout on glass (the Figma card glass over a smoked layer): a big Work Sans number counts up, a fine accent line draws under it, the label rises line by line, the source follows in mono.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `prefix` | (empty) | a short line |
| `suffix` | Suffix | a short line |
| `label` | Label | one short line |
| `source` | Source | a short line |

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 1000 | 16:9 only: left edge, px |
| `y` | 220 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `value` | 123 | The number |
| `prefix` |  | Before the number, like $ or ~ |
| `suffix` | Suffix | After the number, like ms or % |
| `decimals` | 0 | Decimal places |
| `label` | Label | What the number is |
| `source` | Source | Where it comes from (claims table), empty to hide |
| `fill` | 0.62 | How far the accent line draws, 0 to 1 |
| `count_seconds` | 1.2 | Count-up time, seconds |
| `width` | 680 | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | On screen, seconds |
| `prop` | auto | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none |
| `prop_seed` | 1 | Which prop auto picks: any whole number, the same number always gives the same prop |

**`popover/terminal-oneliner`** (16:9 `index.html`, 9:16 `vertical.html`). Terminal one-liner on glass (the Figma card glass over a smoked layer): the window lifts in, types one command, prints one result, and a small glass pill settles beside the title bar.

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
| `x` | 410 | 16:9 only: left edge, px |
| `y` | 170 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `command` | command | The command |
| `output` | Output | One result line, empty to hide |
| `prompt` | $ | Prompt |
| `window_title` | Window title | Window title |
| `chip` | Chip | Chip text, empty to hide |
| `ok_color` |  | Result line color, empty for the material default |
| `width` | 1100 | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | On screen, seconds |
| `prop` | auto | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none |
| `prop_seed` | 1 | Which prop auto picks: any whole number, the same number always gives the same prop |

**`popover/tip-warning`** (16:9 `index.html`, 9:16 `vertical.html`). Tip, warning or note on the official card glass: a mono label with a colored dot, the message rises line by line. kind = tip, warning, or note.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `label` | (empty) | one short line |
| `message` | Message | one or two sentences |

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 900 | 16:9 only: left edge, px |
| `y` | 230 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `kind` | warning | tip, warning, or note |
| `label` |  | Label, empty for the kind default (Tip, Heads up, Note) |
| `message` | Message | The message |
| `kind_color` |  | Override the kind dot color, empty for default |
| `width` | 800 | 16:9 only: card width, px. 440 to 600 makes a narrow card for the side band beside a face; text wraps and shrinks to fit |
| `seconds` | 5 | On screen, seconds |
| `prop` | auto | Official prop behind the corner, by name (globe-copper, soundbar-stone, speaker-clay ...), auto to pick one by prop_seed, auto:<pool> to pick from one pool (globe, block, soundbar, subject, column), empty for none |
| `prop_seed` | 1 | Which prop auto picks: any whole number, the same number always gives the same prop |

**`popover/voice-card`** (16:9 `index.html`, 9:16 `vertical.html`). Voice agent card from the Speak 2026 Figma: the official avatar on a tile in the voice color, the name in Work Sans, a mono descriptor and a player whose progress plays along. 17 voices. The official card glass over a smoked layer.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `name` | (empty) | a name; shrinks, then wraps to 2 lines |
| `descriptor` | Descriptor | a few words |

| Variable | Default | What it does |
|---|---|---|
| `voice` | kai | Voice: colin, alexis, haley, kai, meena, cole, gemma, hannah, miles, kit, sean, cliff, bree, sienna, brittany, brooke or heather (picks the avatar and tile color) |
| `name` |  | Name on the card, empty for the voice name |
| `descriptor` | Descriptor | Mono line: the first word shows at full white, the rest at 50% |
| `color` |  | Tile color, empty for the voice color from Figma (brand name or hex) |
| `avatar` |  | Avatar image, empty for the official one for the voice |
| `progress` | 1 | 1 = the progress fill plays along the track, 0 = a still player |
| `scale` | 0.8 | Card size (1 = Figma master size, 644x813) |
| `x` | 1180 | 16:9 only: left edge, px |
| `y` | 215 | 16:9 only: top edge, px |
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

**`extra/before-after`** (16:9 `index.html`). Before and after, 16:9: two cards in the official card glass. The before side lands, then the after side lifts in beside it and the before side steps back. Transparent over footage, or on a Voice Texture.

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
| `before_label` | Before label | Left kicker |
| `before_value` | Before value | Left headline (\n for a line break) |
| `before_note` | Before note | Left note (mono), empty to hide |
| `after_label` | After label | Right kicker |
| `after_value` | After value | Right headline (\n for a line break) |
| `after_note` | After note | Right note (mono), empty to hide |
| `accent` | fuchsia | After kicker dot color |
| `seconds` | 5 | On screen, seconds |
| `width` | 0 | Width of the whole piece, px; 0 = the default pair across the middle. Under 900 the cards stack, before above after, so the piece fits a side band beside a face (svt uses 440) |
| `x` | -1 | Left edge, px; -1 = centered (the side bands start at 96 and 1384) |
| `y` | -1 | Top edge, px; -1 = centered vertically |
| `bottom` | 0 | With y -1: bottom edge, px, so the piece sits above the player controls (svt uses 960); 0 = centered |
| `texture` |  | Voice Texture backdrop: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name; empty to sit over footage |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off; only with a texture backdrop) |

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

**`extra/chapter-card`** (16:9 `index.html`, 9:16 `vertical.html`). Chapter card on a Voice Texture, no panel: a mono kicker (CHAPTER 02) and the title rise centered as whole lines, then lift away. 9:16 centers the same block in the safe area.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `number` | 00 | 1 to 3 characters |
| `label` | Label | one short line |
| `title` | Title | a few words; wraps to 3 balanced lines, then shrinks |

| Variable | Default | What it does |
|---|---|---|
| `number` | 00 | Chapter number, in the kicker after the label, empty to hide |
| `label` | Label | Mono kicker word, shown before the number (CHAPTER 02), empty to hide |
| `title` | Title | Chapter title, one line per \n |
| `accent` | off_white | Kicker dot color (brand name or hex) |
| `center_y` | 760 | 9:16 only: center of the type block, px |
| `seconds` | 3 | On screen, seconds |
| `texture` | b-teal | Voice Texture: a to d with pink, teal, amber, green or rose (b-teal), or an old felt name; empty for transparent |
| `wobble` | 0.35 | How much the texture warps and drifts, like the haze in the official logo animation: 0 = still, 0.35 = subtle, 1 = strong |
| `fade_in` | 0 | Seconds the whole card fades in over what is under it, 0 for a cut. svt sets it when the card follows a transition |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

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

**`extra/kinetic-number`** (16:9 `index.html`). Kinetic number on a Voice Texture, full frame 16:9: a huge Work Sans number lifts out of its mask and counts up to the value as one line, then a rule draws and the label follows.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `value` | 123 | a number |
| `suffix` | Suffix | a short line |
| `label` | Label | one short line |
| `source` | (empty) | a short line |

| Variable | Default | What it does |
|---|---|---|
| `value` | 123 | The number as shown (commas, dots, % and the like stay as typed) |
| `suffix` | Suffix | After the number, empty for none |
| `label` | Label | Line under it |
| `source` |  | Source (claims table), empty to hide |
| `count` | 1 | 1 = the number counts up as it lifts in, 0 = it lifts in as is |
| `accent` | fuchsia | Source dot color |
| `seconds` | 4 | On screen, seconds |
| `texture` | b-teal | Voice Texture: a to d with pink, teal, amber, green or rose (b-teal), or an old felt name, empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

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

**`extra/showcase`** (16:9 `index.html`, 9:16 `vertical.html`). Showcase, 16:9: a full-screen insert for a screenshot, an inset video or a longer quote. The talking head behind it blurs and darkens (pass backdrop, or blur the face track in Resolve under the alpha render), a centered official card glass frame lifts in, and it all reverses at the end.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `label` | Label | one short line |
| `caption` | Caption | one line; shrinks to fit |
| `quote` | Quote | one or two sentences |
| `attribution` | Attribution | a name and a few words |

| Variable | Default | What it does |
|---|---|---|
| `mode` | auto | What the frame holds: auto (from the media file: image or video), image, video, or quote. With no media and no mode, it shows an empty Media placeholder |
| `media` |  | Screenshot or inset video: a file path (absolute paths are linked in by render.py), empty for the placeholder |
| `media_start` | 0 | Inset video: start this far into the clip, seconds |
| `media_audio` | 0 | Inset video: 1 keeps its sound, 0 mutes it |
| `fit` | contain | Media fit in its box: contain (whole picture, letterboxed) or cover (fill and crop) |
| `aspect` | 16:9 | Media box shape, like 16:9, 4:3, 1:1 or 9:16 |
| `media_width` | 1280 | 16:9 only: media box width, px (the height follows aspect, capped at 740) |
| `label` | Label | Mono dot kicker above, empty to hide |
| `caption` | Caption | Mono line under the media, empty to hide |
| `quote` | Quote | Quote mode: the quote (wraps and shrinks to fit) |
| `attribution` | Attribution | Quote mode: who said it, empty to hide |
| `backdrop` |  | The talking-head clip (or a still) to blur behind the frame; empty renders alpha over footage with a smoked layer (blur the face clip in Resolve for the same span) |
| `backdrop_start` | 0 | Backdrop clip in-point, seconds |
| `blur` | 36 | Backdrop blur, px |
| `dim` | 0.55 | Smoked layer strength 0 to 1 when there is no backdrop |
| `texture` |  | Voice Texture background instead of footage (a to d with pink, teal, amber, green or rose), empty for none; ignored when backdrop is set |
| `grain` | 0.35 | Grain strength 0 to 1 (with a texture background) |
| `accent` | fuchsia | Kicker dot and quote mark color |
| `prop` |  | Official prop behind a corner of the frame, by name, auto to pick by prop_seed, auto:<pool>, empty for none |
| `prop_seed` | 1 | Which prop auto picks |
| `center_y` | 900 | 9:16 only: frame center, px |
| `seconds` | 8 | On screen, seconds (blur in and out included) |

**`extra/thumbnail`** (1280x720 `index.html`). YouTube thumbnail still (1280x720): a Voice Texture and grain, a white Work Sans headline with the key phrase in the accent color, a cutout photo in front of an official prop or a card-glass pane, logo in the corner.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `headline` | Headline with Hero | a few words; break lines with \\n |
| `hero` | Hero | a phrase from the headline |
| `tag` | Tag | a short line |

| Variable | Default | What it does |
|---|---|---|
| `headline` | Headline with Hero | Headline, 2 to 5 words (\n for a line break) |
| `hero` | Hero | Word or phrase in the headline set in the accent color, the official tagline look (one line of it) |
| `tag` | Tag | Small mono tag, empty to hide |
| `photo` |  | Cutout photo (transparent PNG), empty for none (a placeholder figure shows with glass or no shape) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | Logo file (dark version = off-white wordmark) |
| `layout` | left | Text side: left or right |
| `texture` | d-pink | Voice Texture: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name |
| `shape` | column-03 | Official prop beside the headline, by name (column-03, globe-copper, speaker-clay ...), auto to pick by prop_seed, auto:<pool> for one pool, glass for a glass pane instead, empty for none |
| `accent` | fuchsia | Accent: the hero phrase and the tag dot (brand name or hex) |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `prop_seed` | 1 | Which prop auto picks: any whole number, the same number always gives the same prop |
| `seconds` | 0.5 | Length (a still: keep it short) |

**`extra/voice-pill`** (16:9 `index.html`, 9:16 `vertical.html`). Voice name pill from the Speak 2026 Figma: the official avatar in a round icon of the voice color, the name in Azeret Mono caps, on the official name-pill glass. A light label for naming a voice on screen. 17 voices.

Text slots (the default text is the slot name, so a render with no text shows which is which):

| Slot | Shows by default | How much fits |
|---|---|---|
| `label` | (empty) | one short line |

| Variable | Default | What it does |
|---|---|---|
| `voice` | colin | Voice: colin, alexis, haley, kai, meena, cole, gemma, hannah, miles, kit, sean, cliff, bree, sienna, brittany, brooke or heather (picks the avatar and icon color) |
| `label` |  | Text in the pill, empty for the voice name |
| `color` |  | Icon color, empty for the voice color from Figma (brand name or hex) |
| `avatar` |  | Avatar image, empty for the official one for the voice |
| `scale` | 1.5 | Pill size (1 = Figma size, 77 px tall) |
| `x` | 192 | 16:9 only: left edge, px |
| `y` | 840 | 16:9 only: top edge, px |
| `center_y` | 1150 | 9:16 only: pill center, px |
| `seconds` | 4 | On screen, seconds |

**`extra/waveform`** (16:9 `index.html`, 9:16 `vertical.html`). A real waveform of the clip's audio, as bars in a brand material, filling as it plays. Also scroll, spectrum and level styles that move with the voice.

| Variable | Default | What it does |
|---|---|---|
| `data` | media/sample.json | Waveform data from tools/waveform.py peaks |
| `audio` | media/sample.mp3 | Audio to carry in the MOV, empty for silent |
| `style` | progress | progress (whole clip, fills as it plays), scroll, spectrum, level |
| `material` | glass | glass paper clay stone bakelite vinyl copper aluminum |
| `unplayed` | auto | Bars not yet played: auto, outline, flat, ghost, glass, same, hidden |
| `brick` |  | Slab behind the bars: empty for none, match (same material as the bars), or a material name; use panel none and a taller height |
| `depth` | -1 | How far bars stand out, fraction of bar width; -1 = auto (raised on a brick) |
| `panel` | frost | Panel behind the bars: frost or none |
| `bars` | 28 | Number of bars |
| `gap` | 0.16 | Gap between bars, fraction of each slot |
| `radius` | 0.24 | Bar corner radius, fraction of bar width (0.5 = pill) |
| `min_height` | 0.07 | Shortest bar, fraction of full height, so silence still shows |
| `shadow` | 1 | 1 = soft drop shadow under each bar |
| `align` | center | center, bottom, top |
| `scale` | linear | Loudness to height: linear, sqrt, db |
| `gain` | 1 | Height multiplier |
| `pulse` | 0.8 | Progress style: how much bars near the play point bounce with the voice, 0 = still |
| `pulse_width` | 4 | Bars either side of the play point that bounce |
| `playhead` | 0 | 1 = thin line at the play point |
| `tint` |  | Color washed over glass bars, hex, empty for none |
| `width` | 1100 | Panel width, px |
| `height` | 300 | Panel height, px |
| `cx` | 960 | Panel center x, px |
| `cy` | 540 | Panel center y, px |
| `entrance` | 1 | 1 = rise in and fade out, 0 = on for the whole clip |
| `seconds` | 0 | Length, seconds; 0 = the audio length |

**`extra/waveform-captions`** (16:9 `index.html`). The clip's waveform with captions under it from a Deepgram transcript: each line appears whole and the word being spoken lights up.

| Variable | Default | What it does |
|---|---|---|
| `data` | media/sample.json | Waveform data from tools/waveform.py peaks |
| `words` | media/sample.transcript.json | Transcript from tools/transcript.py (Deepgram word timings) |
| `audio` | media/sample.mp3 | Audio to carry in the MOV, empty for silent |
| `style` | progress | Waveform: progress, scroll, spectrum, level |
| `material` | glass | Waveform material (placeholder looks until design sends real textures) |
| `unplayed` | auto | Bars not yet played: auto, outline, flat, ghost, glass, same, hidden |
| `panel` | frost | Panels behind waveform and captions: frost or none |
| `bars` | 28 | Number of bars |
| `gap` | 0.16 | Gap between bars, fraction of each slot |
| `radius` | 0.24 | Bar corner radius, fraction of bar width |
| `min_height` | 0.07 | Shortest bar, fraction of full height, so silence still shows |
| `shadow` | 1 | 1 = soft drop shadow under each bar |
| `playhead` | 0 | 1 = thin line at the play point |
| `pulse` | 0.8 | Progress style: bounce near the play point, 0 = still |
| `width` | 1100 | Width of both panels, px |
| `height` | 260 | Waveform panel height, px |
| `cx` | 960 | Center x, px |
| `cy` | 430 | Waveform center y, px |
| `caption_y` | 720 | Caption center y, px |
| `size` | 56 | Caption font size, px |
| `max_chars` | 36 | Longest caption line, characters |
| `active` | fuchsia | Color of the word being spoken |
| `entrance` | 1 | 1 = rise in and fade out, 0 = on for the whole clip |
| `seconds` | 0 | Length, seconds; 0 = the audio length |

<!-- CATALOG END -->
