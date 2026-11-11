# Script: graphics test: Time any API call with curl

~1:40 · screen first, a little face cam · any day
For: graphics test. Exercises the screen kit: the terminal intro, a terminal one-liner pop-over,
a docs callout, a big number, a before and after, a warning, and one section with no footage
that gets the word-board B-roll.
Code on screen: just a terminal. Every command below is real and runs against any public URL.

Graphics this script calls for, in order:

| Where | Graphic | What goes in it |
|---|---|---|
| Cold open | intro bumper, terminal style | command `curl -w @timing.txt example.com`, title "Time any API call" |
| The one flag | pop-over: terminal one-liner | `curl -o /dev/null -s -w '%{time_total}\n' https://example.com` |
| The one flag | pop-over: docs link | curl.se/docs/manpage.html, "-w, --write-out" |
| What the numbers mean | B-roll word board (no footage) | words "DNS", "connect", "first byte", "total"; hero "first byte" |
| Compare | big number | 0.41 s down to 0.12 s |
| Compare | before and after | "cold" vs "warm" |
| Gotcha | pop-over: warning | "Run it more than once. The first call pays for DNS and TLS." |
| Closer | outro, short | |

---

## [P] Cold open · 0:00-0:08 · 18 words

**Cue:** screen · terminal

**Prompter:**

> you don't need a monitoring tool to know how slow an api call is. curl already tells you.
> [CUE · intro bumper, terminal style]

## [B] The one flag · 0:08-0:35 · 55 words

**Cue:** screen · terminal

**Spoken:**

> the flag is dash w, write out. you give it a format string, and curl fills in the timings
> after the request finishes.
> [PLAY · curl -o /dev/null -s -w '%{time_total}\n' https://example.com]
> [CUE · pop-over: terminal one-liner]
> dash o dev null throws the body away, dash s keeps it quiet, and what's left is one number.
> that's the total time, in seconds. every variable is on the man page.
> [CUE · pop-over: docs link]

## [B] What the numbers mean · 0:35-1:00 · 62 words

**Cue:** b-roll · word board, no footage

**Spoken:**

> total is the sum of a few steps. first the name lookup, that's DNS. then the connection,
> and the TLS handshake if it's https. then the server thinks, and the first byte comes back.
> that first byte is the one I care about most, because that's when your user stops staring
> at nothing. then the rest of the body, and you're done.

## [B] Compare · 1:00-1:22 · 42 words

**Cue:** screen · terminal

**Spoken:**

> [PLAY · curl -o /dev/null -s -w 'dns %{time_namelookup}\nfirst byte %{time_starttransfer}\ntotal %{time_total}\n' https://example.com]
> run it twice and watch it change.
> [CUE · big number]
> the first call took about four tenths
> of a second. the second one, about a tenth.
> [CUE · before and after: cold, warm]
> it's the
> same request to the same server. the difference is everything the first call had to set up.

## [B] Gotcha · 1:22-1:34 · 26 words

**Cue:** to camera

**Spoken:**

> here's the gotcha: never trust one run.
> [CUE · pop-over: warning]
> the first call pays for DNS
> and the handshake. run it five times and look at the middle one.

## [P] Closer · 1:34-1:42 · 17 words

**Cue:** to camera

**Prompter:**

> with one flag, you know where the time goes. the format file I use is linked below.
> [CUE · outro, short]
