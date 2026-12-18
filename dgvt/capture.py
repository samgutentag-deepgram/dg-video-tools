"""dgvt capture: record a web page from a small TOML plan, the same way every time.

Nothing is screen-recorded. Headless Chrome (the one on this Mac, through cdp.py) lays the page
out at a 1920x1080 CSS viewport and device scale 2, and every frame is set up and grabbed on a
virtual clock: frame n is time n / fps, the scroll position and highlight opacity at that time are
put on the page, then the frame is captured. Scrolls come out perfectly smooth, and two runs of
the same plan on the same page give the same video. Frames go straight to ffmpeg as ProRes 422.

A plan:

  url = "https://example.com/docs/page"
  hide = [".announcement-banner", "#cookie-bar"]     # gone from layout, every frame
  # viewport = [1920, 1080]   scale = 2   fps = "23.976"   settle = 1.0   preload = true

  [[step]]
  hold = 1.5                                        # seconds of the page as it is

  [[step]]
  scroll_to = "h2#pricing"                          # a selector, "text=Some heading", or pixels
  seconds = 3
  ease = "in-out"                                   # linear, in, out, in-out
  offset = 96                                       # CSS px kept above the target

  [[step]]
  highlight = "pre code"                            # fades in a box around it, stays until unhighlight
  cursor = true                                     # optional: a pointer glides onto it first, and the
                                                    # box turns on as it lands (or cursor = [x, y], the
                                                    # start in CSS px; cursor_seconds = 1.0, the move)
  [[step]]
  hold = 2
  [[step]]
  unhighlight = true
  [[step]]
  click = "text=Next"                               # instant; the page settles before the next frame
  [[step]]
  wait_for = "article h1"                           # instant; waits until it is on the page
  [[step]]
  goto = "http://localhost:3000/other"              # instant
  [[step]]
  hide = ".chat-widget"                             # instant; adds to the hidden list

Only hold, scroll_to, highlight and unhighlight take time on screen. The rest happen between two
frames, so the viewer sees the page before and after, never a load.
"""
import base64
import json
import math
import pathlib
import subprocess
import sys
import time
import tomllib
from collections import Counter
from fractions import Fraction

from . import cdp, paths

TIMED = ('hold', 'scroll_to', 'highlight', 'unhighlight')
INSTANT = ('goto', 'wait_for', 'click', 'hide')
ACTIONS = TIMED + INSTANT
MODIFIERS = {'seconds', 'ease', 'offset', 'within', 'timeout', 'fade', 'padding', 'note', 'cursor', 'cursor_seconds'}
EASES = ('linear', 'in', 'out', 'in-out')
NAMED_RATES = {'23.976': Fraction(24000, 1001), '29.97': Fraction(30000, 1001),
               '59.94': Fraction(60000, 1001), '47.952': Fraction(48000, 1001)}
DEFAULT_SCROLL_SECONDS = 2.0
DEFAULT_FADE = 0.4
# the optional cursor on a highlight step (Mac, brand review frame 21, 2026-12-17): it glides in from
# low on the right, where nothing is usually highlighted, over CURSOR_SECONDS, then the box fades in
CURSOR_SECONDS = 1.0
CURSOR_FROM = (0.72, 0.9)   # start, as a fraction of the viewport
CURSOR_PRESS = 0.2          # seconds of the little press as it lands


class PlanError(ValueError):
  pass


# ---------------------------------------------------------------- the plan

def parse_fps(text):
  """'23.976', '24000/1001', '24' or 23.976 -> an exact Fraction."""
  text = str(text).strip().replace(' DF', '')
  if text in NAMED_RATES:
    return NAMED_RATES[text]
  try:
    rate = Fraction(text)
  except (ValueError, ZeroDivisionError):
    raise PlanError(f'fps "{text}" is not a frame rate (try 23.976, 24000/1001 or 30)')
  if rate <= 0:
    raise PlanError(f'fps must be above zero, not {text}')
  # 23.976 typed as a decimal is 24000/1001
  return rate.limit_denominator(1001) if rate.denominator > 1001 else rate


def load_plan(path):
  path = pathlib.Path(path)
  try:
    with open(path, 'rb') as f:
      raw = tomllib.load(f)
  except tomllib.TOMLDecodeError as error:
    raise PlanError(f'{path}: {error}')
  return parse_plan(raw, name=path.stem)


