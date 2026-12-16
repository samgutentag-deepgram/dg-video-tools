# dgvt (dg-video-tools)

![dgvt: script in, edit out](docs/images/readme-card.jpg)

dgvt turns a video script into a finished Deepgram video. You give it a script, it gives you a
DaVinci Resolve project with the edit already laid out: your recordings in order, the pauses
trimmed, and Deepgram's motion graphics (name titles, pop-up callouts, chapter cards, intro and
outro) placed where the script asks for them. It then cuts short vertical clips from the same
footage and renders everything ready to upload.

What you end up with, for each video:

- a landscape video (16:9) for YouTube,
- two or three vertical shorts (9:16) for YouTube Shorts and Instagram Reels, with captions,
- the Resolve project, so you or an editor can still change anything by hand.

You don't need to know the commands. The usual way to use dgvt is to open an AI agent (Claude
Code) in this folder and tell it what you want in plain words, like "make a video from this
script". The agent runs dgvt for you and stops to ask whenever a choice is yours.

## What you need first

1. **A Mac.**
2. **Claude Code**, the AI agent that will drive dgvt for you.
3. **DaVinci Resolve Studio 21.1 or newer.** It has to be the paid Studio version: the free
   version can't be controlled by other programs, and dgvt needs that.
4. **A Deepgram API key** from [console.deepgram.com](https://console.deepgram.com). dgvt uses it
   to transcribe your recordings and to make a practice voice-over.
5. **A GitHub account with access to two private repositories:** this one
   (`samgutentag-deepgram/dg-video-tools`) and the brand kit
   (`samgutentag-deepgram/devrel-brand-kit`). Ask Sam Gutentag to invite you to both before you
   start. Without them, setup stops at the download step.

Plan on about 30 minutes for setup, most of it waiting on an 800 MB download of the brand's
textures, music and intro.

## Set up (once per computer)

dgvt can live in any folder on your Mac. The steps below use `~/dg-video-tools` (a folder in
your home folder); to put it somewhere else, use your folder everywhere you see that path.
Your video projects go in a separate folder that setup asks you about (it suggests
`~/Movies/dgvt-projects`). The [setup guide](docs/setup-guide.html) shows the same steps in pictures.

### The easy way: let your agent do it

Open Claude Code in any folder and paste this block. The agent installs dgvt and walks you
through the rest, one step at a time.

```text
Set me up with dgvt (dg-video-tools), Deepgram's script-to-video tool.

1. Check that I have Homebrew, the GitHub CLI (gh) and DaVinci Resolve Studio 21.1 or newer.
   Ask before installing anything. For Resolve, give me the download link.
2. If gh isn't signed in, tell me to type `! gh auth login` here myself, and wait until I have.
3. Ask me where to keep dgvt (suggest ~/dg-video-tools). Use that folder everywhere this
   block says ~/dg-video-tools. Clone the repo there with its brand kit:
   gh repo clone samgutentag-deepgram/dg-video-tools ~/dg-video-tools -- --recurse-submodules
   If that fails with "not found", stop and tell me to ask Sam for invites to
   samgutentag-deepgram/dg-video-tools and samgutentag-deepgram/devrel-brand-kit.
4. Install the dgvt skill:
   mkdir -p ~/.claude/skills && ln -s ~/dg-video-tools/skill/dgvt ~/.claude/skills/dgvt
5. Read ~/dg-video-tools/skill/dgvt/SKILL.md and follow its Setup section until
   `python3 -m dgvt doctor` says "ready." Fix one thing at a time and tell me what each is for.
   Never ask me to paste my Deepgram API key into this chat; tell me which file to put it in.
6. Then read ~/dg-video-tools/README.md, explain "Make a video" to me in plain
   words, and ask what I want to make first.

Keep each reply short, and wait for me before moving on.
```

### By hand

Run these in Terminal.

1. Install the GitHub command line tool and sign in with the account Sam invited:

   ```bash
   brew install gh && gh auth login
   ```

2. Download dgvt and its brand kit:

   ```bash
   gh repo clone samgutentag-deepgram/dg-video-tools ~/dg-video-tools -- --recurse-submodules
   ```

3. Give Claude Code the dgvt skill, so it knows how to drive dgvt:

   ```bash
   mkdir -p ~/.claude/skills && ln -s ~/dg-video-tools/skill/dgvt ~/.claude/skills/dgvt
   ```

4. Open Claude Code in your dgvt folder and say **"set up dgvt"**. It runs the
   setup checker (`python3 -m dgvt doctor`), fixes the first missing piece, and checks again until
   it says `ready.`

Four parts of setup only you can do, and the agent will tell you when:

- **Answer a few questions** about yourself: your name and title as they appear on screen, a
  social handle (or none), and where to keep your video projects.
- **Sign in to GitHub** (step 1 above).
- **Put your Deepgram API key in the `.env` file** in the dgvt folder. Never paste the key into the
  chat.
- **Turn on scripting in Resolve:** open Resolve, go to **Preferences > System > General**, set
  **External scripting using** to **Local**, then restart Resolve.

You can start before Resolve is installed. Writing the script, the shoot list and the prompter
text all work without it.

## Make a video

Every step below is something you say to your agent. The command it runs is listed so you can
follow along, but you don't need to type it. Commands run from the dgvt folder, as
`python3 -m dgvt <command>`.

```mermaid
flowchart TD
  A[1. Script]:::you --> B[2. Practice edit in Resolve]
  B --> C[3. Shoot list and prompter text]
  C --> D[4. You film it]:::you
  D --> E[5. Bring in your recordings]
  E --> F[6. Pick the best takes, you approve]:::you
  F --> G[7. The real edit in Resolve]
  G --> H[8. Shorts, you approve the list]:::you
  H --> I[9. Render and upload]:::you
  classDef you fill:#fdebd3,stroke:#d36e00,stroke-width:3px
  classDef default fill:#dbeafe,stroke:#1d4ed8
```

Orange steps need you. Blue steps the agent runs.

1. **Start a project with your script.** Say "make a video from this script" and give the
   agent the file. It makes a project folder and drafts a shot list: which parts of the script
   are you talking to camera, and which are a screen recording.
   (`dgvt new <name> --think`, then `dgvt plan`.) No script yet? Say so: the agent can start from
   an idea, a code repo you want to show, or a recording of you talking it through.

2. **Add graphics to the script (optional).** To see what's available, browse every graphic in
   the [hosted gallery](https://dg-devrel-motion-templates.fly.dev). To put one in your video,
   use the cue block builder on your own computer:

   1. The first time only, render the previews the builder opens from (about 15 minutes):
      `python3 motion/templates/tools/render_all.py`. Until then the builder page is empty.
   2. Say "open the cue block builder", or run `python3 -m dgvt cues` from the dgvt folder. It
      opens in your browser.
   3. Pick a tab, then click a graphic's preview. The builder opens: a live preview on the left,
      the settings below it.
   4. Change the words and look while it plays. Drag the graphic in the preview to move it.
   5. Copy the block it gives you and paste it into your script, right under the line it goes
      with.

   ![The cue block builder: a live preview of the lower third, every detail labeled beside it, and its settings below](docs/images/cue-block-builder.jpg)

   The builder only runs on your computer. The hosted gallery doesn't include it, because the
   official brand files (textures, music, the intro) stay off the web, and the builder needs
   them. The block format is in [docs/cue-blocks.md](docs/cue-blocks.md).

3. **Build the practice edit.** Say "build the template for this script". dgvt makes a
   placeholder card for each section with a computer voice reading your script, then lays them
   out in Resolve so you can watch the whole video before you film anything. Resolve must be
   open. (`dgvt render`, then `dgvt build`.) To check only the motion graphics, without
   Resolve, run `dgvt graphics` after `dgvt render`: it renders every cue's overlay into
   `build/graphics/` on the placeholder timing. A cue's media path can be relative to the
   project folder or to the script's own folder, so a script kept in a content repo still finds
   its screenshots.

4. **Get ready to film.** Say "what do I need to shoot" and "make the prompter paste". You get a
   printable shoot list, one checklist per setup (you on camera, then each screen recording),
   and the script split into teleprompter chunks, already on your clipboard. Paste it into Elgato
   Camera Hub, Text Mode, with autoscroll off. (`dgvt sheet`, `dgvt prompter --copy`.)

5. **Film it.** Record each setup in one pass with the microphone on every time. Put the files
   in the project's `source/takes/` folder, or tell the agent where they are.

6. **Bring in your recordings.** Say "here are my recordings". dgvt transcribes them, matches
   what you said to the script, and drafts which take goes where. The agent reviews it, picks the
   best take for each section, and shows you a table. Nothing moves on until you say yes.
   (`dgvt ingest`, then `dgvt tighten` once to shorten long pauses.)

   dgvt keeps its own copy of each recording in the project. Your original stays where it was.

7. **Build the real edit.** Say "assemble this". dgvt builds a new timeline in Resolve beside
   the practice one, with your real takes and the graphics in place. Any section you didn't
   film keeps its placeholder and gets a red MISSING marker. (`dgvt assemble`.)

8. **Cut the shorts.** Say "cut the shorts". The agent proposes two or three 20 to 45 second
   clips, each with a headline, and waits for your yes. Then dgvt builds one vertical timeline per
   short, with captions. (`dgvt shorts`.)

9. **Render and publish.** Say "render it". dgvt renders the video and the shorts from Resolve
   into the project's `export/` folder at the right loudness for YouTube. After you upload, give
   the agent the link so it can mark the project published. (`dgvt render-out`,
   `dgvt publish <name> <link>`.)

Changed the script after building, need a reshoot, or want to redo one short? Tell the agent.
The [user guide](docs/user-guide.html) covers each of those.

### Where your files go

Each video is one folder in your projects folder, named like `2026-12-my-video`, with three
folders inside:

| Folder | What's in it |
|---|---|
| `source/` | **Yours.** Script, shot list, recordings, the takes list. Keep it and back it up. |
| `build/` | Everything dgvt can make again. Safe to delete for space. |
| `export/` | The finished videos, ready to upload. |

The projects folder also has an `index.html` page with one tile per video, from idea to
published.

## If something is off

| You see | Do this |
|---|---|
| `python3 -m dgvt doctor` lists a MISS | Ask your agent to "set up dgvt". It fixes them top to bottom. |
| The download fails, or "not found" | Your GitHub account can't see one of the two private repositories yet. Ask Sam for the invite. |
| "Could not reach Resolve" | Open Resolve and check **Preferences > System > General > External scripting using: Local**, then restart it. |
| The graphics builder says it needs the brand pack | `python3 -m dgvt setup`, then refresh the page. |
| The graphics builder says the port is in use | `python3 -m dgvt cues --port 8780` |
| `No module named dgvt` | Run the command from your dgvt folder, like `cd ~/dg-video-tools`. |

## For the AI agent

If you are an agent helping someone with this repo, read this section first.

- **Load the `dgvt` skill** (`skill/dgvt/SKILL.md`, then `skill/dgvt/making-a-video.md`). It is the
  full playbook for setup and for each video step, including where you need the person's yes.
  The person may have never used a terminal: do the steps yourself, explain each in one plain
  sentence, and hand over only what needs their hands, accounts or choices.
- **Run everything from the repo root** as `python3 -m dgvt <command>`. `--help` on any command
  shows its options. `python3 -m dgvt doctor` must say `ready.` before video work.
- **Never ask for the Deepgram API key in chat.** It goes in `<repo>/.env` as
  `DEEPGRAM_API_KEY=...`, which git ignores.
- **Template names and variable ids are a contract. Never rename them.** Scripts in other repos
  name templates (like `popover/callout`) and fields (like `title`, `side`) in their cue blocks.
  A rename or a retired template goes through `dgvt/cueblock.py` (`RENAMED` and
  `_retired_fields`), so old blocks keep working, and the docs come from
  `motion/templates/tools/cue_reference.py`.
- **Resolve is the person's app.** `build`, `assemble`, `shorts` and `render-out` open and
  change a Resolve project; only run them when the person expects that.
- **Keep the setup guide in step:** when `dgvt/doctor.py` gains, drops or renames a check, update
  `docs/setup-guide.html` and the setup table in `skill/dgvt/SKILL.md` in the same change.
- **Check before you finish:** `python3 -m unittest discover -s tests`.

Where things live:

| Path | What |
|---|---|
| `dgvt/` | The tool. `dgvt/cli.py` lists every command. |
| `skill/dgvt/` | The agent skill: setup, then the video steps. |
| `motion/templates/` | The motion graphics templates (HTML and animation, rendered with a transparent background). [README](motion/templates/README.md) |
| `motion/` | Other motion pieces: code pop-overs, word boards, the waveform. [README](motion/README.md) |
| `brand/brand.toml` | Every look and timing number dgvt uses. The reasons are in [docs/RULES.md](docs/RULES.md). |
| `brand-kit/` | The shared Deepgram brand kit (colors, fonts, logos), checked out from its own repo. |
| `docs/` | [Setup guide](docs/setup-guide.html), [user guide](docs/user-guide.html), [cue blocks](docs/cue-blocks.md), [look and editing rules](docs/RULES.md), [recording setup](docs/obs-setup.md). |
| `examples/test-scripts/` | Sample scripts that use every graphic. A good first test. |
| `tests/` | The test suite. |
| `~/.config/dgvt/config.toml` | The person's own settings (name, title, folders), written by `dgvt init`. |

## Read more

- [Setup guide](docs/setup-guide.html): setup in pictures, with the 13 checks.
- [User guide](docs/user-guide.html): every command, every detour, in detail.
- [Hosted gallery](https://dg-devrel-motion-templates.fly.dev): every graphic, playing.
- [Cue blocks](docs/cue-blocks.md): how to ask for a graphic in a script, with every field.
- [Look and editing rules](docs/RULES.md): formats, cuts, shorts, captions, sound, and why.
