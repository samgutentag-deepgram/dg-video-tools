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
- **Official clips**: Mac's finished clips that are used as is (the intro bumper) are listed in
  `official-clips.json`. The gallery shows them first in their category and links the ProRes masters.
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

- **Colors** take a brand name from `brand/brand.toml` (`fuchsia`, `off_white`, `off_black`,
  `brass`, `bakelite`, `clay`, `led`, `glass`, `phosphor`, `light_gray`) or any hex.
  Brand rule: fuchsia is the one strong color per frame.
- **Line breaks**: `\n` inside a text variable. Some templates split on `|` instead (it says so in
  the variable label).
- **Timing**: `seconds` sets the length; entrances and exits are timed from it, so a longer
  `seconds` holds longer. Long text shrinks to fit its box instead of clipping.
- To change a default for good, edit the `default` in the HTML. To change the look, edit the
  `<style>` block (or `style.css`).
- To start a new style from an old one: `sh motion/templates/tools/new.sh outro/my-style`, then
  copy the old style's files into it.

## Swap assets

- **Logo**: intros and outros end on Mac's logo animation, centered and alone (`logo_seconds`
  sets how much of it plays, `logo_sting` 0 silences its sound). The end screen and the thumbnail
  use the static wordmark, `assets/logo/deepgram-logo-2026-dark.svg` (off-white) or
  `-light.svg` (off-black). The logo is never locked up with another element (RULES 7).
- **Photos**: `photo` (`extra/follow-nudge`, `extra/thumbnail`). Props: `shapes` and `shape`
  (`outro/brand-card` props look, `transition/stone-fall`, `popover/quote-card`, `extra/thumbnail`)
  take the official names above. Put photo files inside `motion/templates/` (for example
  `motion/templates/assets/photos/sam.png`, gitignore it if it is large) and pass the path
  relative to the template folder, like `assets/photos/sam.png`. Keep files under
  `motion/templates/`: the renderer serves the template folder, and absolute paths were not
  tested.
- **Music**: `music`, `music_offset` (where to start in the track), `music_volume`. Intros and
  outros carry the music inside the MOV. `assets/music` links to `~/VideoContent/music` (an
  absolute link: it works on this Mac only). Default is the `intro` track from `music.toml`,
  starting at 5.15 s where the beat lands. Pass `"music":""` for a silent MOV.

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

**`intro/title-card`** (16:9 `index.html`). Episode title on a Voice Texture, centered white type with no panel, then Mac's logo animation alone in the center, with its sting. The official look: type straight on the texture, the wordmark as the last beat.

| Variable | Default | What it does |
|---|---|---|
| `title` | Stream TTS\nin 10 lines | Title, one line per \n |
| `kicker` | Episode 03 | Small mono line above the title, empty to hide |
| `accent` | off_white | Kicker dot color (brand name or hex) |
| `title_seconds` | 2.6 | How long the title holds before the logo, seconds |
| `logo` | 1 | 1 = end on the official logo animation, 0 = title only |
| `logo_seconds` | 3 | How much of the logo animation to play, seconds (it builds in 1.2 s, then holds) |
| `logo_sting` | 1 | 1 = the logo animation sound under the logo, 0 = silent |
| `texture` | d-pink | Voice Texture: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name; empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `music` |  | Music under the title, empty for none |
| `music_offset` | 0 | Start this far into the track, seconds |
| `music_volume` | 0.9 | Music gain (1 = as is) |

### Outro bumpers

**`outro/brand-card`** (16:9 `index.html`). Sign-off on a Voice Texture: headline, name and links centered with no panel, then Mac's logo animation alone in the center. The props look brings official props in at the sides. End-screen mode holds 20 s with the type at the left and frames under the YouTube video boxes.

