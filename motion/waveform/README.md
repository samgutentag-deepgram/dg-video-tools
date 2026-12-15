# dg-waveform

Mac's sound visualizer (DevRel design review, 2026-12-04, Figma `xcgtEH8lyd7GLTID4Y2lwn` frames 18
and 30) from a real audio file: a glass card with 20 bars, as a website element or an alpha video.
The video comes from the same `extra/waveform` template dgvt puts in an edit, so the two always match.

For other Claude sessions: the `dg-waveform` skill (`skill/dg-waveform/SKILL.md`) wraps all of this.

## Two modes, two stories

| Mode | Use it for | What it says to the viewer | What it does |
|---|---|---|---|
| **Pre-recorded** (`visualizer`, the default) | Recorded or batch audio: a TTS sample, a clip from a call, a file Deepgram transcribed | "This is a finished recording, and here is where we are in it." | The bars are the shape of the whole clip. Played bars are white 80%, the rest white 5%, filling left to right as it plays. |
| **Live** (`visualizer-live`) | Live audio and streaming: a voice agent talking, streaming transcription, a live mic | "This is happening right now." | The bars move with the voice at each moment, all white, low pitches in the middle and high toward both ends. Quiet means a row of stubs. |

Pick by the story, not by the audio file. A recorded clip shown to stand in for a live stream is
**live**; a live call shown as a saved result is **pre-recorded**.

Both are Mac's design as is: a 480 px card, 40 px padding, 20 bars 20 px wide touching, radius 4.
There are no other looks, colors or sizes to choose. Move or scale the card, nothing else.

| File | What |
|---|---|
| `dg-waveform.js` | The `<dg-waveform>` element: both modes, a file, a page's `<audio>`/`<video>`, or the mic. No dependencies. |
| `visualizer.html` | Both modes on one page, with a mic button. Also the hosted page (`deploy/`). |
| `tools/waveform.py` | `peaks` writes the data JSON; `render` makes the alpha MOV. |
| `tools/transcript.py` | Fetches a Deepgram transcript with word timings, for dgvt's caption graphics. |
| `tools/serve.py` | Local server: no caching, byte ranges so audio can seek. |
| `dg-transcript.js` | Caption lines for the `extra/waveform` template's captions toggle. Not part of dg-waveform's modes. |

## Try it

```sh
python3 motion/waveform/tools/serve.py
# http://localhost:8790/waveform/visualizer.html   (localhost counts as secure, so the mic works)
```

## On a website

Copy `dg-waveform.js` into the app's static folder.

```html
<script src="dg-waveform.js"></script>

<dg-waveform src="voice.mp3" controls></dg-waveform>                          <!-- pre-recorded -->
<dg-waveform preset="visualizer-live" src="voice.mp3" controls></dg-waveform>  <!-- live -->
<dg-waveform preset="visualizer-live" for="my-video"></dg-waveform>            <!-- live, following a <video id="my-video"> -->
```

- `controls`: click to play or pause, click or drag on the bars to seek, arrow keys seek 5 s.
- `peaks="voice.json"` (from `waveform.py peaks`): bars identical to the rendered video, and long
  files skip decoding in the browser. Without it the heights can differ by a few pixels.
- Live from the microphone: `el.startMic()`; from the playing media through Web Audio:
  `el.listenToMedia()`; stop with `el.stopLive()`.
- Events: `ready`, `error`, `seek`, `live`. React or Next: load the script once on the client and
  render the tag as is (it's a custom element).

## As video

```sh
W=motion/waveform/tools/waveform.py
python3 $W render talk.mp3                             # pre-recorded
python3 $W render talk.mp3 --preset visualizer-live    # live
python3 $W render talk.mp3 --vertical --silent         # 9:16, no audio in the MOV
python3 $W render talk.mp3 --set x=100 --set y=80 --set scale=1.5
```

Output: `motion/renders/templates/extra/waveform-<clip>-<mode>.mov`, ProRes 4444 with alpha at
29.97 fps, audio included unless `--silent`. Next to it: an `.mp4` preview, a transparent `.png`
still and a `-check.png` over dark and light. In a dgvt script, a waveform cue does the same
(`live: 1` for the live mode).

Render from the main checkout: HyperFrames won't serve assets from a hidden folder such as a
`.claude/` worktree, and worktrees have no `node_modules` or brand files.

## How the bars are worked out

- **Pre-recorded:** the clip is cut into 20 slices; each bar is the average loudness of its slice,
  placed between the quietest and loudest slice and eased (power 1.5 into an S-curve), so quiet
  slices drop to stubs and loud ones reach full height, as in Mac's mock.
- **Live:** each bar is a slice of the pitch range at that moment (about 150 Hz to 7 kHz, from the
  peaks data or the browser's analyser), mirrored around the middle and eased the same way.
- The bar code in `dg-waveform.js` is copied from `motion/templates/extra/waveform/main.js`;
  `tests/test_waveform_presets.py` fails if they drift apart.
