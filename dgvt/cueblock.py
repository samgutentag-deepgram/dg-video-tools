"""Fenced cue blocks: a script asks for a motion template by name, with every field written out.

    ```cue popover
    type: tip-warning
    side: right
    message: Name your takes.
    ```

The info string is `cue <category>` (a folder in motion/templates). `type` is the template in
that folder. Every other key is one of the template's own variables, read from its
`data-composition-variables`, so a new template takes blocks with no change here. Two keys are
dgvt's, not the template's: `side` (where a pop-over sits) and `at` (seconds after the line
before the block). Anything left out falls back to the template default, or to what dgvt fills
for that template (the video title on the intro, the presenter on the outro).

A block travels through the shot list as one cue line: `<shorthand> block {json}`. The
shorthand prefix keeps the checks that read a cue's first words (holds, hold_seconds) working.
The gallery's configurator (motion/templates/tools/cueblock.js) writes the same block text.
"""
import json
import pathlib
import re

TEMPLATES = pathlib.Path(__file__).resolve().parent.parent / 'motion' / 'templates'
CATEGORIES = ('intro', 'outro', 'lower-third', 'popover', 'transition', 'extra')
# the template a category uses when the block has no type
DEFAULT_TYPE = {'intro': 'title-card', 'outro': 'brand-card', 'lower-third': 'lower-third'}
FENCE = re.compile(r'^```\s*cue\s+(?P<category>[a-z-]+)\s*$', re.I)
KEY = re.compile(r'^(?P<key>[a-z_][a-z0-9_ -]*?)\s*:\s?(?P<value>.*)$', re.I)
MARK = ' block '
# keys dgvt reads itself, never passed to the template
# hold: no lets a full-screen card play over the words instead of holding the face after them
DGVT_KEYS = ('type', 'side', 'at', 'hold')
# side words -> 'right' | 'left' | 'centered', from the viewer's side of the screen. The camera
# is not mirrored (docs/obs-setup.md), so the presenter's right hand shows on screen left.
SIDES = {'right': 'right', 'screen right': 'right', 'left': 'left', 'screen left': 'left',
         'my right': 'left', 'my left': 'right', 'centered': 'centered', 'center': 'centered',
         'centre': 'centered', 'auto': '', '': ''}
# templates that take a side band in 16:9 (dgvt/graphics.py SIDE_OVERLAYS)
SIDED = ('popover/', 'extra/steps')
# how a block reads in the shot list, Resolve markers and the shoot sheet: the words a one-line
# cue starts with, so code that looks at those words treats both forms alike
SHORTHAND = {'intro/title-card': 'intro', 'intro/official': 'intro: official bumper', 'outro/': 'outro',
             'lower-third/': 'lower third', 'popover/': 'pop-over', 'transition/': 'transition',
             'extra/chapter-card': 'chapter card', 'extra/big-text': 'big text',
             'extra/steps': 'steps', 'extra/flowchart': 'flowchart', 'extra/comparison': 'comparison', 'extra/showcase': 'showcase',
             'extra/thumbnail': 'thumbnail',
             'extra/waveform': 'waveform'}
# string variables that are settings, not words on screen (the same list as tools/catalog.py)
NOT_TEXT = {'look', 'accent', 'texture', 'shapes', 'shape', 'prop', 'slab', 'globe', 'logo', 'music', 'photo', 'avatar',
            'color', 'voice', 'kind', 'style', 'layout', 'data', 'words', 'audio', 'material', 'unplayed', 'brick',
            'panel', 'align', 'scale', 'tint', 'active', 'fill', 'kind_color', 'ok_color', 'direction', 'chapters',
            'highlight', 'mode', 'media', 'fit', 'aspect', 'backdrop', 'rock', 'icon'}


class BlockError(ValueError):
  pass


# `cue section` is not a graphic: it sets something about the section it sits in.
#   ```cue section
#   short-only: yes
#   ```
# short-only: the section is recorded with the rest (D28) and can be cut into a short, but never
# plays in the long video (D23).
# An angle name (broll: ..., screen: ...) describes a shot to record for this section, for the shoot
# sheet. Give the same angle more than once for more than one shot, and start the text with
# "must" or "nice" to say whether the cut needs it.
SECTION = 'section'
SHOT_KEYS = ('face', 'screen', 'terminal', 'editor', 'browser', 'wide', 'broll')
SECTION_KEYS = ('short_only',) + SHOT_KEYS
YES, NO = ('yes', 'true', 'on', '1', 'y'), ('no', 'false', 'off', '0', 'n', '')


