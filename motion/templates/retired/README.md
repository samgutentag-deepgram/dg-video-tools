# Retired templates

Moved here on 2026-11-10 when the templates were rebuilt from the official Speak 2026 files
(Mac's Figma library and videos in ~/VideoContent/brand-official). They are kept so the change can
be undone with `git mv`; they are not rendered, not in previews.json and not in the gallery.

| Retired | Replaced by |
|---|---|
| lower-third/glass-bar, glass-terminal-tag, paper-label, paper-stack, photo-circle, waveform-chip | lower-third/lower-third (by way of speak-band, itself retired 2026-12-09) |
| intro/glass-terminal, paper-wave, stone-shapes, type-stack | intro/title-card (was glass-title) |
| transition/paper-sheets, glass-sweep, waveform-rise, felt-iris | transition/felt-wipe and transition/stone-fall |
| extra/voice-pill (2026-12-09) | popover/voice-card (it had become the same card) |
| popover/link-card (2026-12-09) | popover/callout (the link is an optional row) |
| popover/docs-callout (2026-12-09) | popover/callout titled Docs, with the page as its link |
| extra/waveform-captions (2026-12-09) | extra/waveform with captions = 1 |
| lower-third/follow-nudge (2026-12-09) | lower-third/lower-third, its handle row |
| extra/before-after (2026-12-09) | extra/steps, two steps in a row (direction horizontal, labels Before and After) |
| extra/shorts-progress (2026-12-09) | nothing: shorts no longer get a progress bar |

Their `assets` links point one level too shallow from here; move a template back to its category
before rendering it.
| lower-third/speak-band (2026-12-09) | lower-third/lower-third (Speak event only; the name, title and company carry over) |