def parse_plan(raw, name='capture'):
  if not isinstance(raw.get('url'), str) or not raw['url']:
    raise PlanError('the plan needs a url = "..." at the top')
  viewport = raw.get('viewport', [1920, 1080])
  if (not isinstance(viewport, list) or len(viewport) != 2
          or not all(isinstance(v, int) and v > 0 for v in viewport)):
    raise PlanError('viewport is [width, height] in CSS pixels, like [1920, 1080]')
  scale = raw.get('scale', 2)
  if not isinstance(scale, (int, float)) or scale <= 0:
    raise PlanError('scale is the device scale factor, like 2')
  hide = raw.get('hide', [])
  hide = [hide] if isinstance(hide, str) else hide
  if not isinstance(hide, list) or not all(isinstance(h, str) for h in hide):
    raise PlanError('hide is a list of CSS selectors')
  steps = [_step(n + 1, s) for n, s in enumerate(raw.get('step', []))]
  if not any(s['seconds'] > 0 for s in steps):
    raise PlanError('the plan records nothing: add a [[step]] with hold, scroll_to or highlight')
  plan = {
    'name': name, 'url': raw['url'], 'viewport': tuple(viewport), 'scale': scale,
    'fps': parse_fps(raw['fps']) if 'fps' in raw else None,
    'hide': hide, 'steps': steps,
    'settle': float(raw.get('settle', 1.0)),
    'preload': bool(raw.get('preload', True)),
    'freeze': bool(raw.get('freeze', True)),
    'highlight': {'color': raw.get('highlight_color'), 'padding': int(raw.get('highlight_padding', 8))},
    'timeout': float(raw.get('timeout', 20)),
  }
  return plan


def _step(n, raw):
  if not isinstance(raw, dict):
    raise PlanError(f'step {n} is not a table')
  actions = [k for k in raw if k in ACTIONS]
  unknown = [k for k in raw if k not in ACTIONS and k not in MODIFIERS]
  if unknown:
    raise PlanError(f'step {n}: unknown key {", ".join(unknown)} (actions: {", ".join(ACTIONS)})')
  if len(actions) != 1:
    raise PlanError(f'step {n} needs exactly one action ({", ".join(ACTIONS)}), has {len(actions) or "none"}')
  action = actions[0]
  value = raw[action]
  step = {'n': n, 'action': action, 'value': value, 'note': raw.get('note', '')}
  if action == 'hold':
    if not isinstance(value, (int, float)) or value <= 0:
      raise PlanError(f'step {n}: hold is a number of seconds above zero')
    step['seconds'] = float(value)
  elif action == 'scroll_to':
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
      raise PlanError(f'step {n}: scroll_to is a selector or a pixel offset')
    step['seconds'] = float(raw.get('seconds', DEFAULT_SCROLL_SECONDS))
    step['ease'] = raw.get('ease', 'in-out')
    if step['ease'] not in EASES:
      raise PlanError(f'step {n}: ease is one of {", ".join(EASES)}')
    step['offset'] = float(raw.get('offset', 96))
    step['within'] = raw.get('within')
  elif action in ('highlight', 'unhighlight'):
    if action == 'highlight' and not isinstance(value, str):
      raise PlanError(f'step {n}: highlight is a selector')
    fade = float(raw.get('fade', DEFAULT_FADE if action == 'highlight' else 0.3))
    step['fade'] = fade
    step['cursor'] = _cursor(n, action, raw)
    step['cursor_seconds'] = float(raw.get('cursor_seconds', CURSOR_SECONDS)) if step['cursor'] else 0.0
    if step['cursor'] and step['cursor_seconds'] <= 0:
      raise PlanError(f'step {n}: cursor_seconds is how long the cursor moves, above zero')
    needed = fade + step['cursor_seconds']
    step['seconds'] = float(raw.get('seconds', needed))
    step['padding'] = raw.get('padding')
    if step['seconds'] < needed:
      what = 'the cursor move and the fade' if step['cursor'] else 'the fade'
      raise PlanError(f'step {n}: seconds ({step["seconds"]}) is shorter than {what} ({needed:g})')
  else:
    if action == 'hide':
      value = [value] if isinstance(value, str) else value
      if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise PlanError(f'step {n}: hide is a selector or a list of them')
      step['value'] = value
    elif not isinstance(value, str) or not value:
      raise PlanError(f'step {n}: {action} needs a {"URL" if action == "goto" else "selector"}')
    if 'seconds' in raw:
      raise PlanError(f'step {n}: {action} happens between frames and takes no seconds; '
                      'follow it with a hold')
    step['seconds'] = 0.0
    step['timeout'] = float(raw.get('timeout', 0)) or None
  if step['seconds'] < 0:
    raise PlanError(f'step {n}: seconds below zero')
  return step


