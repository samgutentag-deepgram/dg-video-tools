# Keeping dgvt aligned with the design system

Date: 2026-12-11. Status: plan for review, no code changed.

Compared: `deepgram/design-system` at `35badfd` (`@deepgram/design-tokens` 0.15.0, released
2026-12-11) against dgvt `main` at `7e99a45`, with `brand-kit/` pinned at devrel-brand-kit v1.2.0
(`fb1bc4a`). Every value below was read from the token files or built output, not by eye.

## The short version

- **The brand colors already match.** All 11 brand palette colors in devrel-brand-kit have the same
  hex as a design system primitive. One gray differs: secondary text is `#C4C4C4` in the brand kit and
  `#B8B8B8` in the design system.
- **The design system is built for product UI, not video.** Its spacing, type sizes and motion
  durations are rem and millisecond values for apps. dgvt's templates draw on a 1920x1080 frame
  with 80 px titles and half-second moves. Those should stay dgvt's own.
- **The design system has no glass panel.** Mac's card (white 5%, blur 20, radius 12) has no token
  there. Only the Glass button's white 5% fill and the 12 px radius exist.
- **Recommendation: devrel-brand-kit pulls in the design system, dgvt keeps reading only
  devrel-brand-kit.** Nobody on the team installs anything new, and a drift check catches changes.
- **Eight conflicts with Mac's guidance are open questions** (list at the end). None is decided here.

## 1. What the design system is

| Part | What it is | Matters for dgvt |
|---|---|---|
| `packages/design-tokens` | `@deepgram/design-tokens`. Source is W3C design token JSON (DTCG 2025.10) in `tokens/`, split by category; colors split into primitive, semantic and component tiers. Style Dictionary builds `dist/tokens.css` (`--dg-*` variables, dark in `:root`, light under `[data-theme='light']`), `dist/tokens.json` and `dist/tailwind.css` | Yes: this is what we align with |
| `packages/design-tokens/AGENTS.md` | The guide AI agents read. `npx @deepgram/design-tokens init` adds a pointer block to an app's `AGENTS.md` and `CLAUDE.md` | Yes, for the gallery and builder pages |
| `packages/icons` | `@deepgram/icons`: Lucide glyphs under Deepgram names. Not in a release flow yet | Later: dgvt draws 5 icons from Mac's Figma set |
| `packages/react-components` | Ships source, styled with Tailwind 4. Still `"private": true`, not released | No: dgvt pages are generated HTML, not React |
| `apps/docs` | Astro Starlight docs site on Vercel, behind deepgram.com Google sign-in | Reference only |
| `tools/agent-eval`, `tools/console-ui-compare` | Internal checks, not published | No |

**How a consumer pulls it in.** Published only to Deepgram's Artifactory
(`https://deepgram.jfrog.io/artifactory/api/npm/npm/`), not public npm. Installing needs
`dg-artifact auth -t npm` plus an `.npmrc` scope line, then `pnpm add @deepgram/design-tokens`.
`dist/` is not committed, so reading the repo alone gives the JSON source, not the CSS.

**How it changes.** Version 0.x: a minor release can rename or re-value tokens, and the changelog
in the package says how to migrate. Releases ship from a pull request label. Figma follows the token
files; it is not a source. Fonts are never shipped: each app loads its own.

**Token categories in 0.15.0**

| Category | Contents |
|---|---|
| Color primitives | 13 neutrals (`neutral-0` to `neutral-1000`), 11 hue ramps (100, 300, 500, 600, 700, 900), white alpha 5/10/20/30, black alpha 5/10/20/40/60 |
| Color roles | `background`, `foreground`, `border`, `overlay`, accent roles; dark and light values |
| Component | Only `button.glass.bg` (white 5%), `-hover` (10%), `-pressed` (20%) |
| Space | 0 to 96, in rem (`--dg-space-16` is 1rem) |
| Radius | xs 4, sm 6, md 8, lg 12, xl 16, 2xl 24, full 999 (px at 16 px rem) |
| Stroke | hairline 1px, focus 2px |
| Type | Families: display (Perfektta, Work Sans, Arial), sans (Work Sans, Arial), mono (Azeret Mono, Menlo, Consolas). Weights 400/500/600. 17 text styles from display-lg (56px) to code (13px) |
| Shadow | sm, md, lg, overlay |
| Motion | Durations xs 100ms to xl 500ms; easings standard, enter, exit, linear |
| Glass or material | None beyond the Glass button fill. The Figma "Glass" effect style is not a token |

