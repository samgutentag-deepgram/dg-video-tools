# sam-video-tools

![sam-video-tools: script in, edit out](docs/images/readme-card.jpg)

`svt` turns whatever you start with (a script, a code repo, an idea, a ramble, or recordings you
already have) into a DaVinci Resolve edit with Deepgram's motion graphics, then into finished
16:9 and 9:16 videos. You talk to Claude in plain words, like "make a video from this script" or
"here are my recordings", and Claude runs `svt` for you.

This page is what you need to start. The full reference is the
[user guide](docs/user-guide.html); the look and the cut rules are in [docs/RULES.md](docs/RULES.md).

## Start here: paste this into Claude Code

Open Claude Code in any folder and paste this whole block. Claude installs svt, walks you through
setup one step at a time, then shows you how to make your first video. Plan on about 30 minutes,
and ask Sam for invites to both private repos first.

```text
Set me up with svt (sam-video-tools), Deepgram's script-to-video tool, then teach me to use it.

1. Check that I have Homebrew, the GitHub CLI (gh) and DaVinci Resolve Studio 21.1 or newer.
   Install whatever is missing (ask before installing). For Resolve, give me the download link.
2. If gh isn't signed in, tell me to type `! gh auth login` here myself. Wait until I have.
3. Clone the repo with its brand kit:
   gh repo clone samgutentag-deepgram/sam-video-tools ~/VideoContent/sam-video-tools -- --recurse-submodules
   If that fails with "not found", stop and tell me to ask Sam for invites to
   samgutentag-deepgram/sam-video-tools and samgutentag-deepgram/devrel-brand-kit.
4. Install the svt skill:
   mkdir -p ~/.claude/skills && ln -s ~/VideoContent/sam-video-tools/skill/svt ~/.claude/skills/svt
5. Read ~/VideoContent/sam-video-tools/skill/svt/SKILL.md and do "set up svt": run svt doctor,
   fix the first miss, and repeat until it says "ready." Do one fix at a time and tell me
   what each one is for. When it's my turn (my name and title, signing in, Resolve's
   scripting setting), tell me exactly what to click or type. Never ask me to paste my
   Deepgram API key into this chat. Tell me which file to put it in instead.
6. When doctor says ready, read the top of ~/VideoContent/sam-video-tools/README.md (down to
   "# Reference") and walk me through it in plain words: the three folders, the five ways in,
   and the main path. Then ask what I want to make first (a script, a code repo, an idea, a
   ramble, or recordings I already have) and start it with me.

Keep each reply short: one step at a time, and wait for me before moving on.
```

Prefer to do it by hand? The steps are below.

## Get set up (once, about 30 minutes)

