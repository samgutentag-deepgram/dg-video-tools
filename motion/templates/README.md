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
  leaves the frame transparent.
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
npx hyperframes render templates/lower-third/clean-bar --format mov --fps 30000/1001 \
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
python3 motion/templates/tools/render.py lower-third/clean-bar/vertical.html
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

**`lower-third/bold-blocks`** (16:9 `index.html`, 9:16 `vertical.html`). Bold: the name on an off-white block, the title on a fuchsia block, both wiping in with a skewed edge.

| Variable | Default | What it does |
|---|---|---|
| `line1` | Sam Gutentag | Main line: name, topic, or URL |
| `line2` | Developer Advocate, Deepgram | Second line, empty to hide |
| `label` |  | Small tag above, like Topic or Link; empty to hide |
| `mono1` | 0 | 1 = main line in mono (for URLs and commands) |
| `accent` | fuchsia | Accent color (brand name or hex) |
| `ink` | off_white | Main text color |
| `muted` | light_gray | Second line color |
| `panel` | off_black | Panel color |
| `x` | 192 | Left edge, px |
| `y` | 950 | Bottom edge, px |
| `block1` | off_white | Main line block color |
| `text1` | off_black | Main line text color |
| `text2` | off_black | Second line text color (on the accent block) |
| `seconds` | 5 | On screen, seconds |

**`lower-third/clean-bar`** (16:9 `index.html`, 9:16 `vertical.html`). Minimal: a fuchsia bar grows, the name slides out from behind it over a soft dark fade. Works for name, topic, or link.

| Variable | Default | What it does |
|---|---|---|
| `line1` | Sam Gutentag | Main line: name, topic, or URL |
| `line2` | Developer Advocate, Deepgram | Second line, empty to hide |
| `label` |  | Small tag above, like Topic or Link; empty to hide |
| `mono1` | 0 | 1 = main line in mono (for URLs and commands) |
| `accent` | fuchsia | Accent color (brand name or hex) |
| `ink` | off_white | Main text color |
| `muted` | light_gray | Second line color |
| `panel` | off_black | Panel color |
| `x` | 192 | Left edge, px |
| `y` | 950 | Bottom edge, px |
| `plate` | 0.8 | Dark fade behind the text, 0 to 1 |
| `seconds` | 5 | On screen, seconds |

**`lower-third/paper-label`** (16:9 `index.html`, 9:16 `vertical.html`). Editorial: a torn paper strip with the name, a brass sticker with the title, tape, stop-motion jitter.

| Variable | Default | What it does |
|---|---|---|
| `line1` | Sam Gutentag | Main line: name, topic, or URL |
| `line2` | Developer Advocate, Deepgram | Second line, empty to hide |
| `label` |  | Small tag above, like Topic or Link; empty to hide |
| `mono1` | 0 | 1 = main line in mono (for URLs and commands) |
| `accent` | fuchsia | Accent color (brand name or hex) |
| `ink` | off_white | Main text color |
| `muted` | light_gray | Second line color |
| `panel` | off_black | Panel color |
| `x` | 192 | Left edge, px |
| `y` | 950 | Bottom edge, px |
| `paper` | off_white | Paper color |
| `paper_ink` | off_black | Text color on the paper |
| `sticker_color` | brass | Sticker color |
| `seed` | 3 | Torn edge and jitter seed |
| `seconds` | 5 | On screen, seconds |

**`lower-third/photo-circle`** (16:9 `index.html`, 9:16 `vertical.html`). Geometric: a round photo or initials with a ring that draws itself, the name card slides out from behind it.

| Variable | Default | What it does |
|---|---|---|
| `line1` | Sam Gutentag | Main line: name, topic, or URL |
| `line2` | Developer Advocate, Deepgram | Second line, empty to hide |
| `label` |  | Small tag above, like Topic or Link; empty to hide |
| `mono1` | 0 | 1 = main line in mono (for URLs and commands) |
| `accent` | fuchsia | Accent color (brand name or hex) |
| `ink` | off_white | Main text color |
| `muted` | light_gray | Second line color |
| `panel` | off_black | Panel color |
| `x` | 192 | Left edge, px |
| `y` | 950 | Bottom edge, px |
| `photo` |  | Headshot image path, empty for initials |
| `initials` | SG | Initials when there is no photo |
| `avatar_bg` | fuchsia | Circle color behind the initials |
| `seconds` | 5 | On screen, seconds |

