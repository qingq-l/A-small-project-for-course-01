/*
提交版核心代码说明
文件路径: frontend/src/utils/richText.js
说明: 该文件为项目提交时保留的核心实现，用于供评审阅读。
*/

import { marked } from 'marked'

// ── 安全地将任意值序列化为可读字符串 ─────────────────────────────────────────
const safeString = (value) => {
  if (value === null || value === undefined) return ''
  if (typeof value === 'string') return value
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  // 对象/数组：格式化为可读 JSON，避免 [object Object]
  try {
    return JSON.stringify(value, null, 2)
  } catch {
    return String(value)
  }
}

// Configure marked for safe, clean rendering
marked.setOptions({
  breaks: true,
  gfm: true,
})

// ── 自定义渲染器 ──────────────────────────────────────────────────────────────
const renderer = new marked.Renderer()

// 表格：添加横向滚动包裹，防止溢出
renderer.table = function (token) {
  // marked v9+ 传入 token 对象
  if (token && typeof token === 'object' && token.header) {
    // marked v9+ token-based API
    const headerHtml = token.header.map(cell => {
      const text = Array.isArray(cell.tokens)
        ? cell.tokens.map(t => t.text || '').join('')
        : (cell.text || '')
      const align = cell.align ? ` style="text-align:${cell.align}"` : ''
      return `<th${align}>${text}</th>`
    }).join('')
    const bodyHtml = token.rows.map(row => {
      const cells = row.map((cell, i) => {
        const text = Array.isArray(cell.tokens)
          ? cell.tokens.map(t => t.text || '').join('')
          : (cell.text || '')
        const align = (token.align && token.align[i]) ? ` style="text-align:${token.align[i]}"` : ''
        return `<td${align}>${text}</td>`
      }).join('')
      return `<tr>${cells}</tr>`
    }).join('')
    return `<div class="table-wrap"><table class="rich-table"><thead><tr>${headerHtml}</tr></thead><tbody>${bodyHtml}</tbody></table></div>`
  }
  // 旧版 marked 传入字符串 header/body
  const header = typeof token === 'string' ? token : ''
  const body = ''
  return `<div class="table-wrap"><table class="rich-table"><thead>${header}</thead><tbody>${body}</tbody></table></div>`
}

// 代码块：语言标签 + 代码高亮容器
renderer.code = function (token) {
  const code = typeof token === 'object' ? (token.text || '') : String(token || '')
  const language = typeof token === 'object' ? (token.lang || '') : ''
  const lang = language || ''
  const badge = lang ? `<span class="code-lang">${lang}</span>` : ''
  const escaped = code
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
  return `<pre class="code-block">${badge}<code>${escaped}</code></pre>`
}

// 行内代码
renderer.codespan = function (token) {
  const code = typeof token === 'object' ? (token.text || '') : String(token || '')
  const escaped = code
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
  return `<code>${escaped}</code>`
}

// 高亮（==文字==）- marked 默认不支持，通过后处理实现
// 加粗、斜体等交由 marked 默认处理

marked.use({ renderer })

// ── 后处理：支持 ==高亮==、~~删除线~~ 等扩展语法 ──────────────────────────────
const postProcess = (html) => {
  // ==高亮文字==
  html = html.replace(/==(.+?)==/g, '<mark>$1</mark>')
  return html
}

// ── 将嵌套对象/数组扁平化为 Markdown 可读文本 ─────────────────────────────────
const flattenToMarkdown = (value, depth = 0) => {
  if (value === null || value === undefined) return '_无_'
  if (typeof value === 'string') return value
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  if (Array.isArray(value)) {
    if (value.length === 0) return '_（空列表）_'
    return value.map((item, i) => {
      const prefix = `${i + 1}. `
      return prefix + flattenToMarkdown(item, depth + 1)
    }).join('\n')
  }
  if (typeof value === 'object') {
    const lines = []
    for (const [k, v] of Object.entries(value)) {
      const indent = '  '.repeat(depth)
      if (typeof v === 'object' && v !== null) {
        lines.push(`${indent}**${k}**：\n${flattenToMarkdown(v, depth + 1)}`)
      } else {
        lines.push(`${indent}**${k}**：${v === null || v === undefined ? '_无_' : v}`)
      }
    }
    return lines.join('\n')
  }
  return String(value)
}

export const formatRichText = (input) => {
  if (input === null || input === undefined) return ''

  // 如果输入是对象/数组，先转换为可读 Markdown 文本
  let text
  if (typeof input === 'object') {
    text = flattenToMarkdown(input)
  } else {
    text = String(input).trim()
  }

  if (!text) return ''

  try {
    const html = marked.parse(text)
    return postProcess(html)
  } catch {
    // Fallback: basic escaping
    return text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/\n/g, '<br>')
  }
}