def _cursor(n, action, raw):
  """A highlight step's cursor: None, True (start low right) or an [x, y] start in CSS px."""
  if 'cursor_seconds' in raw and not raw.get('cursor'):
    raise PlanError(f'step {n}: cursor_seconds needs cursor = true')
  value = raw.get('cursor')
  if value is None or value is False:
    return None
  if action != 'highlight':
    raise PlanError(f'step {n}: cursor goes on a highlight step')
  if value is True:
    return True
  if (isinstance(value, list) and len(value) == 2
          and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value)):
    return [float(v) for v in value]
  raise PlanError(f'step {n}: cursor is true, or [x, y] where it starts in CSS px')


def ease(kind, p):
  p = min(1.0, max(0.0, p))
  if kind == 'linear':
    return p
  if kind == 'in':
    return p * p * p
  if kind == 'out':
    return 1 - (1 - p) ** 3
  return 4 * p * p * p if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def cursor_at(now, move):
  """Where a highlight step's cursor is `now` seconds in: it fades in over its first 0.2 s, glides
  (in-out) for `move` seconds, then presses once as it lands, when the box starts to fade in."""
  p = ease('in-out', now / move) if move else 1.0
  alpha = min(1.0, now / 0.2)
  scale = 1.0
  if move <= now < move + CURSOR_PRESS:
    scale = 1.0 - 0.12 * math.sin(math.pi * (now - move) / CURSOR_PRESS)
  return {'p': p, 'alpha': alpha, 'scale': scale}


def frame_spans(steps, fps):
  """[(step, first_frame, frame_count)]. Boundaries round from the running total of seconds, so a
  long plan never drifts off the clock by more than half a frame."""
  spans, clock, done = [], Fraction(0), 0
  for step in steps:
    clock += Fraction(step['seconds']).limit_denominator(100000)
    end = int(round(clock * fps))
    spans.append((step, done, end - done))
    done = end
  return spans


# ---------------------------------------------------------------- frame rate and output

def _resolve_rate(project_name):
  """The timeline rate of the project open in Resolve, only when it is this one. Never loads or
  switches projects: a running edit is left as it is."""
  try:
    if subprocess.run(['pgrep', '-x', 'Resolve'], capture_output=True).returncode != 0:
      return None
    probe = subprocess.run(
      [sys.executable, '-c', 'from dgvt import resolve_build as rb\n'
       'p = rb.connect().GetProjectManager().GetCurrentProject()\n'
       'print((p.GetName() if p else "") + "\\t" + str(p.GetSetting("timelineFrameRate") if p else ""))'],
      capture_output=True, text=True, timeout=20, cwd=str(pathlib.Path(__file__).resolve().parent.parent))
  except (OSError, subprocess.TimeoutExpired):
    return None
  name, _, rate = probe.stdout.strip().partition('\t')
  return rate if probe.returncode == 0 and name == project_name and rate else None


def _takes_rate(folder):
  """The most common frame rate among the project's recorded takes (the camera's rate)."""
  rates = Counter()
  for clip in sorted(pathlib.Path(folder).glob('*')) if folder and pathlib.Path(folder).is_dir() else []:
    if clip.suffix.lower() not in ('.mov', '.mp4'):
      continue
    try:
      out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                            'stream=r_frame_rate', '-of', 'csv=p=0', str(clip)],
                           capture_output=True, text=True, timeout=20).stdout.strip()
      if out:
        rates[Fraction(out).limit_denominator(1001)] += 1
    except (OSError, ValueError, ZeroDivisionError, subprocess.TimeoutExpired):
      continue
  return rates.most_common(1)[0][0] if rates else None


