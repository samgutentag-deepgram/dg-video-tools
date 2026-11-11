---
name: video-builder
description: Turn a script and a folder of recordings into DaVinci Resolve timelines: the 16:9 video for YouTube and 30-second 9:16 shorts for Reels and Shorts, using Sam's svt tool. Also builds the placeholder template and the shoot sheet before anything is recorded. Use when Sam says "make the video from these clips", "build the template for this script", "what do I need to shoot", "shot list for this script", "assemble this", "cut this video", or hands over a script with a clips folder.
---

# Video builder

Drives `svt` in `~/VideoContent/sam-video-tools`. Every step is a command there; this
skill supplies the judgment between commands: which clip is which angle, which take is
the keeper, where the flubs are, and where the vertical crop should sit.

Rules for the look and the file names live in `~/VideoContent/sam-video-tools/docs/RULES.md`.
Read it once per session before reviewing takes. Do not restate it to Sam.

Run every command from `~/VideoContent/sam-video-tools` as `python3 -m svt ...`.

## 0. Ask for what is missing

You need a script and, after a shoot, a folder of clips. If Sam did not give a path for
either, ask with AskUserQuestion: one question for the script file, one for the clips
folder, with any likely candidates you can find as options (`ls` the folders Sam named,
recent folders in `~/Downloads`, `~/Movies`, `~/Desktop`). Also ask for the video id
(a short slug, like `jev` or `01`) if the script's folder name does not start with one.

Project working folder: `~/VideoContent/projects/<id>/`. The shot list, placeholders and
ingest output go there, never into the clips folder and never into a code repo.

New video, no folder yet: ask "from a repo or not?", then run
`python3 -m svt new <id> --repo <lab repo>` or `python3 -m svt new <id> --think`. Pick the
North Star and archetypes from what the repo's `advocacy/advocacy.md` or the brain dump is
about and pass them (`--north-star NS2 --long Builder --shorts "Curious dev"`); tell Sam
which you picked in one line; Sam can edit `project.toml` after. For a think piece, Sam
fills `brain-dump.md` next. A folder that exists without `project.toml` is adopted as is.

## 1. Preflight

`python3 -m svt doctor`. Every line must say ok. If Resolve is missing, tell Sam to open
it and set Preferences > System > General > External scripting using: Local, then wait.

## 2. Shot list

`python3 -m svt plan <script> --id <id> -o ~/VideoContent/projects/<id>/shotlist.toml --out ~/VideoContent/projects/<id>/placeholders --angles <names>`