## 2. Where dgvt's styling comes from today

```
deepgram/design-system  (not connected)

devrel-brand-kit v1.2.0
 tokens.toml ─build─> tokens.css
                      colors.css
                      tokens.json
        │
        ▼  brand-kit/ submodule
dgvt
 motion/templates/assets/tokens ──> brand-kit/tokens  (symlink)
 assets/kit.css   (imports colors.css,
                   adds glass, card, type)
 */style.css      (9 templates, some raw rgba)
 tools/gallery.py, configurator.py
                  (own grays, system font)
 brand/brand.toml (fonts, Resolve colors)
```

`motion/templates/assets/tokens` is a symlink to `brand-kit/tokens`, and the four files are identical,
so there is no second copy to drift today.

## 3. Token by token

Legend: **Match** (same value), **Differs** (both values given), **dgvt only**, **design system only**.

### Colors

| Brand kit name | Brand kit | Design system token | Design system | Status |
|---|---|---|---|---|
| `fuchsia` | `#E042FF` | `color.magenta.600` (brand name Quartz) | `#E042FF` | Match, name differs |
| `off_white` | `#FCFAF8` | `color.neutral.25` | `#FCFAF8` | Match |
| `off_black` | `#1D1D1D` | `color.neutral.850` ("Brand's Black") | `#1D1D1D` | Match |
| `brass` | `#F7F300` | `color.yellow.300` | `#F7F300` | Match |
| `bakelite` | `#FA8100` | `color.orange.500` | `#FA8100` | Match |
| `clay` | `#EB2A2E` | `color.red.600` | `#EB2A2E` | Match |
| `led` | `#7F39FF` | `color.purple.700` | `#7F39FF` | Match |
| `glass` | `#00B2FF` | `color.blue.500` | `#00B2FF` | Match |
| `phosphor` | `#7CD941` | `color.green.300` | `#7CD941` | Match |
| `pure_black` | `#000000` | `color.neutral.1000` | `#000000` | Match |
| `pure_white` | `#FFFFFF` | `color.neutral.0` | `#FFFFFF` | Match |
| `light_gray` (secondary text) | `#C4C4C4` | `color.neutral.400` (replaces `brand/light-grey`), `foreground.secondary` on dark | `#B8B8B8` | **Differs** (question DS1) |
| role `ground` | `off_black` `#1D1D1D` | `background.canvas` on dark | `neutral.950` `#0A0A0A` | **Differs** (question DS2) |
| role `text` | `off_white` `#FCFAF8` | `foreground.primary` on dark | `#FCFAF8` | Match |
| role `accent` (links, eyebrows) | `fuchsia` `#E042FF` | `background.action` / `foreground.action` | `#E042FF` / `#00B2FF` | Fill matches; link text **differs** (question DS3) |
| (none) | (none) | rest of 11 hue ramps, 8 more neutrals, alpha ramps, all light-mode roles | many | Design system only |

### Glass and cards

| dgvt | dgvt value | Design system | Status |
|---|---|---|---|
| `--dg-glass-panel-fill` (Mac, Dec 4) | white 5% | `button.glass.bg` = `white-alpha.5`, "only for the Glass button" | Value matches, scope differs (question DS4) |
| `--dg-glass-panel-radius` | 12px | `radius.lg` 0.75rem = 12px | Match |
| `--dg-glass-panel-blur` | 20px | none | dgvt only |
| `.dg-card` under-layer | `#1D1D1D` at 72% | none | dgvt only (video needs it: nothing behind an alpha render to blur) |
| `.pill-glass` fill | white 20% | `color.white-alpha.20` | Match |
| `.pill-glass` stroke | white 18%, 0.5px | no 18% step; hairline is 1px | dgvt only |
| `.glass` (deepgram.com) | white 18%, blur 14, saturate 1.35, radius 24 | radius `2xl` 24px; no 18% step | Radius matches, rest dgvt only |
| `.card-glass` radius | 26px | not on the scale (24 or 999) | dgvt only |
| voice card radius (Mac) | 16px | `radius.xl` 16px | Match |
| outro boxes radius (Mac) | 24px | `radius.2xl` 24px | Match |

### Type

