---
name: dg-waveform
description: Make Mac's sound visualizer, the Deepgram audio waveform card, from a real audio file, as an alpha ProRes overlay for a video or as a drop-in element for a demo app or docs page. Two modes, pre-recorded (the clip's shape fills as it plays) and live (bars move with the voice, for streaming). Uses the dg-waveform tool in dg-video-tools. Use when Sam asks for "a waveform for this clip", "an audio waveform overlay", "Mac's sound visualizer", "the waveform card from the video", "a live waveform", "a waveform for the streaming demo", "a waveform on the demo page", or runs /dg-waveform.
---

# dg-waveform

Everything lives in `motion/waveform/` in the dg-video-tools repo (two folders up from this file;
`readlink` the skill link if needed). Its `README.md` has the details. Run commands from the repo root.

## 1. Pick the mode by the story

| Story | Mode | It says |
|---|---|---|
| Recorded or batch audio: a TTS sample, a call clip, a file Deepgram transcribed | **pre-recorded** (`visualizer`, default) | "A finished recording, and here's where we are in it." The clip's shape fills white as it plays. |
| Live audio or streaming: a voice agent, streaming transcription, a live mic | **live** (`visualizer-live`) | "This is happening right now." The bars move with the voice, all white. |

Pick by what the viewer should believe, not by the file: a recording standing in for a live stream
is **live**. If the story isn't clear from the request, ask which one in one line.

There are only these two modes. No captions, materials, colors or sizes: Mac's card is used as
designed. Move or scale it, nothing else.

## 2a. Video overlay

```sh
python3 motion/waveform/tools/waveform.py render <audio>                           # pre-recorded
python3 motion/waveform/tools/waveform.py render <audio> --preset visualizer-live  # live
```

- Any format ffmpeg reads; a video file works too (its audio is used). About 15 s per 10 s of audio.
- `--vertical` for 9:16, `--silent` to leave the audio out, `--set x=… --set y=… --set scale=…` to
  move it (default top right, 480 px wide).
- Render from the main checkout, not a `.claude/` worktree (HyperFrames refuses hidden folders).
- Output: `motion/renders/templates/extra/waveform-<clip>-<mode>.mov` (ProRes 4444 alpha, 29.97 fps).

**Check before handing over:** read the `-check.png` next to the MOV (the still over dark and
light): the card is there and the bars read. Then give Sam the MOV path and that image.

## 2b. Demo app or docs page

1. Copy `dg-waveform.js` into the app's static or public folder.
2. `<dg-waveform src="voice.mp3" controls>` for pre-recorded, or
   `<dg-waveform preset="visualizer-live" src="voice.mp3" controls>` for live. For a real live
   source call `el.startMic()`, or `el.listenToMedia()` for a playing `<audio>`/`<video>` (`for="id"`).
3. Add `peaks="voice.json"` (from `waveform.py peaks <audio>`) so the bars match the video
   exactly, and for audio over a few minutes.
4. React or Next: load the script once on the client, render the tag as is.

For a new demo app, the create-deepgram-demo skill owns the stack; this only supplies the element.

## See it

`python3 motion/waveform/tools/serve.py` (skip if port 8790 already answers), then
http://localhost:8790/waveform/visualizer.html: both modes and a mic button.

## Don't

- Don't commit renders (`motion/renders/` is ignored) or audio dropped into template `media/`.
- Don't add looks or options back. A change to the card is a change to Mac's design: it goes in
  `motion/templates/extra/waveform/` first, then into `dg-waveform.js` (tests keep the two in step).
