# OBS setup for the face pass

About 10 minutes, once per machine. The guide image is `brand/obs/face-safe-area.png`
(`python3 -m svt guide` rebuilds it if a layout changes).

## Camera

1. Settings → Video: Base and Output resolution **1920x1080**, FPS **30**.
2. Sources → your camera → Properties: pick 1920x1080. Right-click the camera →
   Transform → **Fit to screen**, so it fills the canvas (no desktop around it).
3. If text on your shirt reads backwards, the camera is mirrored: right-click the camera
   → Transform → **Flip Horizontal**. Check with a printed page held up to the lens.

## The guide

1. Sources → **+** → **Image** → name it `Face guide` → browse to
   `brand/obs/face-safe-area.png` in your sam-video-tools folder.
2. Make sure `Face guide` sits **above** the camera in the Sources list.
3. Right-click it → Transform → **Fit to screen**. Right-click → **Lock**.
4. Frame up: face centered on the white line, eyes on the fuchsia eye line, whole head
   inside the fuchsia box. Sit back until your chin clears the captions band.

## Keep it out of the recording

The guide must not be recorded. Pick one:

- **Hide it before you record:** click the eye icon next to `Face guide`. Set a hotkey
  for it in Settings → Hotkeys → `Face guide` Show / Hide.
- **Studio Mode** (recommended): turn it on, keep a `Framing` scene with the camera plus
  the guide on the left (Preview), and record the `Face pass` scene with the camera
  only. Both scenes share the same camera source, so framing carries over.

## Before each session

Glance at the guide with the guide visible, then hide it, then record. One rehearsal
take, thrown away, for levels and framing.