**`lower-third/terminal-tag`** (16:9 `index.html`, 9:16 `vertical.html`). Terminal: a mono pill types the main line after a prompt, the second line prints as a comment, the cursor blinks.

| Variable | Default | What it does |
|---|---|---|
| `line1` | whoami: Sam Gutentag | Main line: name, topic, or URL |
| `line2` | Developer Advocate, Deepgram | Second line, empty to hide |
| `label` |  | Small tag above, like Topic or Link; empty to hide |
| `mono1` | 0 | 1 = main line in mono (for URLs and commands) |
| `accent` | fuchsia | Accent color (brand name or hex) |
| `ink` | off_white | Main text color |
| `muted` | light_gray | Second line color |
| `panel` | off_black | Panel color |
| `x` | 192 | Left edge, px |
| `y` | 950 | Bottom edge, px |
| `prompt` | $ | Prompt before the main line |
| `seconds` | 5 | On screen, seconds |

**`lower-third/waveform-chip`** (16:9 `index.html`, 9:16 `vertical.html`). Voice: a rounded chip with a live speaking meter beside the name, wipes open and closed.

| Variable | Default | What it does |
|---|---|---|
| `line1` | Sam Gutentag | Main line: name, topic, or URL |
| `line2` | Developer Advocate, Deepgram | Second line, empty to hide |
| `label` |  | Small tag above, like Topic or Link; empty to hide |
| `mono1` | 0 | 1 = main line in mono (for URLs and commands) |
| `accent` | fuchsia | Accent color (brand name or hex) |
| `ink` | off_white | Main text color |
| `muted` | light_gray | Second line color |
| `panel` | off_black | Panel color |
| `x` | 192 | Left edge, px |
| `y` | 950 | Bottom edge, px |
| `bars` | 5 | Meter bars, 3 to 9 |
| `seed` | 5 | Meter motion seed |
| `seconds` | 5 | On screen, seconds |

### Pop-overs

**`popover/docs-callout`** (16:9 `index.html`, 9:16 `vertical.html`). Docs callout: a slice of a docs page unfolds, breadcrumb, heading, an excerpt with a marker sweep, the URL.

| Variable | Default | What it does |
|---|---|---|
| `accent` | fuchsia | Accent color (brand name or hex) |
| `ink` | off_white | Main text color |
| `muted` | light_gray | Secondary text color |
| `panel` | off_black | Card color |
| `x` | 950 | 16:9 only: left edge, px |
| `y` | 180 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `breadcrumb` | Docs / Text-to-speech / Streaming | Breadcrumb, parts split by / |
| `heading` | Flush to hear it now | Heading |
| `excerpt` | Send a Flush message to get audio for the text buffered so far. | One or two lines from the page |
| `highlight` | Send a Flush message | Phrase in the excerpt to mark, empty for none |
| `url` | developers.deepgram.com/docs/tts-websocket | Page URL |
| `width` | 780 | 16:9 only: card width, px |
| `seconds` | 5 | On screen, seconds |

**`popover/link-card`** (16:9 `index.html`, 9:16 `vertical.html`). Link: a small browser card types the URL into its address bar, then shows the page title and an arrow that nudges.

| Variable | Default | What it does |
|---|---|---|
| `accent` | fuchsia | Accent color (brand name or hex) |
| `ink` | off_white | Main text color |
| `muted` | light_gray | Secondary text color |
| `panel` | off_black | Card color |
| `x` | 970 | 16:9 only: left edge, px |
| `y` | 180 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `url` | developers.deepgram.com/docs/tts-websocket | URL |
| `site` | Deepgram docs | Site name above the title, empty to hide |
| `title` | Streaming TTS over WebSockets | Page title |
| `description` | Send text, get audio back in chunks. | One line about it, empty to hide |
| `width` | 760 | 16:9 only: card width, px |
| `seconds` | 5 | On screen, seconds |

**`popover/quote-card`** (16:9 `index.html`, 9:16 `vertical.html`). Quote: an off-white editorial card tilts in, a big fuchsia quote mark pops, the quote arrives word by word.