| Variable | Default | What it does |
|---|---|---|
| `look` | plain | plain (type alone on the texture) or props (official props drift in at the sides). Old names: glass and paper = plain, stone = props |
| `headline` | Thanks for\nwatching | Headline, one line per \n |
| `name` | Sam Gutentag | Name |
| `role` | Developer Advocate, Deepgram | Role |
| `links` | developers.deepgram.com\n@samgutentag | Link lines, one per \n (mono) |
| `next_label` | Watch next | End screen: label over the video boxes |
| `shapes` | column-04,globe-copper,block-stone | props look: official props, comma separated (column-04, rock-b9, globe-copper, block-stone ...; old site names still work) |
| `endscreen` | 0 | 1 = end-screen layout, 0 = short outro |
| `guides` | 0 | 1 = draw the end-screen boxes (placement check only) |
| `text_seconds` | 3 | Short outro: how long the text holds before the logo, seconds |
| `logo_seconds` | 3 | Short outro: how much of the logo animation to play, seconds (0 = no logo) |
| `logo_sting` | 1 | 1 = the logo animation sound under the logo, 0 = silent |
| `seconds` | 20 | End screen only: length, seconds |
| `texture` | d-pink | Voice Texture: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name; empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | End screen: static wordmark file (dark version = off-white wordmark) |
| `music` | assets/music/prettyjohn1-no-copyright-music-591301.mp3 | Music file, empty for none |
| `music_offset` | 40 | Start this far into the track, seconds |
| `music_volume` | 0.8 | Music gain (1 = as is) |

### Lower thirds

**`lower-third/speak-band`** (16:9 `index.html`, 9:16 `vertical.html`). Speak 2026 lower third (Figma: Speak26_Lower thirds direction): a full-width band of Voice Texture rises from the bottom edge, a stone sound bar and a chrome globe break its top edge, the name in Work Sans over a mono caps title and company. Built to Mac's Figma spec.

| Variable | Default | What it does |
|---|---|---|
| `name` | Sam Gutentag | Name |
| `title` | Developer Advocate | Job title (mono caps), empty to hide |
| `company` | Deepgram | Company, after the dot; empty to hide |
| `texture` | d-pink | Band fill: an official Voice Texture, <image>-<color> (a to d; pink, teal, amber, green, rose) |
| `slab` | assets/official/artifacts/artifact-soundbar-stone.png | Prop cut off by the band top edge (assets/official/artifacts), empty for none |
| `globe` | assets/official/artifacts/artifact-globe-aluminium.png | Prop that sits on the band top edge (assets/official/artifacts), empty for none |
| `rock` | 1 | 1 = paper rock at the right end (multiply), 0 = none |
| `y` | 1080 | Band bottom edge, px (16:9 default 1080, the frame bottom) |
| `seconds` | 5 | On screen, seconds |

### Pop-overs

**`popover/docs-callout`** (16:9 `index.html`, 9:16 `vertical.html`). Docs callout on the official card glass: breadcrumb in mono, the heading rises in Work Sans, the excerpt follows with a soft accent marker on the key phrase, the URL at the foot.

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 920 | 16:9 only: left edge, px |
| `y` | 210 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `breadcrumb` | Docs / Text-to-speech / Streaming | Breadcrumb, parts split by / |
| `heading` | Flush to hear it now | Heading |
| `excerpt` | Send a Flush message to get audio for the text buffered so far. | One or two lines from the page |
| `highlight` | Send a Flush message | Phrase in the excerpt to mark, empty for none |
| `url` | developers.deepgram.com/docs/tts-websocket | Page URL |
| `width` | 780 | 16:9 only: card width, px |
| `seconds` | 5 | On screen, seconds |

**`popover/link-card`** (16:9 `index.html`, 9:16 `vertical.html`). Link on glass (the Figma card glass over a smoked layer): site kicker in mono, the page title rises in Work Sans, the URL settles in below with an arrow that nudges.

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 920 | 16:9 only: left edge, px |
| `y` | 250 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `url` | developers.deepgram.com/docs/tts-websocket | URL |
| `site` | Deepgram docs | Site name above the title, empty to hide |
| `title` | Streaming TTS over WebSockets | Page title |
| `description` | Send text, get audio back in chunks. | One line about it, empty to hide |
| `width` | 760 | 16:9 only: card width, px |
| `seconds` | 5 | On screen, seconds |