def parse_section(lines):
  """{'short_only': bool, 'shots': {angle: [text, ...]}} from a `cue section` block's body.
  Raises BlockError on a bad line."""
  out = {}
  for raw in lines:
    line = raw.strip()
    if not line or line.startswith('#'):
      continue
    match = KEY.match(line)
    if not match:
      raise BlockError(f'cue section: "{line}" is not a "key: value" line')
    key = match['key'].strip().lower().replace(' ', '_').replace('-', '_')
    if key not in SECTION_KEYS:
      raise BlockError(f'cue section has no field "{key}" (fields: {", ".join(k.replace("_", "-") for k in SECTION_KEYS)})')
    if key in SHOT_KEYS:
      shot = read_value(match['value']).strip()
      if not shot:
        raise BlockError(f'cue section: {key} needs a shot to record, like "{key}: must close-up of the mic"')
      out.setdefault('shots', {}).setdefault(key, []).append(shot)
      continue
    if key in out:
      raise BlockError(f'cue section: {key.replace("_", "-")} is set twice')
    value = read_value(match['value']).lower()
    if value not in YES + NO:
      raise BlockError(f'cue section: {key.replace("_", "-")} is yes or no, not "{value}"')
    out[key] = value in YES
  return out


def read_value(raw):
  """`"  spaced  "` keeps its spaces, `""` is an empty value, `\\n` is a line break."""
  value = raw.strip()
  if len(value) >= 2 and value[0] == value[-1] == '"':
    value = value[1:-1]
  return value.replace('\\n', '\n')


def parse_body(category, lines):
  """{'category': ..., key: value} from a block's body lines. Raises BlockError on a bad line."""
  category = category.lower()
  if category not in CATEGORIES:
    raise BlockError(f'no cue category "{category}" (one of: {", ".join(CATEGORIES)})')
  fields = {'category': category}
  for raw in lines:
    line = raw.strip()
    if not line or line.startswith('#'):
      continue
    match = KEY.match(line)
    if not match:
      raise BlockError(f'cue {category}: "{line}" is not a "key: value" line')
    key = match['key'].strip().lower().replace(' ', '_').replace('-', '_')
    if key in fields:
      raise BlockError(f'cue {category}: {key} is set twice')
    fields[key] = read_value(match['value'])
  return fields


# templates renamed or folded into another (2026-12-09): a block naming the old one still works
# prop settings the design review removed from the cards and the outro (2026-12-09)
RETIRED_PROPS = {'prop', 'prop_seed', 'shapes', 'es_props', 'look'}

RENAMED = {'popover/tip-warning': 'popover/callout', 'extra/kinetic-number': 'extra/big-text',
           'extra/voice-pill': 'popover/voice-card', 'popover/link-card': 'popover/callout',
           'lower-third/glass-card': 'lower-third/lower-third', 'popover/docs-callout': 'popover/callout',
           'extra/before-after': 'extra/steps', 'extra/waveform-captions': 'extra/waveform',
           'lower-third/follow-nudge': 'lower-third/lower-third', 'lower-third/speak-band': 'lower-third/lower-third'}


def template_name(fields):
  kind = fields.get('type') or DEFAULT_TYPE.get(fields['category'], '')
  name = f'{fields["category"]}/{kind}' if kind else fields['category']
  return RENAMED.get(name, name)


