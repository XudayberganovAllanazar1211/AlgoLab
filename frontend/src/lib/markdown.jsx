/*
 * Minimal, safe statement renderer. It never injects HTML: text is turned
 * into React elements, so problem statements cannot cause XSS.
 *
 * Supported: paragraphs (blank-line separated), "- " bullet lists,
 * `inline code`, **bold**, and $math$ with a small LaTeX subset
 * (\le \ge \ne \cdot \times \ldots \to \{ \}, ^{..}, _{..}).
 */
import { Fragment } from 'react'

const SYMBOLS = {
  '\\le': '≤', '\\leq': '≤', '\\ge': '≥', '\\geq': '≥', '\\ne': '≠', '\\neq': '≠', '\\cdot': '·',
  '\\times': '×', '\\ldots': '…', '\\dots': '…', '\\to': '→', '\\{': '{', '\\}': '}', '\\log': 'log',
  '\\max': 'max', '\\min': 'min', '\\sum': '∑', '\\infty': '∞', '\\lfloor': '⌊', '\\rfloor': '⌋', '\\pm': '±',
}

function renderMath(src, keyBase) {
  const out = []
  let i = 0
  let buf = ''
  let k = 0
  const flush = () => { if (buf) { out.push(buf); buf = '' } }
  const group = () => {
    if (src[i] === '{') {
      let depth = 1
      let j = i + 1
      while (j < src.length && depth) { if (src[j] === '{') depth++; else if (src[j] === '}') depth--; j++ }
      const inner = src.slice(i + 1, j - 1)
      i = j
      return inner
    }
    return src[i++] || ''
  }
  while (i < src.length) {
    const ch = src[i]
    if (ch === '\\') {
      const m = /^\\([a-zA-Z]+|[{}])/.exec(src.slice(i))
      if (m) {
        buf += SYMBOLS[m[0]] ?? m[1]
        i += m[0].length
        continue
      }
    }
    if (ch === '^' || ch === '_') {
      flush()
      i++
      const inner = group()
      const Tag = ch === '^' ? 'sup' : 'sub'
      out.push(<Tag key={`${keyBase}-${k++}`}>{renderMath(inner, `${keyBase}-${k}`)}</Tag>)
      continue
    }
    buf += ch
    i++
  }
  flush()
  return out
}

export function renderInline(text, keyBase = 'i') {
  const nodes = []
  const re = /(`[^`]+`|\$[^$]+\$|\*\*[^*]+\*\*)/g
  let last = 0
  let m
  let k = 0
  while ((m = re.exec(text))) {
    if (m.index > last) nodes.push(text.slice(last, m.index))
    const tok = m[0]
    const key = `${keyBase}-${k++}`
    if (tok.startsWith('`')) nodes.push(<code key={key}>{tok.slice(1, -1)}</code>)
    else if (tok.startsWith('$')) nodes.push(<span key={key} className="math">{renderMath(tok.slice(1, -1), key)}</span>)
    else nodes.push(<strong key={key}>{tok.slice(2, -2)}</strong>)
    last = m.index + tok.length
  }
  if (last < text.length) nodes.push(text.slice(last))
  return nodes
}

export function Markdown({ text, className = '' }) {
  if (!text) return null
  const blocks = text.replace(/\r\n/g, '\n').split(/\n\s*\n/)
  return (
    <div className={`statement ${className}`}>
      {blocks.map((block, bi) => {
        const lines = block.split('\n').filter((l) => l.trim() !== '')
        if (lines.length && lines.every((l) => /^\s*-\s+/.test(l))) {
          return (
            <ul key={bi}>
              {lines.map((l, li) => <li key={li}>{renderInline(l.replace(/^\s*-\s+/, ''), `${bi}-${li}`)}</li>)}
            </ul>
          )
        }
        return (
          <p key={bi}>
            {lines.map((l, li) => (
              <Fragment key={li}>{li > 0 && <br />}{renderInline(l, `${bi}-${li}`)}</Fragment>
            ))}
          </p>
        )
      })}
    </div>
  )
}
