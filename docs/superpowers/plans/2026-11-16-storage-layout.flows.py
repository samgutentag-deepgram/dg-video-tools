'''Hand-laid flowcharts for the storage layout plan, as inline SVG that follows the doc theme.'''
import html

FONT = "font-family:system-ui,-apple-system,'Segoe UI',sans-serif;font-size:13px"


def box(n):
  x, y, w, h = n['x'], n['y'], n['w'], n['h']
  shape = n.get('shape', 'box')
  if shape == 'diamond':
    s = f'<polygon points="{x},{y-h/2} {x+w/2},{y} {x},{y+h/2} {x-w/2},{y}" class="fl-node fl-ask"/>'
  else:
    cls = 'fl-node fl-stop' if shape == 'stop' else 'fl-node'
    s = f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="6" class="{cls}"/>'
  lines = n['text']
  top = y - (len(lines) - 1) * 8
  for i, line in enumerate(lines):
    weight = ' font-weight="600"' if i == 0 and n.get('bold') else ''
    s += f'<text x="{x}" y="{top + i*16 + 4}" text-anchor="middle"{weight}>{html.escape(line)}</text>'
  return s


def anchor(n, side):
  x, y, w, h = n['x'], n['y'], n['w'], n['h']
  return {'top': (x, y-h/2), 'bottom': (x, y+h/2), 'left': (x-w/2, y), 'right': (x+w/2, y)}[side]


def edge(nodes, e):
  a, b = nodes[e['from']], nodes[e['to']]
  p1 = anchor(a, e.get('out', 'bottom'))
  p2 = anchor(b, e.get('in', 'top'))
  pts = [p1] + e.get('via', []) + [p2]
  if not e.get('via') and p1[0] != p2[0] and p1[1] != p2[1]:
    pts = [p1, (p2[0], p1[1]), p2] if e.get('out') in ('left', 'right') else [p1, (p1[0], p2[1]), p2]
  d = ' '.join(f'{x},{y}' for x, y in pts)
  s = f'<polyline points="{d}" class="fl-edge" marker-end="url(#fl-arrow)"/>'
  if e.get('label'):
    (x1, y1), (x2, y2) = pts[0], pts[1]
    lx, ly = (x1+x2)/2, (y1+y2)/2
    dx, dy = (0, -6) if y1 == y2 else (8, 4)
    anchor_ = 'middle' if y1 == y2 else 'start'
    s += f'<text x="{lx+dx}" y="{ly+dy}" text-anchor="{anchor_}" class="fl-label">{html.escape(e["label"])}</text>'
  return s


def svg(title, width, height, nodes, edges):
  body = ''.join(edge(nodes, e) for e in edges) + ''.join(box(n) for n in nodes.values())
  return (f'<figure class="flow"><svg viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}" style="{FONT}">'
          '<defs><marker id="fl-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
          '<path d="M0,0 L10,5 L0,10 z" class="fl-head"/></marker></defs>'
          f'{body}</svg></figure>')


def N(x, y, w, h, *text, **kw):
  return dict(x=x, y=y, w=w, h=h, text=list(text), **kw)


def life():
  nodes = {
    'new': N(60, 60, 100, 40, 'svt new', bold=True),
    'active': N(255, 60, 150, 56, 'Active', 'projects/, full', bold=True),
    'pub': N(490, 60, 180, 56, 'Published', 'projects/, full + .drp', bold=True),
    'arch': N(755, 60, 200, 90, 'Archived', 'VideoArchive drive', 'source/ export/', 'project.toml .drp', bold=True),
  }
  edges = [
    dict(**{'from': 'new', 'to': 'active', 'out': 'right', 'in': 'left'}),
    dict(**{'from': 'active', 'to': 'pub', 'out': 'right', 'in': 'left', 'label': 'publish'}),
    dict(**{'from': 'pub', 'to': 'arch', 'out': 'right', 'in': 'left', 'label': 'archive'}),
  ]
  return svg('Project life: new, active, published, archived', 870, 120, nodes, edges)


