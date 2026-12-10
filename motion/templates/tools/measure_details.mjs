// Find where each detail of a loaded sample sits, for the overview modal's labeled boxes.
//
//   node motion/templates/tools/measure_details.mjs < jobs.json > marks.json
//
// jobs.json: [{key, template, vars, still, features: [{label, off}]}]. For each job the template
// loads in headless Chrome (the one HyperFrames downloaded) at 1920x1080 with the loaded vars, and
// again once per feature with that feature's off vars, each seeked to the still time. A feature's
// box is the union of the elements that are gone, or whose own text, source or colors changed, when
// it is off. Cards that only resize around it don't count, which is what a pixel diff got wrong.
// Prints [{key, marks: [{label, box: [x, y, w, h] in percent] | null}]}].
import { readFileSync, readdirSync, existsSync } from 'node:fs'
import { homedir } from 'node:os'
import { join, dirname } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { createRequire } from 'node:module'

const HERE = dirname(fileURLToPath(import.meta.url))
const TEMPLATES = join(HERE, '..')
const require = createRequire(join(TEMPLATES, '..', 'package.json'))
const puppeteer = require('puppeteer-core')

function chromePath () {
  const root = join(homedir(), '.cache', 'hyperframes', 'chrome', 'chrome-headless-shell')
  const versions = existsSync(root) ? readdirSync(root).sort() : []
  for (const v of versions.reverse()) {
    const p = join(root, v, 'chrome-headless-shell-mac-arm64', 'chrome-headless-shell')
    if (existsSync(p)) return p
  }
  throw new Error(`no chrome-headless-shell under ${root}; render one template first so HyperFrames downloads it`)
}

function defaults (template) {
  const html = readFileSync(join(TEMPLATES, template, 'index.html'), 'utf8')
  const m = html.match(/data-composition-variables='(\[[\s\S]*?\])'/)
  const out = {}
  if (m) for (const v of JSON.parse(m[1])) out[v.id] = v.default
  return out
}

// every element's own look at the still time, keyed by a path that survives siblings resizing
async function snapshot (page, template, vars, still) {
  page.on('console', m => { if (m.type() === 'error') process.stderr.write(`console in ${template}: ${m.text()}\n`) })
  page.on('pageerror', e => process.stderr.write(`page error in ${template}: ${e.message}\n`))
  await page.evaluateOnNewDocument(v => {
    window.__hyperframes = { getVariables: () => v }
    addEventListener('unhandledrejection', e => console.error('unhandled: ' + (e.reason && e.reason.stack || e.reason)))
  }, vars)
  await page.goto(pathToFileURL(join(TEMPLATES, template, 'index.html')).href, { waitUntil: 'load' })
  // polled from here: page.waitForFunction never resolves in these pages (the kit holds the clock)
  for (let i = 0; ; i++) {
    if (await page.evaluate(() => !!(window.__timelines && window.__timelines.root))) break
    if (i > 150) throw new Error(`${template} never built its timeline`)
    await new Promise(r => setTimeout(r, 100))
  }
  return page.evaluate(t => {
    window.__timelines.root.seek(t, false)
    const out = {}
    // tag, id, first class and place among siblings with the same: later classes come and go (dim),
    // so they are part of the look, not the key
    const sig = e => e.tagName + (e.id ? '#' + e.id : '') + '.' + String(e.getAttribute('class') || '').trim().split(/\s+/)[0]
    const key = el => {
      const parts = []
      for (let e = el; e && e.id !== 'root' && e !== document.body; e = e.parentElement) {
        const same = [...(e.parentElement ? e.parentElement.children : [])].filter(x => sig(x) === sig(e))
        parts.unshift(sig(e) + ':' + same.indexOf(e))
      }
      return parts.join('>')
    }
    for (const el of document.querySelectorAll('#root *')) {
      const cs = getComputedStyle(el)
      // text is boxed by its glyphs, not its full-width row; a card with a fill keeps its own box
      let r = el.getBoundingClientRect()
      // a visible border frames the element the same way a fill does (the outro's dashed guides)
      const framed = ['Top', 'Right', 'Bottom', 'Left'].some(s => cs['border' + s + 'Style'] !== 'none' && parseFloat(cs['border' + s + 'Width']) > 0)
      const filled = framed || cs.backgroundImage !== 'none' || !/rgba\(0, 0, 0, 0\)|transparent/.test(cs.backgroundColor)
      if (!filled && el.textContent.trim() && !el.querySelector('img, svg, video, canvas')) {
        const range = document.createRange()
        range.selectNodeContents(el)
        const tr = range.getBoundingClientRect()
        if (tr.width > 0 && tr.height > 0) r = tr
      }
      const visible = r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && Number(cs.opacity) > 0.02
      const own = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim()
      out[key(el)] = {
        box: [r.left, r.top, r.width, r.height], visible,
        // an arrow's d is left out: arrows re-route whenever a card above them moves
        look: [own, String(el.getAttribute('class') || ''), el.getAttribute('src') || el.getAttribute('href') || '',
               cs.color, cs.backgroundColor, cs.backgroundImage, cs.borderColor, cs.fill, cs.stroke,
               el.getAttribute('stroke') || '', el.getAttribute('opacity') || '', cs.boxShadow].join('|')
      }
    }
    return out
  }, still)
}

function union (boxes) {
  if (!boxes.length) return null
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity
  for (const [x, y, w, h] of boxes) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x + w); y1 = Math.max(y1, y + h) }
  const pad = 8
  x0 = Math.max(0, x0 - pad); y0 = Math.max(0, y0 - pad); x1 = Math.min(1920, x1 + pad); y1 = Math.min(1080, y1 + pad)
  const pct = (a, d) => Math.round(10000 * a / d) / 100
  return [pct(x0, 1920), pct(y0, 1080), pct(x1 - x0, 1920), pct(y1 - y0, 1080)]
}

const jobs = JSON.parse(readFileSync(0, 'utf8'))
const browser = await puppeteer.launch({ executablePath: chromePath(), args: ['--allow-file-access-from-files'] })
const results = []
try {
  for (const job of jobs) {
    const base = { ...defaults(job.template), ...job.vars }
    const fresh = async () => { const p = await browser.newPage(); await p.setViewport({ width: 1920, height: 1080 }); return p }
    let page = await fresh()
    const on = await snapshot(page, job.template, base, job.still)
    await page.close()
    const marks = []
    for (const f of job.features) {
      page = await fresh()
      const off = await snapshot(page, job.template, { ...base, ...f.off }, job.still)
      await page.close()
      const hits = Object.entries(on)
        .filter(([k, a]) => a.visible && (!off[k] || !off[k].visible || off[k].look !== a.look))
      if (process.env.MEASURE_DEBUG) process.stderr.write(`${job.key} ${f.label}: ${hits.map(([k, a]) => k + ' ' + a.box.map(Math.round)).join('\n  ')}\n`)
      const changed = hits.map(([, a]) => a.box)
      // a container that changed (a highlight fill) swallows its children; that is the box we want
      marks.push({ label: f.label, box: union(changed) })
    }
    results.push({ key: job.key, marks })
    process.stderr.write(`ok ${job.key}: ${marks.filter(m => m.box).length}/${marks.length}\n`)
  }
} finally {
  await browser.close()
}
process.stdout.write(JSON.stringify(results, null, 2) + '\n')
