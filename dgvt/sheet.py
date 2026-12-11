"""Shoot sheet: a print-ready page that says what to record, pass by pass.

Built from the shot list, the "Recording for vertical" list in docs/RULES.md (read from
there, so the rule lives in one place), and an optional <project>/sheet-notes.md with
the notes that only apply to this video. Uses the print-ready HTML template in dgvt/templates/page.html verbatim.
Laid out as a checklist with context: a table of contents, the shot list open first with a
tickable box per file, and every other section folded into a <details> (opened for print).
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
  .sheet td.box input { width: 1.1rem; height: 1.1rem; cursor: pointer; }
  .sheet tr.done td:not(.box) { opacity: 0.45; }
  .toc { margin: 0.6rem 0 1.2rem; padding-left: 1.2rem; }
  .toc li { margin: 0.15rem 0; }
  .toc .count { color: var(--muted); font-size: 0.9rem; }
  .sheet-tools { display: flex; gap: 0.5rem; margin: 0 0 1rem; }
  .sheet-tools button { font: inherit; font-size: 0.85rem; padding: 0.2rem 0.6rem; border: 1px solid var(--rule);
    background: transparent; color: inherit; border-radius: 4px; cursor: pointer; }
  details.part { border-top: 1px solid var(--rule); padding: 0.4rem 0; }
  details.part > summary { cursor: pointer; font-family: var(--sans, system-ui, sans-serif); font-weight: 600;
    font-size: 1.15rem; padding: 0.3rem 0; }
  details.part > summary .count { font-weight: 400; color: var(--muted); font-size: 0.9rem; }
  details.part.pass > summary { font-size: 1.3rem; }
  @media print {
    .sheet-tools, .toc { display: none; }
    details.part.pass { page-break-before: always; }
  }
"""
SCRIPT = """
<script>
(function () {
  var root = document.getElementById('sheet');
  var key = 'dgvt-sheet:' + (root ? root.dataset.video : location.pathname);
  var saved = {};
  try { saved = JSON.parse(localStorage.getItem(key) || '{}'); } catch (e) { saved = {}; }
  document.querySelectorAll('.sheet input[type=checkbox]').forEach(function (box) {
    box.checked = !!saved[box.id];
    box.closest('tr').classList.toggle('done', box.checked);
    box.addEventListener('change', function () {
      saved[box.id] = box.checked;
      box.closest('tr').classList.toggle('done', box.checked);
      try { localStorage.setItem(key, JSON.stringify(saved)); } catch (e) {}
    });
  });
  function setAll(open) { document.querySelectorAll('details.part').forEach(function (d) { d.open = open; }); }
  var expand = document.getElementById('expand-all'), collapse = document.getElementById('collapse-all');
  if (expand) expand.addEventListener('click', function () { setAll(true); });
  if (collapse) collapse.addEventListener('click', function () { setAll(false); });
  document.querySelectorAll('.toc a').forEach(function (a) {
    a.addEventListener('click', function () {
      var target = document.querySelector(a.getAttribute('href'));
      if (target && target.tagName === 'DETAILS') target.open = true;
    });
  });
  var opened = [];
  window.addEventListener('beforeprint', function () {
    document.querySelectorAll('details.part:not([open])').forEach(function (d) { d.open = true; opened.push(d); });
  });
  window.addEventListener('afterprint', function () { opened.forEach(function (d) { d.open = false; }); opened = []; });
})();
</script>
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


def _slug(text):
  return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-') or 'section'


def _note_sections(source):
  """Split sheet-notes.md at its headings: [(title, body markdown)]."""
  sections, title, body = [], 'Notes', []
  for line in source.splitlines():
    heading = re.match(r'^#{1,4}\s+(.*)', line)
    if heading:
      if any(l.strip() for l in body):
        sections.append((title, '\n'.join(body)))
      title, body = heading.group(1).strip(), []
    else:
      body.append(line)
  if any(l.strip() for l in body):
    sections.append((title, '\n'.join(body)))
  return sections


def _part(anchor, title, body, open_=False, count='', extra_class=''):
  """One collapsible section of the sheet."""
  cls = f'part {extra_class}'.strip()
  note = f' <span class="count">{_inline(count)}</span>' if count else ''
  return (f'<details class="{cls}" id="{anchor}"{" open" if open_ else ""}>'
          f'<summary>{_inline(title)}{note}</summary>\n{body}\n</details>')


def build(data, notes_path=None):
  """The sheet as a checklist with context: the shot list open first, everything else folded."""
  video = data['video']
  angles = data['angles']
  voice = next((a for a, v in angles.items() if v.get('audio')), None)
  screens = [a for a in angles if a != voice and a != 'wide']
  order = screens + ([voice] if voice else []) + (['wide'] if 'wide' in angles else [])
  total = sum(b['est'] for b in data['beat'])
  short = sum(b['est'] for b in data['beat'] if b.get('short_only'))
  # the file-name example: the first pass that has a section (a face-only script has no screen pass)
  example = next((shotlist.stem(data, b, a) for a in order for b in data['beat'] if a in b['angles']), 'video_B01_face')
  short_note = f' ({_seconds(short)} of it short-only)' if short else ''
  toc, sections = [], []

  # 1. the shot list: one open section per pass, in shooting order
  for number, angle in enumerate(order, start=1):
    beats = [b for b in data['beat'] if angle in b['angles']]
    if not beats:
      continue
    name = angles[angle]['name']
    rows = [f'<p class="meta">{_inline(angles[angle].get("source", ""))}</p>',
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
      box = f'{stem}'
      rows.append(f'<tr><td class="box"><input type="checkbox" id="{box}" aria-label="{box} recorded"></td>'
                  f'<td><strong>{beat["id"]}</strong> {_inline(beat["title"])}'
                  f'{"<br><em>Short only</em>" if beat.get("short_only") else ""}</td>'
                  f'<td>{what}</td><td class="stem"><code>{stem}</code></td><td class="len">{length}</td></tr>')
    rows.append('</table>')
    anchor = f'pass-{number}'
    count = f'{len(beats)} section(s)'
    title = f'Pass {number}: {name}'
    toc.append((anchor, title, count))
    sections.append(_part(anchor, title, '\n'.join(rows), open_=True, count=count, extra_class='pass'))

  # 2. this video's notes: one section per heading, open only when it holds a must
  if notes_path and pathlib.Path(notes_path).is_file():
    for title, body in _note_sections(pathlib.Path(notes_path).read_text()):
      anchor = f'note-{_slug(title)}'
      must = '**must**' in body.lower()
      toc.append((anchor, title, 'has musts' if must else ''))
      sections.append(_part(anchor, title, markdown(body), open_=must, count='has musts' if must else ''))

  # 3. the standing context, folded
  how = '\n'.join([
    '<ol>',
    f'<li><strong>One pass per angle</strong>, in the order above: '
    + ', then '.join(_inline(angles[a]['name'].lower()) for a in order)
    + '. Screen passes come first, so the narration can describe what was actually captured.</li>',
    '<li><strong>Mic on in every pass.</strong> Only the face cam audio is used in the cut. The other passes '
    'use their audio to line up with the narration, so read along or describe what you are doing.</li>',
    '<li><strong>File names:</strong> <code>&lt;video&gt;_&lt;section&gt;_&lt;angle&gt;</code>, for example '
    f'<code>{example}.mov</code>. Anything after that is ignored, so '
    '<code>take 3</code> is fine. Or record each pass as one long file and let <code>dgvt ingest</code> find the '
    'sections by matching the transcript to the script.</li>',
    '<li><strong>Retakes are free.</strong> Restart the sentence, not the section. Flubs get cut out.</li>',
    '</ol>'])
  after = '\n'.join([
    f'<p>Put the recordings in one folder and run, from <code>{_inline(str(ROOT).replace(str(pathlib.Path.home()), "~"))}</code>:</p>',
    f'<pre><code>python3 -m dgvt ingest {_inline(str(data["_path"]).replace(str(pathlib.Path.home()), "~"))} \\\n'
    '  --clips &lt;folder&gt;</code></pre>',
    '<p>Then ask Claude to review the takes, assemble, and cut the shorts.</p>'])
  for anchor, title, body in (('how', 'How this shoot works', how),
                              ('vertical', 'Recording for vertical', recording_rules()),
                              ('after', 'After the shoot', after)):
    toc.append((anchor, title, ''))
    sections.append(_part(anchor, title, body))

  links = ''.join(f'<li><a href="#{a}">{_inline(t)}</a>{f" <span class=count>{_inline(c)}</span>" if c else ""}</li>'
                  for a, t, c in toc)
  return '\n'.join([
    f'<div id="sheet" data-video="{html.escape(video["id"])}">',
    f'<h1>Shoot sheet: {_inline(video["title"])}</h1>',
    f'<p class="meta" style="margin-top:0">Video <code>{video["id"]}</code> · {len(data["beat"])} sections · '
    f'about {_seconds(total)} of narration{short_note} · generated {datetime.date.today().isoformat()} from '
    f'<code>{_inline(pathlib.Path(video["script"]).name)}</code></p>',
    f'<ol class="toc">{links}</ol>',
    '<div class="sheet-tools"><button type="button" id="expand-all">Expand all</button>'
    '<button type="button" id="collapse-all">Collapse all</button></div>',
    *sections,
    '</div>',
    SCRIPT,
  ])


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