- The parser reads two script shapes: tts-video-series (`## [P]`/`## [B]` with
  **Prompter**/**Spoken** blocks) and role headings (`## CAMERA · title`,
  `## SCREEN · title`, `## BROLL · title`). If the script is neither, convert a copy into
  role headings in the project folder and plan from that. Never edit Sam's script.
- Angles are words: `face`, `screen`, `wide` by default; also `terminal`, `editor`,
  `browser`, `broll`. Pass only the ones this video uses (`--angles face,terminal,browser`).
- Open the shot list and check each section's `primary` against the script's intent.
  Fix it by hand. Sam records **one pass per angle** (face cam reading everything, then
  one screen pass per app, then b-roll), mic on in every pass.

## 3. Placeholder template (before a shoot, or to fill gaps after one)

`python3 -m svt render <shotlist>` then `python3 -m svt build <shotlist>`.

If a placeholder changed after a build, `render` says so: rebuild with `build --fresh`.
Never overwrite a media file Resolve already has open; it shows Media Offline and can
hang Resolve.

## 4. Shoot sheet (before a shoot)

1. Write `~/VideoContent/projects/<id>/sheet-notes.md`: only what applies to this video.
   Pull it from the script's own notes and any shot list next to it (setup, what must be
   in frame per screen section, retake words, room or demo conditions), plus the moments
   the shorts will want, each with a 1 s hold. Markdown: `###` headings, lists, bold,
   `code`. Never restate RULES.md; the sheet includes its recording list itself.
2. `python3 -m svt sheet <shotlist>` writes `shoot-sheet.html` from Sam's print-ready
   template: how the shoot works, the notes, "Recording for vertical", then one checklist
   per pass (screen passes first, then the face cam), each row with the file name and a
   length.
3. Open it in Chrome once (`open -a "Google Chrome" <file>`); after that, say "refresh
   the tab".

## 5. Ingest (after a shoot)

`python3 -m svt ingest <shotlist> --clips <folder>`

Writes `~/VideoContent/projects/<id>/ingest/`: `clips.json`, `clips.md` (transcripts and
script matches), `sheet.png` (three frames per clip) and a drafted `takes.toml`.

If no clip matches the script, the takes may have been read against an older version
of it. Check the script's git history around the recording dates (the clip file names
carry them) and plan from the version that matches. Say so to Sam.

## 6. Review the takes (the part only you can do)

Read `clips.md`, look at `sheet.png`, and edit `takes.toml`:

1. **Angle per clip** in `[clips]`. A face on screen is `face`. An app on screen is
   `screen`, or `terminal`/`editor`/`browser` if the shot list splits them. Ingest guesses
   `face` only for clips that read camera sections.
2. **Keeper per section.** Prefer the last complete read. Remove flubs and retakes by
   splitting a take into several `[[take]]` blocks for the same section and angle; they
   play in order as jump cuts. Use the word times in `clips.json` for in and out points,
   with about 0.3s of air before and 0.4s after.
3. **Screen sections** take two kinds of entries: the narration (angle `face`, from the
   face cam pass) and the picture (the screen angle, from the screen pass). Pick the stretch of the
   screen pass that shows what the script says must be in frame.
4. **Framing** per take or per clip, for shorts: `focus_x` and `focus_y` (0 to 1) put
   the subject in the middle of the crop, `zoom` tightens it, and `content = [x0, y0, x1,
   y1]` (fractions) marks the picture when a recording is inset on a desktop, so no crop
   ever shows wallpaper. Read them off the frames: the face for `face`, the part of the
   app the script is about for a screen angle.
5. Leave a `note` on every take saying why it was picked.
6. A take can name its bounds by what was said instead of seconds: `from = "first words"`,
   `to = "last words."`, and `after = <seconds>` to skip earlier attempts. Use phrases;
   they survive re-transcription and read like the edit decision they are.
7. Ingest detects recordings inset on a desktop and writes `content` for them. Composite
   recordings (camera inset on the screen) use the `composite` angle, with `face_box`
   marking the camera inset.
8. **Read the cut back before building it:** `python3 -m svt transcript <shotlist>` prints
   what the edit says, section by section, with ` / ` at each jump cut. Fix anything that
   repeats, restarts, ends mid-thought, or states a number the script's claims don't
   back. Put transcription mistakes (product names, "Flux" for "flush") in the shot
   list's `caption_fixes`; captions and the transcript both apply them.

Then show Sam a short table: section, picture, audio, length, and anything missing. Do
not assemble until Sam has seen it, unless Sam said to go straight through.

## 7. Assemble

`python3 -m svt assemble <shotlist>` (reads `ingest/takes.toml`; add `--takes <dir>` for
files already named by stem). It builds `<id> <slug> 16x9 v2` beside the placeholder
`v1` timeline. The vertical deliverables are shorts (7b). Use `--version v3` for a new pass, `--replace` to redo one.

Every cut opens on Sam on camera, never on an AI voice (RULES 1d): the opener bumper
plays after the first section. Clear any `WARNING (RULES 1d)` or red `OPENS WITHOUT
YOUR FACE` marker before reporting a cut as ready.

Sections without a real take keep their placeholder card and scratch read, and get a
red **MISSING** marker naming the angle, or `face-voice` when narration is missing.
`--real-only --version v3` makes a second cut of only the sections with a real voice;
`--sections C02,C03` keeps a chosen subset. Offer both when the template has gaps.

## 7b. Shorts

The vertical deliverables are shorts, 20 to 45 seconds (aim for about 30), cut from the
sections that have real narration. Rules are in RULES.md section 1b.

0. Read RULES.md sections 1b, 1c and 1d first: hook, reframing, safe rectangle, captions,
   headline and layouts. Pick the layout per piece only when the automatic one is wrong.
1. Read the transcripts of the assembled sections (`clips.md`, `clips.json`) and the
   script. Propose 2 or 3 shorts in `~/VideoContent/projects/<id>/shorts.toml` (format
   at the top of `svt/shorts.py`). Each one: a standalone idea, the strongest line first,
   an ending that leaves something open, a sentence-case headline, and a `why`.
2. `from` and `to` are phrases as actually spoken (from the transcript, not the script).
   Then `python3 -m svt transcript <shotlist> --shorts` and read every short as a viewer
   who never saw the video: does the first line make sense cold, does it end on
   something open rather than a misstatement, is it 20 to 45 s.
3. Show Sam the list (id, headline, length estimate, why) and wait for Sam's OK.
4. `python3 -m svt shorts <shotlist>` (`--only <id>` to rebuild one, `--replace` to redo).
   It prints each short's length and flags anything outside 20 to 45 s.

## 7c. Music

`assemble`, `build` and `shorts` put a bed on A2 from `~/VideoContent/music/music.toml`
(RULES.md section 11). Choose the tag from the content: `default` for most, `montage` for
quick-cut sequences, `fast` for fast-moving demos; set it per short in `shorts.toml`. If
a track has no `url` in the library, say so in the report: it is the license record.

## 8. Check your own work

Export a still from the middle of every section in every timeline (the 16x9 and each short) through the Resolve
MCP (`project.ExportCurrentFrameAsStill`) or a short svt-side script, and look at them.
Check: the 9:16 crop shows the subject, no frame is black or Media Offline, the
picture matches what the narration says, and in shorts the captions and headline sit in
their bands without covering the subject. Fix `takes.toml` and reassemble with
`--replace` until it holds.

## 9. Report

Lead with the timeline names to open. Then: what is real, what is placeholder, every
MISSING marker as a reshoot list grouped by pass, and any script-version mismatch.
