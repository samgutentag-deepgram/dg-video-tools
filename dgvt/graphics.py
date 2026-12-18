"""Graphics for an assembled cut: each [CUE · ...] line becomes a rendered template, timed to
the word Sam actually said before it.

  time_cues   where each cue lands in a real take, from the ingest transcript's word times
  spec        which motion template a cue means, and the variables to render it with
  render_all  renders every cue's template (cached by template and variables) into graphics/

The templates are video-graphics' work in motion/templates/. This file only reads their
variables and renders them with HyperFrames; it never edits them.
"""
import difflib
import hashlib
import json
import pathlib
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

from . import cueblock, paths, settings
from .media import probe

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOTION = ROOT / 'motion'
TEMPLATES = MOTION / 'templates'
FPS = '30000/1001'
# Used as is, not rendered: a template name starting with file: is a clip on disk.
# Mac's launch-event bumper, from the brand pack (brand/intro)
OFFICIAL_INTRO = 'file:' + str(pathlib.Path(__file__).resolve().parent.parent / 'brand' / 'intro' / 'Deepgram_IntroBumper_Clean.mov')
# a showcase holds the screen this long, its blur in and out included
SHOWCASE_SECONDS = 5.0
TRANSITIONS = ('transition/felt-wipe', 'transition/stone-fall')
# every lower third cue: name, topic, link and terminal tag are kinds of the one glass card
LOWER_THIRD = 'lower-third/lower-third'


def _tokens(text):
  return re.findall(r"[a-z0-9']+", text.lower().replace('’', "'"))


def _quoted(text):
  return re.findall(r'"([^"]*)"', text)


def _site(url):
  host = re.sub(r'^https?://', '', url).split('/')[0]
  return re.sub(r'^www\.', '', host)


def _handle(who):
  """The name lower third's handle row, from the presenter's handle: "@samgutentag" shows with the
  X logo, "github:samgutentag" with another site's (the follow nudge, folded in 2026-12-09)."""
  handle = str(who.get('handle') or '').strip()
  if not handle:
    return {'handle': ''}
  site, _, rest = handle.partition(':')
  if rest and site.lower() in ('x', 'github', 'youtube', 'linkedin', 'discord'):
    return {'handle': rest.strip(), 'site': site.lower()}
  return {'handle': handle, 'site': 'x'}


def _breadcrumb(url):
  path = re.sub(r'^https?://', '', url).split('/')[1:]
  words = [p.replace('-', ' ').capitalize() for p in path if p]
  return ' / '.join(['Docs'] + words[-3:]) if words else 'Docs'


def _plain_list(text):
  return [p.strip().strip('"') for p in text.split(',') if p.strip()]


def time_cues(parts, segments, words):
  """Cue offsets in seconds from the start of the section, in a real take.

  parts: the section's [[beat.part]] list (say, cue, play) from the shot list.
  segments: [(in, out)] seconds of the audio take, back to back on the timeline. A third
  value of False marks a piece from another file (a freeze) that holds no words.
  words: the clip's transcript words, [{w, start, end}].
  A cue lands where the last script word before it was heard. Cues before any words land at 0.
  """
  heard, offset = [], 0.0
  for segment in segments:
    src_in, src_out = segment[:2]
    for word in (words if len(segment) < 3 or segment[2] else []):
      if src_in <= word['start'] and word['end'] <= src_out + 0.05:
        for token in _tokens(word['w']):
          heard.append((token, offset + word['end'] - src_in, offset + word['start'] - src_in))
    offset += src_out - src_in
  length = offset
  script, cues, line_start = [], [], 0
  for part in parts:
    if part['type'] == 'say':
      line_start = len(script)
      script.extend(_tokens(part['text']))
    else:
      cues.append((len(script), line_start, part))
  matcher = difflib.SequenceMatcher(None, script, [h[0] for h in heard], autojunk=False)
  at, starts = {}, {}
  for block in matcher.get_matching_blocks():
    for i in range(block.size):
      at[block.a + i] = heard[block.b + i][1]
      starts[block.a + i] = heard[block.b + i][2]
  out = []
  for before, line, part in cues:
    if before == 0:
      seconds = 0.0
    elif before == len(script) and not holds(part):
      # nothing is said after it: show it while its own line is said, not after the section ends
      known = [i for i in starts if line <= i < before]
      seconds = starts[min(known)] if known else length * line / max(len(script), 1)
    else:
      known = [i for i in at if i < before]
      seconds = at[max(known)] if known else length * before / max(len(script), 1)
    # anchored: this take said the script word right before the cue (or the cue opens the section),
    # so the offset is a real moment in it and not a guess from another take's words
    out.append({'offset': round(min(seconds, length), 3), 'type': part['type'], 'text': part['text'],
                'anchored': before == 0 or (before - 1) in at, 'opens': before == 0})
  return out