| Variable | Default | What it does |
|---|---|---|
| `accent` | fuchsia | Accent color (brand name or hex) |
| `ink` | off_white | Main text color |
| `muted` | light_gray | Secondary text color |
| `panel` | off_black | Card color |
| `x` | 1000 | 16:9 only: left edge, px |
| `y` | 190 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `quote` | The first byte of audio is the only latency your user hears. | The quote |
| `attribution` | Sam Gutentag, building a voice agent | Who said it |
| `paper` | off_white | Card color |
| `paper_ink` | off_black | Text color on the card |
| `width` | 720 | 16:9 only: card width, px |
| `seconds` | 5 | On screen, seconds |

**`popover/stat-count`** (16:9 `index.html`, 9:16 `vertical.html`). Stat callout: a big number counts up with tabular figures, a bar fills, the label and source line follow.

| Variable | Default | What it does |
|---|---|---|
| `accent` | fuchsia | Accent color (brand name or hex) |
| `ink` | off_white | Main text color |
| `muted` | light_gray | Secondary text color |
| `panel` | off_black | Card color |
| `x` | 1060 | 16:9 only: left edge, px |
| `y` | 200 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `value` | 186 | The number |
| `prefix` |  | Before the number, like $ or ~ |
| `suffix` | ms | After the number, like ms or % |
| `decimals` | 0 | Decimal places |
| `label` | to the first byte of audio | What the number is |
| `source` | source: claims table, row 3 | Where it comes from (claims table), empty to hide |
| `fill` | 0.62 | How far the bar fills, 0 to 1 |
| `count_seconds` | 1.0 | Count-up time, seconds |
| `width` | 660 | 16:9 only: card width, px |
| `seconds` | 5 | On screen, seconds |

**`popover/terminal-oneliner`** (16:9 `index.html`, 9:16 `vertical.html`). Terminal one-liner: glitches in, types one command, prints one result, flashes a copied chip, glitches out.

| Variable | Default | What it does |
|---|---|---|
| `accent` | fuchsia | Accent color (brand name or hex) |
| `ink` | off_white | Main text color |
| `muted` | light_gray | Secondary text color |
| `panel` | off_black | Card color |
| `x` | 410 | 16:9 only: left edge, px |
| `y` | 150 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `command` | pip install deepgram-sdk | The command |
| `output` | Successfully installed deepgram-sdk | One result line, empty to hide |
| `prompt` | $ | Prompt |
| `window_title` | zsh | Window title |
| `chip` | copy this | Chip text, empty to hide |
| `ok_color` | phosphor | Result line color |
| `glitch` | 1 | Glitch strength, 0 for a plain fade |
| `width` | 1100 | 16:9 only: card width, px |
| `seconds` | 5 | On screen, seconds |

**`popover/tip-warning`** (16:9 `index.html`, 9:16 `vertical.html`). Tip or warning: a colored icon tile pops and turns, the message slides out of it. kind = tip, warning, or note.

| Variable | Default | What it does |
|---|---|---|
| `accent` | fuchsia | Accent color (brand name or hex) |
| `ink` | off_white | Main text color |
| `muted` | light_gray | Secondary text color |
| `panel` | off_black | Card color |
| `x` | 908 | 16:9 only: left edge, px |
| `y` | 180 | 16:9 only: top edge, px |
| `center_y` | 731 | 9:16 only: card center, px (between headline and captions) |
| `kind` | warning | tip, warning, or note |
| `label` |  | Label, empty for the kind default (Tip, Heads up, Note) |
| `message` | Send Close when you are done so the socket shuts down cleanly. | The message |
| `kind_color` |  | Override the kind color, empty for default |
| `width` | 820 | 16:9 only: card width, px |
| `seconds` | 5 | On screen, seconds |

### Transitions

**`transition/bar-wipe`** (16:9 `index.html`). Brand-color bars sweep across in a stagger, cover the frame at the midpoint, and sweep off the other side. Center the clip on the cut.

| Variable | Default | What it does |
|---|---|---|
| `colors` | fuchsia,led,off_black,glass,off_white | Bar colors, comma list, top to bottom |
| `direction` | right | Travel direction: right, left, down, up |
| `stagger` | 0.045 | Delay between bars, seconds |
| `seconds` | 1.0 | Length, seconds (full cover at the midpoint) |

