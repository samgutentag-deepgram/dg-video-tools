// Writes a fenced cue block, the same text dgvt/cueblock.py reads. gallery.py inlines this file
// into the gallery page; tests/test_configurator.py runs blockText() under node and parses the
// result with dgvt, so the two can't drift.

const SIDE_WORDS = ['', 'screen right', 'screen left', 'my right', 'my left', 'centered']

// a value dgvt reads back unchanged: quotes keep empty values and edge spaces, \n is a line break
function blockValue (value) {
  let text = String(value).replace(/\r?\n/g, '\\n')
  const quote = text === '' || text !== text.trim() || (text.length > 1 && text[0] === '"' && text.at(-1) === '"')
  return quote ? '"' + text + '"' : text
}

// def: {category, type, variables: [{id, type, default}]}; values: {id: value} for the fields
// to write; place: {side, at}. Fields are written in the template's own order.
function blockText (def, values, place = {}) {
  const lines = ['```cue ' + def.category, 'type: ' + def.type]
  if (place.side) lines.push('side: ' + place.side)
  const at = Number(place.at || 0)
  if (at) lines.push('at: ' + (at > 0 ? '+' : '') + at)
  for (const v of def.variables) {
    if (!(v.id in values)) continue
    lines.push(v.id + ': ' + blockValue(values[v.id]))
  }
  lines.push('```')
  return lines.join('\n')
}

// the fields that differ from the template default; all of them when every is true
function changedValues (def, form, every) {
  const out = {}
  for (const v of def.variables) {
    if (!(v.id in form)) continue
    const value = form[v.id]
    if (v.type === 'number') {
      if (value === '' || value === null || Number.isNaN(Number(value))) continue
      if (every || Number(value) !== Number(v.default)) out[v.id] = Number(value)
    } else if (every || String(value) !== String(v.default ?? '')) {
      out[v.id] = value
    }
  }
  return out
}

if (typeof module !== 'undefined') module.exports = { blockText, blockValue, changedValues, SIDE_WORDS }
