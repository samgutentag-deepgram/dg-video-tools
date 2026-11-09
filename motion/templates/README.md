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

Intros and outros are built from the 2026 kit's materials and deepgram.com's own styling. The
shared pieces live in `assets/kit.css` and `assets/kit.js`:

- **Felt** (`.felt`, `K.felt`): a kit felt gradient behind everything, pushed in slowly. The
  `texture` variable picks it (purple, violet, green, mint, teal, magenta, dusk, amber); empty
  leaves the frame transparent. The felt is never still: it sways a few pixels, breathes a
  little brighter and back every few seconds, and a soft pool of light wanders across it.
  Pass `felt_motion` in `--vars` to scale that (0 = still, 1 = default, 2 = twice as much).
- **Glass** (`.glass`): deepgram.com's panel: white at 18%, blur 14 px, saturate 1.35, a rim
  bright at two corners, a soft shadow. It blurs what is behind it in the same composition.
- **Paper** (`.paper`): limestone stock with grain and a contact shadow, for labels and strips.
- **Shapes** (`.shape`): the paper and stone pieces from the site, in `assets/site/shapes`.
- **Grain** (`.grain`, `K.grain`): film grain that moves 12 times a second; `grain` 0 turns it off.
- **Type**: headlines in Perfektta SemiBold (`.display`: 90% leading, -3% tracking), body in
  Work Sans, code and labels in Azeret Mono. Motion uses the site's fast-out, long-settle easing
  (`K.EASE.out`). Text moves by whole lines or words, never single letters.

The felt comes from the brand kit PDF (`python3 -m svt textures`); Perfektta and the shapes come
from deepgram.com (`python3 -m svt site`). Both land in gitignored folders under `brand/`.

## Edit words, colors, and timing

Each template lists its variables at the top of its HTML, in `data-composition-variables`. Change
them per render with `--variables` (or `--variables-file` with a JSON file); anything you leave out
keeps its default:

```
cd motion
npx hyperframes render templates/lower-third/glass-bar --format mov --fps 30000/1001 \
  -o renders/templates/lower-third/my-name.mov \
  --variables '{"line1":"Sam Gutentag","line2":"Developer Advocate, Deepgram","seconds":6}'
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

- **Logo**: `logo` variable, default `assets/logo/deepgram-logo-2026-dark.svg` (off-white
  wordmark, for dark footage). Over light footage use `assets/logo/deepgram-logo-2026-light.svg`.
  Only those kit files; the logo stands alone, top right, never locked up with another element
  (RULES 7). Templates that show the logo keep it apart from the title in space or in time.
- **Photos**: `photo` (lower-third `photo-circle`, `extra/follow-nudge`, `extra/thumbnail`) and
  `shapes` (`intro/stone-shapes`, `outro/brand-card`: names from `brand/site/shapes`). Put the file inside `motion/templates/` (for example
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
python3 motion/templates/tools/render.py intro/glass-title
python3 motion/templates/tools/render.py lower-third/glass-bar/vertical.html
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

**`intro/glass-terminal`** (16:9 `index.html`). A glass terminal window on felt types a command and prints its output, then the title rises under it in display type.

| Variable | Default | What it does |
|---|---|---|
| `command` | python stream_tts.py | Command typed at the prompt |
| `output` | connecting to api.deepgram.com ... ok\nmodel flux-haley-en, 24 kHz\nfirst audio in 186 ms | Output lines, one per \n |
| `title` | Stream TTS in 10 lines | Title under the window |
| `window_title` | ~/demos/flux | Window title bar |
| `prompt` | $ | Prompt |
| `seconds` | 4.2 | Length, seconds |
| `texture` | dusk | Felt texture (purple, violet, green, mint, teal, magenta, dusk, amber), empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | Logo file (dark version = off-white wordmark) |
| `music` | assets/music/prettyjohn1-no-copyright-music-591301.mp3 | Music file, empty for none |
| `music_offset` | 5.15 | Start this far into the track, seconds |
| `music_volume` | 0.9 | Music gain (1 = as is) |

**`intro/glass-title`** (16:9 `index.html`). Felt backdrop, a pane of frosted glass rises into the frame, the title lifts line by line inside it. The brand look at its plainest.

| Variable | Default | What it does |
|---|---|---|
| `title` | Stream TTS\nin 10 lines | Title, one line per \n |
| `kicker` | Episode 03 | Small line above the title |
| `accent` | off_white | Kicker dot color (brand name or hex) |
| `seconds` | 3.5 | Length, seconds |
| `texture` | purple | Felt texture (purple, violet, green, mint, teal, magenta, dusk, amber), empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | Logo file (dark version = off-white wordmark) |
| `music` | assets/music/prettyjohn1-no-copyright-music-591301.mp3 | Music file, empty for none |
| `music_offset` | 5.15 | Start this far into the track, seconds |
| `music_volume` | 0.9 | Music gain (1 = as is) |

**`intro/paper-wave`** (16:9 `index.html`). Strips of paper rise off the felt as a speech waveform and talk for a beat, then fold down into one paper label that carries the title.

| Variable | Default | What it does |
|---|---|---|
| `title` | Stream TTS in 10 lines | Title (one line) |
| `kicker` | Episode 03 | Small line under the title |
| `seed` | 7 | Wave shape seed |
| `seconds` | 3.8 | Length, seconds |
| `texture` | teal | Felt texture (purple, violet, green, mint, teal, magenta, dusk, amber), empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | Logo file (dark version = off-white wordmark) |
| `music` | assets/music/prettyjohn1-no-copyright-music-591301.mp3 | Music file, empty for none |
| `music_offset` | 5.15 | Start this far into the track, seconds |
| `music_volume` | 0.9 | Music gain (1 = as is) |

**`intro/stone-shapes`** (16:9 `index.html`). The paper and stone pieces from deepgram.com slide in from the edges and settle around a glass title pane on felt, with a slow parallax drift.

| Variable | Default | What it does |
|---|---|---|
| `title` | Stream TTS\nin 10 lines | Title, one line per \n |
| `kicker` | Episode 03 | Small line above the title |
| `shapes` | column_03,rock_06,globe_paper,block_paper | Shapes from brand/site/shapes, left then right, comma separated |
| `seconds` | 3.8 | Length, seconds |
| `texture` | green | Felt texture (purple, violet, green, mint, teal, magenta, dusk, amber), empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | Logo file (dark version = off-white wordmark) |
| `music` | assets/music/prettyjohn1-no-copyright-music-591301.mp3 | Music file, empty for none |
| `music_offset` | 5.15 | Start this far into the track, seconds |
| `music_volume` | 0.9 | Music gain (1 = as is) |

**`intro/type-stack`** (16:9 `index.html`). Big display type on felt: each line lifts in on the beat, one line is set on a strip of paper. Whole lines, never single letters.

| Variable | Default | What it does |
|---|---|---|
| `words` | Stream\|TTS in\|10 lines | Title, one line per \| (2 to 4 lines) |
| `hero` | 2 | Which line sits on a paper strip (1 = first, 0 = none) |
| `beat` | 0.3 | Seconds between lines (match the music) |
| `seconds` | 3.2 | Length, seconds |
| `texture` | magenta | Felt texture (purple, violet, green, mint, teal, magenta, dusk, amber), empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | Logo file (dark version = off-white wordmark) |
| `music` | assets/music/prettyjohn1-no-copyright-music-591301.mp3 | Music file, empty for none |
| `music_offset` | 5.15 | Start this far into the track, seconds |
| `music_volume` | 0.9 | Music gain (1 = as is) |

### Outro bumpers

**`outro/brand-card`** (16:9 `index.html`). Sign-off on felt: the logo alone, then headline, name and links on glass, on paper, or on glass among the site's stone pieces. End-screen mode holds 20 s with glass frames under the YouTube video boxes.

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass, paper, or stone (glass pane among the site shapes) |
| `headline` | Thanks for\nwatching | Headline, one line per \n |
| `name` | Sam Gutentag | Name |
| `role` | Developer Advocate, Deepgram | Role |
| `links` | developers.deepgram.com\n@samgutentag | Link lines, one per \n (mono) |
| `next_label` | Watch next | End screen: label over the video boxes |
| `shapes` | column_04,rock_02,block_stone | stone look: shapes from brand/site/shapes, comma separated |
| `endscreen` | 0 | 1 = end-screen layout, 0 = short outro |
| `guides` | 0 | 1 = draw the end-screen boxes (placement check only) |
| `seconds` | 4.5 | Length, seconds (20 for an end screen) |
| `texture` | purple | Felt texture (purple, violet, green, mint, teal, magenta, dusk, amber), empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | Logo file (dark version = off-white wordmark) |
| `music` | assets/music/prettyjohn1-no-copyright-music-591301.mp3 | Music file, empty for none |
| `music_offset` | 40 | Start this far into the track, seconds |
| `music_volume` | 0.8 | Music gain (1 = as is) |

### Lower thirds

**`lower-third/glass-bar`** (16:9 `index.html`, 9:16 `vertical.html`). Frosted glass bar over footage: the pane lifts in, the name rises line by line in Perfektta, the role in Work Sans under a thin rule. Name, topic, or link.

| Variable | Default | What it does |
|---|---|---|
| `line1` | Sam Gutentag | Main line: name, topic, or URL |
| `line2` | Developer Advocate, Deepgram | Second line, empty to hide |
| `label` |  | Small mono tag above, like Topic or Link; empty to hide |
| `mono1` | 0 | 1 = main line in mono (for URLs and commands) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 192 | Left edge, px |
| `y` | 950 | Bottom edge, px |
| `seconds` | 5 | On screen, seconds |

**`lower-third/glass-terminal-tag`** (16:9 `index.html`, 9:16 `vertical.html`). Smoked glass tag in Azeret Mono: a prompt and the command rise in as one line, the second line prints as a comment, the cursor holds.

| Variable | Default | What it does |
|---|---|---|
| `line1` | whoami | Main line: name, topic, or URL |
| `line2` | Sam Gutentag, Developer Advocate | Second line, empty to hide |
| `label` |  | Small mono tag above, like Topic or Link; empty to hide |
| `mono1` | 0 | 1 = main line in mono (for URLs and commands) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 192 | Left edge, px |
| `y` | 950 | Bottom edge, px |
| `prompt` | $ | Prompt before the main line |
| `seconds` | 5 | On screen, seconds |

**`lower-third/paper-label`** (16:9 `index.html`, 9:16 `vertical.html`). Paper label with a small stone or paper shape from deepgram.com tucked behind its corner; the shape drifts in, the paper lifts and settles.

| Variable | Default | What it does |
|---|---|---|
| `line1` | Sam Gutentag | Main line: name, topic, or URL |
| `line2` | Developer Advocate, Deepgram | Second line, empty to hide |
| `label` |  | Small mono tag above, like Topic or Link; empty to hide |
| `mono1` | 0 | 1 = main line in mono (for URLs and commands) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 192 | Left edge, px |
| `y` | 950 | Bottom edge, px |
| `shape` | globe_paper | Corner shape from assets/site/shapes (rock_02, block_paper, globe_paper, column_03...), empty for none |
| `seconds` | 5 | On screen, seconds |

**`lower-third/paper-stack`** (16:9 `index.html`, 9:16 `vertical.html`). Limestone paper card with the name in Perfektta, a smaller off-black tab under it with the role; both lift in and the lines rise out of a mask.

| Variable | Default | What it does |
|---|---|---|
| `line1` | Sam Gutentag | Main line: name, topic, or URL |
| `line2` | Developer Advocate, Deepgram | Second line, empty to hide |
| `label` |  | Small mono tag above, like Topic or Link; empty to hide |
| `mono1` | 0 | 1 = main line in mono (for URLs and commands) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 192 | Left edge, px |
| `y` | 950 | Bottom edge, px |
| `seconds` | 5 | On screen, seconds |

**`lower-third/photo-circle`** (16:9 `index.html`, 9:16 `vertical.html`). A limestone paper disc with a photo or initials and a glass rim, the frosted name card opens from behind it.

| Variable | Default | What it does |
|---|---|---|
| `line1` | Sam Gutentag | Main line: name, topic, or URL |
| `line2` | Developer Advocate, Deepgram | Second line, empty to hide |
| `label` |  | Small mono tag above, like Topic or Link; empty to hide |
| `mono1` | 0 | 1 = main line in mono (for URLs and commands) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 192 | Left edge, px |
| `y` | 950 | Bottom edge, px |
| `photo` |  | Headshot image path, empty for initials |
| `initials` | SG | Initials when there is no photo |
| `seconds` | 5 | On screen, seconds |

**`lower-third/waveform-chip`** (16:9 `index.html`, 9:16 `vertical.html`). Frosted glass chip with a calm speaking meter beside the name. For who is talking, or what is playing.

| Variable | Default | What it does |
|---|---|---|
| `line1` | Sam Gutentag | Main line: name, topic, or URL |
| `line2` | Developer Advocate, Deepgram | Second line, empty to hide |
| `label` |  | Small mono tag above, like Topic or Link; empty to hide |
| `mono1` | 0 | 1 = main line in mono (for URLs and commands) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 192 | Left edge, px |
| `y` | 950 | Bottom edge, px |
| `bars` | 5 | Meter bars, 3 to 9 |
| `seed` | 5 | Meter motion seed |
| `seconds` | 5 | On screen, seconds |

### Pop-overs

**`popover/docs-callout`** (16:9 `index.html`, 9:16 `vertical.html`). Docs callout on limestone paper: breadcrumb in mono, the heading rises in Perfektta, the excerpt follows with a soft accent marker on the key phrase, the URL at the foot.

| Variable | Default | What it does |
|---|---|---|
| `look` | paper | Material: glass (frosted tint, reads over any footage) or paper (limestone) |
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

**`popover/link-card`** (16:9 `index.html`, 9:16 `vertical.html`). Link on frosted glass: site kicker in mono, the page title rises in Perfektta, the URL settles in below with an arrow that nudges.

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass (frosted tint, reads over any footage) or paper (limestone) |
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

**`popover/quote-card`** (16:9 `index.html`, 9:16 `vertical.html`). Quote on limestone paper: the card lifts in, the quote rises line by line in Perfektta, the attribution follows in mono. An optional site shape sits behind the corner.

| Variable | Default | What it does |
|---|---|---|
| `look` | paper | Material: glass (frosted tint, reads over any footage) or paper (limestone) |
| `accent` | fuchsia | Accent color, used sparingly (brand name or hex) |
| `x` | 900 | 16:9 only: left edge, px |
| `y` | 230 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `quote` | The first byte of audio is the only latency your user hears. | The quote |
| `attribution` | Sam Gutentag, building a voice agent | Who said it |
| `shape` | column_03 | Site shape behind the corner (assets/site/shapes), empty for none |
| `width` | 760 | 16:9 only: card width, px |
| `seconds` | 5 | On screen, seconds |

**`popover/stat-count`** (16:9 `index.html`, 9:16 `vertical.html`). Stat callout on frosted glass: a big Perfektta number counts up, a fine accent line draws under it, the label rises line by line, the source follows in mono.

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass (frosted tint, reads over any footage) or paper (limestone) |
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

**`popover/terminal-oneliner`** (16:9 `index.html`, 9:16 `vertical.html`). Terminal one-liner on frosted glass: the window lifts in, types one command, prints one result, and a small paper chip settles beside the title bar.

| Variable | Default | What it does |
|---|---|---|
| `look` | glass | Material: glass (frosted tint, reads over any footage) or paper (limestone) |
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

**`popover/tip-warning`** (16:9 `index.html`, 9:16 `vertical.html`). Tip, warning or note on limestone paper: a mono label with a colored dot, the message rises line by line. kind = tip, warning, or note.

| Variable | Default | What it does |
|---|---|---|
| `look` | paper | Material: glass (frosted tint, reads over any footage) or paper (limestone) |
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

### Transitions

**`transition/felt-iris`** (16:9 `index.html`). A paper globe from deepgram.com rolls in and a felt disc with a limestone rim grows out of it to cover the cut; then a hole opens in the felt from the same point as the globe drops away. Center the clip on the cut.

| Variable | Default | What it does |
|---|---|---|
| `texture` | magenta | Felt texture (purple, violet, green, mint, teal, magenta, dusk, amber) |
| `shape` | globe_paper | Shape from brand/site/shapes the iris opens from, empty for none |
| `cx` | 960 | Iris center, x px |
| `cy` | 540 | Iris center, y px |
| `seconds` | 1.3 | Length, seconds (full cover at the midpoint) |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

**`transition/felt-wipe`** (16:9 `index.html`). A full-frame felt panel with limestone paper edges slides across, settles over the cut at the midpoint, and carries on out the far side. Center the clip on the cut.

| Variable | Default | What it does |
|---|---|---|
| `texture` | violet | Felt texture (purple, violet, green, mint, teal, magenta, dusk, amber) |
| `direction` | right | Travel direction: right, left, down, up |
| `seconds` | 1.2 | Length, seconds (full cover at the midpoint) |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

**`transition/glass-sweep`** (16:9 `index.html`). Tall panes of deepgram.com glass sweep across ahead of a felt panel; the felt covers the cut at the midpoint while a wide pane glides over it, then the felt slides out behind a second pair of panes. Center the clip on the cut.

| Variable | Default | What it does |
|---|---|---|
| `texture` | teal | Felt texture (purple, violet, green, mint, teal, magenta, dusk, amber) |
| `direction` | left | Travel direction: left or right |
| `seconds` | 1.3 | Length, seconds (full cover at the midpoint) |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

**`transition/paper-sheets`** (16:9 `index.html`). A felt sheet, a limestone sheet and a second felt sheet sweep through in a stack: each lands a beat after the last, the felt one covers the cut, then they lift off top sheet first. Center the clip on the cut.

| Variable | Default | What it does |
|---|---|---|
| `texture` | amber | Felt texture of the top sheet (purple, violet, green, mint, teal, magenta, dusk, amber) |
| `under` | dusk | Felt texture of the bottom sheet |
| `direction` | up | Travel direction: up, down, left, right |
| `seed` | 3 | Sheet angle seed |
| `seconds` | 1.3 | Length, seconds (full cover at the midpoint) |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

**`transition/stone-fall`** (16:9 `index.html`). The stone and paper shapes from deepgram.com tumble down the frame carrying a felt curtain behind them; the felt covers the cut at the midpoint and a second row of shapes trails it out. Center the clip on the cut.

| Variable | Default | What it does |
|---|---|---|
| `texture` | green | Felt texture (purple, violet, green, mint, teal, magenta, dusk, amber) |
| `shapes` | rock_03,column_03,globe_paper,block_stone,rock_07,block_paper | Shapes from brand/site/shapes, comma separated, along the leading edge (reversed on the trailing edge) |
| `direction` | down | Travel direction: down or up |
| `seed` | 4 | Placement and tumble seed |
| `seconds` | 1.3 | Length, seconds (full cover at the midpoint) |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

**`transition/waveform-rise`** (16:9 `index.html`). Limestone paper strips rise from the center line as a speech waveform, widen into a wall of paper with felt showing in the seams at the midpoint, then fold back down to the line. Center the clip on the cut.

| Variable | Default | What it does |
|---|---|---|
| `bars` | 22 | Number of paper strips |
| `texture` | purple | Felt texture behind the strips (purple, violet, green, mint, teal, magenta, dusk, amber) |
| `seed` | 6 | Waveform seed |
| `seconds` | 1.3 | Length, seconds (full cover at the midpoint) |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

### Extras

**`extra/before-after`** (16:9 `index.html`). Before and after, 16:9: the before side lands on frosted glass, then the after side lifts in on limestone paper beside it and the before side steps back. Transparent over footage, or on felt.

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
| `texture` |  | Felt backdrop (purple, violet, green, mint, teal, magenta, dusk, amber), empty to sit over footage |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off; only with a felt backdrop) |

**`extra/caption-styles`** (9:16 `index.html`). Brand captions for shorts (9:16), Perfektta, 2 to 4 words at a time, each chunk lifting in whole: outline (off-white with a dark outline, the active word in fuchsia), glass (the chunk on a frosted glass chip, a marker glides under the active word) or paper (a limestone chip glides from word to word).

| Variable | Default | What it does |
|---|---|---|
| `text` | Send a flush and the audio starts while the model is still talking | What is said |
| `style` | outline | outline (over a face), glass (over a screen), or paper (active word on a paper chip). Old names stroke, box, pop still work |
| `words_per_chunk` | 3 | Words on screen at a time (brand: 2 to 4) |
| `word_seconds` | 0.3 | Seconds per word (even timing for the sample) |
| `center_y` | 1100 | Caption center, px (brand: 1100, or 1150 over a face) |
| `size` | 80 | Font size, px |
| `active` | fuchsia | outline: active word color; glass: marker under the active word |
| `seconds` | 0 | Length, seconds; 0 = fit the text |

**`extra/chapter-card`** (16:9 `index.html`, 9:16 `vertical.html`). Chapter card on felt: a glass pane rises, the chapter number lifts out of its mask, then the kicker and the title lines. 16:9 sets them side by side, 9:16 stacks them in the safe area.

| Variable | Default | What it does |
|---|---|---|
| `number` | 02 | Chapter number, empty to hide |
| `label` | Chapter | Small mono line above the title, empty to hide |
| `title` | Flush,\nthen listen | Chapter title, one line per \n |
| `accent` | off_white | Kicker dot color (brand name or hex) |
| `center_y` | 760 | 9:16 only: center of the pane, px |
| `seconds` | 3 | On screen, seconds |
| `texture` | violet | Felt texture (purple, violet, green, mint, teal, magenta, dusk, amber), empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

**`extra/follow-nudge`** (16:9 `index.html`). Subscribe nudge (16:9 only; shorts carry no on-screen call to action, RULES 1b): a paper card (or frosted glass) lifts in at the bottom right with a felt avatar, the handle in Perfektta and a bell that swings once.

| Variable | Default | What it does |
|---|---|---|
| `handle` | @samgutentag | Handle |
| `line` | Subscribe for the next build | Line under the handle |
| `initials` | SG | Initials in the circle (when there is no photo) |
| `photo` |  | Headshot image path, empty for initials |
| `look` | paper | Card material: paper or glass (frosted, for busy footage) |
| `texture` | purple | Felt behind the initials (purple, violet, green, mint, teal, magenta, dusk, amber) |
| `accent` | fuchsia | Bell dot color |
| `right` | 192 | Gap from the right edge, px |
| `bottom` | 140 | Gap from the bottom edge, px |
| `seconds` | 5 | On screen, seconds |

**`extra/kinetic-number`** (16:9 `index.html`). Kinetic number on felt, full frame 16:9: a huge Perfektta number lifts out of its mask and counts up to the value as one line, then a rule draws and the label follows.

| Variable | Default | What it does |
|---|---|---|
| `value` | 10 | The number as shown (commas, dots, % and the like stay as typed) |
| `suffix` | lines | After the number, empty for none |
| `label` | of Python, start to first audio | Line under it |
| `source` |  | Source (claims table), empty to hide |
| `count` | 1 | 1 = the number counts up as it lifts in, 0 = it lifts in as is |
| `accent` | fuchsia | Source dot color |
| `seconds` | 4 | On screen, seconds |
| `texture` | teal | Felt texture (purple, violet, green, mint, teal, magenta, dusk, amber), empty for transparent |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |

**`extra/shorts-progress`** (9:16 `index.html`). Shorts progress (9:16 only): a frosted glass track along the top of the safe area fills over the whole short, a gap at each section break, and a paper chip names each section as it starts.

| Variable | Default | What it does |
|---|---|---|
| `seconds` | 30 | Length of the short, seconds (the bar fills over this) |
| `chapters` | 9,21 | Section breaks at these seconds, comma list, empty for none |
| `labels` | hook\|build\|result | Optional label per section, \| separated, empty for none |
| `fill` | off_white | Fill color (brand name or hex) |
| `accent` | fuchsia | Leading dot color |
| `y` | 286 | Bar top, px (the safe rectangle starts at 270) |

**`extra/thumbnail`** (1280x720 `index.html`). YouTube thumbnail still (1280x720): felt and grain, a Perfektta headline with the key phrase on a limestone paper strip, a cutout photo in front of a site shape or a glass pane, logo in the corner.

| Variable | Default | What it does |
|---|---|---|
| `headline` | Stream TTS\nin 10 lines | Headline, 2 to 5 words (\n for a line break) |
| `hero` | 10 lines | Word or phrase in the headline set on a paper strip (one line of it) |
| `tag` | Flux TTS / Python | Small mono tag, empty to hide |
| `photo` |  | Cutout photo (transparent PNG), empty for none (a placeholder figure shows with glass or no shape) |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | Logo file (dark version = off-white wordmark) |
| `layout` | left | Text side: left or right |
| `texture` | purple | Felt texture (purple, violet, green, mint, teal, magenta, dusk, amber) |
| `shape` | column_02 | Behind the photo: a site shape (column_04, rock_06_wide, globe_paper, block_stone...), glass, or empty |
| `accent` | fuchsia | Tag dot color |
| `grain` | 0.35 | Grain strength 0 to 1 (0 = off) |
| `seconds` | 0.5 | Length (a still: keep it short) |

<!-- CATALOG END -->