**`popover/quote-card`** (16:9 `index.html`, 9:16 `vertical.html`). Quote on the official card glass: the card lifts in, the quote rises line by line in Work Sans, the attribution follows in mono. An optional official prop sits behind the corner.

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 900 | 16:9 only: left edge, px |
| `y` | 230 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `quote` | The first byte of audio is the only latency your user hears. | The quote |
| `attribution` | Sam Gutentag, building a voice agent | Who said it |
| `shape` | column-03 | Official prop behind the corner (column-03, rock-b9, globe-copper ...), empty for none |
| `width` | 760 | 16:9 only: card width, px |
| `seconds` | 5 | On screen, seconds |

**`popover/stat-count`** (16:9 `index.html`, 9:16 `vertical.html`). Stat callout on glass (the Figma card glass over a smoked layer): a big Work Sans number counts up, a fine accent line draws under it, the label rises line by line, the source follows in mono.

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 1000 | 16:9 only: left edge, px |
| `y` | 220 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `value` | 186 | The number |
| `prefix` |  | Before the number, like $ or ~ |
| `suffix` | ms | After the number, like ms or % |
| `decimals` | 0 | Decimal places |
| `label` | to the first byte of audio | What the number is |
| `source` | source: claims table, row 3 | Where it comes from (claims table), empty to hide |
| `fill` | 0.62 | How far the accent line draws, 0 to 1 |
| `count_seconds` | 1.2 | Count-up time, seconds |
| `width` | 680 | 16:9 only: card width, px |
| `seconds` | 5 | On screen, seconds |

**`popover/terminal-oneliner`** (16:9 `index.html`, 9:16 `vertical.html`). Terminal one-liner on glass (the Figma card glass over a smoked layer): the window lifts in, types one command, prints one result, and a small glass pill settles beside the title bar.

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 410 | 16:9 only: left edge, px |
| `y` | 170 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `command` | pip install deepgram-sdk | The command |
| `output` | Successfully installed deepgram-sdk | One result line, empty to hide |
| `prompt` | $ | Prompt |
| `window_title` | zsh | Window title |
| `chip` | copy this | Chip text, empty to hide |
| `ok_color` |  | Result line color, empty for the material default |
| `width` | 1100 | 16:9 only: card width, px |
| `seconds` | 5 | On screen, seconds |

**`popover/tip-warning`** (16:9 `index.html`, 9:16 `vertical.html`). Tip, warning or note on the official card glass: a mono label with a colored dot, the message rises line by line. kind = tip, warning, or note.

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass, the official card glass (paper is retired and falls back to glass) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 900 | 16:9 only: left edge, px |
| `y` | 230 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `kind` | warning | tip, warning, or note |
| `label` |  | Label, empty for the kind default (Tip, Heads up, Note) |
| `message` | Send Close when you are done so the socket shuts down cleanly. | The message |
| `kind_color` |  | Override the kind dot color, empty for default |
| `width` | 800 | 16:9 only: card width, px |
| `seconds` | 5 | On screen, seconds |

**`popover/voice-card`** (16:9 `index.html`, 9:16 `vertical.html`). Voice agent card from the Speak 2026 Figma: the official avatar on a tile in the voice color, the name in Work Sans, a mono descriptor and a player whose progress plays along. 17 voices. The official card glass over a smoked layer.

| Variable | Default | What it does |
|---|---|---|
| `voice` | kai | Voice: colin, alexis, haley, kai, meena, cole, gemma, hannah, miles, kit, sean, cliff, bree, sienna, brittany, brooke or heather (picks the avatar and tile color) |
| `name` |  | Name on the card, empty for the voice name |
| `descriptor` | Singaporean clear & professional | Mono line: the first word shows at full white, the rest at 50% |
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
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

