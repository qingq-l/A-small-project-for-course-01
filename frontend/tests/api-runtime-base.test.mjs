import test from 'node:test'
import assert from 'node:assert/strict'

import * as api from '../src/utils/api.js'

test('runtime API base falls back to same-origin proxy in dev mode', () => {
  assert.equal(typeof api.resolveRuntimeApiBase, 'function')
  assert.equal(
    api.resolveRuntimeApiBase('http://localhost:8000', { isDev: true }),
    ''
  )
})

test('stream URL uses current browser origin in dev mode', () => {
  assert.equal(
    api.buildStreamUrl('http://localhost:8000', 'http://127.0.0.1:5173', { isDev: true }),
    'ws://127.0.0.1:5173/api/chat/stream'
  )
})
