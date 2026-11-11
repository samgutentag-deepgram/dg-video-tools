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

from .media import probe

MOTION = pathlib.Path(__file__).resolve().parent.parent / 'motion'
TEMPLATES = MOTION / 'templates'
FPS = '30000/1001'
# Used as is, not rendered: a template name starting with file: is a clip on disk.
OFFICIAL_INTRO = 'file:' + str(pathlib.Path.home() / 'VideoContent/brand-official/02-speak-intro-bumper/Deepgram_IntroBumper_Clean.mov')
TRANSITIONS = ('transition/felt-wipe', 'transition/stone-fall')


def _tokens(text):
  return re.findall(r"[a-z0-9']+", text.lower().replace('’', "'"))


def _quoted(text):
  return re.findall(r'"([^"]*)"', text)


def _site(url):
  host = re.sub(r'^https?://', '', url).split('/')[0]
  return re.sub(r'^www\.', '', host)


def _breadcrumb(url):
  path = re.sub(r'^https?://', '', url).split('/')[1:]
  words = [p.replace('-', ' ').capitalize() for p in path if p]
  return ' / '.join(['Docs'] + words[-3:]) if words else 'Docs'


def _plain_list(text):
  return [p.strip().strip('"') for p in text.split(',') if p.strip()]


def time_cues(parts, segments, words):
  """Cue offsets in seconds from the start of the section, in a real take.

  parts: the section's [[beat.part]] list (say, cue, play) from the shot list.
  segments: [(in, out)] seconds of the audio take, back to back on the timeline.
  words: the clip's transcript words, [{w, start, end}].
  A cue lands where the last script word before it was heard. Cues before any words land at 0.
  """
  heard, offset = [], 0.0
  for src_in, src_out in segments:
    for word in words:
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
    elif before == len(script):
      # nothing is said after it: show it while its own line is said, not after the section ends
      known = [i for i in starts if line <= i < before]
      seconds = starts[min(known)] if known else length * line / max(len(script), 1)
    else:
      known = [i for i in at if i < before]
      seconds = at[max(known)] if known else length * before / max(len(script), 1)
    out.append({'offset': round(min(seconds, length), 3), 'type': part['type'], 'text': part['text']})
  return out


def spec(cue, video, sequence):
  """(template, variables) for one cue's text, or (None, reason) when nothing renders it.
  sequence counts transitions so each one uses a different style."""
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
    return 'outro/brand-card', {**PRESENTER_OUTRO, 'endscreen': 1 if 'end-screen' in low or 'end screen' in low else 0,
                                'music': '', 'seconds': 12 if 'short' not in low else 6}
  if low.startswith('transition'):
    return TRANSITIONS[sequence % len(TRANSITIONS)], {}
  if low.startswith('chapter card'):
    label = text.split(':', 1)[1].strip() if ':' in text else ''
    number, _, title = label.partition(' ')
    return 'extra/chapter-card', {'number': number, 'title': title or label, 'label': 'Chapter'}
  if low.startswith('lower third'):
    what = kind.split(':', 1)[1].strip() if ':' in kind else ''
    value = quoted[0] if quoted else ''
    if what == 'name':
      return 'lower-third/speak-band', dict(PRESENTER_BAND)
    if what == 'topic':
      return 'lower-third/speak-band', {'name': value or video['title'], 'title': 'This video', 'company': ''}
    if what == 'link':
      return 'lower-third/speak-band', {'name': value, 'title': 'Link below', 'company': ''}
    if what == 'terminal tag':
      return 'lower-third/speak-band', {'name': value, 'title': 'Run this', 'company': ''}
    return None, f'no lower third style for "{what}"'
  if low.startswith('pop-over') or low.startswith('popover'):
    what = kind.split(':', 1)[1].strip() if ':' in kind else ''
    value = quoted[0] if quoted else ''
    if what in ('tip', 'warning'):
      return 'popover/tip-warning', {'kind': what, 'message': value or ('Tip' if what == 'tip' else 'Careful')}
    if what == 'quote':
      return 'popover/quote-card', {'quote': value, 'attribution': ''}
    if what == 'link card':
      # pop-over: link card, "url", "title", "description"
      if not quoted:
        return 'popover/link-card', {}
      url, title, description = (quoted + ['', '', ''])[:3]
      return 'popover/link-card', {'url': url, 'site': _site(url), 'title': title or url,
                                   'description': description}
    if what in ('docs callout', 'docs link'):
      # pop-over: docs callout, "url", "heading", "excerpt", "the words to highlight"
      if not quoted:
        return 'popover/docs-callout', {}
      url, heading, excerpt, highlight = (quoted + ['', '', '', ''])[:4]
      return 'popover/docs-callout', {'url': url, 'heading': heading, 'excerpt': excerpt,
                                      'highlight': highlight, 'breadcrumb': _breadcrumb(url)}
    if what == 'terminal one-liner':
      return 'popover/terminal-oneliner', {'command': value, 'output': '', 'window_title': 'zsh', 'prompt': '$'}
    if what == 'voice card':
      # pop-over: voice card, kai, "optional descriptor"
      fields = _plain_list(rest)
      if not fields:
        return None, 'voice card needs a voice name'
      variables = {'voice': fields[0].lower()}
      if value:
        variables['descriptor'] = value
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
    # voice pill, colin, "optional label"
    fields = _plain_list(rest)
    if not fields:
      return None, 'voice pill needs a voice name'
    variables = {'voice': fields[0].lower()}
    if quoted:
      variables['label'] = quoted[0]
    return 'extra/voice-pill', variables
  if low.startswith('waveform'):
    return None, 'waveform graphics need the played clip rendered with dg-waveform first: not wired yet'
  if low.startswith('big number'):
    fields = _plain_list(rest)
    value = fields[0] if fields else ''
    if not value:
      return None, 'big number needs a value'
    label = quoted[0] if quoted else (fields[1] if len(fields) > 1 else '')
    return 'extra/kinetic-number', {'value': value, 'suffix': '', 'label': label,
                                    'source': ''}
  if low.startswith('before and after'):
    pair = quoted if len(quoted) >= 2 else _plain_list(text.split(':', 1)[1] if ':' in text else '')
    if len(pair) < 2:
      return None, 'before and after needs two values'
    return 'extra/before-after', {'before_label': 'Before', 'after_label': 'After',
                                  'before_value': pair[0], 'after_value': pair[1],
                                  'before_note': '', 'after_note': ''}
  return None, 'no template for this cue'


