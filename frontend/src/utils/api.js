import axios from 'axios'

export function resolveApiBase(rawBase) {
  return String(rawBase || '').trim().replace(/\/+$/, '')
}

export function buildStreamUrl(rawBase, browserOrigin) {
  const normalizedBase = resolveApiBase(rawBase)
  if (!normalizedBase) {
    const fallbackOrigin = String(browserOrigin || '').replace(/\/+$/, '')
    return `${fallbackOrigin.replace(/^http:/, 'ws:').replace(/^https:/, 'wss:')}/api/chat/stream`
  }

  return `${normalizedBase.replace(/^http:/, 'ws:').replace(/^https:/, 'wss:')}/api/chat/stream`
}

export function configureAxiosBaseURL(rawBase) {
  const normalizedBase = resolveApiBase(rawBase)
  axios.defaults.baseURL = normalizedBase || ''
  return normalizedBase
}
