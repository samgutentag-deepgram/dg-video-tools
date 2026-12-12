---
name: dgvt
description: Set up and drive dgvt, the tool that turns a video script into a DaVinci Resolve edit (placeholder cut, real takes, 9:16 shorts) with Deepgram's motion graphics. Walks a new teammate through installing everything, one fix at a time, then runs the video steps. Use when someone says "set up dgvt", "install dgvt", "dgvt doctor fails", "get me ready to make videos", "make a video from this script", "build the template for this script", "what do I need to shoot", "make the prompter paste", "turn this ramble into a video", "assemble this", "cut the shorts", or hands over a script or a folder of recordings.
---

# dgvt

dgvt lives in the repo this skill sits in. Find it once per session: the skill folder is
`<repo>/skill/dgvt`, so the repo is two folders up from this file (`readlink` the skill link if
needed). Run every command from the repo as `python3 -m dgvt ...`. Call that folder `<repo>`
below, and say the real path to the person, never `<repo>`.

Two jobs, in this order:

1. **Setup.** Any time `python3 -m dgvt doctor` has a MISS line, or the person is new, do
   [Setup](#setup) first. Nothing else works until it says `ready.`
2. **Making a video.** Read `making-a-video.md` (next to this file) and follow it.

The person reading may never have used a terminal much. Say what each step is for in one plain
sentence, do the step yourself when you can, and hand it to them only when it needs their
hands, their accounts or their choices.

When a change touches a color, a font weight, a line height or how something moves, take the value
from Deepgram's design system first and from the brand kit only where the design system has none.
`AGENTS.md` at the repo root says where each one lives.

## Setup

The doctor is the checklist. It runs its checks in the order a machine gets set up, and every
miss prints a `fix:` line.

```
python3 -m dgvt doctor
```

Loop until it ends with `ready.`:

1. Take the **first** MISS line only. Tell the person what it is in one sentence.
2. Fix it the way the table below says: run it yourself, or hand it over.
3. Run the doctor again. Show the line that changed. Then the next MISS.

Before any install that changes their machine (Homebrew, pip, npm), say what you are about to
run and why, and get a yes once for the whole setup.

| MISS line | Who does it | How |
|---|---|---|
| Python 3.11 or newer | you, after a yes | `brew install python`. If Homebrew is missing, hand over: the install line from brew.sh, in their terminal. |
| settings (dgvt init) | they choose, you run | Ask with one AskUserQuestion round: name as it goes on screen, title, social handle (or none), projects folder (offer `~/Movies/dgvt-projects`, or anywhere they like). Then `python3 -m dgvt init --yes --name "..." --title "..." --handle "..." --projects "..."`. Company defaults to Deepgram and the outro link to developers.deepgram.com. |
| Pillow | you | `python3 -m pip install pillow` (add `--break-system-packages` if pip refuses) |
| ffmpeg, ffprobe | you, after a yes | `brew install ffmpeg` |
| node | you, after a yes | `brew install node` |
| motion packages | you | `python3 -m dgvt setup` (it runs `npm ci` in `motion/` and fetches the brand pack) |
| GitHub CLI signed in | they do it | `brew install gh` if missing, then they type `! gh auth login` in this session. It is interactive, so you cannot answer it. They sign in with the GitHub account that was invited to the team repo. |
| brand kit | you | `python3 -m dgvt setup` checks out the `brand-kit/` submodule. If it fails, their GitHub account cannot see `samgutentag-deepgram/devrel-brand-kit` yet: ask Sam for an invite. |
| brand pack | you | `python3 -m dgvt setup`. About 800 MB from the brand kit's media release: the official textures and props, the intro bumper and the music. If the download fails with a 404, their GitHub account cannot see the kit repo yet: ask whoever invited them. |
| Deepgram API key | they do it | They make a key at console.deepgram.com. **Never ask them to paste the key into the chat.** Have them run `! echo 'DEEPGRAM_API_KEY=their-key' >> <repo>/.env` with the real path, or edit `.env` themselves. `.env` is ignored by git. |
| projects folder | you | `mkdir -p` the folder the doctor names, or rerun `dgvt init` if they want another place. |
| DaVinci Resolve | they do it | DaVinci Resolve **Studio** 21.1 or newer (the free version has no scripting). Open it, then Preferences > System > General > External scripting using: **Local**, then restart Resolve. Resolve must be open whenever dgvt builds a timeline. If they only want the prompter or the graphics builder today, `python3 -m dgvt doctor --no-resolve` skips this check. |

When the doctor says `ready.`, give them a two-minute first win, then stop and ask what they
want to make:

1. `python3 -m dgvt cues` opens the cue block builder: every motion graphic, live, with the block
   to paste into a script.
2. `python3 -m dgvt prompter examples/test-scripts/kit-sampler.md --check` shows how a script
   turns into the prompter paste.

### When setup goes sideways

- **The brand pack won't download:** it comes from the brand kit's release
  (`samgutentag-deepgram/devrel-brand-kit`, named in `brand-kit/media.toml`), not from this repo. Their
  GitHub account needs read access to the kit repo.
- **Resolve check times out:** Resolve is still starting, or the scripting preference was set
  without a restart.
- **Something not in this table:** read the error to them in one sentence, check
  `<repo>/README.md` ("If something is off"), and say plainly if you are guessing.

### Their own settings, later

`python3 -m dgvt init` with no flags asks every question again, showing the current answer as the
default. A guest presenter for one video goes in that project's `project.toml`:

```toml
[presenter]
name = "Grace Hopper"
title = "Guest engineer"
```

### Installing this skill (for the person, once)

The repo can live in any folder; this uses `~/dg-video-tools`. Change both lines together.

```
gh repo clone samgutentag-deepgram/dg-video-tools ~/dg-video-tools -- --recurse-submodules
mkdir -p ~/.claude/skills
ln -s ~/dg-video-tools/skill/dgvt ~/.claude/skills/dgvt
```

Then, in Claude Code: "set up dgvt".
