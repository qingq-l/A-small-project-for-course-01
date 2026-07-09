import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

import { parse, compileTemplate } from '@vue/compiler-sfc'

test('App.vue template compiles without structural directive errors', () => {
  const source = readFileSync(new URL('../src/App.vue', import.meta.url), 'utf8')
  const { descriptor } = parse(source, { filename: 'src/App.vue' })
  const result = compileTemplate({
    source: descriptor.template.content,
    filename: 'src/App.vue',
    id: 'app-template-compile'
  })

  assert.deepEqual(
    result.errors.map(error => typeof error === 'string' ? error : error.message),
    []
  )
})