def no_hold(part):
  """A cue block with `hold: no`: it plays over the words, so the take never pauses for it."""
  fields = cueblock.decode(part['text']) if part.get('type') == 'cue' else None
  return bool(fields) and 'hold' in fields and str(fields['hold']).strip().lower() in cueblock.NO


def holds(part):
  """A cue that wants the picture to itself after the words: a played clip, a full-screen insert.
  At the end of a section it lands after the last word, not at the start of its line."""
  low = part['text'].lower()
  if no_hold(part):
    return False
  return (part['type'] == 'play' or low.startswith(('showcase', 'thumbnail'))
          or (low.startswith('intro') and 'official' in low))


def hold_seconds(part, plays, vertical=False):
  """How long the take must stay quiet after a cue, so the graphic or clip has the moment alone.
  0 for overlays Sam talks over."""
  low = part['text'].lower()
  if part['type'] == 'play':
    clip = plays.get(part['text'])
    return probe(clip)['duration'] + 0.6 if clip else 2.0
  if part['type'] != 'cue' or no_hold(part):
    return 0.0
  if low.startswith('intro') and 'official' in low:
    return probe(OFFICIAL_INTRO[5:])['duration'] + 0.3
  if low.startswith('showcase'):
    return SHOWCASE_SECONDS - 0.5
  if low.startswith('thumbnail'):
    return 3.5
  # cards that sit beside the face (steps, comparisons, before and after) get no hold in 16:9: a
  # hold is a freeze of the face, and the face never freezes where it shows (Sam, 2026-12-15)
  if vertical and low.startswith('before and after'):
    return 3.0
  if vertical and low.startswith('steps'):
    return 4.0
  if vertical and low.startswith(('flowchart', 'comparison', 'compare')):
    return 4.0
  if vertical and low.startswith(('pop-over', 'popover', 'code card')):
    # 9:16 cards sit over the face, so they get a beat of their own
    return 2.8
  return 0.0


def _who(video):
  """The presenter for this video: dgvt init's settings, with the project's [presenter] on top.
  Every template's empty slot shows its placeholder name, so dgvt fills the presenter's own."""
  out = video.get('out')
  return settings.presenter(paths.find_root(out) if out else None)


def _media_path(value, video=None):
  """A media file a cue names. A relative path is looked for in the project folder, then next to
  the script (which may live in a content repo), then in this repo, and the first that exists
  wins; when none does, the project's path is returned so the error names where it should be."""
  path = pathlib.Path(value).expanduser()
  if path.is_absolute():
    return path
  bases = []
  out = (video or {}).get('out')
  root = paths.find_root(out) if out else None
  if root:
    bases.append(root)
    if video.get('script'):
      bases.append(paths.Project(root).resolve(video['script']).parent)
  bases.append(ROOT)
  return next((b / path for b in bases if (b / path).exists()), bases[0] / path)