def choose_fps(flag, plan, project, brand, resolve_rate=_resolve_rate, takes_rate=_takes_rate):
  """(fps, where it came from). Same order of trust as the rest of dgvt: what you said, then the
  Resolve project's timeline rate (what assemble matches), then the camera's, then brand.toml."""
  if flag:
    return parse_fps(flag), '--fps'
  if plan.get('fps'):
    return plan['fps'], 'the plan'
  if project is not None:
    rate = resolve_rate(project.name)
    if rate:
      return parse_fps(rate), f'Resolve project "{project.name}"'
    rate = takes_rate(project.takes if project.new else None)
    if rate:
      return rate, 'the recorded takes'
  return parse_fps(brand['formats']['landscape']['fps']), 'brand.toml'


def output_path(plan, out, project):
  """Where a capture lands: -o, else <project>/source/screen/<plan name>.mov. `plan` only needs
  a 'name' (a .tape passes {'name': its stem})."""
  if out:
    return pathlib.Path(out).expanduser()
  if project is None:
    raise SystemExit('Not inside a project: pass --project <folder> (writes to its source/screen/) '
                     'or -o <file.mov>.')
  if not project.new:
    raise SystemExit(f'{project.root} is in the older layout, with no source/screen/. Pass -o, or move it '
                     'with `dgvt migrate`.')
  return project.screen / f'{plan["name"]}.mov'


def takes_snippet(project, out, seconds, angle='browser'):
  clip = out.stem.replace(' ', '-')
  file = project.rel(out) if project is not None else str(out)
  return (f'[clips.{clip}]\nfile = "{file}"\nangle = "{angle}"\n\n'
          f'[[take]]\nbeat = "B00"        # the section it plays in\nclip = "{clip}"\n'
          f'in = 0.0\nout = {seconds:.3f}\nnote = "scripted capture: {out.name}"')


# ---------------------------------------------------------------- the page

PAGE_JS = r"""
(() => {
  if (window.__dgvt) return;
  const find = (sel) => {
    if (sel.startsWith('text=')) {
      const want = sel.slice(5).trim().toLowerCase();
      const tags = 'h1,h2,h3,h4,h5,h6,a,button,summary,label,th,td,li,p,span,code,div';
      let best = null;
      for (const el of document.querySelectorAll(tags)) {
        const text = (el.innerText || el.textContent || '').trim().toLowerCase();
        if (!text.includes(want)) continue;
        if (!best || best.contains(el)) best = el;
      }
      return best;
    }
    try { return document.querySelector(sel); }
    catch (e) {
      // ids that start with a digit ("#2026-11-20-...") are not valid CSS; look them up as ids
      if (/^#[^\s.>+~\[:]+$/.test(sel)) return document.getElementById(sel.slice(1));
      throw new Error(`"${sel}" is not a valid CSS selector`);
    }
  };
  const scroller = (within) => within ? find(within) : (document.scrollingElement || document.documentElement);
  window.__dgvt = {
    find, scroller,
    css: '',
    ensure() {
      let s = document.getElementById('__dgvt_style');
      if (!s) { s = document.createElement('style'); s.id = '__dgvt_style'; (document.head || document.documentElement).appendChild(s); }
      if (s.textContent !== this.css) s.textContent = this.css;
      let o = document.getElementById('__dgvt_overlay');
      if (!o) {
        o = document.createElement('div'); o.id = '__dgvt_overlay';
        o.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:2147483647;';
        document.documentElement.appendChild(o);
      }
      return o;
    },
    target(sel, offset, within) {
      const el = find(sel);
      if (!el) return null;
      const box = scroller(within);
      const top = el.getBoundingClientRect().top;
      const base = within ? box.getBoundingClientRect().top : 0;
      const y = box.scrollTop + top - base - offset;
      return Math.max(0, Math.min(y, box.scrollHeight - box.clientHeight));
    },
    clamp(y, within) {
      const box = scroller(within);
      return Math.max(0, Math.min(y, box.scrollHeight - box.clientHeight));
    },
    frame(y, within, boxes, color, cursor) {
      const o = this.ensure();
      this.pointer(cursor);
      if (y !== null) {
        const box = scroller(within);
        if (box === document.scrollingElement || box === document.documentElement) window.scrollTo(0, y);
        else box.scrollTop = y;
      }
      while (o.children.length > boxes.length) o.lastChild.remove();
      boxes.forEach(([sel, alpha, pad], i) => {
        const el = find(sel);
        let d = o.children[i];
        if (!d) { d = document.createElement('div'); o.appendChild(d); }
        if (!el || alpha <= 0) { d.style.display = 'none'; return; }
        const r = el.getBoundingClientRect();
        d.style.cssText = `position:fixed;display:block;box-sizing:border-box;left:${r.left - pad}px;` +
          `top:${r.top - pad}px;width:${r.width + 2 * pad}px;height:${r.height + 2 * pad}px;` +
          `border:3px solid ${color};border-radius:10px;background:${color}1f;` +
          `box-shadow:0 0 0 6px ${color}33;opacity:${alpha};`;
      });
      return true;
    },
    // the cursor: a plain arrow, black with a white edge, its tip at a point that glides from where
    // it starts to the middle of the target, eased by the caller (p 0..1); press shrinks it a little
    pointer(c) {
      let d = document.getElementById('__dgvt_cursor');
      if (!c || c.alpha <= 0) { if (d) d.style.display = 'none'; return; }
      if (!d) {
        d = document.createElement('div'); d.id = '__dgvt_cursor';
        d.innerHTML = '<svg width="30" height="44" viewBox="0 0 30 44" xmlns="http://www.w3.org/2000/svg">' +
          '<path d="M2 2 L2 36 L10.5 28.5 L16.5 42 L22 39.5 L16 26.5 L27.5 26.5 Z" fill="#000" stroke="#fff" ' +
          'stroke-width="2.5" stroke-linejoin="round"/></svg>';
        document.documentElement.appendChild(d);
      }
      const el = find(c.sel);
      let tx = c.from[0], ty = c.from[1];
      if (el) { const r = el.getBoundingClientRect(); tx = r.left + r.width / 2; ty = r.top + r.height / 2; }
      const x = c.from[0] + (tx - c.from[0]) * c.p, y = c.from[1] + (ty - c.from[1]) * c.p;
      d.style.cssText = `position:fixed;display:block;left:${x - 2}px;top:${y - 2}px;pointer-events:none;` +
        `z-index:2147483647;opacity:${c.alpha};transform:scale(${c.scale});transform-origin:2px 2px;` +
        `filter:drop-shadow(0 2px 3px rgba(0,0,0,0.35));`;
    },
  };
})();
"""

