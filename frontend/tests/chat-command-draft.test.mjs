import test from 'node:test'
import assert from 'node:assert/strict'

import { prepareCommandDraft, prepareQuickOptionDraft } from '../src/utils/chatCommandDraft.js'

test('prepareCommandDraft turns a command into an editable draft without auto-send', () => {
  assert.deepEqual(
    prepareCommandDraft('帮我查询红色盒装口琴的销售数据', { closePanel: true }),
    {
      nextInput: '帮我查询红色盒装口琴的销售数据',
      shouldSend: false,
      shouldClosePanel: true
    }
  )
})

test('prepareQuickOptionDraft keeps shortcut text editable and does not auto-send', () => {
  assert.deepEqual(
    prepareQuickOptionDraft('查看样本最新窗口内销量前10的商品'),
    {
      nextInput: '查看样本最新窗口内销量前10的商品',
      shouldSend: false,
      shouldClosePanel: false
    }
  )
})
