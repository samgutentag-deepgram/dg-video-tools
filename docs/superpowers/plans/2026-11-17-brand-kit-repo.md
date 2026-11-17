# One brand kit repo

Plan, 2026-11-17. Status: **Phase 1 done 2026-11-17** (kit `v1.0.0`, media release `media-v1`). **Phase 2 built** on changelog-posts branch `brand-kit`, not pushed, for review with Sam (comparison page: `changelog-posts/renders/brand-kit-compare/index.html`). Phase 3 waits for the cold test and Sam's yes.

## Goal

One place to keep the Deepgram brand up to date. Every project that needs logos, colors, fonts, backgrounds or the big media files reads them from that one place. Later, Sam can point a Claude session at any project and say "rebrand it with this brand kit", and the kit itself tells that session what to do.

## Decisions already made

| Topic | Decision |
|---|---|
| Shape | One repo. Small files in git, big media as a release zip, each project pinned to a version (Sam, 2026-11-17) |
| Home | `samgutentag-deepgram`, private for now (Sam, 2026-11-17) |
| First projects | sam-video-tools (svt) and changelog-posts. Built so any project can join later (Sam, 2026-11-17) |
| Timing | svt's part waits until packaging's v0.1 cold test is done. The current brand pack and `brand_pack.py` FOLDERS and PROBES stay as they are until then (orchestrator, 2026-11-17) |
| Repo name | `devrel-brand-kit` (Sam, 2026-11-17) |
| Media zip | In the kit repo's own releases (Sam, 2026-11-17) |
| Old svt pack | svt's `brand-pack` release stays in place until the kit's media is tested (Sam, 2026-11-17) |
| Headline font | Work Sans stands in for Perfektta. Perfektta is design-team only and never goes in the kit |

## What goes where

```
devrel-brand-kit/            (private repo)
  README.md                    what this is, how to use it
  REBRAND.md                   instructions a Claude session follows
  tokens/
    tokens.toml                the one source: colors, type, spacing
    tokens.css                 generated: CSS custom properties
    tokens.json                generated: for JS and anything else
  logo/                        2026 wordmark SVGs + PNGs
  fonts/                       Work Sans, Azeret Mono (static and
                               variable), OFL licenses
  backgrounds/                 deck-template backgrounds (led,
                               meadow, sky, teal)
  rules.md                     usage rules: what never to draw
                               (the D, artifacts), headline case,
                               which background for which post type
  scripts/
    build-tokens               tokens.toml -> css + json
    media                      status / fetch / pack / publish
                               (ported from svt's brand_pack.py)
  media.toml                   which media release this commit uses
  media/                       NOT in git, fetched from the release
    textures/ official/ intro/ music/
```

In git (small, about 3 MB): tokens, logos, fonts, backgrounds, rules. Each project gets these from a submodule.

As a release zip (about 800 MB): textures, official renders, the intro bumper, music. Only projects that need them (svt today) fetch them.

Never in the kit: Perfektta, and anything design marked as design-team only.

## How a project uses it

1. **Small files.** Add the kit as a git submodule at `brand-kit/`, pinned to a tag. To update: bump the submodule, commit. Cloud runs and teammates get the files with `git clone --recurse-submodules`.
2. **Big files.** Run `brand-kit/scripts/media fetch`. It downloads the media release that the pinned kit commit names in `media.toml`. It downloads into `brand-kit/media/` (gitignored).
3. **On Sam's Mac.** One working checkout at `~/Developer/devrel-brand-kit` is where edits happen. Push, tag, and then bump each project's submodule. The project submodules are read-only copies.

## REBRAND.md (the "rebrand it" entry point)

Written for a Claude session that has never seen the project. It says:

1. Add the kit as a submodule at `brand-kit/`.
2. Find the project's existing colors, fonts and logos.
3. Replace them with `tokens.css` / `tokens.json` values and the kit's files. Never copy values by hand when the project can import the tokens file.
4. Follow `rules.md`. Show Sam a before/after before committing.

## Phases

### Phase 1: build the kit (about 1.5 hours, no project touched)

1. Create the repo, private, on samgutentag-deepgram.
2. Copy in logos, fonts, backgrounds from svt `brand/` (the current, merged copy).
3. Pull the palette, fonts and logo sections out of svt `brand.toml` into `tokens/tokens.toml`. Write `build-tokens`.
4. Move the publish and fetch logic from `svt/brand_pack.py` into `scripts/`. Publish media as release `media-v1`. Sam says yes before the publish (about 10 minutes upload).
5. Write README, REBRAND.md, rules.md.

### Phase 2: changelog-posts (about 45 minutes)

1. Add the submodule.
2. `render.py` reads backgrounds and fonts from `brand-kit/`. `card.html` takes colors from `tokens.css`.
3. Check that the cloud run clones submodules. Render one card before and after, and compare.
4. Delete changelog-posts' own `brand/` and `fonts/` only after that check passes.

### Phase 3: svt (about 1.5 hours, after the cold test)

1. Add the submodule. svt's `brand.toml` keeps the video rules (formats, shorts, cuts) and reads palette, fonts and logo from the kit's tokens.
2. `svt brand fetch` downloads from the kit's release instead of svt's own `brand-pack` release. `svt doctor` and `setup` check the kit's media folder.
3. The local symlinks (intro, music) move to the kit's `media/` on Sam's Mac.
4. Send the orchestrator the new fetch steps and size for the guides.

### Phase 4: later projects

Point a session at the project and say "rebrand it with the brand kit at samgutentag-deepgram/devrel-brand-kit". REBRAND.md does the rest.