**`transition/glitch-cut`** (16:9 `index.html`). Digital glitch: torn horizontal slices in brand colors build to a full off-black frame with scanlines at the midpoint, then break apart.

| Variable | Default | What it does |
|---|---|---|
| `base` | off_black | Cover color at the midpoint |
| `colors` | fuchsia,glass,clay,off_white | Glitch slice colors, comma list |
| `tag` | // next | Mono text flashed at the midpoint, empty for none |
| `seed` | 13 | Glitch pattern seed |
| `seconds` | 0.8 | Length, seconds (full cover at the midpoint) |

**`transition/paper-tear`** (16:9 `index.html`). Collage wipe: a torn off-white sheet with a halftone edge slides across in stop-motion steps, a second sheet covers at the midpoint, both pull away.

| Variable | Default | What it does |
|---|---|---|
| `paper` | off_white | First sheet color |
| `second` | off_black | Second sheet color (covers at the midpoint) |
| `accent` | fuchsia | Halftone color on the first sheet |
| `seed` | 2 | Torn edge seed |
| `seconds` | 1.0 | Length, seconds (full cover at the midpoint) |

**`transition/shape-iris`** (16:9 `index.html`). Brand-shape reveal: concentric circles grow from a point to cover the frame, then the cover splits into four quarter-circles that spin off to the corners.

| Variable | Default | What it does |
|---|---|---|
| `colors` | fuchsia,led,off_black | Ring colors, outside in; the last one covers the frame |
| `cx` | 960 | Where the circles start, x px |
| `cy` | 540 | Where the circles start, y px |
| `seconds` | 1.2 | Length, seconds (full cover at the midpoint) |

**`transition/waveform-rise`** (16:9 `index.html`). Audio wipe: a row of full-height bars rises like a loud waveform, peaks into a solid wall at the midpoint, then falls away from the top.

| Variable | Default | What it does |
|---|---|---|
| `colors` | fuchsia,off_black,off_black,led,off_black | Bar colors, comma list, cycled left to right |
| `bars` | 24 | Number of bars |
| `seed` | 6 | Waveform seed |
| `seconds` | 1.0 | Length, seconds (full cover at the midpoint) |

**`transition/whip-streak`** (16:9 `index.html`). Whip pan: motion streaks tear across, a skewed panel whips through and covers the frame at the midpoint, then whips off. Pairs with a fast camera move.

| Variable | Default | What it does |
|---|---|---|
| `base` | off_black | Cover color |
| `streaks` | off_white,fuchsia,light_gray,off_white | Streak colors, comma list |
| `direction` | left | left or right (the way the whip travels) |
| `seed` | 8 | Streak pattern seed |
| `seconds` | 0.7 | Length, seconds (full cover at the midpoint) |

### Extras

**`extra/before-after`** (16:9 `index.html`). Before and after: a split card, the before side lands dim, a divider sweeps across and the after side lights up in fuchsia.

| Variable | Default | What it does |
|---|---|---|
| `before_label` | Before | Left tag |
| `before_value` | Wait for the whole file | Left headline |
| `before_note` | speak(text) then play(mp3) | Left note (mono) |
| `after_label` | After | Right tag |
| `after_value` | Play as it streams | Right headline |
| `after_note` | send_flush() and listen | Right note (mono) |
| `accent` | fuchsia | After side color |
| `ink` | off_white | Text color |
| `muted` | light_gray | Before side and note color |
| `panel` | off_black | Card color |
| `seconds` | 5 | On screen, seconds |

**`extra/caption-styles`** (9:16 `index.html`). Caption style samples for shorts (9:16): the brand caption, Work Sans ExtraBold 74, 2 to 4 words, the active word in fuchsia, with an outline (face), a box (screen) or a word block (pop).

| Variable | Default | What it does |
|---|---|---|
| `text` | Send a flush and the audio starts while the model is still talking | What is said |
| `style` | stroke | stroke (over a face), box (over a screen), or pop (word block) |
| `words_per_chunk` | 3 | Words on screen at a time (brand: 2 to 4) |
| `word_seconds` | 0.3 | Seconds per word (even timing for the sample) |
| `center_y` | 1100 | Caption center, px (brand: 1100, or 1150 over a face) |
| `size` | 74 | Font size, px (brand: 74) |
| `active` | fuchsia | Active word color |
| `ink` | off_white | Other words color |
| `outline` | off_black | Outline or box color |
| `seconds` | 0 | Length, seconds; 0 = fit the text |

