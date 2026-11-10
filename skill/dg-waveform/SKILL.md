---
name: dg-waveform
description: Make a Deepgram-style audio waveform, with optional word-highlighted captions, from a real audio file, as an alpha ProRes overlay for a video or as a drop-in element for a demo app or docs page. Uses the dg-waveform tool in sam-video-tools. Use when Sam asks for "a waveform for this clip", "an audio waveform overlay", "the voice card waveform", "the glass glyph waveform", "captions that highlight the spoken word", "karaoke captions for this audio", "a waveform on the demo page", or runs /dg-waveform.
---

# dg-waveform

Everything lives in `~/VideoContent/sam-video-tools/motion/waveform/`. Its `README.md` is the
reference for every option; read it when you need a flag this page doesn't cover. Run commands
from `~/VideoContent/sam-video-tools`.

## Placeholder rule, always

Every textured material (clay, stone, dark-stone, bakelite, aluminum, paper, vinyl, copper,
bricks) is a **placeholder** until the design team sends real textures. Only the `glyph` and
`card` presets are matched to the official Speak assets.

- Default to a preset. Use a textured material only when Sam asks for one.
- When you hand over anything textured, say in one line that it is a placeholder look.
- Never edit or invent textures, colors or new materials to make a placeholder look better.
  That goes on the design asks list (`~/Desktop/design-asks-waveform-materials.md`).

## 0. Preflight (one check, a few seconds)

1. `git -C ~/VideoContent/sam-video-tools branch --show-current` must print `feat/waveform`.
   The tool is parked on that branch. If it prints anything else, stop and tell Sam; do not
   switch branches yourself, another session may be working there.
2. Audio path exists. Any format ffmpeg reads; a video file works too (its audio is used).
3. Captions only: `DEEPGRAM_API_KEY` in the environment or `sam-video-tools/.env`.

## 1. Pick the look

| Need | Use |
|---|---|
| Voice sample, TTS demo, "voice agent" feel | `--preset card` (white pills, thin playhead) |
| Speak chapter style, hero moment | `--preset glyph` (glass outline bars that touch) |
| Sam names a material | `--material <name>`, say it's a placeholder |
| Light footage behind it | presets are white; add `--panel frost` so they read |

Styles (`--style`): `progress` (default, whole clip fills as it plays), `scroll`, `spectrum`, `level`.

## 2a. Video overlay

```sh
python3 motion/waveform/tools/waveform.py render <audio> --preset card
python3 motion/waveform/tools/waveform.py render <audio> --preset card --captions --keyterm Deepgram
python3 motion/waveform/tools/waveform.py render <audio> --preset glyph --silent --vertical
```

- About 15 s for a 10 s clip. Captions fetch the transcript once and save
  `<audio>.transcript.json` next to the audio; reuse it with `--words`.
- Pass `--keyterm` for every brand or product name in the audio (Deepgram, Flux, Nova, Aura).
- Captions are 16:9 only. Move things with `--set cy=… --set caption_y=… --set width=…`.
- Output is in `motion/renders/templates/extra/`: the `.mov` (ProRes 4444 alpha, 29.97 fps,
  audio unless `--silent`) is the file for Resolve.

**Check before handing over:** read the `-check.png` next to the MOV (the still over dark and
light). Bars visible, the right caption word lit, nothing outside the safe box. Then give Sam
the MOV path and that check image (SendUserFile it if he's on another device).

## 2b. Demo app or docs page

1. Copy `dg-waveform.js` and `dg-transcript.js` into the app's static or public folder. Copy
   `dg-materials.js` too only if a textured material is used (it is ~100 KB).
2. Paste the markup from the README's "On a website" section. The first example there is the
   `card` preset written as attributes.
3. Captions: `python3 motion/waveform/tools/transcript.py <audio>` once, ship the JSON with the
   audio, and point `<dg-transcript src=… for="<waveform id>">` at it. For live audio in an app,
   feed it the app's own Deepgram word results instead (`el.tr.load(words)` takes a raw
   `/v1/listen` response or a words array).
4. Audio over a few minutes: ship `waveform.py peaks <audio>` output and add `peaks="…json"`.
5. React or Next: load the scripts once on the client, render the tags as-is.

For a new demo app, the create-deepgram-demo skill owns the stack; this only supplies the
waveform and caption elements.

## Try looks before rendering

`python3 motion/waveform/tools/serve.py` (skip it if port 8790 already answers), then
http://localhost:8790/waveform/demo.html. The preset buttons and the all-materials gallery are
there; any setting in the lab maps to a `--set` key.

## Don't

- Don't commit renders (`motion/renders/` is ignored) or audio dropped into template `media/`.
- Don't change `dg-waveform.js` from another session to fix a look. Note it for Sam instead;
  the tool is parked waiting on design assets.
