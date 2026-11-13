# sam-video-tools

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

## Needs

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

## The cue block builder

Every motion template, playing live in the browser: pick a style, change it with dropdowns and
sliders, drag it into place, and copy the cue block to paste into a script
([docs/cue-blocks.md](docs/cue-blocks.md) has the format).

```sh
python3 -m svt setup   # once per machine: the motion packages (npm) and the brand pack
python3 -m svt cues    # opens the builder in Chrome at http://localhost:8770
```

The brand pack is design's official textures and props (about 510 MB). They are too big for git,
so `setup` downloads them from this repo's `brand-pack` release with the GitHub CLI (`gh`), which
needs read access to the repo. No `gh`? Download `svt-brand-pack.zip` from the release page and
run `python3 -m svt setup --file svt-brand-pack.zip`. `python3 -m svt brand status` says what is
missing. Maintainers update the pack with `python3 -m svt brand publish`.

## Script format `plan` reads

`## [P] Title · 0:00-0:12` for a piece read verbatim (its **Prompter** blockquote), and
`## [B] Title · 0:12-0:37` for a beat (its **Spoken** blockquote). A `**Cue:**` line
picks the primary angle: "to camera" is `face`, "terminal" is `terminal`, "code" or a
file name is `editor`, "browser" is `browser`, "screen" is `screen`. Role headings
(`## CAMERA ·`, `## SCREEN ·`) work too. Inside
the blockquote, `[PLAY · ...]` leaves room for a demo and `[CUE · ...]` drops a marker.

## The skill

`skill/video-builder/SKILL.md`, linked at `~/.claude/skills/video-builder`, walks Claude
through the whole thing: ask for the script and clips folder, plan, ingest, pick the
keepers and cut the flubs in `takes.toml`, set the 9:16 crop per take, assemble, then
build the shorts, and check stills from every timeline before reporting.

Working files for each video go in `~/VideoContent/projects/<id>/`, not in this repo.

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
| `svt/cli.py` | the commands |
| `skill/video-builder/` | the Claude skill that drives all of it |
| `brand/` | `brand.toml` (the rules as data), fonts (OFL), logos from the 2026 kit |
| `examples/` | a shot list per video built so far |
| `tests/` | `python3 -m unittest discover tests` |
