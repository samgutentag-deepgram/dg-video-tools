# dg-waveform

A real audio waveform drawn as bars, plus captions that light up the word being spoken. The same
code draws it on a website and in the HyperFrames templates that render it to alpha video.

> **Status: parked, 2026-11-09.** It works and is fine to use, but every
> textured material is a **placeholder**. Design has the asks
> (`~/Desktop/design-asks-waveform-materials.md`). Only the two presets, `glyph` and `card`, are
> matched to the official Speak assets by measurement. See [Picking back up](#picking-back-up).

For other Claude sessions: the `dg-waveform` skill (`skill/dg-waveform/SKILL.md`) wraps all of this.

| File | What |
|---|---|
| `dg-waveform.js` | The drawing, the live inputs (mic, playing media) and the `<dg-waveform>` element. No dependencies. |
| `dg-transcript.js` | `<dg-transcript>`: caption lines from a Deepgram transcript, current word highlighted. |
| `dg-materials.js` | The material swatches, as embedded JPEGs. Generated, don't edit. |
| `demo.html` | Waveform lab: every option, every material at once, presets, a file or the mic. |
| `lab-help.js` | The lab's hover help: what each setting does, with live previews of its values. |
| `transcript-demo.html` | Captions lab: line and page modes over the sample clip. |
| `tools/waveform.py` | `peaks` writes the data JSON; `render` makes an alpha MOV, with or without captions. |
| `tools/transcript.py` | Fetches a nova-3 transcript with word timings (`<audio>.transcript.json`). |
| `tools/build_materials.py` | Cuts the placeholder swatches from official frames and the brand kit, rewrites `dg-materials.js`. |
| `tools/serve.py` | Local server for the labs: no caching, byte ranges so audio can seek. |

## Try it

```sh
python3 motion/waveform/tools/serve.py
# http://localhost:8790/waveform/demo.html             (localhost counts as secure, so the mic works)
# http://localhost:8790/waveform/transcript-demo.html
```

## As video

```sh
W=motion/waveform/tools/waveform.py
python3 $W render talk.mp3 --preset card                      # voice agent card dots
python3 $W render talk.mp3 --preset glyph --silent            # Speak glass outline glyph, no audio in the MOV
python3 $W render talk.mp3 --preset card --captions           # plus captions (fetches the transcript once)
python3 $W render talk.mp3 --captions --keyterm Deepgram      # keyterms fix brand spellings
python3 $W render talk.mp3 --material copper --style scroll --panel none --set bars=48
python3 $W render talk.mp3 --style spectrum --vertical        # 9:16 (no captions in vertical yet)
```

Output: `motion/renders/templates/extra/<waveform|captions>-<clip>-<preset or style>-<material>.mov`,
ProRes 4444 with alpha at 29.97 fps, audio included unless `--silent`. Next to it: an `.mp4`
preview, a transparent `.png` still and a `-check.png` over dark and light. Every template variable
can be passed with `--set key=value`; `--material` and `--panel` override a preset.

The presets are white and meant for dark footage; on light footage they disappear. Paper draws with
multiply blending (kit rule): in Resolve set that clip's composite mode to Multiply.

## On a website

Copy `dg-waveform.js`, `dg-transcript.js` and (for textured materials) `dg-materials.js`.

```html
<script src="dg-materials.js"></script>
<script src="dg-waveform.js"></script>
<script src="dg-transcript.js"></script>

<dg-waveform id="wave" src="voice.mp3" material="flat" panel="none" bars="48" gap="0.46"
  radius="0.5" minheight="0.18" shadow="false" unplayed="same" playhead="true" controls></dg-waveform>
<dg-transcript src="voice.transcript.json" for="wave"></dg-transcript>

<dg-waveform for="my-video" panel="none" unplayed="ghost"></dg-waveform>   <!-- follow a <video id="my-video"> -->
<dg-waveform src="long.mp3" peaks="long.json" controls></dg-waveform>       <!-- skip decoding long files -->
```

That first element is the `card` preset written out; the `glyph` preset is `material="glass-outline"
bars="21" gap="0.04" radius="0.16" minheight="0.3" shadow="false" panel="none"`.

Waveform live input: `el.startMic()`, `el.listenToMedia()`, `el.stopLive()`. Events on both elements:
`ready`, `error`; the waveform also fires `seek` and `live`. Size with CSS; `--dg-radius` and `--dg-pad`
set the panel. Captions style with `--dg-font`, `--dg-size`, `--dg-weight`, `--dg-ink`, `--dg-todo`,
`--dg-active`. `mode="page"` on `<dg-transcript>` shows the whole transcript, click a word to seek.
In React, load the scripts once client-side and render the tags as-is (they are custom elements).

## Options

| Option | Values | Notes |
|---|---|---|
| `mode` (template and CLI: `style`) | progress, scroll, spectrum, level | progress = whole clip, fills as it plays; scroll = live history; spectrum = mirrored bands; level = one speaking shape |
| `material` | glass glass-outline flat paper clay stone dark-stone bakelite vinyl copper aluminum | glass-outline and flat are measured; the textured ones are placeholders |
| `unplayed` | auto, outline, flat, ghost, glass, same, hidden | auto: outline, flat on a brick, ghost for glass-outline and flat |
| `brick` | '', match, or a material | a slab the bars stand out of; placeholder look |
| `depth` | -1 (auto) or 0..1 | how far bars stand out; auto raises them on a brick |
| `panel` | glass, frost, none | glass blurs what's behind it (web only); frost reads over anything |
| `bars`, `gap`, `radius`, `minHeight` (template: `min_height`), `align` | | shape |
| `scale`, `gain`, `floor` | linear, sqrt, db | how loudness maps to height |
| `attack`, `release`, `rate` | 0..1, 0..1, bars/s | live smoothing and scroll speed |
| `pulse`, `pulseWidth` | 0..1, bars | progress style: bars near the play point bounce with the voice |
| `shadow`, `bevel`, `playhead`, `tint` | | finish |

## Picking back up

When design sends the real assets (the five asks in the Desktop file):

1. **Textures.** Put them in `~/VideoContent/brand-official/`, point `OFFICIAL` in
   `tools/build_materials.py` at full files instead of video-frame crops, drop the column
   normalizing and mirroring for real tileable textures, rerun it, and remove the PLACEHOLDER
   notes (this README, the header of `dg-materials.js`, the template variable label).
2. **Slab renders.** If they send per-material slab and bar renders, the brick should draw from
   those images instead of a tiled texture. That is a change to `paint()` and `brickPattern` in
   `dg-waveform.js`.
3. **Glass and card specs.** Replace the measured numbers in `PRESETS` (`tools/waveform.py`) and in
   `demo.html` with the spec values.
4. **Usage rules.** If materials are restricted, cut the `MATERIALS` list to what's allowed.
5. **Name** for `dark-stone` (my label; the kit doesn't name it).

Known limits until then: the crops are small and mirrored to fill (aluminum shows repeat marks), the
carved pocket and stepped bars of the real slabs aren't drawn, glass in video can't blur what's
behind it, and the paper tile is nearly invisible on dark backgrounds.