def spec(cue, video, sequence):
  """(template, variables) for one cue's text, or (None, reason) when nothing renders it.
  sequence counts transitions so each one uses a different style."""
  fields = cueblock.decode(cue['text'])
  if fields is not None:
    return block_spec(fields, video, sequence)
  text = cue['text'].strip()
  kind, _, rest = text.partition(',')
  kind = kind.strip().lower()
  quoted = _quoted(text)
  low = text.lower()

  if low.startswith('intro'):
    # the title card, with the video's title unless the cue quotes one. Mac's event bumper is
    # only used when a cue asks for it by name ("intro: official bumper")
    if 'official' in low:
      return OFFICIAL_INTRO, {}
    # generated bumpers are picture only: the music comes from the bed on its own track
    return 'intro/title-card', {'title': quoted[0] if quoted else video['title'], 'kicker': '', 'music': '',
                                'logo_sting': 0}
  if low.startswith('outro'):
    # the end screen is the default; outro, centered (or short) is the centered sign-off
    centered = 1 if ('centered' in low or 'short' in low) else 0
    return 'outro/brand-card', {**settings.outro(_who(video)), 'centered': centered,
                                'music': '', 'seconds': 12 if not centered else 6}
  if low.startswith('transition'):
    return TRANSITIONS[sequence % len(TRANSITIONS)], {}
  if low.startswith('chapter card'):
    label = text.split(':', 1)[1].strip() if ':' in text else ''
    number, _, title = label.partition(' ')
    return 'extra/chapter-card', {'number': number, 'title': title or label, 'label': 'Chapter'}
  if low.startswith('lower third'):
    what = kind.split(':', 1)[1].strip() if ':' in kind else ''
    value = quoted[0] if quoted else ''
    # the glass card from Mac's design review
    if what == 'name':
      return LOWER_THIRD, {'kind': 'name', **settings.band(_who(video)), **_handle(_who(video))}
    if what == 'topic':
      return LOWER_THIRD, {'kind': 'tag', 'name': value or video['title'], 'title': 'This video', 'company': ''}
    if what == 'link':
      # the lower-third link is retired: a link is the callout card with its link row
      return 'popover/callout', {'title': _site(value), 'url': value,
                                 'message': quoted[1] if len(quoted) > 1 else value}
    if what == 'terminal tag':
      # retired: a command to run is the terminal one-liner
      return 'popover/terminal-oneliner', {'command': value, 'output': '', 'window_title': 'zsh', 'prompt': '$',
                                           'chip': ''}
    return None, f'no lower third style for "{what}"'
  if low.startswith('pop-over') or low.startswith('popover'):
    what = kind.split(':', 1)[1].strip() if ':' in kind else ''
    value = quoted[0] if quoted else ''
    if what in ('tip', 'warning', 'note', 'callout'):
      # one callout card: the cue word is its title, and a warning is the pink highlight
      title = {'warning': 'Heads up', 'callout': ''}.get(what, what.title())
      return 'popover/callout', {'title': title, 'highlight': 1 if what == 'warning' else 0,
                                 'message': value or ('Careful' if what == 'warning' else what.title())}
    if what == 'quote':
      # pop-over: quote, "the line", "optional source": the callout card with the quote marks in
      # the message and the source as its title
      line = value.strip().strip('"\u201c\u201d')
      return 'popover/callout', {'title': quoted[1] if len(quoted) > 1 else '', 'message': f'\u201c{line}\u201d'}
    if what == 'link card':
      # pop-over: link card, "url", "title": the callout card with its link row (the link card
      # folded into the callout, 2026-12-09; a description has nowhere to go and is dropped)
      if not quoted:
        return None, 'link card needs a url, like link card, "developers.deepgram.com", "Title"'
      url, title = (quoted + ['', ''])[:2]
      return 'popover/callout', {'title': _site(url), 'url': url, 'message': title or url}
    if what in ('docs callout', 'docs link'):
      # pop-over: docs callout, "url", "heading": retired 2026-12-09, now the callout card titled
      # Docs with the page as its link (the excerpt has nowhere to go and is dropped)
      if not quoted:
        return None, 'docs callout needs a url, like docs callout, "developers.deepgram.com/docs/tts", "Heading"'
      url, heading = (quoted + ['', ''])[:2]
      return 'popover/callout', {'title': 'Docs', 'url': url, 'message': heading or _breadcrumb(url)}
    if what == 'terminal one-liner':
      return 'popover/terminal-oneliner', {'command': value, 'output': '', 'window_title': 'zsh', 'prompt': '$',
                                           'chip': ''}
    if what == 'voice card':
      # pop-over: voice card, kai, "optional descriptor"
      fields = _plain_list(rest)
      if not fields:
        return None, 'voice card needs a voice name'
      variables = {'voice': fields[0].lower(), 'descriptor': value or 'Flux text-to-speech'}
      return 'popover/voice-card', variables
    if what == 'stat':
      fields = _plain_list(rest)
      number = re.match(r'([^\d]*)([\d.]+)\s*(.*)', fields[0]) if fields else None
      if not number:
        return None, 'stat needs a number'
      return 'popover/stat-count', {'value': float(number.group(2)) if '.' in number.group(2) else int(number.group(2)),
                                    'prefix': number.group(1).strip(), 'suffix': number.group(3).strip(),
                                    'label': value, 'source': ''}
    return None, f'no pop-over style for "{what}"'
  if low.startswith('voice pill'):
    # retired: voice pill, colin, "optional label" is the voice card now
    fields = _plain_list(rest)
    if not fields:
      return None, 'voice pill needs a voice name'
    variables = {'voice': fields[0].lower(), 'descriptor': 'Flux text-to-speech'}
    if quoted:
      variables['name'] = quoted[0]
    return 'popover/voice-card', variables
  if low.startswith('waveform'):
    # the clip it shows is the [PLAY] after it: render_all fills in its data and length
    # "waveform with captions" turns the caption line on (the old waveform-captions template)
    return 'extra/waveform', {'captions': 1 if 'caption' in low else 0}
  if low.startswith('showcase'):
    what = kind.split(':', 1)[1].strip() if ':' in kind else ''
    if what == 'quote':
      # the full-frame quote over dimmed footage (Mac's design review, frame 13)
      quote, attribution = (quoted + ['', ''])[:2]
      return 'popover/quote-card', {'quote': quote, 'attribution': attribution,
                                    'seconds': SHOWCASE_SECONDS}
    if what in ('screenshot', 'image', 'video', 'clip'):
      if not quoted:
        return None, f'showcase {what} needs a file path'
      media, label, caption = (quoted + ['', '', ''])[:3]
      path = _media_path(media, video)
      if not path.is_file():
        return None, f'showcase file not found: {path}'
      return 'extra/showcase', {'mode': 'image' if what in ('screenshot', 'image') else 'video',
                                'media': str(path), 'label': label, 'caption': caption,
                                'seconds': SHOWCASE_SECONDS}
    return None, f'no showcase style for "{what}"'
  if low.startswith('thumbnail'):
    # never the cutout of Sam: in a video it reads as a fake green screen
    hero = re.search(r'hero\s+"([^"]*)"', text)
    return 'extra/thumbnail', {'headline': quoted[0] if quoted else video['title'],
                               'hero': hero.group(1) if hero else '', 'tag': '', 'seconds': 3.5,
                               'photo': ''}
  if low.startswith('big number') or low.startswith('big text'):
    # big text: any words, not only a number (big number is the older name)
    fields = _plain_list(rest)
    value = fields[0] if fields else ''
    if not value:
      return None, 'big text needs a value'
    label = quoted[0] if quoted else (fields[1] if len(fields) > 1 else '')
    return 'extra/big-text', {'value': value, 'suffix': '', 'label': label,
                                    'source': ''}
  if low.startswith('before and after'):
    pair = quoted if len(quoted) >= 2 else _plain_list(text.split(':', 1)[1] if ':' in text else '')
    if len(pair) < 2:
      return None, 'before and after needs two values'
    # two steps in a row, labeled Before and After (before and after folded into steps, 2026-12-09)
    variables = {'direction': 'horizontal', 'steps': f'{pair[0]}|{pair[1]}', 'labels': 'Before|After',
                 'notes': '', 'top': BEFORE_AFTER_TOP, 'bottom': PLAYER_CONTROLS_TOP}
    if 'centered' in low:
      # x -1: centered across, and schedule leaves it there
      variables['x'] = -1
    return 'extra/steps', variables
  if low.startswith('flowchart'):
    # flowchart: "problem", "left option", "right option", "left result", "right result"
    # (the results are optional): a decision tree, full frame
    parts = quoted if quoted else _plain_list(text.split(':', 1)[1] if ':' in text else '')
    if len(parts) < 3:
      return None, 'flowchart needs a problem and two options'
    problem, left, right, left_result, right_result = (parts + ['', ''])[:5]
    return 'extra/flowchart', {'problem': problem, 'left': left, 'right': right, 'left_result': left_result,
                               'right_result': right_result, 'left_eyebrow': '', 'right_eyebrow': ''}
  if low.startswith('comparison') or low.startswith('compare'):
    # comparison: "Before: three takes | cut by hand", "After: one take | dgvt finds the cuts"
    if len(quoted) < 2:
      return None, 'comparison needs two quoted columns, like "Before: a | b", "After: c | d"'
    cols = []
    for column in quoted[:2]:
      title, _, items = column.partition(':')
      if not items.strip():
        return None, f'comparison column "{column}" needs a title, a colon, then items split by |'
      cols.append((title.strip(), '|'.join(i.strip() for i in items.split('|') if i.strip())))
    return 'extra/comparison', {'left_title': cols[0][0], 'left_items': cols[0][1],
                                'right_title': cols[1][0], 'right_items': cols[1][1]}
  if low.startswith('steps'):
    # steps: "record", "transcribe", "cut": two to four cards top to bottom, left side
    items = quoted if quoted else _plain_list(text.split(':', 1)[1] if ':' in text else '')
    if len(items) < 2:
      return None, 'steps needs two to four steps'
    return 'extra/steps', {'steps': '|'.join(items[:4]), 'notes': ''}
  return None, 'no template for this cue'