You need a Mac with Claude Code, DaVinci Resolve Studio 21.1+, a Deepgram API key, and a GitHub
account invited to both private repos: this one and
[`devrel-brand-kit`](https://github.com/samgutentag-deepgram/devrel-brand-kit). Ask Sam for the invites.

```sh
brew install gh && gh auth login        # sign in with the invited account first
gh repo clone samgutentag-deepgram/sam-video-tools ~/VideoContent/sam-video-tools -- --recurse-submodules
mkdir -p ~/.claude/skills && ln -s ~/VideoContent/sam-video-tools/skill/svt ~/.claude/skills/svt
```

Then open Claude Code anywhere and say **"set up svt"**. Claude runs `svt doctor`, fixes the first
miss, and checks again until it says `ready.` Four things only you can do: answer a few questions
about yourself (name, title, handle), sign in to GitHub, put your Deepgram key in `.env` (never in
the chat), and set Resolve's **Preferences > System > General > External scripting using** to
**Local**. The [setup picture guide](https://claude.ai/artifact/QdwGnJx9876R3RW429Noh8) walks it
step by step.

## Three folders in every project

Each video is a folder, `<projects>/<yyyy-mm>-<name>/`, with its own git repo. The folder name is
the project's ID.

| Folder | What's in it |
|---|---|
| `source/` | **Yours.** Script, shot list, takes list, recordings. Keep it, back it up. |
| `build/` | Everything svt can make again. Safe to clean up for space. |
| `export/` | The finished videos, ready to upload. |

## Five ways in, one path out

```mermaid
flowchart TD
  S[a script]:::you --> N
  C[a code repo]:::you --> N
  I[an idea]:::you --> N
  R[a ramble on camera]:::you --> T[transcribe: script + shots to record]
  T --> N
  F[recordings you already have]:::you --> N
  N[new project] --> P[plan the shots]
  P --> RE[placeholders + scratch voice]
  RE --> B[pretend cut in Resolve]
  B --> SH[shoot sheet + prompter]
  SH --> FILM[you film it]:::you
  FILM --> IN[transcribe the takes]
  RE -. already filmed .-> IN
  IN --> PICK[Claude picks the keepers, you say yes]:::you
  PICK --> TI[trim the pauses]
  TI --> AS[the real cut in Resolve]
  AS --> SO[shorts, after you OK the list]
  SO --> OUT[render and master]
  OUT --> PUB[upload, then mark published]:::you
  classDef you fill:#fdebd3,stroke:#d36e00,stroke-width:3px
```

Orange steps need you. The rest Claude runs with `svt`, and it waits for your yes before the real
cut and before the shorts.

| Step | Command | What it makes | Resolve open? |
|---|---|---|---|
| New project | `svt new <name>` (`--repo PATH`, `--think`) | `project.toml`, `source/ build/ export/` | |
| Plan the shots | `svt plan` | `source/02-shotlist.toml` | |
| Placeholders | `svt render` | `build/placeholders/`: cards and a scratch voice | |
| Pretend cut | `svt build` | timeline `16x9 v1`, `build/music/` | yes |
| Shoot sheet, prompter | `svt sheet`, `svt prompter --copy` | `build/shoot-sheet.html`, `build/prompter.md` | |
| You film it | | `source/takes/` | |
| Transcribe the takes | `svt ingest` | `build/ingest/`, draft `source/04-takes.toml` | |
| Trim the pauses | `svt tighten`, once | pauses down to 0.7 s | |
| The real cut | `svt assemble` | timeline `16x9 v2`, `build/graphics/` | yes |
| Shorts | `svt shorts` | one `short <id>` timeline each, `build/shorts/` | yes |
| Render and master | `svt render-out` | `export/<slug>-16x9.mp4`, `*-master.mp4` at -14 LUFS | yes |
| Publish | `svt publish <name> <url>` | marked published, `.drp` saved | |

Already filmed? Follow the dotted line: new, plan, placeholders, then straight to transcribing your
recordings. Every project also shows up on `index.html` in your projects folder, one tile per
video, from Idea to Exported.

## Common detours

| When | Do |
|---|---|
| A section is missing, or you reshoot | film it again → `svt ingest` → merge `04-takes.draft.toml` → `svt tighten` → `svt assemble --version v3` |
| You changed the script after building | edit `01-script.md` → `svt plan --force` → `svt render` → `svt build --replace` |
| Redo one short | edit `03-shorts.toml` → `svt shorts --only <id> --replace` → `svt render-out --timeline short` |
| No Resolve yet | `plan`, `render`, `sheet` and `prompter` all work without it; film when ready |
| A vertical version with its own script | `svt new <name>-vertical` with `parent = "<first project>"`: same path, same takes |

## Once in a while

- `svt clean <name>` frees space by deleting what svt can make again. Skip `--all` unless the
  video is done: it deletes the transcripts and placeholders too.
- `svt archive <name>` copies a finished project to the archive drive, checks every file, then
  asks before deleting it from your Mac.
- Moving projects to an SSD: copy the folder, point `svt init --projects` at it, run `svt index`.
  Relink media in Resolve by hand.
- `svt migrate` moves projects made before this folder layout. It changes nothing until `--apply`.

## Graphics: the cue block builder

Every motion graphic (intros, outros, lower thirds, pop-overs, transitions, extras) has a preview
in the [hosted gallery](https://dg-devrel-motion-templates.fly.dev/). To make one for your video,
run `python3 -m svt cues`: pick a template, change it while it plays, and paste the cue block it
gives you into your script, right after the line it goes with. The full format is
[docs/cue-blocks.md](docs/cue-blocks.md).

---

# Reference

The rest of this page is detail for when you need it.

## The cue block builder, in detail

![The cue block builder: a live preview and the block to copy on the left, the settings on the right](docs/images/cue-block-builder.jpg)

### Use it

1. **Pick a tab and a template.** Each tab (Intro bumpers, Outro bumpers, Lower thirds,
   Pop-overs, Transitions, Extras) opens with the builder at the top. The **Style** menu starts
   you from any look in the gallery, like the outro's end screen or the amber lower third.
   "slots" shows each text field's name where its words go.
2. **Change it on the right.** Settings are grouped: Text, Position and size, Look, Timing,
   More. A changed field turns pink; ↺ puts it back. Hover a field name, or tick **Show
   descriptions**, to see what it does and its default.
3. **Watch it on the left.** The preview is the template itself, running with your settings.
   Pause and scrub with the bar under it. **16:9** and **9:16** switch shapes where a template
   has both.
4. **Drag to place it.** Drag the graphic in the preview to move it. That sets `x` and `y` in
   16:9 and `center_y` in 9:16. If dragging does nothing, the template is centering it: type a
   number into `x` first.
5. **Line breaks:** press Enter in any text field. The break shows on screen, and the rest still
   wraps.
6. **Copy the block** and paste it into your `script.md` on its own lines, right after the line
   it goes with:

````markdown
> part two is advice. when the docs say it better than I can, I put the page up.
```cue popover
type: tip-warning
side: my right
kind: tip
message: Name your takes before you shoot them.
```
````

The block plays when that line ends in the take. `side` puts a pop-over beside you (`my right`
is screen left, since the camera isn't mirrored), and `at: +0.5` starts it half a second after the line ends.
Fields you leave alone use the template default and stay out of the block; tick **Every field**
to write them all. The full format, with every template and field, is
[docs/cue-blocks.md](docs/cue-blocks.md).

### If something is off

| You see | Do this |
|---|---|
| "The live preview needs the brand pack" in the builder | `python3 -m svt setup`, then refresh the page |
| `svt cues` says the port is in use | `python3 -m svt cues --port 8780` |
| No `gh`, or `gh` can't see the repo | Download `devrel-brand-media.zip` from the kit's release page, then `python3 -m svt setup --file ~/Downloads/devrel-brand-media.zip` |
| `setup` can't check out the brand kit | Your GitHub account needs read access to `samgutentag-deepgram/devrel-brand-kit`; ask Sam |
| Design sent new textures or props | Sam ships them as a new kit release; pull, then `python3 -m svt setup --refresh` |
| Not sure what is missing | `python3 -m svt brand status` |

## Tools

Everything runs as `python3 -m svt <command>`; `--help` on any command shows its options.

**Set up and motion graphics**

| Command | What it does |
|---|---|
| `setup` | First run on a machine: motion packages and the brand pack |
| `cues` | The cue block builder, live in the browser |
| `brand status`, `brand fetch`, `brand publish` | What brand files are here, download them, or (maintainers) upload a new pack |
| `init` | Your settings: name and title for the graphics, and where your folders are |
| `doctor` | Is this machine ready: every tool, setting and file, with the fix for each miss |
| `python3 -m svt.convert_cues SCRIPT.md` | Rewrites a script's one-line `[CUE · ...]` lines as cue blocks |

**Before the shoot**

| Command | What it does |
|---|---|
| `new ID` | Starts a project folder with `project.toml` and its own git repo |
| `plan SCRIPT.md` | Drafts a shot list from a script |
| `render SHOTLIST` | Placeholder cards and a scratch read (Flux TTS), one clip per section per angle |
| `build SHOTLIST` | The Resolve project, bins, and 16:9 and 9:16 placeholder timelines |
| `sheet SHOTLIST` | A print-ready shoot sheet, pass by pass |
| `prompter SCRIPT.md` (or a project folder) | The Elgato Prompter paste: one chapter per spoken stretch, with the time and what is on screen. `--plain` for words only, `--copy` for the clipboard, `--check` for a chapter report |
| `transcribe FILE` | One recording, like an unscripted ramble, to `source/00-transcript.md`: one sentence per line with its time. `--keyterm` for names it might mishear |
| `guide` | The face cam safe-area overlay for OBS |

**After the shoot**

| Command | What it does |
|---|---|
| `ingest SHOTLIST --clips DIR` | Transcribes the recordings, a contact sheet, and a draft `takes.toml` |
| `tighten SHOTLIST` | Shortens long pauses inside each section |
| `voices SHOTLIST` | Waveform data and transcripts for the `[PLAY]` clips |
| `assemble SHOTLIST` | Real takes in: new 16:9 and 9:16 timelines with the graphics |
| `shorts SHOTLIST` | The 9:16 shorts from `shorts.toml`: pieces, captions, headline |
| `collage SHOTLIST` | Word-board B-roll for sections with no footage |
| `status SHOTLIST` | Which sections have real takes yet |
| `transcript SHOTLIST` | The cut as text, to read for flow |
| `master RENDER.mp4` | The upload master: the whole mix at -14 LUFS |
| `site` | Saves deepgram.com's headline font and paper shapes into `brand/site` |

**Finish and keep track**

| Command | What it does |
|---|---|
| `render-out SHOTLIST` | Renders from Resolve to `export/`, then the upload master |
| `publish ID [URL]` | Marks it published, adds the URL, saves the `.drp` |
| `index` | Rebuilds `index.html` in your projects folder |
| `clean ID` | Deletes renders svt can make again; asks first |
| `archive ID` | Copies to the archive drive, checks every file, asks before deleting |
| `migrate` | Moves older projects into the folder layout (dry run until `--apply`) |

**Template tools** (in `motion/templates/tools/`, for people changing the templates)

| Script | What it does |
|---|---|
| `render.py TEMPLATE` | Renders one template to an alpha MOV, an MP4 preview and stills |
| `render_all.py` | Renders every style in `previews.json` (also the builder's Style menu), then the gallery |
| `serve.py` | The gallery and builder on your network, for a phone or tablet |
| `gallery.py --public` | The hosted gallery page; `deploy/deploy.sh` ships it to Fly |
| `cue_reference.py` | Regenerates the field reference in `docs/cue-blocks.md` |

## Script format `plan` reads

`## [P] Title · 0:00-0:12` for a piece read verbatim (its **Prompter** blockquote), and
`## [B] Title · 0:12-0:37` for a beat (its **Spoken** blockquote). A `**Cue:**` line
picks the primary angle: "to camera" is `face`, "terminal" is `terminal`, "code" or a
file name is `editor`, "browser" is `browser`, "screen" is `screen`. Role headings
(`## CAMERA ·`, `## SCREEN ·`) work too. In a role section the words go on a `**Spoken:**` line (or the plain lines under it) or in
`>` lines; other bold labels (`**Shows:**`, `**Hold:**`) are direction, and `plan` stops on a
section with no spoken words. Inside
the blockquote, `[PLAY · ...]` leaves room for a demo and `[CUE · ...]` drops a marker.

## Driving it from Claude Code

The official Blackmagic MCP server (File > Setup AI Assistants in Resolve) exposes
`run_script` against the live project. The build itself stays in this repo so it can be
rerun and diffed; use the MCP to inspect a timeline, fix one clip, or try an API call
before it goes into `svt/resolve_build.py`.

## Layout

| Path | What |
|---|---|
| `svt/new.py` | `svt new`: project folder, git repo, `.gitignore`, `project.toml` |
| `svt/script.py` | script.md to beats |
| `svt/shotlist.py` | shot list draft, load, and the file-name contract |
| `svt/tts.py` | Flux TTS batch requests, cached, joined per beat |
| `svt/cards.py` | placeholder card drawing |
| `svt/render.py` | cards and audio to .mov, writes `manifest.json` |
| `svt/resolve_build.py` | Resolve project, bins, timelines, markers |
| `svt/ingest.py` | clip inventory, Deepgram transcripts, contact sheet, script matching, takes draft |
| `svt/assemble.py` | placeholders plus real takes: picture, audio and length rules per section |
| `svt/shorts.py` | shorts: pieces by spoken phrase, captions and headline overlay, `.srt` |
| `svt/music.py` | music bed: library, loudness under the voice, license record |
| `svt/layout.py` | calibrated placement of a source rectangle into a vertical frame |
| `svt/sheet.py` | print-ready shoot sheet, pass by pass |
| `svt/prompter.py` | the Elgato Prompter paste from a script |
| `svt/transcribe.py` | one recording, like a ramble, to a timed transcript |
| `svt/settings.py` | per-person settings from `~/.config/svt/config.toml` |
| `svt/doctor.py` | `svt init` and `svt doctor` |
| `svt/cueblock.py` | fenced cue blocks: parse, check against the template, write |
| `svt/convert_cues.py` | one-line cues to cue blocks |
| `svt/brand_pack.py` | the brand pack from the brand kit: status, fetch (links into `brand/`), publish |
| `motion/templates/` | the motion templates; `tools/configurator.py` is the cue block builder |
| `svt/cli.py` | the commands |
| `skill/svt/` | the Claude skill: setup, then the whole video flow |
| `brand/` | `brand.toml` (the rules as data), fonts (OFL), logos from the 2026 kit |
| `examples/` | a shot list per video built so far |
| `tests/` | `python3 -m unittest discover tests` |
