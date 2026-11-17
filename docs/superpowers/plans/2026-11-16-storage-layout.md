# Storage layout for many projects

Plan, 2026-11-16. Status: **draft, for review with Sam.** Nothing below is built yet.

## Goal

Sam records dozens of videos a month. Any project must be easy to find by hand in Finder, open in Resolve, and re-render, without asking Claude where the files are. One index page lists every project, including the archived ones.

## Decisions already made (2026-11-15)

| Topic | Decision |
|---|---|
| Split | Each project splits into `source/` (keep), `build/` (svt can rebuild it) and `export/` (finals, kept) |
| Folder name | Flat, date prefix from the **creation** month: `2026-11-kit-sampler`. Never renamed |
| Title changes | The folder keeps its name; the index page shows the current title |
| Same name twice | The second one gets `-2`: `2026-11-demo-2` |
| Allowed characters | Whatever Resolve accepts in a project name; svt uses lowercase letters, digits and hyphens |
| Shorts | Live inside the parent video's folder. Shorts are mostly cut from the long video, plus some extra takes |
| Status | active, published, archived |
| Archive | Copy to the 1 TB drive, check every file, ask Sam, only then delete from the Mac |
| Backup warning | `svt archive` warns that the drive holds the only copy, until a backup exists |
| Index page | `svt index` writes `projects/index.html`. Sam reviews it and bookmarks it in Chrome |
| Resolve | Resolve project name equals the folder name. A `.drp` export is saved into the folder on publish and on archive |
| Logs | Inside each project, in `logs/` |
| Recordings | `svt ingest` replaces each link in `source/takes/` with the recording it points at, moved in from the Elgato folder, so a project holds its own footage |
| Paths in files | Relative to the project folder. `svt migrate` rewrites the old full paths |
| Takes file | `source/04-takes.toml`, because Sam edits it. Transcripts and holds stay in `build/ingest/` |
| Resolve names | The Resolve project is named after the folder. `svt migrate --rename-resolve` renames the old ones, with Resolve open |
| Vertical videos | A video with its own 9:16 script is its own project, `<name>-vertical`. `parent` in project.toml names the video whose footage it reuses (`../<parent>/source/takes/...`, never copied). Parent and children are archived together and the index shows them as a pair. `everything-vertical` is one: it has its own script and recording |
| Archived list | `projects/archived.toml` lists every archived project and where it is, so the index works with the drive unplugged |
| Archive drive | Formatted APFS (encrypted), named `VideoArchive`. Archive root `/Volumes/VideoArchive/svt-archive/`, set by `$SVT_ARCHIVE`. Flat date-prefixed folders, same as `projects/` |
| File numbers | Files Sam edits by hand get a two-digit, zero-indexed prefix in workflow order: `00-brain-dump.md`, `01-script.md`, `02-shotlist.toml`, `03-shorts.toml`. Files svt writes stay unnumbered. A demo has no brain dump and simply starts at `01` |

## The folder layout

```
projects/                       $SVT_PROJECTS (one setting)
├─ index.html                   svt index
├─ 2026-11-kit-sampler/
│  ├─ project.toml              id, title, status, dates, URLs
│  ├─ 2026-11-kit-sampler.drp   saved on publish / archive
│  ├─ source/                   KEEP. Back this up.
│  │  ├─ 00-brain-dump.md
│  │  ├─ 01-script.md
│  │  ├─ 02-shotlist.toml
│  │  ├─ 03-shorts.toml
│  │  ├─ music-used.json         written by svt, no number
│  │  ├─ takes/
│  │  │  └─ shorts/             extra takes for shorts only
│  │  ├─ screen/                screen recordings
│  │  ├─ broll/                 chosen B-roll
│  │  └─ voices/                chosen TTS takes
│  ├─ build/                    svt clean deletes this
│  │  ├─ graphics/
│  │  ├─ ingest/
│  │  ├─ placeholders/
│  │  ├─ music/                 music beds rendered to length
│  │  └─ shorts/                rendered short overlays
│  ├─ export/                   finals, kept
│  │  ├─ 2026-11-kit-sampler.mp4
│  │  └─ shorts/
│  │     └─ 01-hook.mp4
│  └─ logs/
└─ 2026-11-everything/
```

`svt/paths.py` looks for the numbered name first and the old name second, so commands keep working on projects that are not migrated yet.

Why `voices/` sits in `source/`, though svt made it: TTS output differs from one call to the next, so the take Sam approved is a choice, not something svt can rebuild identically.

## Project life

