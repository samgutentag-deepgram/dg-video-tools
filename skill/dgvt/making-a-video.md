# Making a video with dgvt

Every step is an dgvt command. This file supplies the judgment between commands: which clip is
which angle, which take is the keeper, where the flubs are, where the vertical crop sits.

Before reviewing takes, read `<repo>/docs/RULES.md` once per session (the look, the cuts, the file
names). Do not restate it to the person. The full human guide is `<repo>/docs/user-guide.html`.

`python3 -m dgvt doctor` must say `ready.` first. If it does not, go back to Setup in `SKILL.md`.

## The project folder

`python3 -m dgvt new <id>` makes `<projects>/<yyyy-mm>-<id>/` with its own git repo:

```
project.toml          id, title, status, dates, presenter override
source/               what the person made or chose. Keep it.
  01-script.md   02-shotlist.toml   03-shorts.toml   04-takes.toml   sheet-notes.md
  takes/  screen/  broll/  voices/
build/                what dgvt can make again (`dgvt clean` deletes it)
  graphics/  ingest/  placeholders/  music/  shorts/  shoot-sheet.html  prompter.md
export/               finals
```

Commands that take a shot list find the rest of the project from it, so pass
`source/02-shotlist.toml` and let the defaults do the work.

## 0. Ask for what is missing

You need a script, and after a shoot a folder of recordings. If either path is missing, ask
with AskUserQuestion: one question per path, with likely candidates as options (`ls` folders
they named, recent folders in `~/Downloads`, `~/Movies`, `~/Desktop`).

Where the script comes from:

- **They have a script:** `dgvt new <id> --think` (a script with no code repo behind it), then copy the
  script to `source/01-script.md`. Without `--repo` or `--think`, `dgvt new` stops and asks. If the script already lives in
  a content repo, leave it there and point the project at it instead, in `project.toml`:
  `[files]` then `script = "<path to script.md>"`. Run `dgvt plan` on the project folder or on that script: both use the project's name and folders.
- **They have a code file or a repo to show:** `dgvt new <id> --repo <repo>`, then draft
  `source/01-script.md` around the code with them. Read the code first; the script shows what
  the code does, in their words, not yours.
- **They have an idea in a sentence:** `dgvt new <id> --think`, which starts `source/00-brain-dump.md`.
  Help them fill it, then draft the script from it.
