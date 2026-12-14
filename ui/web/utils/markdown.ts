function escapeHtml(s: string): string {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

function renderInline(s: string): string {
  let out = escapeHtml(s)
  out = out.replace(/`([^`]+)`/g, '<code class="md-inline-code">$1</code>')
  out = out.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
  out = out.replace(/(^|[^*])\*([^*]+)\*(?!\*)/g, '$1<em>$2</em>')
  out = out.replace(
    /\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g,
    '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>',
  )
  return out
}

export function renderMarkdown(src: string): string {
  if (!src) return ''
  const parts: string[] = []
  const fenceRe = /```([a-zA-Z0-9_+-]*)\n([\s\S]*?)```/g
  let last = 0
  let match: RegExpExecArray | null

  const pushText = (chunk: string) => {
    const lines = chunk.split('\n')
    let inUl = false
    let inOl = false
    const closeLists = () => {
      if (inUl) {
        parts.push('</ul>')
        inUl = false
      }
      if (inOl) {
        parts.push('</ol>')
        inOl = false
      }
    }
    for (const line of lines) {
      const h = line.match(/^(#{1,3})\s+(.*)$/)
      if (h) {
        closeLists()
        const lvl = h[1].length
        parts.push(`<h${lvl + 2} class="md-h">${renderInline(h[2])}</h${lvl + 2}>`)
        continue
      }
      const ul = line.match(/^\s*[-*]\s+(.*)$/)
      if (ul) {
        if (inOl) {
          parts.push('</ol>')
          inOl = false
        }
        if (!inUl) {
          parts.push('<ul class="md-list">')
          inUl = true
        }
        parts.push(`<li>${renderInline(ul[1])}</li>`)
        continue
      }
      const ol = line.match(/^\s*\d+\.\s+(.*)$/)
      if (ol) {
        if (inUl) {
          parts.push('</ul>')
          inUl = false
        }
        if (!inOl) {
          parts.push('<ol class="md-list">')
          inOl = true
        }
        parts.push(`<li>${renderInline(ol[1])}</li>`)
        continue
      }
      closeLists()
      if (!line.trim()) {
        parts.push('<div class="md-gap"></div>')
      } else if (line.startsWith('> ')) {
        parts.push(`<blockquote class="md-quote">${renderInline(line.slice(2))}</blockquote>`)
      } else {
        parts.push(`<p class="md-p">${renderInline(line)}</p>`)
      }
    }
    closeLists()
  }

  while ((match = fenceRe.exec(src)) !== null) {
    if (match.index > last) pushText(src.slice(last, match.index))
    const lang = escapeHtml(match[1] || 'code')
    const code = escapeHtml(match[2].replace(/\n$/, ''))
    parts.push(
      `<div class="md-code-wrap"><div class="md-code-bar"><span>${lang}</span><button type="button" class="md-copy-btn" data-copy-code="1">Kopyala</button></div><pre class="md-pre"><code>${code}</code></pre></div>`,
    )
    last = fenceRe.lastIndex
  }
  if (last < src.length) pushText(src.slice(last))
  return parts.join('')
}