def archive():
  c = 260
  nodes = {
    'start': N(c, 25, 250, 34, 'svt archive 2026-11-kit-sampler', bold=True),
    'drp': N(c, 90, 220, 34, 'Save the .drp from Resolve'),
    'copy': N(c, 165, 300, 50, 'Copy source/ export/ project.toml .drp', 'to /Volumes/VideoArchive/svt-archive/'),
    'check': N(c, 265, 300, 90, 'Every copied file matches?', 'size + checksum', shape='diamond'),
    'stop': N(530, 265, 140, 50, 'Stop.', 'Nothing is deleted', shape='stop', bold=True),
    'warn': N(c, 365, 260, 34, 'Warn: the drive is the only copy'),
    'ask': N(c, 450, 220, 70, 'Delete the Mac copy?', shape='diamond'),
    'keep': N(90, 535, 150, 34, 'Keep both copies'),
    'del': N(430, 535, 150, 34, 'Delete from the Mac'),
    'rec': N(c, 610, 300, 34, 'Record archived_to, rebuild index.html'),
  }
  edges = [
    {'from': 'start', 'to': 'drp'},
    {'from': 'drp', 'to': 'copy'},
    {'from': 'copy', 'to': 'check'},
    {'from': 'check', 'to': 'stop', 'out': 'right', 'in': 'left', 'label': 'no'},
    {'from': 'check', 'to': 'warn', 'label': 'yes'},
    {'from': 'warn', 'to': 'ask'},
    {'from': 'ask', 'to': 'keep', 'out': 'left', 'in': 'top', 'label': 'no'},
    {'from': 'ask', 'to': 'del', 'out': 'right', 'in': 'top', 'label': 'yes'},
    {'from': 'keep', 'to': 'rec', 'out': 'bottom', 'in': 'left', 'via': [(90, 610)]},
    {'from': 'del', 'to': 'rec', 'out': 'bottom', 'in': 'right', 'via': [(430, 610)]},
  ]
  return svg('Archive flow: copy, check, warn, ask, then delete', 610, 640, nodes, edges)


def migrate():
  c = 220
  nodes = {
    'run': N(c, 25, 140, 34, 'svt migrate', bold=True),
    'dry': N(c, 95, 300, 34, 'Dry run: print every move and rename'),
    'ok': N(c, 185, 180, 70, 'Sam approves?', shape='diamond'),
    'fix': N(480, 185, 170, 50, 'Change the plan,', 'run the dry run again'),
    'apply': N(c, 275, 190, 34, 'svt migrate --apply'),
    'clean': N(c, 350, 290, 50, 'svt clean on the three big projects', 'about 70 GB back'),
  }
  edges = [
    {'from': 'run', 'to': 'dry'},
    {'from': 'dry', 'to': 'ok'},
    {'from': 'ok', 'to': 'fix', 'out': 'right', 'in': 'left', 'label': 'no'},
    {'from': 'fix', 'to': 'dry', 'out': 'top', 'in': 'right', 'via': [(480, 95)]},
    {'from': 'ok', 'to': 'apply', 'label': 'yes'},
    {'from': 'apply', 'to': 'clean'},
  ]
  return svg('Migration flow: dry run, approval, apply, clean', 590, 385, nodes, edges)


CSS = '''
  .flow { margin: 1rem 0; page-break-inside: avoid; }
  .flow svg { width: 100%; height: auto; max-width: 46rem; display: block; }
  .flow text { fill: var(--text); }
  .flow .fl-label { fill: var(--muted); font-size: 12px; font-style: italic; }
  .flow .fl-node { fill: var(--setup-bg); stroke: var(--muted); stroke-width: 1.2; }
  .flow .fl-ask { fill: var(--watch-bg); stroke: var(--watch-border); }
  .flow .fl-stop { stroke-dasharray: 4 3; }
  .flow .fl-edge { fill: none; stroke: var(--muted); stroke-width: 1.4; }
  .flow .fl-head { fill: var(--muted); }
'''

DIAGRAMS = [life, archive, migrate]