- **They recorded an unscripted ramble to find the ideas:** see [Ramble for ideas](#ramble-for-ideas)
  below. It ends with a script and a pickup shoot list.

Script shape: sections are `## [P] Title · 0:00-0:12` (a prompter piece, read word for word,
its **Prompter:** blockquote) or `## [B] Title · 0:12-0:37` (a beat, spoken from the draft, its
**Spoken:** blockquote), each with a `**Cue:**` line that starts with an angle word (to camera,
terminal, editor, browser, screen). Role headings (`## CAMERA · title`, `## SCREEN · title`)
work too. In a role section the words go on a `**Spoken:**` line (or the plain lines under it) or in
`>` lines; other bold labels (`**Shows:**`, `**Hold:**`) are direction, and `plan` stops on a
section with no spoken words. Graphics go in as cue blocks: `python3 -m dgvt cues` builds each block to paste. Never
rewrite their script without asking; draft in a copy and show them.

### Ramble for ideas

Some videos start as a few minutes of talking to camera with no script, to find out what the
video is. Turn that into a script and a list of what to record next.

1. `dgvt new <id> --think`, then link the ramble into `source/takes/`. `ingest` later copies a
   linked recording into the project and leaves the original where it was.
2. `python3 -m dgvt transcribe <project>/source/takes/<ramble file>` writes
   `source/00-transcript.md`: one sentence per line with its `**m:ss**` time, as heard, nothing
   corrected. Add `--keyterm "Name"` for product or people names it might mishear. The result is
   cached, so ingest does not pay for the same file again.
3. Draft `source/00-brain-dump.md` (the one point, who it is for, what was said) and then
   `source/01-script.md` from the transcript, in their words. Show both before going on.
4. **Coverage pass.** Read the transcript against the script. Shots for one section (most of
   the B-roll and screen passes) go into the script, in that section's ` ```cue section ` block,
   one line per shot: `broll: must PodTrak close-up, levels moving` or `screen: nice the
   builder playing a pop-over` (format in `<repo>/docs/cue-blocks.md`, "Shots to record").
   `dgvt plan` carries them to the shoot sheet's "What to record" column. Everything else goes
   in `source/sheet-notes.md`, which `dgvt sheet` prints at the top as the pickup list: the
   prompts, topics, facts and re-takes below, plus notes for a whole pass ("hold 5 s, slow
   push", "2560x1440, big fonts"). Mark every item **must** (the cut needs it) or **nice**
   (better with it), and name the script section it lands in:
   1. **Talk more about this:** an idea said once with no example, a question asked and never
      answered, a thought that trails off. Each one is a prompt to answer on camera.
   2. **Key topics, in order:** the spine for the next ramble or the scripted take.
   3. **Facts to capture:** names, numbers and claims to say cleanly on camera, especially ones
      the transcript misheard, or to check before publishing.
   4. **Clean re-takes:** the weak lines, rewritten as the sentence to say.
   5. **B-roll pass:** hardware on the desk, as product shots (as `broll:` lines in the script).
   6. **Screen pass:** code or commands as a terminal or editor, an AI agent's work as that
      agent's window, the tool itself as a screen capture (as `screen:`, `terminal:` or
      `editor:` lines in the script).
   7. **Moments the shorts will want.**

   What becomes which shot: hardware is B-roll of the object, code is a terminal or editor, an
   agent is its window, and an abstract idea is a graphic or `dgvt collage`.
5. Then carry on from [Shot list](#1-shot-list). The ramble's own takes can still go into the cut.

A worked example: `2026-11-talk-first-obs/source/sheet-notes.md` in the projects folder, if it
exists on this machine.

## 1. Shot list

`python3 -m dgvt plan source/01-script.md --angles <names>` writes `source/02-shotlist.toml`.
Once that file exists, `plan` keeps it, because it holds your edits. After a script change,
pass `--force` to write it again (your hand edits go), or carry the change over by hand.

- The video id defaults to the project folder name, for example `2026-11-kit-sampler`. It
  starts every file name and timeline. Pass `--id <id>` only to use a shorter one.
- Angles are words: `face`, `screen`, `wide` by default; also `terminal`, `editor`, `browser`,
  `broll`. Pass only the ones this video uses.
- Check each section's `primary` against the script's intent and fix it by hand. The person
  records **one pass per angle** (face cam reading everything, then one screen pass per app,
  then B-roll), mic on in every pass.

## 2. Placeholder cut (before a shoot, or to fill gaps after one)

`python3 -m dgvt render <shotlist>` then `python3 -m dgvt build <shotlist>`. Resolve must be open.
To check the motion graphics first, without Resolve, `python3 -m dgvt graphics <shotlist>` renders
every cue's overlay into `build/graphics/` (`--sections B05` for one section).

`render` never rewrites a placeholder file. Unchanged ones are reused, and a changed one goes
to a new name (`<stem>.r2.mov`, `.r3.mov`, ...) that the manifest points at, so a Resolve
project that has the old file open never sees it change (that shows Media Offline and can hang
Resolve). To use the changed ones, build a new timeline: `build --version v2`, or `--replace`.

## 3. Shoot sheet and prompter (before a shoot)

1. Write `source/sheet-notes.md`: only what applies to this video (setup, what must be in frame
   per screen section, retake words, the moments the shorts will want, each with a 1 s hold).
   Markdown with `###` headings. Never restate RULES.md; the sheet includes its own recording list.
2. `python3 -m dgvt sheet <shotlist>` writes `build/shoot-sheet.html`, one checklist per pass.
   Open it in Chrome once.
3. `python3 -m dgvt prompter <project folder> --copy` writes `build/prompter.md` and puts it on the
   clipboard. They paste it into Camera Hub, Text Mode, autoscroll off. `--plain` gives words only.
   `--by section` gives one chapter per section, split only where a clip plays, with a stop that
   says how long to stay quiet. A project that always reads that way sets it in `project.toml`:
   `[prompter]` with `by = "section"` and `play_seconds = 20` (the longest clip).

## 4. Ingest (after a shoot)

`python3 -m dgvt ingest <shotlist> --clips <folder>` writes `build/ingest/` (`clips.json`,
`clips.md` with transcripts and script matches, `sheet.png` with three frames per clip) and a
drafted `source/04-takes.toml`.

If no clip matches the script, the takes were probably read against an older version of it.
Check the script's git history around the recording dates (the clip file names carry them) and
plan from the version that matches. Say so.

## 5. Review the takes (the part only you can do)

Read `clips.md`, look at `sheet.png`, and edit `source/04-takes.toml`:

1. **Angle per clip** in `[clips]`. A face on screen is `face`; an app on screen is `screen`, or
   `terminal`/`editor`/`browser` if the shot list splits them.
2. **Keeper per section.** Prefer the last complete read. Cut flubs by splitting a take into
   several `[[take]]` blocks for the same section and angle; they play in order as jump cuts.
   About 0.3 s of air before and 0.4 s after.
3. **Screen sections** take two entries: the narration (angle `face`, from the face cam pass)
   and the picture (the screen angle). Pick the stretch that shows what the script says must be
   in frame.
   A screen shot that should only play for a moment, with the face as the section's picture,
   is an `[[insert]]` instead: `beat`, `clip`, `in`, `out` and `at`, the spoken words it starts
   on (`lead` starts it that many seconds early). It plays on its angle's track from those words
   for its own length, then cuts back to the face; one insert stops where the next on its track
   starts. Give inserts video-only files (`ffmpeg -i in.mov -map 0:v -c copy out.mov`): Resolve
   21.2 crashes placing a video-only item from an OBS recording with many audio tracks.
4. **Framing for shorts:** `focus_x`, `focus_y` (0 to 1) center the subject, `zoom` tightens,
   `content = [x0, y0, x1, y1]` marks a recording inset on a desktop so no crop shows wallpaper.
5. Bounds by what was said: `from = "first words"`, `to = "last words."`, `after = <seconds>` to
   skip earlier attempts. Phrases survive re-transcription.
6. A `note` on every take saying why it was picked.
7. **Read the cut back:** `python3 -m dgvt transcript <shotlist>` prints what the edit says, with
   ` / ` at each jump cut. Fix repeats, restarts, half thoughts, and numbers the script's claims
   do not back. Transcription mistakes go in the shot list's `caption_fixes`.

Show them a short table (section, picture, audio, length, anything missing) and wait for a yes
before assembling, unless they said to go straight through.

### Browser takes without a screen recording

A web page (live docs, a local docs build on `localhost`, any site) can be recorded from a plan
instead of by hand: no misclicks, scrolls at an even speed, and the same video every run.

1. Write a capture plan (`.toml`). `examples/changelog-2026-11-20.capture.toml` is a full one;
   the format is at the top of `dgvt/capture.py`. Top level: `url`, and `hide = [...]` for
   anything that must not air (a site-wide banner, a cookie bar, a chat widget). Then `[[step]]`
   blocks, each with one action:
   - `hold = 2` seconds of the page as it is
   - `scroll_to = "<selector>"` (or `"text=Some heading"`, or a pixel offset) with `seconds`,
     `ease` (`in-out` by default) and `offset` (CSS px kept above it, clear of a sticky header)
   - `highlight = "<selector>"` fades in a brand-color box that stays; `unhighlight = true` fades
     it out. `cursor = true` on the highlight step moves a pointer onto it first and turns the box
     on as it lands (`cursor_seconds`, default 1.0)
   - `click`, `wait_for`, `goto`, `hide`: happen between two frames, so no load is ever on screen
2. `python3 -m dgvt capture <plan.toml> --project <project>` writes
   `source/screen/<plan name>.mov`: ProRes 422, 3840x2160 (a 1920x1080 page at scale 2), at the
   Resolve project's frame rate (or the takes', or `--fps 23.976`).
3. It prints a `[clips]` and `[[take]]` block for `source/04-takes.toml` with angle `browser`.
   Set `beat` to the section, and trim `in`/`out` if the section is shorter. The shot list
   must list `browser` in its angles (use `screen` instead if it does not split them).
4. Look at a frame before using it: `--frames <folder>` keeps every frame as a PNG.

It runs the Chrome already installed, headless, with a throwaway profile: your own windows and
sign-ins are never touched, and a page behind a sign-in is not reachable. Pages that animate with
scripts (not CSS) can still differ between runs; CSS animations and transitions are frozen at
their end state.

### Terminal demos: a VHS `.tape`

A terminal demo can be replayed the same way from a [VHS](https://github.com/charmbracelet/vhs)
tape instead of recorded in OBS. `dgvt capture <demo.tape> --project <project>` runs `vhs` on it
and wraps the result to `source/screen/<tape name>.mov` with the same ProRes 422, 3840x2160,
23.976 fps as every other capture (`--fps` to change the rate), then prints a `[[take]]` block
with angle `terminal`.

- The tape needs an `Output <name>.mp4` line; dgvt wraps that file. A relative path is fine: VHS
  runs in a throwaway folder, so nothing lands in the project but the `.mov`.
- VHS runs under a clean environment (HOME, USER, PATH, LANG, TERM, plus `DEEPGRAM_API_KEY` when
  set). That keeps the Deepgram CLI out of agent mode, which it switches on when it sees
  `AI_AGENT` or `CLAUDECODE`. The key is passed through, never printed.
- With a `$` prompt, wait on it with `Wait /\$$/`: a bare `Wait` looks for `>`.
- An existing capture is never overwritten. `vhs` missing? `brew install vhs`.

## 6. Assemble

`python3 -m dgvt assemble <shotlist>` builds the `v2` timeline beside the placeholder `v1`.
`--version v3` for a new pass, `--replace` to redo one, `--real-only` for only the sections with
a real voice. Every cut opens on the person on camera, never on an AI voice (RULES 1d): clear any
`WARNING (RULES 1d)` or red marker before calling a cut ready. Sections without a real take keep
their placeholder and get a red **MISSING** marker.

### Notes on the cut

Review the cut in Resolve. Wherever something is off, park the playhead, press **M**, and type
what's wrong in the marker ("lower third too early", "clipped word", "wrong card"). Then:

1. `python3 -m dgvt notes <shotlist>` lists every marker the editor added, with its timecode, the
   section it sits in and what is on each video track under it. dgvt's own markers are left out.
2. Fix each note where it lives (the script, the shot list, the takes file, a graphic), never by
   hand on the timeline, so the fix survives the next build.
3. **Ask the editor before rebuilding.** `--replace` deletes the timeline and its hand edits;
   review markers are carried over to the new one, but trims and moved clips are not.
4. `python3 -m dgvt notes <shotlist> --done FRAME ...` removes a marker once its fix is in.

Once the cut is locked, duplicate the timeline before any hand polish.

## 7. Shorts

20 to 45 seconds each, about 30, from sections with real narration (RULES 1b, 1c, 1d).

1. Propose 2 or 3 in `source/03-shorts.toml` (format at the top of `dgvt/shorts.py`): the
   strongest line first, an ending that leaves something open, a sentence-case headline, a `why`.
   `from` and `to` are phrases as actually spoken, from the transcript.
2. `python3 -m dgvt transcript <shotlist> --shorts` and read each one as a viewer who never saw
   the video.
3. Show the list and wait for a yes, then `python3 -m dgvt shorts <shotlist>`.

Music: `assemble`, `build` and `shorts` put a bed on A2 from the music library (the brand pack's,
unless `dgvt init` set another). Tags: `default`, `montage` for quick cuts, `fast` for fast demos.

## 8. Check your own work

Export a still from the middle of every section in every timeline and look at it: the 9:16 crop
shows the subject, nothing is black or Media Offline, the picture matches the narration, captions
and headline sit in their bands. Fix the takes and reassemble with `--replace` until it holds.

## 9. Finish

`python3 -m dgvt render-out <shotlist>` renders the cut and the shorts to `export/` and masters
them to -14 LUFS. After upload, `python3 -m dgvt publish <id> <url>`.

Report: the timeline names to open first, what is real, what is still placeholder, every MISSING
marker as a reshoot list grouped by pass.