# What dgvt fills in a block that leaves these out: the same values the one-line cues use.
def _block_fills(template, video):
  if template == 'intro/title-card':
    return {'title': video['title'], 'kicker': '', 'music': '', 'logo_sting': 0}
  if template == 'outro/brand-card':
    return {**settings.outro(_who(video)), 'music': ''}
  if template == 'extra/thumbnail':
    # never the cutout of Sam: in a video it reads as a fake green screen
    return {'headline': video['title'], 'photo': ''}
  if template == LOWER_THIRD:
    return {**settings.band(_who(video)), **_handle(_who(video))}
  return {}


def block_spec(fields, video, sequence):
  """(template, variables) for a fenced cue block (dgvt/cueblock.py)."""
  try:
    template, variables, place = cueblock.resolve(fields)
  except cueblock.BlockError as error:
    return None, str(error)
  if template == 'intro/official':
    return OFFICIAL_INTRO, {}
  if template == 'transition':
    return TRANSITIONS[sequence % len(TRANSITIONS)], {}
  variables = {**_block_fills(template, video), **variables}
  for key in ('media', 'backdrop'):
    if variables.get(key):
      variables[key] = str(_media_path(variables[key], video))
  if place['side'] == 'centered' and template.startswith(cueblock.SIDED):
    if template == 'extra/steps':
      variables.update(x=-1, direction='horizontal')
    else:
      width = variables.get('width') or POPOVER_WIDTH
      variables.update(x=round((1920 - width) / 2), width=width)
  return template, variables


