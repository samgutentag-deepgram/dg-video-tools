# dg-waveform

A real audio waveform drawn as bars in the eight brand materials (2026 brand kit, p14). The same
code draws it on a website and in the HyperFrames template that renders it to alpha video.

| File | What |
|---|---|
| `dg-waveform.js` | The drawing, the live inputs (mic, playing media) and the `<dg-waveform>` element. No dependencies. |
| `dg-materials.js` | The material swatches, as embedded JPEGs. Generated, don't edit. |
| `demo.html` | Waveform lab: try every option, a file, or the mic. |
| `tools/waveform.py` | `peaks` writes the data JSON; `render` makes an alpha MOV via `templates/extra/waveform`. |
| `tools/build_materials.py` | Cuts the swatches out of the brand kit PDF and rewrites `dg-materials.js`. |

## Try it

```sh
python3 motion/waveform/tools/serve.py
# open http://localhost:8790/waveform/demo.html  (localhost counts as secure, so the mic works)
```

## On a website

```html
<script src="dg-materials.js"></script>
<script src="dg-waveform.js"></script>
<dg-waveform src="talk.mp3" material="copper" controls></dg-waveform>
<dg-waveform for="my-video" panel="none" unplayed="ghost"></dg-waveform>   <!-- follow a <video id="my-video"> -->
<dg-waveform src="long-episode.mp3" peaks="long-episode.json" controls></dg-waveform>   <!-- skip decoding -->
```

Live: `el.startMic()`, `el.listenToMedia()`, `el.stopLive()`. Events: `ready`, `seek`, `live`, `error`.
Size it with CSS (`height`, `width`); `--dg-radius` and `--dg-pad` set the panel's corners and padding.
Use `peaks` for anything over a few minutes: decoding a long file in the browser is slow and memory hungry.

## As video

```sh
python3 motion/waveform/tools/waveform.py render talk.mp3 --material glass --style progress
python3 motion/waveform/tools/waveform.py render talk.mp3 --material copper --style scroll --panel none --set bars=48
python3 motion/waveform/tools/waveform.py render talk.mp3 --style spectrum --vertical
```

Output: `motion/renders/templates/extra/waveform-<clip>-<style>-<material>.mov` (ProRes 4444 with
alpha, audio included unless `--silent`). Every template variable can be passed with `--set key=value`.

## Options

| Option | Values | Notes |
|---|---|---|
| `mode` (template and CLI: `style`) | progress, scroll, spectrum, level | progress = whole clip, fills as it plays; scroll = live history; spectrum = mirrored bands; level = one speaking shape |
| `material` | glass paper clay stone bakelite vinyl copper aluminum | paper draws with multiply blending (kit rule); in Resolve set the clip's composite mode to Multiply |
| `unplayed` | auto, outline, flat, ghost, glass, same, hidden | auto: outline (the deepgram.com hollow glass), or flat on a brick |
| `brick` | '', match, or a material | the deepgram.com slab: bars stand out of a block; match uses the bars' material |
| `depth` | -1 (auto) or 0..1 | how far bars stand out; auto raises them on a brick |
| `panel` | glass, frost, none | glass blurs what's behind it (web only); frost reads over anything, use it for video |
| `bars`, `gap`, `radius`, `minHeight`, `align` | | shape |
| `scale`, `gain`, `floor` | linear, sqrt, db | how loudness maps to height |
| `attack`, `release`, `rate` | 0..1, 0..1, bars/s | live smoothing and scroll speed |
| `pulse`, `pulseWidth` | 0..1, bars | progress style: bars near the play point bounce with the voice |
| `shadow`, `bevel`, `playhead`, `tint` | | finish |

Glass over footage: an alpha render can't blur what will sit behind it, so the template's panel is
frosted (dark under-layer plus a white wash) rather than blurred.