# animations jump straight to their end state (a fade-in shows, a spinner stops), so no frame
# depends on how long a page took to load
FREEZE_CSS = ('*,*::before,*::after{animation-duration:0s!important;animation-delay:0s!important;'
              'animation-iteration-count:1!important;transition-duration:0s!important;'
              'transition-delay:0s!important;caret-color:transparent!important;scroll-behavior:auto!important}'
              'html,body{scroll-behavior:auto!important}')


def page_css(hide, freeze):
  css = ''.join(f'{sel}{{display:none!important}}' for sel in hide)
  return css + (FREEZE_CSS if freeze else '')


class Session:
  """The page and everything set on it: what is hidden, where it is scrolled, what is highlighted."""

  def __init__(self, page, plan, color, log=print):
    self.page, self.plan, self.color, self.log = page, plan, color, log
    self.hide = list(plan['hide'])
    self.y = None
    self.within = None
    self.boxes = []          # [selector, alpha, padding]
    self.cursor = None       # {sel, from, p, alpha, scale} while a highlight step's cursor is up

  def install(self):
    self.page.evaluate(PAGE_JS)
    self.page.evaluate(f'window.__dgvt.css = {json.dumps(page_css(self.hide, self.plan["freeze"]))}; '
                       'window.__dgvt.ensure(); true')

  def settle(self, timeout):
    """Fonts loaded, images done, then the plan's settle time for scripts that draw late."""
    self.page.evaluate('document.fonts ? document.fonts.ready.then(() => true) : true', await_promise=True)
    self.page.evaluate(f"""new Promise(done => {{
      const end = Date.now() + {int(timeout * 1000)};
      const check = () => {{
        const busy = [...document.images].some(i => !i.complete);
        if (!busy || Date.now() > end) done(true); else setTimeout(check, 100);
      }};
      check();
    }})""", await_promise=True)
    time.sleep(self.plan['settle'])

  def goto(self, url, timeout):
    self.page.events.clear()
    result = self.page.send('Page.navigate', url=url)
    if result.get('errorText'):
      raise SystemExit(f'Could not open {url}: {result["errorText"]}')
    try:
      self.page.wait_event('Page.loadEventFired', timeout=timeout)
    except cdp.CDPError:
      self.log(f'  {url} still loading after {timeout:.0f}s; recording what is there')
    self.install()
    if self.plan['preload']:
      self.preload()
    self.settle(timeout)
    self.install()
    self.y = 0
    self.page.evaluate('window.scrollTo(0, 0); true')

  def preload(self):
    """Scroll the whole page once, off the record, so lazy images and late sections are loaded
    before the first frame."""
    self.page.evaluate("""(async () => {
      const box = document.scrollingElement || document.documentElement;
      for (let y = 0; y < box.scrollHeight; y += innerHeight * 0.8) {
        window.scrollTo(0, y); await new Promise(r => setTimeout(r, 120));
      }
      window.scrollTo(0, 0); return true;
    })()""", await_promise=True)

  def wait_for(self, selector, timeout):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
      self.install()
      if self.page.evaluate(f'!!window.__dgvt.find({json.dumps(selector)})'):
        return
      time.sleep(0.1)
    raise SystemExit(f'"{selector}" never appeared on {self.current_url()} within {timeout:.0f}s')

  def current_url(self):
    return self.page.evaluate('location.href')

  def target(self, step):
    value = step['value']
    within = step.get('within')
    if isinstance(value, str):
      y = self.page.evaluate(f'window.__dgvt.target({json.dumps(value)}, {step["offset"]}, {json.dumps(within)})')
      if y is None:
        raise SystemExit(f'step {step["n"]}: scroll_to "{value}" matches nothing on {self.current_url()}')
      return y
    return self.page.evaluate(f'window.__dgvt.clamp({float(value)}, {json.dumps(within)})')

  def current_y(self, within):
    return self.page.evaluate(f'window.__dgvt.scroller({json.dumps(within)}).scrollTop')

  def click(self, selector, timeout):
    box = self.page.evaluate(f"""(() => {{
      const el = window.__dgvt.find({json.dumps(selector)});
      if (!el) return null;
      const r = el.getBoundingClientRect();
      return [r.left + r.width / 2, r.top + r.height / 2, r.bottom > 0 && r.top < innerHeight];
    }})()""")
    if not box:
      raise SystemExit(f'click "{selector}" matches nothing on {self.current_url()}')
    x, y, visible = box
    if not visible:
      raise SystemExit(f'click "{selector}": it is off screen. Add a scroll_to before the click.')
    before = self.current_url()
    self.page.events.clear()
    for kind in ('mousePressed', 'mouseReleased'):
      self.page.send('Input.dispatchMouseEvent', type=kind, x=x, y=y, button='left', clickCount=1)
    # park the pointer in a corner so no hover state is left behind
    self.page.send('Input.dispatchMouseEvent', type='mouseMoved', x=0, y=0)
    time.sleep(0.3)
    if any(e['method'] == 'Page.frameStartedLoading' for e in self.page.events):
      try:
        self.page.wait_event('Page.loadEventFired', timeout=timeout)
      except cdp.CDPError:
        pass
    self.install()
    self.settle(timeout)
    self.install()
    after = self.current_url()
    if after != before:
      self.log(f'  click went to {after}')
      self.y = self.current_y(None)
      self.within = None

  def draw(self, y):
    self.page.evaluate(f'window.__dgvt.frame({json.dumps(y)}, {json.dumps(self.within)}, '
                       f'{json.dumps(self.boxes)}, {json.dumps(self.color)}, {json.dumps(self.cursor)})')

  def shoot(self):
    data = self.page.send('Page.captureScreenshot', format='png', fromSurface=True,
                          captureBeyondViewport=False)['data']
    return base64.b64decode(data)


