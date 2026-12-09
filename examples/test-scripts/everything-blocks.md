# Script: every graphic, one video

The cue block copy of `everything.md`: the same video, with every cue written as a fenced `cue`
block. Each block keeps the one-line cue it replaced as a `# was:` comment. Rebuild this file with
`python3 -m svt.convert_cues --note examples/test-scripts/everything.md`.

~3:30 · face cam all the way · any day, one sitting
For: one recording that uses every 16:9 graphic in the motion templates, so a single cut tests
them all. The script talks about the graphics themselves, so every line has a reason for its
graphic to appear. Read it straight through and leave a quiet beat at each [PLAY]: that is where
a voice clip plays in the edit. The cues tell the edit what goes where, not you.
Then cut the 30 second short from "Voices" to test the 9:16 pieces: the glass pill headline,
captions, the progress bar, the vertical voice pill and the follow nudge.

Graphics this script calls for, in order:

| Where | Graphic |
|---|---|
| Cold open | intro: title card |
| Hello | lower third: name, then lower third: topic |
| Each part | chapter card: 01 Commands, 02 Advice, 03 Voices, 04 Numbers, 05 Odds and ends |
| Between parts | transition: felt wipe, then stone fall (svt alternates them) |
| Commands | lower third: terminal tag, pop-overs: terminal one-liner, link card |
| Advice | pop-overs: docs callout, tip, warning, quote; showcase insert (full screen, face blurred behind) |
| Voices | pop-over: voice card, voice pill, waveform with captions |
| Numbers | pop-over: stat, big number, before and after (side band) |
| Odds and ends | lower third: link; showcase: screenshot, then video clip; waveform (no captions); before and after (centered); thumbnail; the official launch-event bumper |
| No footage | word-board B-roll: "felt", "glass", "paper", "grain"; hero "glass" |
| Closer | outro, end-screen mode |

Not in this cut, by design: the three caption styles (outline, glass, pill), the follow nudge
and the shorts progress bar. They are 9:16 only, so they come from shorts cut out of this same
take: one short per caption style.

---

## [P] Cold open · 0:00-0:07 · 15 words

**Cue:** to camera

**Prompter:**

> this video uses every graphic I have, start to finish. it takes about three minutes.
```cue intro
# was: [CUE · intro bumper]
type: title-card
```

## [B] Hello · 0:07-0:20 · 19 words

**Cue:** to camera

**Spoken:**

> hi, I'm Sam.
```cue lower-third
# was: [CUE · lower third: name]
type: glass-card
```
> I make developer videos at Deepgram, and this one exists to test my own graphics kit.
```cue lower-third
# was: [CUE · lower third: topic, "Every graphic, one video"]
type: glass-card
kind: tag
name: Every graphic, one video
title: This video
company: ""
```

## [B] Commands · 0:20-0:45 · 45 words

**Cue:** to camera

**Spoken:**

```cue extra
# was: [CUE · chapter card: 01 Commands]
type: chapter-card
number: 01
label: Chapter
title: Commands
```
> part one is commands. when I want you to type something, it shows up low on the screen
```cue lower-third
# was: [CUE · lower third: terminal tag, "pip install deepgram-sdk"]
type: glass-card
kind: tag
name: pip install deepgram-sdk
title: Run this
company: ""
```
> or as a little terminal with what it prints.
```cue popover
# was: [CUE · pop-over: terminal one-liner, "python3 --version"]
type: terminal-oneliner
command: python3 --version
output: ""
window_title: zsh
chip: ""
```
> and when I say a link out loud, like the repo for this kit, a card shows it.
```cue popover
# was: [CUE · pop-over: link card, "https://github.com/samgutentag/sam-video-tools", "sam-video-tools", "A script in, a Resolve edit out"]
type: link-card
url: https://github.com/samgutentag/sam-video-tools
site: github.com
title: sam-video-tools
description: A script in, a Resolve edit out
```

## [B] Advice · 0:45-1:26 · 67 words

**Cue:** to camera

**Spoken:**

```cue transition
# was: [CUE · transition]
```
```cue extra
# was: [CUE · chapter card: 02 Advice]
type: chapter-card
number: 02
label: Chapter
title: Advice
```
> part two is advice. when the docs say it better than I can, I put the page up.
```cue popover
# was: [CUE · pop-over: docs callout, "https://developers.deepgram.com/docs/tts-websocket", "Flush to hear it now", "Send a Flush message to get audio for the text buffered so far.", "Send a Flush message"]
type: docs-callout
breadcrumb: Docs / Docs / Tts websocket
heading: Flush to hear it now
excerpt: Send a Flush message to get audio for the text buffered so far.
highlight: Send a Flush message
url: https://developers.deepgram.com/docs/tts-websocket
```
> a tip is for the thing I wish someone had told me sooner.
```cue popover
# was: [CUE · pop-over: tip, "Name your takes before you shoot them."]
type: tip-warning
kind: tip
message: Name your takes before you shoot them.
```
> a warning is for the thing that will bite you.
```cue popover
# was: [CUE · pop-over: warning, "Never record over your only take."]
type: tip-warning
message: Never record over your only take.
```
> and a quote is for a line worth saying twice.
```cue popover
# was: [CUE · pop-over: quote, "Make it work, then make it pretty."]
type: quote-card
quote: Make it work, then make it pretty.
attribution: ""
```
> and when a screenshot or a longer quote needs the whole screen, I step back behind it.
```cue extra
# was: [CUE · showcase: quote, "Record the whole thing in one take. Let the tool find the cuts.", "the svt user guide"]
type: showcase
mode: quote
label: ""
caption: ""
quote: Record the whole thing in one take. Let the tool find the cuts.
attribution: the svt user guide
seconds: 5
```