def placement(cue):
  """A block's side and delay ({'side': ..., 'at': seconds}); a one-line cue has neither."""
  fields = cueblock.decode(cue['text'])
  if fields is None:
    return {'side': '', 'at': 0.0}
  try:
    return cueblock.resolve(fields)[2]
  except cueblock.BlockError:
    return {'side': '', 'at': 0.0}


# The face guide's box (brand/obs/face-safe-area.png) spans x 655 to 1335 of 1920, and the 5%
# action-safe edge is 96 px. A cue block with side: left or right puts its card in the clear band
# on that side; without one, a card keeps Mac's spot for it (see schedule).
POPOVER_WIDTH = 440
# the top of YouTube's player controls on a 1080 px frame: a before-and-after row sits on it
PLAYER_CONTROLS_TOP = 960
# and the top of the lower band that row is centered in, so it sits under the face like Mac's review
BEFORE_AFTER_TOP = 600
POPOVER_SIDES = ({'x': 1920 - 96 - POPOVER_WIDTH, 'width': POPOVER_WIDTH},
                 {'x': 96, 'width': POPOVER_WIDTH})
# Overlays that take a side band: pop-overs, and steps stacked top to bottom.
SIDE_OVERLAYS = ('popover/', 'extra/steps')
# Templates that take prop_seed: auto props, picked per graphic. Mac's design review dropped the
# props from the cards and the outro; only these two still carry them.
PROPPED = ('transition/stone-fall',)
# Graphics that fill the frame: nothing that needs Sam's face sits over them.
FULL_FRAME = ('extra/chapter-card', 'extra/big-text', 'extra/flowchart', 'extra/comparison', 'transition/', 'extra/showcase', 'extra/thumbnail',
              OFFICIAL_INTRO)
# One felt texture for every full-frame graphic in a video, so a transition into a chapter
# card doesn't snap between two colors. [video] texture in the shot list picks it; the default
# changes from video to video.
TEXTURES = [f'{image}-{color}' for color in ('pink', 'teal', 'amber', 'green', 'rose') for image in 'abcd']


def video_texture(video):
  """The shot list's [video] texture, else one picked from the video id, so each video
  gets its own felt and a rerun of the same video keeps it."""
  if video.get('texture'):
    return video['texture']
  return TEXTURES[int(hashlib.sha1(video['id'].encode()).hexdigest(), 16) % len(TEXTURES)]
# Graphics that are their own stretch of the timeline, not an overlay.
BUMPERS = {'intro/title-card': 'opener', OFFICIAL_INTRO: 'opener', 'outro/brand-card': 'closer'}

# The logo bug rides its own track for the whole 16:9 cut (Sam, 2026-12-17), so the graphics under it
# leave theirs off. These show a logo of their own (the title card, the official intro, the end card)
# or need the off-black one on a light edge (the showcase): they keep it, and the track gaps over them.
OWN_LOGO = (*BUMPERS, 'extra/showcase')
LOGO_BUG = 'internal/logo-bug'


def own_logo(template):
  return template in OWN_LOGO


def logo_bug_still(out_dir):
  """The logo bug alone on a transparent 1920x1080 PNG, from the kit, so its spot never drifts
  from the one the graphics used."""
  mov, _ = render_one(LOGO_BUG, {}, out_dir)
  png = mov.with_suffix('.png')
  if not png.is_file():
    tmp = png.with_suffix('.part.png')
    result = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '1.0', '-i', str(mov), '-frames:v', '1',
                             '-pix_fmt', 'rgba', str(tmp)], capture_output=True, text=True)
    if result.returncode != 0 or not tmp.is_file():
      raise RuntimeError(f'no logo bug still from {mov.name}: {result.stderr.strip()[-300:]}')
    tmp.rename(png)
  return png


# Templates rendered with their sample text: the cue names the graphic but not its words.
NEEDS_TEXT = set()


def _composition(template):
  """'popover/tip-warning/vertical.html' -> (its folder, 'vertical.html'); a plain name -> (folder, None)."""
  if template.endswith('.html'):
    path = TEMPLATES / template
    return path.parent, path.name
  return TEMPLATES / template, None