# The face guide's box (brand/obs/face-safe-area.png) spans x 655 to 1335 of 1920, and the 5%
# action-safe edge is 96 px. Pop-overs go in the clear band on either side, alternating.
POPOVER_WIDTH = 440
POPOVER_SIDES = ({'x': 1920 - 96 - POPOVER_WIDTH, 'width': POPOVER_WIDTH},
                 {'x': 96, 'width': POPOVER_WIDTH})
# Overlays that take a side band: pop-overs, and before-after in its stacked side layout.
SIDE_OVERLAYS = ('popover/', 'extra/before-after')
# Every template's empty slot shows its placeholder name, so svt fills the presenter's own.
PRESENTER_BAND = {'name': 'Sam Gutentag', 'title': 'Developer Advocate', 'company': 'Deepgram'}
PRESENTER_OUTRO = {'headline': 'Thanks for watching', 'name': 'Sam Gutentag',
                   'role': 'Developer Advocate, Deepgram', 'links': 'developers.deepgram.com\n@samgutentag',
                   'next_label': 'Watch next'}
# Templates that take prop_seed: auto props, picked per graphic.
PROPPED = ('popover/', 'lower-third/speak-band', 'outro/brand-card', 'transition/stone-fall')
# Graphics that fill the frame: nothing that needs Sam's face sits over them.
FULL_FRAME = ('extra/chapter-card', 'extra/kinetic-number', 'transition/')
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


# Templates rendered with their sample text: the cue names the graphic but not its words.
NEEDS_TEXT = {'popover/link-card', 'popover/docs-callout'}


def _template_digest(template):
  folder = TEMPLATES / template
  parts = [template]
  # the template's own files, plus the kit every template shares
  shared = [TEMPLATES / 'assets' / 'kit.js', TEMPLATES / 'assets' / 'kit.css']
  for path in sorted(folder.glob('*')) + shared:
    if path.is_file():
      parts.append(f'{path.name}:{path.stat().st_mtime_ns}')
  return parts


