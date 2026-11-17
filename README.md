# sam-video-tools

![sam-video-tools: script in, edit out](docs/images/readme-card.jpg)

Hand it a script and a shot list. It builds a branded placeholder edit in DaVinci
Resolve, with every camera angle on its own track, a scratch read from Flux TTS, and a
16:9 and a 9:16 timeline. Record the real takes with the names the cards tell you, run
`conform`, and the real footage lands in new timelines next to the placeholders, trimmed.

```
script.md ──plan──▶ shotlist.toml ──render──▶ placeholders/*.mov ──build──▶ Resolve: v1
                                                                            │
                         real takes named 01_B03_screen.mov ──conform──▶ Resolve: v2-conformed
```

The look and the naming rules are in [docs/RULES.md](docs/RULES.md).
New to it? Start with the user guide, [docs/user-guide.html](docs/user-guide.html): every
step, worked through on two practice videos.

## Start here

- **See every motion graphic:** the hosted gallery at
  [dg-devrel-motion-templates.fly.dev](https://dg-devrel-motion-templates.fly.dev/) plays a preview
  of every template and style. Nothing to install.
- **Make one for your video:** the [cue block builder](#the-cue-block-builder) runs on your machine.
  Pick a template, change it while it plays, and copy the block into your script.
- **Set up with Claude Code:** link the [skill](#the-skill) and say "set up svt". It walks you
  through every install, one fix at a time.
- **Build a whole video:** a script in, a DaVinci Resolve edit out. See [Use](#use) and the
  [user guide](docs/user-guide.html).
- **Picture guides:** [setup](https://claude.ai/artifact/QdwGnJx9876R3RW429Noh8),
  [using svt on a typical day](https://claude.ai/artifact/Xgfu919gMQTZQvyQE5adgw) and
  [how the skill works](https://claude.ai/artifact/G5FhCAmJMFxGTZEAMjoyi1). If a link does not
  open, ask whoever invited you to the repo to share it.

## The cue block builder

![The cue block builder: a live preview and the block to copy on the left, the settings on the right](docs/images/cue-block-builder.jpg)

Every motion template (intros, outros, lower thirds, pop-overs, transitions, extras) playing live
in your browser. You pick a template and a style, change the words, colors, props, position and
timing with dropdowns and sliders, and copy the cue block that asks for exactly that graphic in a
script.

### Set it up (once per machine, about 5 minutes)

You need:

- **Access to this repo and the brand kit** (`samgutentag-deepgram/devrel-brand-kit`). Both are
  private; ask Sam for an invite to each.
- **Python 3.11 or newer** and **Pillow** (`python3 -m pip install pillow`).
- **Node.js** (`brew install node`) for the motion packages.
- **The GitHub CLI**, signed in with an account that can read this repo (`brew install gh`, then
  `gh auth login`). It downloads the brand kit's media.

Then:

```sh
gh repo clone samgutentag-deepgram/sam-video-tools -- --recurse-submodules
cd sam-video-tools
python3 -m svt setup   # brand kit, motion packages (npm) and the brand pack (about 800 MB, one time)
python3 -m svt cues    # opens the builder in Chrome at http://localhost:8770
```

`setup` checks each piece and only does what is missing, so it is safe to run again. Colors,
fonts and logos come from the shared brand kit, checked out in `brand-kit/` (a git submodule;
`setup` checks it out if the clone skipped it). The brand pack is design's official Voice Textures
and props, the intro bumper and the music. They are too big for git, so they live as a download on
the kit's [media-v1 release](https://github.com/samgutentag-deepgram/devrel-brand-kit/releases/tag/media-v1),
and `setup` links them into `brand/`.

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
| `assemble SHOTLIST` (or `conform`) | Real takes in: new 16:9 and 9:16 timelines with the graphics |
| `shorts SHOTLIST` | The 9:16 shorts from `shorts.toml`: pieces, captions, headline |
| `collage SHOTLIST` | Word-board B-roll for sections with no footage |
| `status SHOTLIST` | Which sections have real takes yet |
| `transcript SHOTLIST` | The cut as text, to read for flow |
| `master RENDER.mp4` | The upload master: the whole mix at -14 LUFS |
| `site` | Saves deepgram.com's headline font and paper shapes into `brand/site` |

**Template tools** (in `motion/templates/tools/`, for people changing the templates)

| Script | What it does |
|---|---|
| `render.py TEMPLATE` | Renders one template to an alpha MOV, an MP4 preview and stills |
| `render_all.py` | Renders every style in `previews.json` (also the builder's Style menu), then the gallery |
| `serve.py` | The gallery and builder on your network, for a phone or tablet |
| `gallery.py --public` | The hosted gallery page; `deploy/deploy.sh` ships it to Fly |
| `cue_reference.py` | Regenerates the field reference in `docs/cue-blocks.md` |

## Needs (for whole videos)

- DaVinci Resolve Studio 21.1+, running, with **Preferences > System > General >
  External scripting using: Local**
- `ffmpeg` and `ffprobe` (Homebrew), Python 3.11+, Pillow
- `DEEPGRAM_API_KEY` in the environment, in `.env` here, or in a file passed with `--env`

## Use

```sh
# 0. start the project folder: its own git repo, media ignored, project.toml
python3 -m svt new tts03 --repo ~/LABS/tts-lab      # demo-led
python3 -m svt new why-latency --think              # think piece, writes brain-dump.md

# 1. draft a shot list from a script, then edit it: primary angles, lengths, bumpers
python3 -m svt plan ~/LABS/tts-video-series/videos/01-what-is-flux-tts/script.md \
  -o examples/01-what-is-flux-tts.shotlist.toml \
  --out ~/LABS/tts-video-series/takes/01-concept/placeholders \
  --opener ~/LABS/tts-video-series/takes/bumpers/opener-01.mp4 \
  --closer ~/LABS/tts-video-series/takes/bumpers/closer.mp4

# 2. cards + scratch read -> one .mov per beat per angle (about a minute for 3 min of video)
python3 -m svt render examples/01-what-is-flux-tts.shotlist.toml --env ~/LABS/tts-video-series/.env

# 3. Resolve project "svt 01 what-is-flux-tts" with bins and the 16x9 timeline
python3 -m svt build examples/01-what-is-flux-tts.shotlist.toml

# 4. after the shoot: transcribe a folder of clips, draft which clip covers which section
python3 -m svt ingest  examples/01-what-is-flux-tts.shotlist.toml --clips ~/Movies/takes/01
#    review <project>/ingest/takes.toml (angles, keepers, jump cuts, 9:16 focus), then
python3 -m svt assemble examples/01-what-is-flux-tts.shotlist.toml
#    or, for files already named 01_B03_screen.mov and so on
python3 -m svt assemble examples/01-what-is-flux-tts.shotlist.toml --takes ~/Movies/takes/01
python3 -m svt status   examples/01-what-is-flux-tts.shotlist.toml

# 5. vertical shorts, about 30 s each, from <project>/shorts.toml
python3 -m svt shorts   examples/01-what-is-flux-tts.shotlist.toml
```

No script in the tts-video-series format? Write the shot list by hand from
`examples/01-what-is-flux-tts.shotlist.toml`, leave out the `[[beat.part]]` blocks, set
`est` per beat, and render with `--no-tts`.

## Script format `plan` reads

`## [P] Title · 0:00-0:12` for a piece read verbatim (its **Prompter** blockquote), and
`## [B] Title · 0:12-0:37` for a beat (its **Spoken** blockquote). A `**Cue:**` line
picks the primary angle: "to camera" is `face`, "terminal" is `terminal`, "code" or a
file name is `editor`, "browser" is `browser`, "screen" is `screen`. Role headings
(`## CAMERA ·`, `## SCREEN ·`) work too. Inside
the blockquote, `[PLAY · ...]` leaves room for a demo and `[CUE · ...]` drops a marker.

## The skill

`skill/svt/` is the Claude Code skill. Link it once:

```sh
mkdir -p ~/.claude/skills
ln -s "$(pwd)/skill/svt" ~/.claude/skills/svt
```

Then tell Claude Code "set up svt". It runs `svt doctor`, fixes each miss in order (or tells
you exactly what to do when it needs your accounts or your hands), and writes your settings
with `svt init`. After that, "make a video from this script" runs the whole flow:
`skill/svt/making-a-video.md` covers the script, the shot list, the prompter, the takes, the
assemble, the shorts and the final render.

Your settings live in `~/.config/svt/config.toml` (your name and title for the graphics, your
folders). Working files for each video go in the projects folder you picked, not in this repo.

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