def _retired_fields(template, fields):
  """A block written for a retired template or layout, moved onto the one that replaced it."""
  fields = dict(fields)
  old = f'{fields["category"]}/{fields.get("type", "")}'
  keep = lambda *keys: {k: fields[k] for k in keys if k in fields}
  if old == 'extra/voice-pill':
    fields['category'], fields['type'] = 'popover', 'voice-card'
    if 'label' in fields:
      fields['name'] = fields.pop('label')
  if old == 'popover/link-card':
    # the link card folded into the callout: its title is the message, its site the title
    fields = {'category': 'popover', 'type': 'callout', 'url': fields.get('url', ''),
              'message': fields.get('title') or fields.get('url', ''), 'title': fields.get('site', ''),
              **keep('side', 'at', 'seconds', 'x', 'y', 'width', 'bottom', 'accent')}
  if old == 'popover/docs-callout':
    # the docs callout is retired: the callout titled Docs, its heading the message, its url the link
    fields = {'category': 'popover', 'type': 'callout', 'title': 'Docs', 'url': fields.get('url', ''),
              'message': fields.get('heading') or fields.get('url', ''),
              **keep('side', 'at', 'seconds', 'x', 'y', 'width', 'bottom', 'accent')}
  if old == 'extra/before-after':
    # before and after folded into steps: two steps in a row, labeled with the old eyebrows
    pair = lambda a, b: f'{fields.get(a, "")}|{fields.get(b, "")}'
    fields = {'category': 'extra', 'type': 'steps', 'direction': 'horizontal',
              'steps': pair('before_value', 'after_value'),
              'labels': f'{fields.get("before_label") or "Before"}|{fields.get("after_label") or "After"}',
              'notes': pair('before_note', 'after_note').strip('|') and pair('before_note', 'after_note'),
              **keep('side', 'at', 'seconds', 'accent')}
  if old == 'lower-third/follow-nudge':
    # the follow nudge folded into the lower third: the name card with its handle row
    fields = {'category': 'lower-third', 'type': 'lower-third', 'kind': 'name',
              **{k: fields[k] for k in ('handle', 'side', 'at', 'seconds', 'accent') if k in fields}}
  if old == 'lower-third/speak-band':
    # the Speak event's lower third is retired: the same name, title and company on the glass card
    fields = {'category': 'lower-third', 'type': 'lower-third', 'kind': 'name',
              **keep('name', 'text', 'title', 'company', 'side', 'at', 'seconds', 'width')}
  if old == 'extra/waveform-captions':
    # the captions are a toggle on the one waveform card now
    fields = {**fields, 'type': 'waveform', 'captions': '1'}
  if template == 'extra/showcase' and fields.get('mode', '').strip().lower() == 'quote':
    # the showcase's quote mode is retired (2026-12-10): the full-screen quote card says it
    fields = {'category': 'popover', 'type': 'quote-card', 'quote': fields.get('quote', ''),
              'attribution': fields.get('attribution', ''), **keep('at', 'seconds')}
    template = 'popover/quote-card'
  if template == 'popover/quote-card' and fields.get('layout', '').strip().lower() == 'card':
    # the quote on a card is the callout card, the quote marks in its message
    fields = {'category': 'popover', 'type': 'callout', 'message': f'\u201c{fields.get("quote", "")}\u201d',
              'title': fields.get('eyebrow') or fields.get('attribution', ''), **keep('side', 'at', 'seconds')}
  elif template == 'popover/quote-card':
    for key in ('layout', 'eyebrow', 'x', 'y', 'width', 'top_y'):
      fields.pop(key, None)
  if template == 'lower-third/lower-third' and fields.get('kind', '').strip().lower() == 'link':
    # the lower-third link is retired: the callout card with its link row
    fields = {'category': 'popover', 'type': 'callout', 'url': fields.get('name', ''),
              'message': fields.get('name', ''), 'title': '', **keep('at', 'seconds')}
  if template_name(fields) == 'popover/callout' and ('kind' in fields or 'label' in fields):
    # the callout lost its kinds: the label (or the kind's word) is the title, a warning the highlight
    kind = fields.pop('kind', '').strip().lower()
    label = fields.pop('label', '')
    words = {'tip': 'Tip', 'warning': 'Heads up', 'note': 'Note', 'quote': '', 'link': ''}
    fields.setdefault('title', label or words.get(kind, ''))
    if kind == 'warning':
      fields['highlight'] = '1'
    if kind == 'quote' and fields.get('message') and not fields['message'].startswith(('"', '\u201c')):
      fields['message'] = f'\u201c{fields["message"]}\u201d'
  if template_name(fields) == 'outro/brand-card' and 'endscreen' in fields:
    # endscreen became the default; centered is the old full card
    fields['centered'] = '0' if str(fields.pop('endscreen')).strip() in ('1', 'true', 'yes') else '1'
  return template_name(fields), fields


def shorthand(template):
  for prefix, words in SHORTHAND.items():
    if template == prefix or (prefix.endswith('/') and template.startswith(prefix)):
      return words
  return template.split('/')[-1].replace('-', ' ')


def encode(fields):
  """The shot list's one-line form of a block."""
  return shorthand(template_name(fields)) + MARK + json.dumps(fields, ensure_ascii=False)