def _link_media(variables, folder):
  """A file outside the template (a screenshot, a clip, a voice's waveform data) is linked into
  <template>/media/ and passed as media/<name>: the render only serves the template's own folder.
  The same rule as motion/templates/tools/render.py, whose media/ folders are gitignored."""
  out = {}
  for key, value in variables.items():
    if isinstance(value, str) and value.startswith(('/', '~')) and pathlib.Path(value).expanduser().is_file():
      source = pathlib.Path(value).expanduser().resolve()
      media = folder / 'media'
      media.mkdir(exist_ok=True)
      link = media / f'{hashlib.sha1(str(source).encode()).hexdigest()[:10]}{source.suffix.lower()}'
      if not link.exists():
        link.symlink_to(source)
      value = f'media/{link.name}'
    out[key] = value
  return out


def _template_digest(template):
  folder, _ = _composition(template)
  parts = [template]
  # the template's own files, plus the kit every template shares
  shared = [TEMPLATES / 'assets' / 'kit.js', TEMPLATES / 'assets' / 'kit.css']
  for path in sorted(folder.glob('*')) + shared:
    if path.is_file():
      parts.append(f'{path.name}:{path.stat().st_mtime_ns}')
  return parts


def _purge_frame_cache():
  """HyperFrames keeps the frames it pulls from a <video> in $TMPDIR. macOS clears old files
  there but leaves the folder and its .hf-complete mark, so HyperFrames trusts an empty entry
  and fails with 'captured 0 of expected N frames'. Drop those entries. True if any went."""
  import os
  import shutil
  import tempfile
  root = pathlib.Path(tempfile.gettempdir()) / f'hyperframes-extract-cache-{os.getuid()}'
  stale = [d for d in root.glob('hfcache-*') if (d / '.hf-complete').is_file()
           and not any(f.name != '.hf-complete' for f in d.iterdir())] if root.is_dir() else []
  for folder in stale:
    shutil.rmtree(folder, ignore_errors=True)
  return bool(stale)


def render_one(template, variables, out_dir, resolution=None):
  """resolution: a hyperframes preset such as '4k', drawn at a higher pixel density from the same layout."""
  if template.startswith('file:'):
    path = pathlib.Path(template[5:])
    if not path.is_file():
      raise RuntimeError(f'missing clip {path}')
    return path, False
  folder, composition = _composition(template)
  # the frame rate is part of the name (a 29.97 render does not stand in for 23.976), except at the
  # long-standing default, so renders made before this keep their names
  key = [_template_digest(template), variables] + ([FPS] if FPS != '30000/1001' else []) + ([resolution] if resolution else [])
  digest = hashlib.sha1(json.dumps(key, sort_keys=True).encode()).hexdigest()[:10]
  out = out_dir / f'{template.replace("/", "-").replace(".html", "")}-{digest}.mov'
  if out.is_file():
    return out, False
  variables = _link_media(variables, folder)
  tmp = out.with_suffix('.part.mov')
  cmd = ['npx', 'hyperframes', 'render', str(folder), '--format', 'mov', '--fps', FPS,
         '--quiet', '-o', str(tmp)]
  if composition:
    cmd += ['-c', composition]
  if resolution:
    cmd += ['--resolution', resolution]
  if variables:
    cmd += ['--variables', json.dumps(variables)]
  result = subprocess.run(cmd, cwd=MOTION, capture_output=True, text=True)
  if result.returncode != 0 and 'captured 0 of expected' in (result.stderr + result.stdout) and _purge_frame_cache():
    result = subprocess.run(cmd, cwd=MOTION, capture_output=True, text=True)
  if result.returncode != 0 or not tmp.is_file():
    raise RuntimeError(f'{template} did not render: {(result.stderr or result.stdout).strip()[-400:]}')
  tmp.rename(out)
  return out, True


def _declared(template):
  """The variable ids a template's composition declares."""
  if template.startswith('file:'):
    return set()
  folder, composition = _composition(template)
  html = (folder / (composition or 'index.html')).read_text()
  match = re.search(r"data-composition-variables='(.*?)'>", html, re.S)
  return {v['id'] for v in json.loads(match.group(1))} if match else set()


def planned_seconds(template, variables):
  """How long a template runs: its `seconds` variable, as given or as the template's default."""
  if 'seconds' in variables:
    return float(variables['seconds'])
  if template.startswith('file:'):
    return probe(template[5:])['duration']
  folder, composition = _composition(template)
  html = (folder / (composition or 'index.html')).read_text()
  match = re.search(r"data-composition-variables='(.*?)'>", html, re.S)
  defaults = {v['id']: v.get('default') for v in json.loads(match.group(1))} if match else {}
  return float(defaults.get('seconds') or 5)


