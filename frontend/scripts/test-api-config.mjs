import assert from 'node:assert/strict'
import { buildStreamUrl, configureAxiosBaseURL, resolveApiBase } from '../src/utils/api.js'

assert.equal(resolveApiBase(undefined), '')
assert.equal(resolveApiBase('http://localhost:8000/'), 'http://localhost:8000')
assert.equal(
  buildStreamUrl('http://localhost:8000', 'http://localhost:4173'),
  'ws://localhost:8000/api/chat/stream',
)
assert.equal(
  buildStreamUrl('https://demo.example.com', 'http://localhost:4173'),
  'wss://demo.example.com/api/chat/stream',
)
assert.equal(
  buildStreamUrl('', 'http://localhost:4173'),
  'ws://localhost:4173/api/chat/stream',
)
assert.equal(configureAxiosBaseURL('http://localhost:8000/'), 'http://localhost:8000')