```mermaid
flowchart LR
  new["svt new"] --> active["Active<br/>projects/, full"]
  active -->|svt publish| published["Published<br/>projects/, full + .drp"]
  published -->|svt archive| archived["Archived<br/>VideoArchive drive<br/>source/ export/ project.toml .drp<br/>no build/, no logs/"]
```

`project.toml` gains a `[status]` table: `state`, `published` (date), `urls` (list), `archived_to` (path on the drive).

## Archiving

```mermaid
flowchart TD
  start["svt archive 2026-11-kit-sampler"] --> drp["Save the .drp from Resolve"]
  drp --> copy["Copy source/ export/ project.toml .drp<br/>to /Volumes/VideoArchive/svt-archive/"]
  copy --> check{"Every copied file matches?<br/>size + checksum"}
  check -->|no| stop["Stop. Nothing is deleted"]
  check -->|yes| warn["Warn: the drive is the only copy"]
  warn --> ask{"Delete the Mac copy?"}
  ask -->|no| keep["Keep both copies"]
  ask -->|yes| del["Delete from the Mac"]
  keep --> rec["Record archived_to, rebuild index.html"]
  del --> rec
```

Nothing is deleted without Sam's yes. If the check fails, it stops and deletes nothing.

## The index page

```
┌ projects/index.html ─────────────┐
│ Active                           │
│ 2026-11-tts03  Voice demo   2 GB │
│   script · Resolve: name · logs  │
│ Published                        │
│ 2026-11-kit-sampler  Kit  1.4 GB │
│   export · youtube.com/…         │
│ Archived (drive offline)         │
│ 2026-10-jev   …                  │
└──────────────────────────────────┘
```

Links open the folder or file in Finder. Archived rows read from `projects/archived.toml`, so they still appear when the drive is unplugged.

## Commands

| Command | Does |
|---|---|
| `svt new <name>` | Creates `<yyyy-mm>-<name>/` in the new layout, adds `-2` if taken |
| `svt index` | Rebuilds `projects/index.html`. Also runs after new, publish and archive |
| `svt clean <id>` / `--every` | Shows the size, asks, deletes the renders svt makes again on its own: `build/graphics`, `build/shorts`, `build/music`, the shoot sheet. Keeps `build/ingest` (transcripts, and the holds the takes file names) and `build/placeholders` (scratch reads), because making those again costs Deepgram calls. `--all` deletes them too |
| `svt publish <id> <url>` | Sets status, adds the URL, saves the `.drp` |
| `svt archive <id>` | The flow above |
| `svt migrate` | Moves the old projects. Dry run unless `--apply` |

## Code changes

Folder names are spelled out across about 15 modules today (`'graphics'`, `'ingest'`, `'shorts'` and so on). One new module, `svt/paths.py`, owns every path in a project, and every module asks it instead. Then the layout lives in one place.

Each project's `.gitignore` changes to ignore `build/`, `export/` and `logs/` along with media, as it does now.

## Migration of the existing projects

| Today | Becomes | Note |
|---|---|---|
| kit-sampler (43 GB) | 2026-11-kit-sampler | `graphics/` (41 GB) goes to `build/` |
| everything (25 GB) | 2026-11-everything | |
| everything-vertical (12 GB) | 2026-11-everything-vertical | `parent = "2026-11-everything"` |
| jev, jev2, tts01, tts02 | dated from the folder's creation time | no `project.toml` yet; one is written |
| `*.log` at the top | each project's `logs/` | |
| `script.md` and friends | `01-script.md` and so on | renamed in `source/` |

```mermaid
flowchart TD
  run["svt migrate"] --> dry["Dry run: print every move and rename"]
  dry --> ok{"Sam approves?"}
  ok -->|no| fix["Change the plan, run the dry run again"]
  fix --> dry
  ok -->|yes| apply["svt migrate --apply"]
  apply --> clean["svt clean on the three big projects<br/>about 70 GB back"]
```

Nothing moves until Sam approves the dry run.

## Status, 2026-11-16

Approved and built: `svt/paths.py`, `svt new`, `svt migrate` (run: all seven projects moved), `svt clean`, `svt index`, `svt publish`, `svt archive`. Waiting on Sam: the Resolve renames, and the first `svt clean --every`.

## Order of work, after approval

1. `svt/paths.py`, with every module moved over to it. Tests run after this multi-file change.
2. `svt new` in the new layout.
3. `svt migrate`: dry run, Sam reviews, then apply.
4. `svt index`, then `svt clean`.
5. `svt publish`, then `svt archive`. `svt archive` is built and tested against a folder on the Mac; it runs for real once the drive arrives.