**`extra/chapter-card`** (16:9 `index.html`, 9:16 `vertical.html`). Chapter card: a dark band, a big fuchsia chapter number rolls up, the title wipes in with a rule under it.

| Variable | Default | What it does |
|---|---|---|
| `number` | 02 | Chapter number |
| `label` | Chapter | Small label above the title, empty to hide |
| `title` | Flush, then listen | Chapter title |
| `accent` | fuchsia | Number and rule color |
| `ink` | off_white | Title color |
| `muted` | light_gray | Label color |
| `panel` | off_black | Band color |
| `band_opacity` | 0.92 | Band opacity, 0 to 1 (1 hides the footage) |
| `center_y` | 760 | 9:16 only: center of the card, px |
| `seconds` | 3 | On screen, seconds |

**`extra/follow-nudge`** (16:9 `index.html`). Subscribe nudge (16:9 only; shorts carry no on-screen call to action, RULES 1b): a pill slides in with your circle, handle and a bell that rings twice.

| Variable | Default | What it does |
|---|---|---|
| `handle` | @samgutentag | Handle |
| `line` | Subscribe for the next build | Line under the handle |
| `initials` | SG | Initials in the circle (when there is no photo) |
| `photo` |  | Headshot image path, empty for initials |
| `accent` | fuchsia | Circle and bell color |
| `ink` | off_white | Handle color |
| `muted` | light_gray | Line color |
| `panel` | off_black | Pill color |
| `right` | 192 | Gap from the right edge, px |
| `bottom` | 140 | Gap from the bottom edge, px |
| `seconds` | 5 | On screen, seconds |

**`extra/kinetic-number`** (16:9 `index.html`). Kinetic number: a huge odometer, each digit spins and lands right to left, the suffix and label follow. Full-frame, 16:9.

| Variable | Default | What it does |
|---|---|---|
| `value` | 10 | The number as shown, digits roll (commas and dots stay put) |
| `suffix` | lines | After the number |
| `label` | of Python, start to first audio | Line under it |
| `source` |  | Source (claims table), empty to hide |
| `accent` | fuchsia | Suffix and rule color |
| `ink` | off_white | Number color |
| `muted` | light_gray | Label color |
| `loops` | 2 | Full spins before landing |
| `seconds` | 4 | On screen, seconds |

**`extra/shorts-progress`** (9:16 `index.html`). Shorts progress bar (9:16 only): a thin bar along the top of the safe area fills over the whole short, with ticks and a label for each section.

| Variable | Default | What it does |
|---|---|---|
| `seconds` | 30 | Length of the short, seconds (the bar fills over this) |
| `chapters` | 9,21 | Tick marks at these seconds, comma list, empty for none |
| `labels` | hook\|build\|result | Optional label per section, \| separated, empty for none |
| `accent` | fuchsia | Fill color |
| `track` | off_white | Track color |
| `track_opacity` | 0.25 | Track opacity |
| `ink` | off_white | Label color |
| `y` | 282 | Bar top, px (the safe rectangle starts at 270) |

**`extra/thumbnail`** (1280x720 `index.html`). YouTube thumbnail still (1280x720, opaque): a two-line headline with a fuchsia block on the key phrase, a cutout photo over a big brand circle, logo in the corner.

| Variable | Default | What it does |
|---|---|---|
| `headline` | Stream TTS\nin 10 lines | Headline, 2 to 5 words (\n for a line break) |
| `hero` | 10 lines | Word or phrase in the headline that gets the fuchsia block |
| `tag` | Flux TTS / Python | Small mono tag, empty to hide |
| `photo` |  | Cutout photo (transparent PNG), empty for a placeholder |
| `logo` | assets/logo/deepgram-logo-2026-dark.svg | Logo file (dark version = off-white wordmark) |
| `layout` | left | Text side: left or right |
| `bg` | off_black | Background color |
| `shape` | led | Big shape behind the photo |
| `accent` | fuchsia | Hero block color |
| `ink` | off_white | Headline color |
| `seconds` | 0.5 | Length (a still: keep it short) |

<!-- CATALOG END -->