**`transition/stone-fall`** (16:9 `index.html`). Official stone and paper props tumble down the frame carrying a Voice Texture curtain behind them; the felt covers the cut at the midpoint and a second row of shapes trails it out. Center the clip on the cut.

| Variable | Default | What it does |
|---|---|---|
| `texture` | d-green | Voice Texture: a to d with pink, teal, amber, green or rose (d-green), or an old felt name |
| `shapes` | rock-a2,column-03,globe-stone,block-stone,rock-b9,block-paper | Official props, comma separated, along the leading edge (reversed on the trailing edge) |
| `direction` | down | Travel direction: down or up |
| `seed` | 4 | Placement and tumble seed |
| `seconds` | 1.3 | Length, seconds (full cover at the midpoint) |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

### Extras

**`extra/before-after`** (16:9 `index.html`). Before and after, 16:9: two cards in the official card glass. The before side lands, then the after side lifts in beside it and the before side steps back. Transparent over footage, or on a Voice Texture.

| Variable | Default | What it does |
|---|---|---|
| `before_label` | Before | Left kicker |
| `before_value` | Wait for the whole file | Left headline (\n for a line break) |
| `before_note` | speak(text) then play(mp3) | Left note (mono), empty to hide |
| `after_label` | After | Right kicker |
| `after_value` | Play as it streams | Right headline (\n for a line break) |
| `after_note` | send_flush() and listen | Right note (mono), empty to hide |
| `accent` | fuchsia | After kicker dot color |
| `seconds` | 5 | On screen, seconds |
| `width` | 0 | Width of the whole piece, px; 0 = the default pair across the middle. Under 900 the cards stack, before above after, so the piece fits a side band beside a face (svt uses 440) |
| `x` | -1 | Left edge, px; -1 = centered (the side bands start at 96 and 1384) |
| `y` | -1 | Top edge, px; -1 = centered vertically |
| `texture` |  | Voice Texture backdrop: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name; empty to sit over footage |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off; only with a texture backdrop) |

**`extra/caption-styles`** (9:16 `index.html`). Brand captions for shorts (9:16), Work Sans, 2 to 4 words at a time, each chunk lifting in whole: outline (off-white with a dark outline, the active word in the accent color, the official tagline look), glass (the chunk on the official card glass, a marker glides under the active word) or pill (a pill in the official name-pill glass glides from word to word).

| Variable | Default | What it does |
|---|---|---|
| `text` | Send a flush and the audio starts while the model is still talking | What is said |
| `style` | outline | outline (over a face), glass (over a screen), or pill (active word on a glass pill). Old names stroke, box, pop and paper still work |
| `words_per_chunk` | 3 | Words on screen at a time (brand: 2 to 4) |
| `word_seconds` | 0.3 | Seconds per word (even timing for the sample) |
| `center_y` | 1100 | Caption center, px (brand: 1100, or 1150 over a face) |
| `size` | 80 | Font size, px |
| `active` | fuchsia | outline: active word color; glass: marker under the active word |
| `seconds` | 0 | Length, seconds; 0 = fit the text |

**`extra/chapter-card`** (16:9 `index.html`, 9:16 `vertical.html`). Chapter card on a Voice Texture, no panel: a mono kicker (CHAPTER 02) and the title rise centered as whole lines, then lift away. 9:16 centers the same block in the safe area.

| Variable | Default | What it does |
|---|---|---|
| `number` | 02 | Chapter number, in the kicker after the label, empty to hide |
| `label` | Chapter | Mono kicker word, shown before the number (CHAPTER 02), empty to hide |
| `title` | Flush,\nthen listen | Chapter title, one line per \n |
| `accent` | off_white | Kicker dot color (brand name or hex) |
| `center_y` | 760 | 9:16 only: center of the type block, px |
| `seconds` | 3 | On screen, seconds |
| `texture` | b-teal | Voice Texture: a to d with pink, teal, amber, green or rose (b-teal), or an old felt name; empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