# Mac's design review puts every card over footage in one of two spots: bottom-left (lower thirds,
# tip and warning, link, docs, the quote card, before and after) or top-right (these).
TOP_RIGHT = ('popover/terminal-oneliner', 'popover/stat-count', 'popover/voice-card')
SPOTS = ('bottom-left', 'top-right')


def _full_frame(entry):
  """Full-frame graphics, and the quote in its full layout (the frame dimmed under the quote)."""
  if entry['template'] == 'popover/quote-card':
    return True
  return entry['template'].startswith(FULL_FRAME)


def schedule(beat, length):
  """Move a section's overlays so each one is readable and none covers another.

  Cards wait for a full-frame graphic to finish. Each card keeps Mac's spot for it (the
  template's default position), and cards that share a spot take turns. A cue block that
  names a side gets the narrow band beside the face instead. Nothing runs past the end of
  its section."""
  full = [(e['offset'], e['offset'] + e['planned']) for e in beat['graphics'] if _full_frame(e)]
  free = {spot: 0.0 for spot in SPOTS}
  for entry in sorted(beat['graphics'], key=lambda e: e['offset']):
    kind = entry['template']
    if (not kind.startswith(('lower-third/',) + SIDE_OVERLAYS) or _full_frame(entry)
        or entry['vars'].get('x') == -1 or entry.get('side') == 'centered'):
      continue
    begin = entry['offset']
    for start, end in full:
      if start - 0.2 < begin < end:
        begin = end + 0.3
    side = {'right': 0, 'left': 1}.get(entry.get('side', ''))
    if side is not None:
      # a block that names a side gets the narrow band beside the face, and shares that band's spot
      spot = ('top-right', 'bottom-left')[side]
      entry['vars'] = dict(entry['vars'], **POPOVER_SIDES[side])
      if kind == 'extra/steps':
        # a row does not fit the band: the steps stack instead
        entry['vars']['direction'] = 'vertical'
      if kind == 'popover/voice-card':
        # no width setting: the website card is 432 px at scale 1, already the band's width
        entry['vars'].pop('width')
    else:
      # the template's own default is Mac's spot for it, so dgvt leaves x and width alone
      spot = 'top-right' if kind in TOP_RIGHT else 'bottom-left'
    begin = max(begin, free[spot])
    seconds = entry['planned']
    # stop before the section ends, or before a full-frame graphic would cover it
    stop = min([length] + [start for start, _ in full if start > begin + 0.5])
    if begin + seconds > stop:
      seconds = max(2.5, stop - begin)
      begin = min(begin, max(0.0, stop - seconds))
      entry['vars'] = dict(entry['vars'], seconds=round(seconds, 2))
    entry['offset'] = begin
    free[spot] = begin + seconds + 0.2


# the voice card comes in this long before its [PLAY] clip, so it has settled when the voice starts
VOICE_LEAD = 1.0

# the waveform card starts this long before its [PLAY] clip, so it is in before the voice; the
# template places it top right (Mac's design review) and starts the bars after lead_seconds
WAVEFORM_LEAD = 0.4


def _voice_files(clip):
  """The waveform data and transcript dgvt writes next to a played clip (see play_files)."""
  clip = pathlib.Path(clip)
  return clip.with_suffix('.json'), clip.with_suffix('.transcript.json')


