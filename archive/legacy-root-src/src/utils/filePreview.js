/*
提交版核心代码说明
文件路径: frontend/src/utils/filePreview.js
说明: 该文件为项目提交时保留的核心实现，用于供评审阅读。
*/

import axios from 'axios'
import { formatRichText } from './richText.js'

const OFFICE_DOC_EXTENSIONS = new Set(['doc', 'docx'])
const OFFICE_SHEET_EXTENSIONS = new Set(['xls', 'xlsx'])
const PDF_EXTENSIONS = new Set(['pdf'])
const TEXT_EXTENSIONS = new Set(['txt', 'md', 'markdown', 'csv'])

// 安全地将任意值转为字符串（防止 [object Object]）
const safeToString = (value) => {
  if (value === null || value === undefined) return ''
  if (typeof value === 'string') return value
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  try {
    return JSON.stringify(value, null, 2)
  } catch {
    return String(value)
  }
}

const escapeHtml = (value = '') =>
  safeToString(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')

export const getFileExtension = (filename = '') =>
  filename.split('.').pop()?.toLowerCase() || ''

export const getPreviewKind = (filename = '') => {
  const ext = getFileExtension(filename)
  if (OFFICE_DOC_EXTENSIONS.has(ext)) return 'docx'
  if (OFFICE_SHEET_EXTENSIONS.has(ext)) return 'excel'
  if (PDF_EXTENSIONS.has(ext)) return 'pdf'
  if (TEXT_EXTENSIONS.has(ext)) return 'text'
  return filename ? 'unsupported' : 'none'
}

const looksLikeMarkdown = (content = '') =>
  /(^|\n)(#{1,6}\s|[-*+]\s|\d+\.\s|>\s|\|.+\||```|\*\*|__)/m.test(content)

export const renderPreviewHtml = (content, filename = '') => {
  // 安全处理：防止 content 为对象时出现 [object Object]
  const text = safeToString(content)
  const ext = getFileExtension(filename)
  if (ext === 'md' || ext === 'markdown' || looksLikeMarkdown(text)) {
    return formatRichText(text)
  }
  return `<pre class="preview-plain-text">${escapeHtml(text)}</pre>`
}

export const createPreviewState = () => ({
  filename: '',
  status: 'idle',
  kind: 'none',
  src: '',
  html: '',
  error: '',
  revoke: null
})

export const releasePreviewState = (state) => {
  if (typeof state.revoke === 'function') {
    state.revoke()
  }
  state.revoke = null
  state.src = ''
  state.html = ''
}

const buildDownloadUrl = (backendUrl, sessionId, filename, preferOutput) => {
  const params = new URLSearchParams({
    session_id: sessionId,
    filename
  })

  if (typeof preferOutput === 'boolean') {
    params.set('prefer_output', String(preferOutput))
  }

  return `${backendUrl}/api/v1/module/download?${params.toString()}`
}

export const loadPreviewAsset = async ({ backendUrl, sessionId, filename, preferOutput }) => {
  const kind = getPreviewKind(filename)
  if (kind === 'none' || kind === 'unsupported') {
    return { kind }
  }

  if (kind === 'docx' || kind === 'excel') {
    const response = await axios.get(buildDownloadUrl(backendUrl, sessionId, filename, preferOutput), {
      responseType: 'arraybuffer'
    })
    return { kind, src: response.data }
  }

  if (kind === 'pdf') {
    const response = await axios.get(buildDownloadUrl(backendUrl, sessionId, filename, preferOutput), {
      responseType: 'blob'
    })
    const objectUrl = URL.createObjectURL(response.data)
    return {
      kind,
      src: objectUrl,
      revoke: () => URL.revokeObjectURL(objectUrl)
    }
  }

  const response = await axios.get(`${backendUrl}/api/v1/module/preview_text`, {
    params: {
      session_id: sessionId,
      filename,
      ...(typeof preferOutput === 'boolean' ? { prefer_output: preferOutput } : {})
    }
  })
  // 安全提取 content：防止返回对象时出现 [object Object]undefined
  const rawContent = response.data?.content ?? response.data ?? ''
  const contentStr = safeToString(rawContent)
  return {
    kind,
    html: renderPreviewHtml(contentStr, filename)
  }
}
