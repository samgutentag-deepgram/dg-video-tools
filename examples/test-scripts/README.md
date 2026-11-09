# Test scripts

Four short scripts to record so the new graphics have real footage to sit on. None of them is
about a product. Each opens with a table of the graphics it calls for, and every graphic is
also a `[CUE · ...]` line in the script, so it shows up on the placeholder cards and the prompter.

| Script | Length | Shoots | Tests |
|---|---|---|---|
| [T0 The whole kit in one take](T0-kit-sampler.md) | ~2:00 | face cam, one sitting | nearly everything: start here |
| [T1 Three checks before I ship a demo](T1-ship-ready-demos.md) | ~2:00 | face cam, a little terminal | intro, name and link lower thirds, chapter cards, transitions, tip, stat and quote pop-overs, end screen |
| [T2 Time any API call with curl](T2-time-any-api-call.md) | ~1:40 | terminal, a little face cam | terminal intro, one-liner and docs pop-overs, word-board B-roll, big number, before and after, warning |
| [T3 One curl flag](T3-short-one-curl-flag.md) | ~0:35 | 9:16, face cam and terminal | captions, progress bar, code card, vertical lower third, follow nudge |

Run one through the pipeline like any other script:

    python3 -m svt plan examples/test-scripts/T2-time-any-api-call.md -o t2.shotlist.toml
    # set [video] out, then for the B-roll section add:
    #   [beat.collage]
    #   words = ["DNS", "connect", "first byte", "total"]
    #   hero = 3
    python3 -m svt render t2.shotlist.toml
    python3 -m svt build t2.shotlist.toml

T2 and T3 run real commands against example.com, so the numbers on screen are your own.