def render_all(plan, video, out_dir, fps, plays=None, source_at=None):
  """Fill beat['graphics'] for every cue a template can render, timed and placed, and
  render them. Fill beat['sounds'] with each [PLAY] clip and the audio of an inserted bumper.
  plays: {[PLAY] text: clip path}. source_at(beat, seconds): (take file, seconds into it), for
  a showcase that blurs the real picture behind it. Returns (jobs, fresh renders, skipped cues)."""
  plays = plays or {}
  out_dir.mkdir(parents=True, exist_ok=True)
  jobs, skipped, transitions = [], [], 0
  for beat in plan['beats']:
    beat['graphics'], beat['sounds'] = [], []
    cues = beat.get('cues', [])
    # clips cued at the same moment play one after another, not on top of each other; done first so
    # a waveform or voice card before the second clip lines up with where that clip now plays
    busy = 0.0
    for index, cue in enumerate(cues):
      if cue['type'] == 'play' and cue['text'] in plays:
        at = max(cue['offset'] + 0.3, busy + 0.4 if busy else 0.0)
        busy = at + probe(plays[cue['text']])['duration']
        cues[index] = dict(cue, offset=at - 0.3)
    for index, cue in enumerate(cues):
      if cue['type'] == 'play':
        if cue['text'] in plays:
          beat['sounds'].append({'file': str(plays[cue['text']]), 'offset': cue['offset'] + 0.3})
        else:
          skipped.append((beat['id'], cue['text'], 'no clip for this [PLAY] in the shot list [plays]'))
        continue
      if cue['type'] != 'cue':
        continue
      template, variables = spec(cue, video, transitions)
      if template is None:
        skipped.append((beat['id'], cue['text'], variables))
        continue
      if template.startswith('extra/waveform'):
        clip = next((plays.get(c['text']) for c in cues[index + 1:] if c['type'] == 'play'), None)
        if not clip:
          skipped.append((beat['id'], cue['text'], 'a waveform needs a [PLAY] with a clip after it'))
          continue
        data, words = _voice_files(clip)
        captions = int(variables.get('captions') or 0) == 1
        if not data.is_file() or (captions and not words.is_file()):
          skipped.append((beat['id'], cue['text'], f'no waveform data next to {clip} (dgvt voices writes it)'))
          continue
        play_at = next(c['offset'] for c in cues[index + 1:] if c['type'] == 'play') + 0.3
        variables = dict(variables, data=str(data), audio='', lead_seconds=WAVEFORM_LEAD,
                         seconds=round(probe(clip)['duration'] + 0.8, 2))
        if captions:
          variables.update(words=str(words))
        cue = dict(cue, offset=max(0.0, play_at - WAVEFORM_LEAD))
      if template == 'popover/voice-card':
        # a [PLAY] after the card: the card comes in VOICE_LEAD before the clip and its timeline bar
        # fills over exactly the clip's length
        play = next((c for c in cues[index + 1:] if c['type'] == 'play'), None)
        clip = plays.get(play['text']) if play else None
        if clip:
          length = probe(clip)['duration']
          play_at = play['offset'] + 0.3
          variables = dict(variables, clip_start=VOICE_LEAD, clip_seconds=round(length, 2),
                           seconds=round(VOICE_LEAD + length + 0.8, 2))
          cue = dict(cue, offset=max(0.0, play_at - VOICE_LEAD))
      if template == 'extra/showcase' and source_at:
        backdrop = source_at(beat, cue['offset'])
        if backdrop:
          variables = dict(variables, backdrop=backdrop[0], backdrop_start=round(backdrop[1], 3))
      if template == OFFICIAL_INTRO:
        beat['sounds'].append({'file': template[5:], 'offset': cue['offset']})
      if template.startswith('transition/'):
        transitions += 1
      # each full-frame template carries the design review's color (fuchsia intro and outro, green
      # chapters); only a texture set in the shot list's [video] table replaces it
      if ((template.startswith(FULL_FRAME) or template in BUMPERS) and not template.startswith('file:')
          and template != 'extra/showcase' and video.get('texture')):
        variables = {'texture': video['texture'], **variables}
      if template.startswith(PROPPED):
        # a different prop per graphic, the same ones on every rerun of this video
        seed = int(hashlib.sha1(f'{video["id"]}|{beat["id"]}|{cue["text"]}'.encode()).hexdigest(), 16) % 1000
        variables = {'prop_seed': seed, **variables}
      if not own_logo(template) and not template.startswith('file:') and 'logo_bug' in _declared(template):
        variables = dict(variables, logo_bug=0)
      place = placement(cue)
      entry = {'template': template, 'vars': variables, 'offset': max(0.0, cue['offset'] + place['at']),
               'text': cue['text'], 'side': place['side'], 'planned': planned_seconds(template, variables)}
      if template.startswith('transition/'):
        # centered on the cut, so half of it can sit in the section before
        entry['offset'] -= entry['planned'] / 2
      elif template.startswith(FULL_FRAME) and template != 'extra/showcase':
        # a full-frame card that starts while a transition covers the frame dissolves in over
        # it, finishing before the transition ends: a hard cut between the two felts jumps
        wipe = next((g for g in beat['graphics'] if g['template'].startswith('transition/')
                     and g['offset'] <= entry['offset'] < g['offset'] + g['planned']), None)
        if wipe and 'fade_in' in _declared(template):
          left = wipe['offset'] + wipe['planned'] - entry['offset']
          entry['vars'] = dict(entry['vars'], fade_in=round(max(0.15, min(0.4, left - 0.1)), 2))
      beat['graphics'].append(entry)
      jobs.append(entry)
    schedule(beat, float(beat['frames'] / fps))
  fresh = 0
  with ThreadPoolExecutor(max_workers=3) as pool:
    results = list(pool.map(lambda e: render_one(e['template'], e['vars'], out_dir), jobs))
  for entry, (path, new) in zip(jobs, results):
    entry['file'] = str(path)
    entry['seconds'] = probe(path)['duration']
    fresh += new
  return jobs, fresh, skipped
