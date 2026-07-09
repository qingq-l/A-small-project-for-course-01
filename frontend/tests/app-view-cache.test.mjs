import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

import { parse } from '@vue/compiler-sfc'

const source = readFileSync(new URL('../src/App.vue', import.meta.url), 'utf8')
const { descriptor } = parse(source)
const template = descriptor.template?.content.replace(/\s+/g, ' ') || ''

test('App caches both primary workspace views when switching pages', () => {
  assert.match(
    template,
    /<KeepAlive>\s*<ChatAnalysisView\b[^>]*v-if="activeView === 'chat'"[^>]*\/>\s*<DashboardView\b[^>]*v-else-if="activeView === 'dashboard'"[^>]*\/>\s*<\/KeepAlive>/,
    '智能分析和数据看板应作为显式组件分支放在同一个 KeepAlive 中安全切换'
  )

  assert.match(
    template,
    /<DataManageView\b[^>]*v-if="activeView === 'data'"[^>]*\/>\s*<HistoryView\b[^>]*v-else-if="activeView === 'history'"[^>]*\/>/,
    '辅助工具页面应继续按当前视图直接渲染，避免和主工作区缓存层混用'
  )
})