def _encoder(out, fps, size):
  width, height = size
  rate = f'{fps.numerator}/{fps.denominator}'
  return ['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', rate, '-c:v', 'png', '-i', '-',
          '-vf', f'scale={width}:{height}:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv422p10le',
          '-c:v', 'prores_ks', '-profile:v', '2', '-vendor', 'apl0', '-r', rate,
          '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
          str(out)]


def render(plan, out, fps, size, color, frames_dir=None, log=print, chrome=None):
  """Record the plan to `out`. Returns (frame count, seconds). `frames_dir` also keeps each
  frame as a PNG (for tests and for checking a frame by eye)."""
  out = pathlib.Path(out)
  out.parent.mkdir(parents=True, exist_ok=True)
  partial = out.with_name(out.stem + '.partial' + out.suffix)
  spans = frame_spans(plan['steps'], fps)
  total = spans[-1][1] + spans[-1][2]
  width, height = plan['viewport']
  started = time.monotonic()
  with cdp.Chrome(binary=chrome) as page:
    page.send('Page.enable')
    page.send('Runtime.enable')
    page.send('Emulation.setDeviceMetricsOverride', width=width, height=height,
              deviceScaleFactor=plan['scale'], mobile=False)
    session = Session(page, plan, color, log=log)
    session.goto(plan['url'], plan['timeout'])
    encoder = subprocess.Popen(_encoder(partial, fps, size), stdin=subprocess.PIPE)
    written = 0
    last = None
    try:
      for step, first, count in spans:
        action, value = step['action'], step['value']
        timeout = step.get('timeout') or plan['timeout']
        if action == 'goto':
          session.goto(value, timeout)
          last = None
        elif action == 'wait_for':
          session.wait_for(value, timeout)
          last = None
        elif action == 'click':
          session.click(value, timeout)
          last = None
        elif action == 'hide':
          session.hide += value
          session.install()
          last = None
        changing = action in ('scroll_to', 'highlight', 'unhighlight')
        if action == 'scroll_to':
          session.within = step.get('within')
          start = session.current_y(session.within)
          end = session.target(step)
          log(f'  step {step["n"]}: scroll {start:.0f} -> {end:.0f} px over {step["seconds"]:g}s')
        elif action == 'highlight':
          pad = step['padding'] if step['padding'] is not None else plan['highlight']['padding']
          session.boxes.append([value, 0.0, pad])
          box = session.boxes[-1]
          move = step['cursor_seconds']
          if step['cursor']:
            origin = step['cursor'] if step['cursor'] is not True else [width * CURSOR_FROM[0], height * CURSOR_FROM[1]]
            session.cursor = {'sel': value, 'from': origin, 'p': 0.0, 'alpha': 0.0, 'scale': 1.0}
        elif action == 'unhighlight':
          fading = [list(b) for b in session.boxes]
          cursor_alpha = session.cursor['alpha'] if session.cursor else 0.0
        for i in range(count):
          t = (i + 1) / count if count else 1.0
          if action == 'scroll_to':
            session.y = start + (end - start) * ease(step['ease'], t)
          elif action == 'highlight':
            now = float((i + 1) / fps)
            lit = now - move
            box[1] = (min(1.0, lit / step['fade']) if step['fade'] else 1.0) if lit >= 0 else 0.0
            if step['cursor']:
              session.cursor.update(cursor_at(now, move))
          elif action == 'unhighlight':
            alpha = max(0.0, 1 - ((i + 1) / fps) / step['fade']) if step['fade'] else 0.0
            session.boxes = [[sel, a * alpha, pad] for sel, a, pad in fading]
            if session.cursor:
              session.cursor['alpha'] = cursor_alpha * alpha
          if changing or last is None:
            session.draw(session.y)
            last = session.shoot()
            if frames_dir:
              pathlib.Path(frames_dir).mkdir(parents=True, exist_ok=True)
              (pathlib.Path(frames_dir) / f'{written:05d}.png').write_bytes(last)
          elif frames_dir:
            (pathlib.Path(frames_dir) / f'{written:05d}.png').write_bytes(last)
          encoder.stdin.write(last)
          written += 1
          if written % 48 == 0:
            log(f'  frame {written}/{total}  ({time.monotonic() - started:.0f}s)')
        if action == 'scroll_to':
          session.y = end
        elif action == 'highlight':
          box[1] = 1.0
          if step['cursor']:
            session.cursor.update(p=1.0, alpha=1.0, scale=1.0)
        elif action == 'unhighlight':
          session.boxes = []
          session.cursor = None
        if changing:
          last = None
      encoder.stdin.close()
      if encoder.wait() != 0:
        raise SystemExit('ffmpeg could not write the ProRes file (see the error above)')
    except BaseException:
      if encoder.stdin and not encoder.stdin.closed:
        encoder.stdin.close()
      encoder.kill()
      encoder.wait()
      partial.unlink(missing_ok=True)
      raise
  partial.replace(out)
  return written, float(Fraction(written) / fps)
