"""Shoot sheet: a print-ready page that says what to record, pass by pass.

Built from the shot list, the "Recording for vertical" list in docs/RULES.md (read from
there, so the rule lives in one place), and an optional <project>/sheet-notes.md with
the notes that only apply to this video. Uses the print-ready HTML template in svt/templates/page.html verbatim.
"""
import datetime
import html
import pathlib
import re

from . import shotlist
from .config import ROOT

# a copy of Sam's print-ready template, shipped in the package so teammates have it too
TEMPLATE = pathlib.Path(__file__).parent / 'templates' / 'page.html'
EXTRA_CSS = """
  .sheet td.box { width: 1.6rem; text-align: center; font-size: 1.1rem; }
  .sheet td.stem code { white-space: nowrap; }
  .sheet .lines { color: var(--muted); font-size: 0.9rem; }
  .sheet .shots { margin: 0; padding-left: 1.1rem; }
  .sheet td.len { white-space: nowrap; }
  .pass { page-break-before: always; }
"""


def _inline(text):
  text = html.escape(text, quote=False)
  text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
  text = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', text)
  return text


def markdown(source):
  """Just enough markdown for notes: headings, lists, quotes, paragraphs, bold, code."""
  out, para, lst = [], [], None

  def flush():
    nonlocal para, lst
    if para:
      out.append(f'<p>{_inline(" ".join(para))}</p>')
      para = []
    if lst:
      out.append(f'</{lst}>')
      lst = None

  for raw in source.splitlines():
    line = raw.rstrip()
    heading = re.match(r'^(#{2,4})\s+(.*)', line)
    bullet = re.match(r'^\s*[-*]\s+(.*)', line)
    number = re.match(r'^\s*\d+\.\s+(.*)', line)
    if heading:
      flush()
      level = min(len(heading.group(1)) + 1, 4)
      out.append(f'<h{level}>{_inline(heading.group(2))}</h{level}>')
    elif bullet or number:
      kind = 'ul' if bullet else 'ol'
      if para:
        out.append(f'<p>{_inline(" ".join(para))}</p>')
        para = []
      if lst != kind:
        if lst:
          out.append(f'</{lst}>')
        out.append(f'<{kind}>')
        lst = kind
      out.append(f'<li>{_inline((bullet or number).group(1))}</li>')
    elif line.startswith('>'):
      flush()
      out.append(f'<blockquote>{_inline(line[1:].strip())}</blockquote>')
    elif not line.strip():
      flush()
    elif lst and raw[:1] in (' ', '\t') and line.strip():
      out[-1] = out[-1][:-5] + ' ' + _inline(line.strip()) + '</li>'
    else:
      para.append(line.strip())
  flush()
  return '\n'.join(out)


def recording_rules():
  """The numbered list under '## 1c' in docs/RULES.md."""
  rules = (ROOT / 'docs' / 'RULES.md').read_text()
  match = re.search(r'^## 1c\..*?\n(.*?)(?=^## |\Z)', rules, re.S | re.M)
  if not match:
    return ''
  block = '\n'.join(l for l in match.group(1).splitlines() if not l.startswith('The shoot sheet'))
  return markdown(block)


def _words(beat, count, last=False):
  said = ' '.join(p['text'] for p in beat['part'] if p['type'] == 'say').split()
  if not said:
    return ''
  piece = said[-count:] if last else said[:count]
  return ' '.join(piece)


def _seconds(value):
  minutes, seconds = divmod(int(round(value)), 60)
  return f'{minutes}:{seconds:02d}'


def _shots(texts):
  """A section's shots for one angle, each with its must or nice tag up front."""
  items = []
  for text in texts:
    match = re.match(r'(must|nice)\b[:\s]*(.*)', text, re.I | re.S)
    need, rest = (match.group(1).lower(), match.group(2)) if match else ('', text)
    items.append(f'<li>{f"<strong>{need}</strong> " if need else ""}{_inline(rest)}</li>')
  return f'<ul class="shots">{"".join(items)}</ul>'