## [B] Voices · 1:26-2:04 · 40 words

**Cue:** to camera

**Spoken:**

```cue transition
# was: [CUE · transition]
```
```cue extra
# was: [CUE · chapter card: 03 Voices]
type: chapter-card
number: 03
label: Chapter
title: Voices
```
> part three is voices. when I play a text-to-speech voice, its card comes up first. this
> one is Kai.
```cue popover
# was: [CUE · pop-over: voice card, kai]
type: voice-card
descriptor: Flux text-to-speech
```
> [PLAY · Kai reads one line]
> while a voice plays, a small label says whose it is.
```cue extra
# was: [CUE · voice pill, colin, "Colin"]
type: voice-pill
label: Colin
```
> [PLAY · Colin reads one line]
> and for a short clip, the waveform carries the captions.
```cue extra
# was: [CUE · waveform captions]
type: waveform-captions
```
> [PLAY · a short clip with its captions]

## [B] Numbers · 2:04-2:31 · 33 words

**Cue:** to camera

**Spoken:**

```cue transition
# was: [CUE · transition]
```
```cue extra
# was: [CUE · chapter card: 04 Numbers]
type: chapter-card
number: 04
label: Chapter
title: Numbers
```
> part four is numbers. a stat counts up, like the twenty templates in this video.
```cue popover
# was: [CUE · pop-over: stat, 20, "templates in this video"]
type: stat-count
value: 20
suffix: ""
label: templates in this video
```
> a big number takes over the whole screen.
```cue extra
# was: [CUE · big number, 1, "take, start to finish"]
type: kinetic-number
value: 1
suffix: ""
label: take, start to finish
```
> and a before and after shows when something got better.
```cue extra
# was: [CUE · before and after: "cut by hand", "cut by svt"]
type: before-after
before_label: Before
before_value: cut by hand
before_note: ""
after_label: After
after_value: cut by svt
after_note: ""
```

## [B] Odds and ends · 2:31-2:58 · 74 words

**Cue:** to camera

**Spoken:**

```cue transition
# was: [CUE · transition]
```
```cue extra
# was: [CUE · chapter card: 05 Odds and ends]
type: chapter-card
number: 05
label: Chapter
title: Odds and ends
```
> part five is the odds and ends. a link I want you to type goes low on the screen, like my GitHub.
```cue lower-third
# was: [CUE · lower third: link, "github.com/samgutentag"]
type: glass-card
kind: link
name: github.com/samgutentag
title: Link below
company: ""
```
> a screenshot gets the whole screen, with a label and a caption.
```cue extra
# was: [CUE · showcase: screenshot, "motion/templates/extra/showcase/samples/waveform-lab.jpg", "Waveform lab", "Every waveform style on one page"]
type: showcase
mode: image
media: motion/templates/extra/showcase/samples/waveform-lab.jpg
label: Waveform lab
caption: Every waveform style on one page
seconds: 5
```
> so does a clip from somewhere else.
```cue extra
# was: [CUE · showcase: video, "~/VideoContent/projects/2026-11-kit-sampler/source/broll/kit_B06_broll-5f0166c1.mp4", "Word board", "B-roll the kit made from four words"]
type: showcase
mode: video
media: ~/VideoContent/projects/2026-11-kit-sampler/source/broll/kit_B06_broll-5f0166c1.mp4
label: Word board
caption: B-roll the kit made from four words
seconds: 5
```
> a waveform on its own just shows the sound.
```cue extra
# was: [CUE · waveform]
type: waveform
```
> [PLAY · a short clip, no captions]
> a before and after can take the middle of the screen too.
```cue extra
# was: [CUE · before and after, centered: "three takes", "one take"]
type: before-after
side: centered
before_label: Before
before_value: three takes
before_note: ""
after_label: After
after_value: one take
after_note: ""
```
> this is the thumbnail for this video.
```cue extra
# was: [CUE · thumbnail: "Every graphic, one video", hero "graphic"]
type: thumbnail
headline: Every graphic, one video
hero: graphic
seconds: 3.5
```
> and this is the intro Deepgram made for a launch event.
```cue intro
# was: [CUE · intro: official bumper]
type: official
```

## [B] What it's made of · 2:58-3:18 · 32 words

**Cue:** b-roll · word board, no footage

**Spoken:**

> when a section has no footage, the kit makes some. it uses the same materials as the
> website: felt for the background, glass for panels, paper for labels, and a little grain.

## [P] Closer · 3:18-3:31 · 25 words

**Cue:** to camera · end screen, leave room on the right

**Prompter:**

> that's every graphic. if one of them looked wrong to you, tell me which one in the
> comments. and the next video is right here.
```cue outro
# was: [CUE · outro, end-screen mode]
type: brand-card
endscreen: 1
seconds: 12
```
