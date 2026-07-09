import axios from 'axios'

export function resolveApiBase(rawBase) {
  return String(rawBase || '').trim().replace(/\/+$/, '')
}

export function resolveRuntimeApiBase(rawBase, { isDev = false } = {}) {
  if (isDev) {
    return ''
  }

  return resolveApiBase(rawBase)
}

export function buildStreamUrl(rawBase, browserOrigin, { isDev = false } = {}) {
  const normalizedBase = resolveRuntimeApiBase(rawBase, { isDev })
  const fallbackOrigin = String(browserOrigin || '').replace(/\/+$/, '')

  if (!normalizedBase) {
    return `${fallbackOrigin.replace(/^http:/, 'ws:').replace(/^https:/, 'wss:')}/api/chat/stream`
  }

  return `${normalizedBase.replace(/^http:/, 'ws:').replace(/^https:/, 'wss:')}/api/chat/stream`
}

export function configureAxiosBaseURL(rawBase, { isDev = false } = {}) {
  const normalizedBase = resolveRuntimeApiBase(rawBase, { isDev })
  axios.defaults.baseURL = normalizedBase || ''
  return normalizedBase
}