**`extra/follow-nudge`** (16:9 `index.html`). Subscribe nudge (16:9 only; shorts carry no on-screen call to action, RULES 1b): a pill in the official name-pill glass (or the darker card glass) lifts in at the bottom right with a Voice Texture avatar, the handle in Work Sans and a bell that swings once.

| Variable | Default | What it does |
|---|---|---|
| `handle` | @samgutentag | Handle |
| `line` | Subscribe for the next build | Line under the handle |
| `initials` | SG | Initials in the circle (when there is no photo) |
| `photo` |  | Headshot image path, empty for initials |
| `look` | pill | pill (the official name-pill glass) or card (the official card glass, darker, for busy footage). Old names: paper = pill, glass = card |
| `texture` | d-pink | Voice Texture behind the initials: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name |
| `accent` | fuchsia | Bell dot color |
| `right` | 192 | Gap from the right edge, px |
| `bottom` | 140 | Gap from the bottom edge, px |
| `seconds` | 5 | On screen, seconds |

**`extra/kinetic-number`** (16:9 `index.html`). Kinetic number on a Voice Texture, full frame 16:9: a huge Work Sans number lifts out of its mask and counts up to the value as one line, then a rule draws and the label follows.

| Variable | Default | What it does |
|---|---|---|
| `value` | 10 | The number as shown (commas, dots, % and the like stay as typed) |
| `suffix` | lines | After the number, empty for none |
| `label` | of Python, start to first audio | Line under it |
| `source` |  | Source (claims table), empty to hide |
| `count` | 1 | 1 = the number counts up as it lifts in, 0 = it lifts in as is |
| `accent` | fuchsia | Source dot color |
| `seconds` | 4 | On screen, seconds |
| `texture` | b-teal | Voice Texture: a to d with pink, teal, amber, green or rose (b-teal), or an old felt name, empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

**`extra/shorts-progress`** (9:16 `index.html`). Shorts progress (9:16 only): a track in the official name-pill glass along the top of the safe area fills over the whole short, a gap at each section break, and a glass pill names each section as it starts.

| Variable | Default | What it does |
|---|---|---|
| `seconds` | 30 | Length of the short, seconds (the bar fills over this) |
| `chapters` | 9,21 | Section breaks at these seconds, comma list, empty for none |
| `labels` | hook\|build\|result | Optional label per section, \| separated, empty for none |
| `fill` | off_white | Fill color (brand name or hex) |
| `accent` | fuchsia | Leading dot color |
| `y` | 286 | Bar top, px (the safe rectangle starts at 270) |

**`extra/thumbnail`** (1280x720 `index.html`). YouTube thumbnail still (1280x720): a Voice Texture and grain, a white Work Sans headline with the key phrase in the accent color, a cutout photo in front of an official prop or a card-glass pane, logo in the corner.

| Variable | Default | What it does |
|---|---|---|
| `headline` | Stream TTS\nin 10 lines | Headline, 2 to 5 words (\n for a line break) |
| `hero` | 10 lines | Word or phrase in the headline set in the accent color, the official tagline look (one line of it) |
| `tag` | Flux TTS / Python | Small mono tag, empty to hide |
| `photo` |  | Cutout photo (transparent PNG), empty for none (a placeholder figure shows with glass or no shape) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | Logo file (dark version = off-white wordmark) |
| `layout` | left | Text side: left or right |
| `texture` | d-pink | Voice Texture: a to d with pink, teal, amber, green or rose (d-pink), or an old felt name |
| `shape` | column-03 | Behind the photo: an official prop (column-03, rock-b2, globe-copper, block-stone...), glass, or empty |
| `accent` | fuchsia | Accent: the hero phrase and the tag dot (brand name or hex) |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `seconds` | 0.5 | Length (a still: keep it short) |

**`extra/voice-pill`** (16:9 `index.html`, 9:16 `vertical.html`). Voice name pill from the Speak 2026 Figma: the official avatar in a round icon of the voice color, the name in Azeret Mono caps, on the official name-pill glass. A light label for naming a voice on screen. 17 voices.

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