def render_one(template, variables, out_dir):
  if template.startswith('file:'):
    path = pathlib.Path(template[5:])
    if not path.is_file():
      raise RuntimeError(f'missing clip {path}')
    return path, False
  digest = hashlib.sha1(json.dumps([_template_digest(template), variables], sort_keys=True).encode()).hexdigest()[:10]
  out = out_dir / f'{template.replace("/", "-")}-{digest}.mov'
  if out.is_file():
    return out, False
  tmp = out.with_suffix('.part.mov')
  cmd = ['npx', 'hyperframes', 'render', str(TEMPLATES / template), '--format', 'mov', '--fps', FPS,
         '--quiet', '-o', str(tmp)]
  if variables:
    cmd += ['--variables', json.dumps(variables)]
  result = subprocess.run(cmd, cwd=MOTION, capture_output=True, text=True)
  if result.returncode != 0 or not tmp.is_file():
    raise RuntimeError(f'{template} did not render: {(result.stderr or result.stdout).strip()[-400:]}')
  tmp.rename(out)
  return out, True


def planned_seconds(template, variables):
  """How long a template runs: its `seconds` variable, as given or as the template's default."""
  if 'seconds' in variables:
    return float(variables['seconds'])
  if template.startswith('file:'):
    return probe(template[5:])['duration']
  html = (TEMPLATES / template / 'index.html').read_text()
  match = re.search(r"data-composition-variables='(.*?)'>", html, re.S)
  defaults = {v['id']: v.get('default') for v in json.loads(match.group(1))} if match else {}
  return float(defaults.get('seconds') or 5)


def schedule(beat, length):
  """Move a section's overlays so each one is readable and none covers Sam's face.

  Lower thirds and pop-overs wait for a full-frame graphic to finish. Lower thirds take
  turns. Pop-overs go on the side of the face that is free (right first), and wait when
  both sides are busy. Nothing runs past the end of its section."""
  full = [(e['offset'], e['offset'] + e['planned']) for e in beat['graphics'] if e['template'].startswith(FULL_FRAME)]
  lower_free, sides_free = 0.0, [0.0, 0.0]
  for entry in sorted(beat['graphics'], key=lambda e: e['offset']):
    kind = entry['template']
    if not kind.startswith(('lower-third/',) + SIDE_OVERLAYS):
      continue
    begin = entry['offset']
    for start, end in full:
      if start - 0.2 < begin < end:
        begin = end + 0.3
    if kind.startswith('lower-third/'):
      begin = max(begin, lower_free)
    else:
      side = next((s for s in (0, 1) if sides_free[s] <= begin), min((0, 1), key=lambda s: sides_free[s]))
      begin = max(begin, sides_free[side])
      entry['vars'] = dict(entry['vars'], **POPOVER_SIDES[side])
      if kind == 'popover/voice-card':
        # no width setting: at scale 0.65 it is about 440 px, the band's width
        entry['vars'].pop('width')
        entry['vars']['scale'] = 0.65
    seconds = entry['planned']
    # stop before the section ends, or before a full-frame graphic would cover it
    stop = min([length] + [start for start, _ in full if start > begin + 0.5])
    if begin + seconds > stop:
      seconds = max(2.5, stop - begin)
      begin = min(begin, max(0.0, stop - seconds))
      entry['vars'] = dict(entry['vars'], seconds=round(seconds, 2))
    entry['offset'] = begin
    end = begin + seconds + 0.2
    if kind.startswith('lower-third/'):
      lower_free = end
    else:
      sides_free[side] = end


def render_all(plan, video, out_dir, fps):
  """Fill beat['graphics'] for every cue a template can render, timed and placed, and
  render them. Returns (jobs, fresh renders, skipped cues)."""
  out_dir.mkdir(parents=True, exist_ok=True)
  jobs, skipped, transitions = [], [], 0
  for beat in plan['beats']:
    beat['graphics'] = []
    for cue in beat.get('cues', []):
      if cue['type'] != 'cue':
        continue
      template, variables = spec(cue, video, transitions)
      if template is None:
        skipped.append((beat['id'], cue['text'], variables))
        continue
      if template.startswith('transition/'):
        transitions += 1
      if (template.startswith(FULL_FRAME) or template in BUMPERS) and not template.startswith('file:'):
        variables = dict(variables, texture=video_texture(video))
      if template.startswith(PROPPED):
        # a different prop per graphic, the same ones on every rerun of this video
        seed = int(hashlib.sha1(f'{video["id"]}|{beat["id"]}|{cue["text"]}'.encode()).hexdigest(), 16) % 1000
        variables = dict(variables, prop_seed=seed)
      entry = {'template': template, 'vars': variables, 'offset': cue['offset'], 'text': cue['text'],
               'planned': planned_seconds(template, variables)}
      if template.startswith('transition/'):
        # centered on the cut, so half of it can sit in the section before
        entry['offset'] -= entry['planned'] / 2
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
