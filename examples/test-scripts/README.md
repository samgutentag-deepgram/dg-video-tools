# Test scripts

A few short scripts to record so the new graphics have real footage to sit on. None of them is
about a product. Each opens with a table of the graphics it calls for, and every graphic is
also a `[CUE · ...]` line in the script, so it shows up on the placeholder cards and the prompter.

| Script | Length | Shoots | Tests |
|---|---|---|---|
| [Every graphic, take two](every-graphic-take-two.md) | ~4:30 | face cam, one sitting | every 16:9 template after Mac's design review (2026-12-08), each with its own callout line |
| [Every graphic, take two, standing up](every-graphic-take-two-vertical.md) | ~2:30 | 9:16, face cam and terminal | every 9:16 template after Mac's design review, each with its own callout line |
| [Every graphic, one video](everything.md) | ~3:30 | face cam, one sitting | every 16:9 template in the gallery |
| [Every graphic, one short](everything-vertical.md) | ~1:40 | 9:16, face cam and terminal | every 9:16 template: headline, progress bar, all three caption styles, all four layouts, centered cards, follow nudge |
| [The whole kit in one take](kit-sampler.md) | ~2:00 | face cam, one sitting | nearly everything: start here |
| [Three checks before I ship a demo](ship-ready-demos.md) | ~2:00 | face cam, a little terminal | intro, name and link lower thirds, chapter cards, tip, stat and quote pop-overs, end screen |
| [Time any API call with curl](curl-timing.md) | ~1:40 | terminal, a little face cam | terminal intro, one-liner and docs pop-overs, word-board B-roll, big number, before and after, warning |
| [One curl flag](one-curl-flag.md) | ~0:35 | 9:16, face cam and terminal | captions, progress bar, code card, vertical lower third, follow nudge |

Run one through the pipeline like any other script:

    python3 -m dgvt plan examples/test-scripts/curl-timing.md -o curl.shotlist.toml
    # set [video] out, then for the B-roll section add:
    #   [beat.collage]
    #   words = ["DNS", "connect", "first byte", "total"]
    #   hero = 3
    python3 -m dgvt render curl.shotlist.toml
    python3 -m dgvt build curl.shotlist.toml

The curl timing and one curl flag scripts run real commands against example.com, so the numbers on screen are your own.