| Item | dgvt | Design system | Status |
|---|---|---|---|
| Sans family | Work Sans, fallback Helvetica Neue, Arial | Work Sans, Arial | Match (fallback differs, harmless) |
| Mono family | Azeret Mono, Menlo, Consolas | Azeret Mono, Menlo, Consolas | Match |
| Display family | Work Sans with Perfektta's metrics | Perfektta, then Work Sans | Match in practice: dgvt never has Perfektta, so both render Work Sans |
| Display weight | `.display` 600; `.dg-title` 500 | display styles 600 | `.dg-title` **differs** (question DS5) |
| Display tracking | -0.03em | `letter-spacing.display` -0.03em | Match |
| Display line height | 0.9 (`.display`, Mac's outro); 1.0 (`.dg-title`) | 0.93 to 0.96 | **Differs** (question DS6) |
| Mono tracking | 0.03em | `letter-spacing.mono` 0.03em | Match |
| Eyebrow | Azeret Mono Regular 400, caps | `label-mono-caps`: Medium 500, caps | **Differs** (question DS7) |
| Sizes | 20 to 150 px on a 1920x1080 frame | 12 to 56 px for screens | Different jobs, keep dgvt's |
| Font files | `brand-kit/fonts` (Work Sans, Azeret Mono TTF) | not shipped, by design | dgvt only |

### Spacing, shadow, motion

| Item | dgvt | Design system | Status |
|---|---|---|---|
| Card padding | 45/45/35 px (Mac) | scale stops at 96px in 4px steps; 45 and 35 are off it | Different jobs, keep dgvt's |
| Shadows on cards | none (Mac) | `shadow.sm` to `overlay` | No conflict: the design system doesn't require them |
| Shadows on props, paper | soft drop shadows | none | dgvt only |
| Durations | 0.12 to 1.4 s, mostly 0.2 to 0.7 s (GSAP) | 100 to 500 ms for UI | Different jobs (question DS8) |
| Easing | GSAP `power1.out`, `power2.inOut`, `sine.inOut`, `none` | `standard` (0.2,0,0,1), `enter` (0,0,0,1), `exit` (0.3,0,1,1), `linear` | Different curves (question DS8) |

### Assets

| Asset | dgvt | Design system | Status |
|---|---|---|---|
| Logo, favicon | `brand-kit/logo` | none | dgvt only |
| Fonts | `brand-kit/fonts` | none, by design | dgvt only |
| Icons | 5 SVGs from Mac's Figma set (`assets/icons`) | `@deepgram/icons`, Lucide under Deepgram names, redraw planned | Overlap later; keep Mac's for now |
| Textures, music, official renders, bumpers | `brand-kit/media`, `assets/official` | none | dgvt only |
| Resolve clip and marker colors | `brand/brand.toml` | none | dgvt only (Resolve has a fixed list) |

### The gallery and builder pages

These are product UI, so the design system fits them best. Today they carry their own values:

| Gallery or builder | Value today | Design system role | Its value (dark) |
|---|---|---|---|
| page background, dark | `#1D1D1D` | `background.canvas` | `#0A0A0A` |
| card, dark | `#262626` | `background.default` / `raised` | `#121212` / `#1D1D1D` |
| hairline, dark | `#3A3A3A` | `border.subtle` | `#2B2B2B` |
| muted text, dark | `#AAAAAA` | `foreground.secondary` | `#B8B8B8` |
| code block, dark | `#2E2E2E` | `background.subtle` | `#2B2B2B` |
| muted text, light | `#666666` | `foreground.secondary` (light) | `neutral.600` `#666666` |
| focus ring | 3px `#1A6FD1`, offset 2px | `stroke.focus` 2px `border.focus`, offset `space.2` | 2px `#FCFAF8` |
| headings, nav | system-ui | `font.family.sans` | Work Sans |
| radius | 4, 6, 8, 10, 12px | xs, sm, md, (none), lg | 10px is off the scale |

## 4. How dgvt should consume it

```
A. dgvt installs the package
   teammate ─> Artifactory login ─> pnpm
   dgvt is Python: new toolchain. No.

B. brand kit carries it   (recommended)
   design-system ─sync─> devrel-brand-kit
                          (pinned copy +
                           drift check)
                               │ submodule
                               ▼
                             dgvt
   teammate: nothing new

C. dgvt keeps its own copy
   design-system ─sync─> dgvt
   every brand-kit user repeats it
```

**Recommendation: B.** Reasons:

1. **Nothing new for teammates.** Hasana and the rest already get the brand through `brand-kit/`. An
   Artifactory login and pnpm would be a new setup step for every person and for the Fly gallery
   build, which would need an Artifactory credential.
2. **One place resolves conflicts.** devrel-brand-kit already holds Mac's glass panel. Where Mac and the
   design system disagree, the brand kit's own value wins and carries a note naming Mac's source.
3. **Other projects benefit.** changelog-posts and anything else on the brand kit get the same check.

**What B looks like in devrel-brand-kit:**

1. `design-system/` holds a pinned copy of the published `tokens.css`, `tokens.json` and
   `VERSION` (`0.15.0`), taken from the Artifactory package Sam installs. Nobody else needs access.
2. `scripts/sync-design-system` fetches a named version, replaces the copy, and runs the check.
3. `tokens.toml` names the design system token for each brand color it matches
   (`fuchsia = { hex = "#E042FF", design_system = "color.magenta.600" }`). `build-tokens` fails if
   the hex no longer matches the pinned copy, so drift is caught on the next build.
4. Values Mac set that the design system lacks or disagrees with go in a `[video]` section, each with
   its source (`Mac, Figma review 2026-12-04`).
5. The build fails if a brand kit variable name equals a design system variable name with a
   different value. Both use the `--dg-` prefix; no name collides today (checked all 23 brand kit names
   against the 297 in 0.15.0).

**What changes in dgvt:**

1. Bump `brand-kit/` to the release that has the above.
2. The gallery and builder pages load the design system's `tokens.css` from the brand kit and use its
   roles (table in section 3). This changes how the gallery looks, not any video.
3. Template CSS (`kit.css`, the 9 `style.css` files) keeps its brand kit names. Raw `rgba()` that equal
   a token (white 5%, 20%) move to variables. No pixel changes; checked by rendering every template
   before and after and comparing frames.
4. dgvt's `AGENTS.md`/`CLAUDE.md` says: product UI follows the design system, video follows the brand
   kit and Mac. That rule tells an agent working for a non-technical teammate which source applies.

## 5. Steps and time

| Step | Where | Time | Visible change |
|---|---|---|---|
| 1. Pinned copy, sync script, drift and collision checks, release v1.3.0 | devrel-brand-kit | 2 to 3 hours | None |
| 2. Bump submodule, gallery and builder onto design system roles | dgvt | 2 hours | Gallery and builder pages |
| 3. Template raw values to variables, render-and-compare check | dgvt | 2 hours | None (proved by frame compare) |
| 4. Apply Sam's answers to DS1 to DS8 | brand kit and dgvt | 1 to 3 hours, depends on answers | Depends |
| 5. Agent guidance line | dgvt | 15 minutes | None |

Each step is its own pull request. Steps 2 and 3 wait for step 1.

**Staying aligned:** when the design system ships a release, Sam runs
`scripts/sync-design-system <version>` in the brand kit. If a matched color changed, the build fails
and names it; a new token just shows up. A scheduled reminder is possible later; it would need a token
that can read the private design system repo from the samgutentag-deepgram org.

## 6. Questions for Sam

Each one is a place the design system and Mac's guidance (or the brand kit) disagree. Nothing changes
until you answer.

| ID | Question | What "use the design system" does | My recommendation |
|---|---|---|---|
| DS1 | Secondary text gray: brand kit `#C4C4C4`, design system `#B8B8B8` | Video secondary text gets slightly darker | Keep `#C4C4C4` for video, design system value for gallery |
| DS2 | Dark ground: brand kit and Mac `#1D1D1D`, design system canvas `#0A0A0A` | Video backgrounds go near-black | Keep `#1D1D1D` for video, `#0A0A0A` for gallery |
| DS3 | Link text: Mac fuchsia `#E042FF`, design system `foreground.action` blue `#00B2FF` | Link rows in cards turn blue | Keep fuchsia (Mac) |
| DS4 | Glass panel: ask the design system team to add Mac's card (white 5%, blur 20, radius 12) as a token? | They own it; we'd read it from them | Yes, ask; keep ours until it lands |
| DS5 | Card title weight: dgvt Work Sans 500 (matches Perfektta SemiBold by eye), design system display 600 | Titles get bolder | Keep 500 |
| DS6 | Headline line height: Mac 0.9, design system 0.93 to 0.96 | Headlines spread a little | Keep 0.9 (Mac) |
| DS7 | Eyebrow weight: Mac Azeret Mono Regular 400, design system `label-mono-caps` Medium 500 | Eyebrows get heavier | Keep 400 (Mac) |
| DS8 | Motion: adopt the design system's easing curves in templates? | Moves feel like product UI | No; video timing stays dgvt's |