def decode(text):
  """The fields of a block cue line, or None for a one-line cue."""
  head, mark, body = text.partition(MARK)
  if not mark or not body.startswith('{'):
    return None
  try:
    fields = json.loads(body)
  except json.JSONDecodeError:
    return None
  return fields if isinstance(fields, dict) and 'category' in fields else None


def declared(template):
  """[{id, type, default, label}] from the template's index.html, or None if there is none."""
  html = TEMPLATES / template / 'index.html'
  if not html.is_file():
    return None
  match = re.search(r"data-composition-variables='(.*?)'>", html.read_text(), re.S)
  return json.loads(match.group(1)) if match else []


def text_slots(variables):
  return [v['id'] for v in variables if v.get('type') == 'string' and v['id'] not in NOT_TEXT
          and not str(v.get('default', '')).startswith('assets/')]


def _number(key, value):
  try:
    number = float(value)
  except ValueError:
    raise BlockError(f'{key} must be a number, not "{value}"')
  return int(number) if number.is_integer() and '.' not in value else number


def resolve(fields):
  """(template, variables, placement) for a block.

  placement: {'side': 'right'|'left'|'centered'|'', 'at': seconds}. Raises BlockError when the
  template doesn't exist or a key isn't one of its variables. The official intro bumper is
  `cue intro` with `type: official` and returns template 'intro/official'."""
  template, fields = _retired_fields(template_name(fields), fields)
  placement = {'side': '', 'at': 0.0}
  side = fields.get('side', '').strip().lower()
  if side not in SIDES:
    raise BlockError(f'side "{side}" is not one of: right, left, centered, my right, my left, screen right, screen left')
  placement['side'] = SIDES[side]
  if fields.get('at', '').strip():
    placement['at'] = float(_number('at', fields['at'].strip().lstrip('+')))
  if template in ('intro/official', 'transition'):
    # a transition with no type takes dgvt's turn: felt wipe, then stone fall
    return template, {}, placement
  if '/' not in template:
    raise BlockError(f'cue {template} needs a type (a template in motion/templates/{template}/)')
  variables = declared(template)
  if variables is None:
    raise BlockError(f'no template {template} (no motion/templates/{template}/index.html)')
  by_id = {v['id']: v for v in variables}
  out = {}
  for key, value in fields.items():
    if key in DGVT_KEYS or key == 'category':
      continue
    target = key
    if key not in by_id:
      # two friendly names: text is the template's first text slot, color its texture
      slots = text_slots(variables)
      if key == 'text' and slots:
        target = slots[0]
      elif key == 'color' and 'texture' in by_id:
        target = 'texture'
      elif key in RETIRED_PROPS:
        # the props Mac's design review dropped: an old block that still sets one builds without it
        continue
      else:
        raise BlockError(f'{template} has no field "{key}" (fields: {", ".join(by_id)})')
    if target in out:
      raise BlockError(f'{template}: {key} sets {target} twice')
    out[target] = _number(key, value) if by_id[target].get('type') == 'number' else value
  if placement['side'] and not template.startswith(SIDED):
    placement['ignored'] = f'side is only used by pop-overs and steps, not {template}'
  return template, out, placement



def write_value(value):
  """A value dgvt reads back unchanged (the same rule as motion/templates/tools/cueblock.js)."""
  text = str(value).replace('\r\n', '\n').replace('\n', '\\n')
  quote = text == '' or text != text.strip() or (len(text) > 1 and text[0] == text[-1] == '"')
  return f'"{text}"' if quote else text


def write(template, values=None, side='', at=0):
  """The fenced block for a template ('popover/tip-warning') and the values to set, in the
  template's own field order. Values the template doesn't declare come last."""
  category, _, kind = template.partition('/')
  lines = [f'```cue {category}']
  if kind:
    lines.append(f'type: {kind}')
  if side:
    lines.append(f'side: {side}')
  if at:
    lines.append(f'at: {at:+g}')
  values = dict(values or {})
  order = [v['id'] for v in (declared(template) or [])]
  for key in sorted(values, key=lambda k: order.index(k) if k in order else len(order)):
    value = values[key]
    if isinstance(value, float) and value.is_integer():
      value = int(value)
    lines.append(f'{key}: {write_value(value)}')
  return '\n'.join(lines + ['```'])
