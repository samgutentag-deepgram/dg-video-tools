# dgvt: notes for agents

## Where design values come from

Deepgram's design system (github.com/deepgram/design-system) is the source of truth for colors, type,
radius, shadow and motion. dgvt reads it through the brand kit, never directly:

1. **Take the value from the design system first.** Its tokens are pinned in
   `brand-kit/design-system/tokens.css` and load in every template through
   `motion/templates/assets/kit.css` (`--dg-color-*`, `--dg-typography-*`, `--dg-motion-easing-*`).
   The gallery and builder pages get the same file from `tools/configurator.py`.
2. **Use a brand kit value only where the design system has none.** Brand colors, the glass card,
   fonts, the logo and textures come from `brand-kit/tokens/tokens.toml`, through
   `motion/templates/assets/tokens/colors.css` and `dgvt.config`.
3. **Keep a dgvt value only for what is video-specific.** That covers frame sizes, durations,
   card padding and the smoked under-layer that stands in for blur on an alpha render. Write a comment
   next to the value saying where it came from.

Never paste a hex, weight, line height or easing curve into a template when a variable carries it.
Never edit `brand-kit/` here: change the brand kit in its own repo, release a tag, then move the
submodule to that tag. The one deliberate exception is link text, which stays fuchsia instead of the
design system's blue (Sam, 2026-12-11).