def build(data, notes_path=None):
  video = data['video']
  angles = data['angles']
  voice = next((a for a, v in angles.items() if v.get('audio')), None)
  screens = [a for a in angles if a != voice and a != 'wide']
  order = screens + ([voice] if voice else []) + (['wide'] if 'wide' in angles else [])
  total = sum(b['est'] for b in data['beat'])
  short = sum(b['est'] for b in data['beat'] if b.get('short_only'))
  # the file-name example: the first pass that has a section (a face-only script has no screen pass)
  example = next((shotlist.stem(data, b, a) for a in order for b in data['beat'] if a in b['angles']), 'video_B01_face')
  short_note =f' ({_seconds(short)} of it short-only)' if short else ''
  parts = [
    f'<h1>Shoot sheet: {_inline(video["title"])}</h1>',
    f'<p class="meta" style="margin-top:0">Video <code>{video["id"]}</code> · {len(data["beat"])} sections · '
    f'about {_seconds(total)} of narration{short_note} · generated {datetime.date.today().isoformat()} from '
    f'<code>{_inline(pathlib.Path(video["script"]).name)}</code></p>',
    '<h2>How this shoot works</h2>',
    '<ol>',
    f'<li><strong>One pass per angle</strong>, in the order below: '
    + ', then '.join(_inline(angles[a]['name'].lower()) for a in order)
    + '. Screen passes come first, so the narration can describe what was actually captured.</li>',
    '<li><strong>Mic on in every pass.</strong> Only the face cam audio is used in the cut. The other passes '
    'use their audio to line up with the narration, so read along or describe what you are doing.</li>',
    '<li><strong>File names:</strong> <code>&lt;video&gt;_&lt;section&gt;_&lt;angle&gt;</code>, for example '
    f'<code>{example}.mov</code>. Anything after that is ignored, so '
    '<code>take 3</code> is fine. Or record each pass as one long file and let <code>svt ingest</code> find the '
    'sections by matching the transcript to the script.</li>',
    '<li><strong>Retakes are free.</strong> Restart the sentence, not the section. Flubs get cut out.</li>',
    '</ol>',
  ]
  if notes_path and pathlib.Path(notes_path).is_file():
    parts += ['<h2>Notes for this video</h2>', markdown(pathlib.Path(notes_path).read_text())]
  parts += ['<h2>Recording for vertical</h2>', recording_rules()]

  for number, angle in enumerate(order, start=1):
    beats = [b for b in data['beat'] if angle in b['angles']]
    if not beats:
      continue
    name = angles[angle]['name']
    parts += [f'<div class="pass"><h2>Pass {number}: {_inline(name)}</h2>',
              f'<p>{_inline(angles[angle].get("source", ""))}. {len(beats)} section(s).</p>',
              '<table class="sheet"><tr><th></th><th>Section</th><th>What to record</th><th>File name</th><th>Length</th></tr>']
    for beat in beats:
      stem = shotlist.stem(data, beat, angle)
      if angle == voice:
        role = 'On camera' if beat['primary'] == voice else f'Voice-over for the {angles[beat["primary"]]["name"].lower()} pass'
        first, last = _words(beat, 8), _words(beat, 6, last=True)
        what = (f'<strong>{_inline(role)}</strong><div class="lines">Starts: "{_inline(first)} ..."<br>'
                f'Ends: "... {_inline(last)}"</div>')
        if beat.get('shots', {}).get(angle):
          what += _shots(beat['shots'][angle])
        length = f'~{_seconds(beat["est"])}'
      else:
        cue = beat.get('cue') or 'what the narration describes'
        plays = [p['text'] for p in beat['part'] if p['type'] in ('play', 'cue')]
        extra = ''.join(f'<br>{_inline(p)}' for p in plays)
        shots = beat.get('shots', {}).get(angle)
        head = _shots(shots) if shots else _inline(cue)
        what = f'{head}<div class="lines">Narration it sits under: "{_inline(_words(beat, 10))} ..."{extra}</div>'
        length = f'at least {_seconds(beat["est"] + 10)}'
      parts.append(f'<tr><td class="box">☐</td><td><strong>{beat["id"]}</strong> {_inline(beat["title"])}'
                   f'{"<br><em>Short only</em>" if beat.get("short_only") else ""}</td>'
                   f'<td>{what}</td><td class="stem"><code>{stem}</code></td><td class="len">{length}</td></tr>')
    parts.append('</table></div>')

  parts += ['<h2>After the shoot</h2>',
            f'<p>Put the recordings in one folder and run, from <code>{_inline(str(ROOT).replace(str(pathlib.Path.home()), "~"))}</code>:</p>',
            f'<pre><code>python3 -m svt ingest {_inline(str(data["_path"]).replace(str(pathlib.Path.home()), "~"))} \\\n'
            '  --clips &lt;folder&gt;</code></pre>',
            '<p>Then ask Claude to review the takes, assemble, and cut the shorts.</p>']
  return '\n'.join(parts)


def write(data, out_path, notes_path=None):
  if not TEMPLATE.is_file():
    raise SystemExit(f'Template not found: {TEMPLATE}')
  template = TEMPLATE.read_text()
  content = build(data, notes_path)
  page = template.replace('<title>DOCUMENT TITLE</title>', f'<title>Shoot sheet: {html.escape(data["video"]["title"])}</title>')
  page = re.sub(r'(<!-- ===== CONTENT START ===== -->).*?(<!-- ===== CONTENT END ===== -->)',
                lambda m: f'{m.group(1)}\n{content}\n{m.group(2)}', page, flags=re.S)
  page = page.replace('  /* ===== Document-specific styles may be ADDED below this line ===== */',
                      '  /* ===== Document-specific styles may be ADDED below this line ===== */' + EXTRA_CSS)
  if '—' in content:
    content_fixed = content.replace(' — ', ', ').replace('—', ', ')
    page = page.replace(content, content_fixed)
  pathlib.Path(out_path).write_text(page)
  return out_path
