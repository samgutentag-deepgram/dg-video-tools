"""Render a plan or spec .md into its print-ready HTML review copy.

    python3 dgvt/tools/render_plan.py docs/superpowers/plans/<name>.md

Writes <name>.html beside the .md, from the print-ready template in dgvt/templates/page.html. Each ```mermaid block is
replaced by the next hand-drawn SVG from <name>.flows.py beside the .md (DIAGRAMS and CSS),
because the review copy carries no external assets. Without that file, mermaid blocks show
as source. The .md stays canonical; never edit the HTML.
"""
import html
import importlib.util
import pathlib
import re
import sys

TEMPLATE = pathlib.Path(__file__).resolve().parent.parent / 'templates' / 'page.html'

if len(sys.argv) != 2:
  sys.exit('usage: python3 dgvt/tools/render_plan.py PLAN.md')
src = pathlib.Path(sys.argv[1]).resolve()
template = TEMPLATE
out = src.with_suffix('.html')
flows_path = src.with_name(src.stem + '.flows.py')
DIAGRAMS, FLOW_CSS = [], ''
if flows_path.is_file():
  spec = importlib.util.spec_from_file_location('flows', flows_path)
  flows = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(flows)
  DIAGRAMS, FLOW_CSS = flows.DIAGRAMS, flows.CSS
flow_iter = iter(DIAGRAMS)


def inline(text):
  text = html.escape(text, quote=False)
  text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
  text = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', text)
  return text


def convert(md):
  lines = md.splitlines()
  out, i, title = [], 0, 'Plan'
  while i < len(lines):
    line = lines[i]
    if line.startswith('```mermaid'):
      i += 1
      while i < len(lines) and not lines[i].startswith('```'):
        i += 1
      drawing = next(flow_iter, None)
      out.append(drawing() if drawing else '<pre><code>(mermaid diagram, no drawing in the .flows.py file)</code></pre>')
      i += 1
      continue
    if line.startswith('```'):
      i += 1
      block = []
      while i < len(lines) and not lines[i].startswith('```'):
        block.append(html.escape(lines[i], quote=False))
        i += 1
      out.append('<pre><code>' + '\n'.join(block) + '</code></pre>')
      i += 1
      continue
    m = re.match(r'(#{1,3}) (.*)', line)
    if m:
      level = len(m.group(1))
      if level == 1:
        title = m.group(2)
      out.append(f'<h{level}>{inline(m.group(2))}</h{level}>')
      i += 1
      continue
    if line.startswith('|'):
      rows = []
      while i < len(lines) and lines[i].startswith('|'):
        cells = [c.strip() for c in lines[i].strip('|').split('|')]
        if not all(re.fullmatch(r'-+', c) for c in cells):
          rows.append(cells)
        i += 1
      head, *body = rows
      t = '<table><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in head) + '</tr>'
      for r in body:
        t += '<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>'
      out.append(t + '</table>')
      continue
    if re.match(r'(- |\d+\. )', line):
      ordered = line[0].isdigit()
      items = []
      while i < len(lines) and re.match(r'(- |\d+\. )', lines[i]):
        items.append(re.sub(r'^(- |\d+\. )', '', lines[i]))
        i += 1
      tag = 'ol' if ordered else 'ul'
      out.append(f'<{tag}>' + ''.join(f'<li>{inline(x)}</li>' for x in items) + f'</{tag}>')
      continue
    if not line.strip():
      i += 1
      continue
    para = []
    while i < len(lines) and lines[i].strip() and not re.match(r'(#|```|\||- |\d+\. )', lines[i]):
      para.append(lines[i])
      i += 1
    out.append('<p>' + inline(' '.join(para)) + '</p>')
  return title, '\n'.join(out)


title, body = convert(src.read_text())
page = template.read_text()
page = page.replace('<title>DOCUMENT TITLE</title>', f'<title>{html.escape(title)}</title>')
page = re.sub(r'(<!-- ===== CONTENT START ===== -->\n).*?(\n<!-- ===== CONTENT END ===== -->)',
              lambda m: m.group(1) + body + m.group(2), page, flags=re.S)
page = page.replace('/* ===== Document-specific styles may be ADDED below this line ===== */',
                    '/* ===== Document-specific styles may be ADDED below this line ===== */\n  pre { line-height: 1.25; }' + FLOW_CSS)
out.write_text(page)
print(out)
