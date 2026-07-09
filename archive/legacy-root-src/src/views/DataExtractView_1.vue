<!--
提交版核心代码说明
文件路径: frontend/src/views/DataExtractView.vue
说明: 该文件为项目提交时保留的核心实现，用于供评审阅读。
-->

<template>
  <div class="view-tab2">
    <div class="display-canvas premium-card">
      <div class="canvas-header">
        <div class="header-left">
          <el-icon class="canvas-icon"><Monitor /></el-icon>
          <span class="canvas-title">AI 对话式数据挖掘</span>
          <el-tag size="small" type="info" effect="plain" class="status-tag">
            {{ chatHistory.length === 0 ? '等待开启对话' : `已进行 ${chatHistory.length} 轮挖掘` }}
          </el-tag>
          <el-tag size="small" type="primary" effect="light" style="margin-left: 10px;">
            当前勾选目标: {{ globalState.selectedFiles.length }} 份文档
          </el-tag>
        </div>

        <div class="header-right" style="display: flex; gap: 10px;">
          <el-button type="primary" plain size="small" @click="openHistoryDrawer">
            <el-icon><Coin /></el-icon> 查看数据库档案
          </el-button>

          <el-button
            type="danger"
            plain
            size="small"
            @click="clearExtractionHistory"
            :disabled="isExtracting || chatHistory.length === 0"
          >
            <el-icon><Delete /></el-icon> 清空记录
          </el-button>
        </div>
      </div>

      <div class="selected-files-strip" v-if="globalState.selectedFiles.length > 0">
        <span class="selected-files-label">当前参与挖掘：</span>
        <el-tag
          v-for="file in globalState.selectedFiles"
          :key="file"
          size="small"
          type="primary"
          effect="plain"
          class="selected-file-tag"
        >
          {{ file }}
        </el-tag>
      </div>

      <div class="entity-toolbar" v-if="chatHistory.some(c => c.displayMode === 'entity')">
        <el-input
          v-model="entityKeyword"
          clearable
          size="small"
          class="entity-search"
          placeholder="筛选字段或值（模糊匹配）"
        />
        <el-checkbox v-model="onlyHasNumber">仅显示含数字项</el-checkbox>
      </div>

      <div class="canvas-body chat-container" ref="canvasBodyRef">
        <div v-if="chatHistory.length === 0 && !isExtracting" class="empty-state">
          <el-icon class="empty-icon"><MagicStick /></el-icon>
          <p>知识检索探针已就绪<br />请勾选左侧文档，并发送指令挖掘关键信息</p>
        </div>

        <div v-for="(chat, index) in filteredHistory" :key="index" class="chat-turn">
          <div class="message-row user-row">
            <div class="message-content user-bubble">{{ chat.command }}</div>
            <div class="avatar user-avatar"><el-icon><UserFilled /></el-icon></div>
          </div>

          <div class="message-row ai-row">
            <div class="avatar ai-avatar"><el-icon><Cpu /></el-icon></div>
            <div class="message-content ai-bubble">
              <div v-if="chat.isLoading" class="ai-loading">
                <el-icon class="is-loading spin-icon"><Loading /></el-icon>
                <div class="loading-copy">
                  <span>正在深度阅读选中的文档并整理回复...</span>
                  <small>
                    已等待 {{ chat.loadingSeconds || 0 }}s
                    <span v-if="(chat.loadingSeconds || 0) >= 15">，正在极速抽取并整理结构化结果</span>
                  </small>
                </div>
              </div>

              <div v-else-if="chat.displayMode === 'entity'" class="ai-doc-container">
                <div class="doc-header">
                  <div class="doc-title"><el-icon><Document /></el-icon> 实体数据报告</div>
                  <div class="doc-meta">
                    共返回 <strong style="color: #409eff;">{{ chat.resultCards.length }}</strong> 份文件结果
                  </div>
                </div>

                <div class="result-overview-bar" v-if="chat.resultCards?.length">
                  <div class="overview-item">
                    <span class="overview-label">文件数</span>
                    <span class="overview-value">{{ chat.resultCards.length }}</span>
                  </div>
                  <div class="overview-item">
                    <span class="overview-label">表格源</span>
                    <span class="overview-value">
                      {{ chat.resultCards.filter(i => i.source_type === 'structured').length }}
                    </span>
                  </div>
                  <div class="overview-item">
                    <span class="overview-label">文档源</span>
                    <span class="overview-value">
                      {{ chat.resultCards.filter(i => i.source_type !== 'structured').length }}
                    </span>
                  </div>
                </div>

                <div class="entity-groups">
                  <div
                    v-for="(card, cardIndex) in chat.resultCards"
                    :key="`${card.filename}_${cardIndex}`"
                    class="entity-group-card"
                  >
                    <div class="entity-group-header">
                      <div class="file-card-left">
                        <span class="entity-group-name">{{ card.filename }}</span>
                        <el-tag size="small" :type="card.source_type === 'structured' ? 'success' : 'primary'" effect="plain">
                          {{ card.source_type === 'structured' ? '表格源' : '文档源' }}
                        </el-tag>
                        <el-tag size="small" type="info" effect="plain">{{ card.file_type.toUpperCase() }}</el-tag>
                      </div>

                      <el-tag size="small" type="primary" effect="plain">
                        {{ card.count }} 条
                      </el-tag>
                    </div>

                    <!-- ====================== -->
                    <!-- 你要的新版 entity 展示模板 -->
                    <!-- ====================== -->
                    <div v-if="card.view_type === 'single_value'" class="single-value-card">
                      <div class="single-value-title">{{ card.singleValue.title }}</div>
                      <div class="single-value-number">{{ card.singleValue.value }}</div>
                      <div class="single-value-meta">
                        <span v-if="card.singleValue.extra?.entity">实体：{{ card.singleValue.extra.entity }}</span>
                        <span v-if="card.singleValue.extra?.metric">指标：{{ card.singleValue.extra.metric }}</span>
                        <span v-if="card.singleValue.extra?.date">日期：{{ card.singleValue.extra.date }}</span>
                      </div>
                    </div>

                    <div v-else-if="card.view_type === 'grouped_records'" class="grouped-records-wrap">
                      <div class="grouped-record-card" v-for="(group, gidx) in card.groups" :key="`${card.filename}_${gidx}`">
                        <div class="grouped-record-header">
                          <span class="grouped-record-title">{{ group.name }}</span>
                          <el-tag size="small" type="info" effect="plain">
                            {{ Object.keys(group.fields || {}).length }} 项
                          </el-tag>
                        </div>

                        <table class="kv-two-col-table">
                          <tbody>
                            <tr v-for="(val, key) in group.fields" :key="key" class="kv-row">
                              <td class="kv-key-cell">{{ key }}</td>
                              <td class="kv-val-cell">{{ val }}</td>
                            </tr>
                          </tbody>
                        </table>
                      </div>
                    </div>

                    <div v-else-if="card.view_type === 'table'" class="structured-table-wrap">
                      <el-table :data="card.rows.slice(0, 50)" border stripe size="small" max-height="340">
                        <el-table-column
                          v-for="col in card.columns"
                          :key="col"
                          :prop="col"
                          :label="col"
                          min-width="140"
                          show-overflow-tooltip
                        />
                      </el-table>
                      <div v-if="card.rows.length > 50" style="font-size:12px; color:#909399; margin-top:6px; text-align:right;">
                        仅展示前 50 行，共 {{ card.rows.length }} 行，完整数据请查看「数据库档案」
                      </div>
                    </div>

                    <div v-else class="grouped-kv-wrap">
                      <div
                        class="entity-subgroup"
                        v-for="(group, gIdx) in card.groupedItems"
                        :key="`${card.filename}_${group.groupName}_${gIdx}`"
                      >
                        <div class="entity-subgroup-header">
                          <span class="entity-subgroup-title">{{ group.groupName }}</span>
                          <el-tag size="small" type="info" effect="plain">{{ group.items.length }} 项</el-tag>
                        </div>

                        <table class="kv-two-col-table">
                          <tbody>
                            <tr
                              v-for="(item, i) in group.items"
                              :key="`${card.filename}_${gIdx}_${i}`"
                              class="kv-row"
                            >
                              <td class="kv-key-cell" v-html="renderHighlight(item.label, false)"></td>
                              <td class="kv-val-cell" v-html="renderHighlight(item.value, true)"></td>
                            </tr>
                          </tbody>
                        </table>
                      </div>
                    </div>

                  </div>

                  <div class="entity-bottom-bar">
                    <div class="db-saved-watermark" v-if="!chat.isError">
                      <el-icon><Select /></el-icon> 结构化数据已落库
                    </div>
                    <div class="entity-action-btns" v-if="!chat.isError">
                      <el-button size="small" type="primary" plain @click="exportEntityAsTable(chat)">
                        <el-icon><Grid /></el-icon> 导出为表格
                      </el-button>
                    </div>
                  </div>
                </div>
              </div>

              <div v-else-if="chat.displayMode === 'text'" class="ai-text-result-box">
                <template v-if="chat.textCards && chat.textCards.length > 0">
                  <div class="text-result-file-card" v-for="(card, idx) in chat.textCards" :key="`${card.filename}_${idx}`">
                    <div class="text-result-header">
                      <div class="file-card-left">
                        <span class="entity-group-name">{{ card.filename }}</span>
                        <el-tag size="small" :type="card.source_type === 'structured' ? 'success' : 'primary'" effect="plain">
                          {{ card.source_type === 'structured' ? '表格源' : '文档源' }}
                        </el-tag>
                        <el-tag size="small" type="info" effect="plain">{{ card.file_type.toUpperCase() }}</el-tag>
                      </div>
                    </div>
                    <div class="ai-markdown-text" v-html="formatMarkdown(card.text)"></div>
                  </div>
                </template>

                <template v-else>
                  <div class="ai-markdown-text" v-html="formatMarkdown(chat.textResult)"></div>
                </template>

                <div class="db-saved-watermark" style="margin-top: 15px;" v-if="!chat.isError">
                  <el-icon><Select /></el-icon> AI 提炼文本已自动落库
                </div>
              </div>

              <div v-else class="ai-text-result-box">
                <div class="ai-markdown-text">暂无可展示结果。</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="interaction-footer">
      <div class="quick-options">
        <div v-for="(option, index) in quickOptions" :key="index" class="option-chip" @click="useQuickOption(option.command)">
          <el-icon class="chip-icon"><component :is="option.icon || 'Star'" /></el-icon>
          {{ option.label }}
          <el-icon class="delete-chip-icon" @click.stop="removeOption(index)"><Close /></el-icon>
        </div>
        <div class="option-chip add-custom-chip" @click="showAddDialog = true">
          <el-icon class="chip-icon"><Plus /></el-icon> 自定义指令
        </div>
      </div>

      <div class="chat-input-wrapper">
        <div class="chat-input-area cyber-input-box">
          <el-input
            v-model="inputCommand"
            type="textarea"
            :rows="2"
            placeholder="输入自然语言指令（例如：提取文档中的核心指标数据）..."
            resize="none"
            class="custom-input"
            @keydown.enter.prevent="executeCommand"
          />
          <el-button
            type="primary"
            class="send-btn tech-gradient-btn"
            :disabled="!inputCommand.trim() || isExtracting"
            @click="executeCommand"
          >
            <el-icon><Promotion /></el-icon>
          </el-button>
        </div>
      </div>
    </div>

    <el-drawer v-model="showHistoryDrawer" title="🗄️ 底层数据库提取档案" size="450px" class="db-drawer">
      <div v-if="dbRecords.length === 0" class="empty-state" style="margin-top: 50px;">暂无数据库存档记录</div>
      <div v-else class="db-records-list">
        <div v-for="record in dbRecords" :key="record.id" class="db-record-card" @click="openRecordDetail(record)">
          <div class="record-header">
            <span class="record-prompt">{{ record.prompt }}</span>
            <el-tag size="small" type="success" effect="dark">ID: {{ record.id }}</el-tag>
          </div>
          <div class="record-source"><el-icon><Document /></el-icon> {{ record.filename }}</div>
          <div class="click-to-view">点击查看完整内容 ➔</div>
        </div>
      </div>
    </el-drawer>

    <el-dialog v-model="showRecordDetail" :title="'档案详情 (数据库记录ID: ' + currentRecord.id + ')'" width="650px">
      <div class="detail-prompt-box"><strong>提问指令：</strong> {{ currentRecord.prompt }}</div>
      <div class="detail-content-box">
        <!-- 表格结构：{ shape: 'table', rows, columns } -->
        <template v-if="currentRecord.data?.shape === 'table' && Array.isArray(currentRecord.data?.rows)">
          <el-table :data="currentRecord.data.rows.slice((currentRecord._page-1)*50, currentRecord._page*50)" border stripe size="small" style="width:100%" max-height="420">
            <el-table-column
              v-for="col in (currentRecord.data.columns || Object.keys(currentRecord.data.rows[0] || {}))"
              :key="col" :prop="col" :label="col" min-width="120" show-overflow-tooltip
            />
          </el-table>
          <el-pagination
            v-if="currentRecord.data.rows.length > 50"
            v-model:current-page="currentRecord._page"
            :page-size="50"
            :total="currentRecord.data.rows.length"
            layout="prev, pager, next, total"
            small
            style="margin-top:8px; justify-content:flex-end; display:flex;"
          />
        </template>
        <template v-else-if="Array.isArray(currentRecord.data)">
          <table class="formal-doc-table">
            <tbody>
              <template v-for="(itemObj, index) in currentRecord.data" :key="index">
                <tr v-for="(val, key) in itemObj" :key="`${key}_${index}`">
                  <td class="label-cell">{{ key }}</td>
                  <td class="value-cell">{{ val }}</td>
                </tr>
              </template>
            </tbody>
          </table>
        </template>
        <template v-else>
          <div class="ai-markdown-text" v-html="formatMarkdown(currentRecord.data)"></div>
        </template>
      </div>
    </el-dialog>

    <el-dialog v-model="showAddDialog" title="✨ 添加自定义" width="400px">
      <div class="dialog-form">
        <el-input v-model="newOption.label" placeholder="按钮名称" maxlength="10" />
        <el-input v-model="newOption.command" type="textarea" :rows="3" placeholder="具体指令内容..." style="margin-top: 16px;" />
      </div>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" @click="saveCustomOption">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, watch, computed, markRaw } from 'vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'
import { globalState } from '../store.js'
import { getSessionId } from '../utils/session.js'
import { formatRichText } from '../utils/richText.js'

const BACKEND_URL = import.meta.env.VITE_API_BASE_URL || ''
const CURRENT_SESSION_ID = getSessionId()

const inputCommand = ref('')
const isExtracting = ref(false)
const canvasBodyRef = ref(null)

const chatHistory = ref([])

const showHistoryDrawer = ref(false)
const dbRecords = ref([])
const showRecordDetail = ref(false)
const currentRecord = ref({})

const showAddDialog = ref(false)
const newOption = ref({ label: '', command: '' })

const entityKeyword = ref('')
const onlyHasNumber = ref(false)

const defaultOptions = [
  { label: '提取关键信息', command: '帮我提取文档中的关键信息，注意提取后保持高度的可读性和逻辑性。', icon: 'Aim' },
  { label: '提取实体数据', command: '帮我全面提取文档中的实体数据，请尽量多给出可用键值对。', icon: 'Connection' }
]
const quickOptions = ref([])

// v2: 升级存储 key，废弃旧缓存（旧 key 无版本后缀，数据结构与当前不兼容）
const CHAT_STORAGE_KEY = `chat_history_v2_${CURRENT_SESSION_ID}`

onMounted(() => {
  const savedOptions = localStorage.getItem('customPromptChips_v6')
  if (savedOptions) quickOptions.value = JSON.parse(savedOptions)
  else {
    quickOptions.value = [...defaultOptions]
    localStorage.setItem('customPromptChips_v6', JSON.stringify(quickOptions.value))
  }

  localStorage.removeItem(`chat_history_${CURRENT_SESSION_ID}`)

  const savedChat = localStorage.getItem(CHAT_STORAGE_KEY)
  if (savedChat) {
    try {
      const parsed = JSON.parse(savedChat)
      chatHistory.value = parsed.map(turn => {
        if (turn.displayMode !== 'entity' || !Array.isArray(turn._rawResults)) return turn
        const resultCards = buildEntityResultCards(turn._rawResults)
        const totalCount = resultCards.reduce((s, c) => s + (c.count || 0), 0)
        return { ...turn, resultCards, results: resultCards }
      })
    } catch {
      chatHistory.value = []
    }
    scrollToBottom()
  }
})

watch(chatHistory, (newVal) => {
  localStorage.setItem(CHAT_STORAGE_KEY, JSON.stringify(newVal))
}, { deep: true })

const formatMarkdown = (text) => {
  return formatRichText(text)
}

const splitTags = (value) => {
  const text = String(value ?? '')
  return text.split(/[,，、]/).map(t => t.trim()).filter(Boolean)
}

const normalizeEntityItems = (data) => {
  if (!Array.isArray(data)) return []
  const items = []
  data.forEach((item) => {
    if (!item || typeof item !== 'object') return

    if ('entity' in item && 'field' in item && 'value' in item) {
      items.push({
        label: `${String(item.entity)} - ${String(item.field)}`,
        value: String(item.value)
      })
      return
    }

    if ('label' in item && 'value' in item) {
      items.push({ label: String(item.label), value: String(item.value) })
      return
    }

    Object.keys(item).forEach((key) => {
      items.push({ label: String(key), value: String(item[key]) })
    })
  })
  return items
}

const detectGroupKeyFromLabel = (label) => {
  const text = String(label || '').trim()

  const regionMatch = text.match(
    /(北京市|天津市|上海市|重庆市|新疆维吾尔自治区|广西壮族自治区|宁夏回族自治区|西藏自治区|内蒙古自治区|香港特别行政区|澳门特别行政区|.+?省|.+?市|.+?自治区|.+?州|.+?县|.+?区)/
  )
  if (regionMatch) return regionMatch[1]

  const subjectMatch = text.match(/^(.*?)(人口|人均GDP|新增病例|检测量|金额|电话|地址|联系人|日期|编号)/)
  if (subjectMatch) return subjectMatch[1]

  return '其他'
}

const groupKvItemsByEntity = (items) => {
  const map = {}

  ;(items || []).forEach(item => {
    const groupKey = detectGroupKeyFromLabel(item.label)
    if (!map[groupKey]) map[groupKey] = []
    map[groupKey].push(item)
  })

  return Object.keys(map).map(groupName => ({
    groupName,
    items: map[groupName]
  }))
}

const isExcelFile = (fileType = '') => {
  return ['xlsx', 'xls', 'csv'].includes(String(fileType).toLowerCase())
}

const tryBuildTableFromArray = (data) => {
  if (!Array.isArray(data) || data.length === 0) return null
  const first = data[0]
  if (!first || typeof first !== 'object' || Array.isArray(first)) return null
  const columns = Object.keys(first)
  if (columns.length === 0) return null
  return { columns, rows: data }
}

const buildEntityResultCards = (results) => {
  if (!Array.isArray(results)) return []

  return results.map(fileRes => {
    const data = fileRes.data || {}
    const fileType = fileRes.file_type || 'unknown'

    const base = {
      filename: fileRes.filename,
      file_type: fileType,
      source_type: fileRes.source_type || 'document',
      count: 0,
      view_type: 'unknown'
    }

    if (isSingleValueShape(data)) {
      return {
        ...base,
        view_type: 'single_value',
        count: 1,
        singleValue: data,
        groupedItems: [],
        rows: [],
        columns: []
      }
    }

    if (isGroupedRecordsShape(data)) {
      return {
        ...base,
        view_type: 'grouped_records',
        count: data.groups.length,
        groupKey: data.group_key,
        groups: data.groups,
        groupedItems: [],
        rows: [],
        columns: []
      }
    }

    if (isTableShape(data)) {
      return {
        ...base,
        view_type: 'table',
        count: data.rows.length,
        rows: markRaw(data.rows),
        columns: markRaw(data.columns || (data.rows.length > 0 ? Object.keys(data.rows[0]) : [])),
        groupedItems: [],
        _page: 1
      }
    }

    // Excel/CSV 文件：尝试将数组数据自动转换为表格视图
    if (isExcelFile(fileType) && Array.isArray(data)) {
      const tableData = tryBuildTableFromArray(data)
      if (tableData) {
        return {
          ...base,
          view_type: 'table',
          count: tableData.rows.length,
          rows: markRaw(tableData.rows),
          columns: markRaw(tableData.columns),
          groupedItems: [],
          _page: 1
        }
      }
    }

    const items = normalizeEntityItems(data)
    const groupedItems = groupKvItemsByEntity(items)

    return {
      ...base,
      view_type: 'kv',
      count: items.length,
      items,
      groupedItems,
      rows: [],
      columns: []
    }
  })
}

const buildTextCards = (results) => {
  if (!Array.isArray(results)) return []

  return results.map(fileRes => ({
    filename: fileRes.filename,
    file_type: fileRes.file_type || 'unknown',
    source_type: fileRes.source_type || 'document',
    text: String(fileRes.data || '').trim()
  })).filter(item => item.text)
}

const buildMergedText = (cards) => {
  if (!Array.isArray(cards) || cards.length === 0) return ''

  return cards.map(card => `## ${card.filename}\n\n${card.text}`).join('\n\n')
}

const filteredHistory = computed(() => {
  const kw = entityKeyword.value.trim().toLowerCase()

  return (chatHistory.value || []).map(turn => {
    if (!turn || turn.displayMode !== 'entity' || !Array.isArray(turn.resultCards)) return turn

    const resultCards = turn.resultCards.map(card => {
      if (card.view_type === 'table' || card.view_type === 'single_value' || card.view_type === 'grouped_records') {
        return card
      }

      const groupedItems = (card.groupedItems || [])
        .map(group => {
          let items = [...(group.items || [])]

          if (kw) {
            items = items.filter(it =>
              String(it?.label ?? '').toLowerCase().includes(kw) ||
              String(it?.value ?? '').toLowerCase().includes(kw)
            )
          }

          if (onlyHasNumber.value) {
            items = items.filter(it => /\d/.test(String(it?.value ?? '')))
          }

          return { ...group, items }
        })
        .filter(group => group.items.length > 0)

      return {
        ...card,
        groupedItems,
        count: groupedItems.reduce((sum, g) => sum + g.items.length, 0)
      }
    }).filter(card =>
      card.view_type === 'table' ||
      card.view_type === 'single_value' ||
      card.view_type === 'grouped_records' ||
      card.count > 0
    )

    return {
      ...turn,
      resultCards
    }
  })
})

const renderHighlight = (text, isValue = false) => {
  let str = String(text ?? '')
  const kw = entityKeyword.value.trim()

  if (isValue) {
    str = str.replace(
      /(\d[\d,\.]*\s*(亿元|万元|元|万亿|万|%|人|位|年|月|日|家|个|平方公里)?)/g,
      '§§§$1¶¶¶'
    )
  }

  if (kw) {
    const safeKw = kw.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    str = str.replace(
      new RegExp(`(${safeKw})`, 'gi'),
      '<mark class="search-kw-mark">$1</mark>'
    )
  }

  if (isValue) {
    str = str.replace(/§§§/g, '<strong class="num-highlight">').replace(/¶¶¶/g, '</strong>')
  }

  return str
}

const saveCustomOption = () => {
  if (!newOption.value.label.trim() || !newOption.value.command.trim()) {
    ElMessage.warning('请完整填写按钮名称和指令内容')
    return
  }

  quickOptions.value.push({
    label: newOption.value.label.trim(),
    command: newOption.value.command.trim(),
    icon: 'Star'
  })

  localStorage.setItem('customPromptChips_v6', JSON.stringify(quickOptions.value))
  newOption.value = { label: '', command: '' }
  showAddDialog.value = false
  ElMessage.success('自定义指令已保存')
}

const removeOption = (index) => {
  quickOptions.value.splice(index, 1)
  localStorage.setItem('customPromptChips_v6', JSON.stringify(quickOptions.value))
}

const useQuickOption = (command) => {
  if (!isExtracting.value) {
    inputCommand.value = command
    executeCommand()
  }
}

const toggleEntityTableView = (turnIndex) => {
  const turn = chatHistory.value[turnIndex]
  if (turn) turn.showAsTable = !turn.showAsTable
}

const exportEntityAsTable = (chat) => {
  if (!chat.resultCards || chat.resultCards.length === 0) return
  const rows = []
  chat.resultCards.forEach(card => {
    if (card.view_type === 'table' && card.rows) {
      card.rows.forEach(row => rows.push({ ...row, _source: card.filename }))
    } else if (card.groupedItems) {
      card.groupedItems.forEach(group => {
        group.items.forEach(item => {
          rows.push({ source: card.filename, group: group.groupName, field: item.label, value: item.value })
        })
      })
    }
  })
  if (rows.length === 0) { ElMessage.info('没有可导出的数据'); return }

  // Build CSV
  const headers = Object.keys(rows[0])
  const csvContent = [
    headers.join(','),
    ...rows.map(row => headers.map(h => `"${String(row[h] || '').replace(/"/g, '""')}"`).join(','))
  ].join('\n')

  const blob = new Blob(['\uFEFF' + csvContent], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `entity_export_${Date.now()}.csv`
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
  ElMessage.success('实体数据已导出为 CSV 文件')
}

const scrollToBottom = () => {
  nextTick(() => {
    if (canvasBodyRef.value) {
      canvasBodyRef.value.scrollTo({ top: canvasBodyRef.value.scrollHeight, behavior: 'smooth' })
    }
  })
}

const openHistoryDrawer = async () => {
  showHistoryDrawer.value = true
  try {
    const res = await axios.get(`${BACKEND_URL}/api/v1/module2/extraction_records?session_id=${CURRENT_SESSION_ID}`)
    if (res.data.status === 'success') dbRecords.value = res.data.records
  } catch (error) {
    ElMessage.error('拉取数据库记录失败')
  }
}

const openRecordDetail = (record) => {
  const data = record.data
  if (data?.shape === 'table' && Array.isArray(data?.rows)) {
    currentRecord.value = { ...record, data: { ...data, rows: markRaw(data.rows) }, _page: 1 }
  } else {
    currentRecord.value = { ...record, _page: 1 }
  }
  showRecordDetail.value = true
}

const clearExtractionHistory = async () => {
  try {
    const res = await axios.delete(`${BACKEND_URL}/api/v1/module2/records/clear?session_id=${CURRENT_SESSION_ID}`)
    if (res.data.status === 'success') {
      chatHistory.value = []
      dbRecords.value = []
      globalState.lastExtractResults = []
      ElMessage.success(`清理完毕！已彻底销毁 ${res.data.deleted_count} 条数据库存档。`)
    }
  } catch (error) {
    ElMessage.error(`清理失败: ${error.response?.data?.detail || error.message}`)
  }
}

const isSingleValueShape = (data) => {
  return data && typeof data === 'object' && data.shape === 'single_value'
}

const isGroupedRecordsShape = (data) => {
  return data && typeof data === 'object' && data.shape === 'grouped_records' && Array.isArray(data.groups)
}

const isTableShape = (data) => {
  return data && typeof data === 'object' && data.shape === 'table' && Array.isArray(data.rows)
}

const executeCommand = async () => {
  if (!inputCommand.value.trim() || isExtracting.value) return
  if (globalState.selectedFiles.length === 0) {
    ElMessage.warning('⚠️ 请先在左侧边栏勾选需要提炼的目标文档！')
    return
  }

  const cmd = inputCommand.value
  inputCommand.value = ''
  isExtracting.value = true

  // 判断 extractMode：指令含关键词 或 勾选文件中包含 Excel/CSV 时，走 entity 模式
  const hasExcelFile = (globalState.selectedFiles || []).some(f =>
    /\.(xlsx|xls|csv)$/i.test(f)
  )
  let extractMode = 'text'
  if (
    cmd.includes('实体') || cmd.includes('结构化') || cmd.includes('表格') ||
    cmd.includes('提取机构') || hasExcelFile
  ) {
    extractMode = 'entity'
  }

  const turnIndex = chatHistory.value.length
  chatHistory.value.push({
    command: cmd,
    isLoading: true,
    displayMode: 'empty',
    results: [],
    resultCards: [],
    entityGroups: [],
    textCards: [],
    textResult: '',
    isError: false,
    loadingSeconds: 0
  })
  scrollToBottom()

  const loadingTimer = setInterval(() => {
    const turn = chatHistory.value[turnIndex]
    if (turn?.isLoading) turn.loadingSeconds += 1
  }, 1000)

  try {
    const res = await axios.post(
      `${BACKEND_URL}/api/v1/module2/chat_extract`,
      {
        session_id: CURRENT_SESSION_ID,
        message: cmd,
        extract_mode: extractMode,
        strict: false,
        selected_files: globalState.selectedFiles
      },
      { timeout: 0 }
    )

    if (res.data.status === 'success') {
      const results = res.data.extracted_results || []
      globalState.lastExtractResults = results

      if (extractMode === 'entity') {
        const resultCards = buildEntityResultCards(results)
        const totalCount = resultCards.reduce((sum, item) => sum + (item.count || 0), 0)

        if (resultCards.length > 0 && totalCount > 0) {
          chatHistory.value[turnIndex].results = resultCards
          chatHistory.value[turnIndex].resultCards = resultCards
          chatHistory.value[turnIndex].entityGroups = []
          chatHistory.value[turnIndex].displayMode = 'entity'
          chatHistory.value[turnIndex]._rawResults = results   // 保存原始数据供缓存恢复时重新处理
        } else {
          chatHistory.value[turnIndex].isError = true
          chatHistory.value[turnIndex].textResult = `<p style="color:#f56c6c;">未提取到可展示的实体数据。</p>`
          chatHistory.value[turnIndex].displayMode = 'text'
        }
      } else {
        const textCards = buildTextCards(results)
        const mergedText = buildMergedText(textCards)

        if (mergedText.trim()) {
          chatHistory.value[turnIndex].textCards = textCards
          chatHistory.value[turnIndex].textResult = mergedText
          chatHistory.value[turnIndex].displayMode = 'text'
        } else {
          chatHistory.value[turnIndex].isError = true
          chatHistory.value[turnIndex].textResult = `<p style="color:#f56c6c;">AI 未在文档中找到与此相关的信息。</p>`
          chatHistory.value[turnIndex].displayMode = 'text'
        }
      }
    }
  } catch (error) {
    chatHistory.value[turnIndex].isError = true
    const message = error.response?.data?.detail || error.message
    chatHistory.value[turnIndex].textResult = `<p style="color:#f56c6c;">⚠️ 提炼失败: ${message}</p>`
    chatHistory.value[turnIndex].displayMode = 'text'
  } finally {
    clearInterval(loadingTimer)
    chatHistory.value[turnIndex].isLoading = false
    isExtracting.value = false
    scrollToBottom()
  }
}
</script>

<style scoped>
.view-tab2 { display: flex; flex-direction: column; height: 100%; gap: 16px; box-sizing: border-box; overflow: hidden; padding: 0;}
.premium-card { background: #ffffff; border-radius: 16px; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04), 0 4px 12px rgba(0, 0, 0, 0.02); border: 1px solid #e8ecf1; display: flex; flex-direction: column;}
.display-canvas { flex: 1; min-height: 0; margin-bottom: 4px;}
.canvas-header { height: 56px; flex-shrink: 0; border-bottom: 1px solid #f1f5f9; display: flex; align-items: center; justify-content: space-between; padding: 0 24px;}
.header-left { display: flex; align-items: center; }
.canvas-icon { font-size: 20px; color: #409eff; margin-right: 10px; }
.canvas-title { font-size: 16px; font-weight: 800; color: #1d2129; margin-right: 10px;}
.status-tag { border-radius: 12px; }

.selected-files-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 10px 24px;
  border-top: 1px solid #f8fafc;
  border-bottom: 1px solid #f1f5f9;
  background: #fcfdff;
}

.selected-files-label {
  font-size: 13px;
  color: #64748b;
  font-weight: 700;
}

.selected-file-tag {
  border-radius: 999px;
}

.entity-toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 24px;
  border-bottom: 1px dashed #e2e8f0;
  background: #fcfdff;
}
.entity-search { width: 320px; }

.chat-container { flex: 1; padding: 24px 30px; overflow-y: auto; display: flex; flex-direction: column; gap: 24px; scroll-behavior: smooth;}
.chat-container::-webkit-scrollbar { width: 6px; }
.chat-container::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 3px; }
.chat-turn { display: flex; flex-direction: column; gap: 16px; width: 100%; animation: fadeIn 0.4s ease forwards; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

.message-row { display: flex; align-items: flex-start; max-width: 100%; }
.avatar { width: 34px; height: 34px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 16px; flex-shrink: 0; }
.message-content { padding: 14px 18px; border-radius: 14px; font-size: 14px; line-height: 1.6; word-break: break-all; }

.user-row { justify-content: flex-end; padding-left: 60px; }
.user-avatar { background: #3b82f6; color: white; margin-left: 10px; }
.user-bubble { background: #eff6ff; color: #1e293b; border-top-right-radius: 4px; font-weight: 500; border: 1px solid #dbeafe; }

.ai-row { justify-content: flex-start; padding-right: 20px; }
.ai-avatar { background: #f0f4f8; color: #3b82f6; margin-right: 10px; border: 1px solid #e2e8f0; }
.ai-bubble { background: #ffffff; color: #1e293b; border: 1px solid #e8ecf1; border-top-left-radius: 4px; width: 100%; max-width: 100%; }

.ai-loading { display: flex; align-items: center; gap: 10px; color: #409eff; font-weight: bold; }
.loading-copy { display: flex; flex-direction: column; gap: 4px; }
.loading-copy small { color: #94a3b8; font-size: 12px; font-weight: 500; }
.spin-icon { animation: spin 2s linear infinite; font-size: 18px;}

.result-overview-bar {
  display: flex;
  gap: 16px;
  padding: 12px 14px;
  border: 1px solid #edf2f7;
  border-radius: 12px;
  background: #fbfdff;
  margin: 10px 0 16px;
}

.overview-item {
  display: flex;
  flex-direction: column;
  min-width: 90px;
}

.overview-label {
  font-size: 12px;
  color: #64748b;
  margin-bottom: 4px;
}

.overview-value {
  font-size: 18px;
  font-weight: 700;
  color: #0f172a;
}

.entity-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 12px;
  padding: 16px;
  background: #f8fafc;
  border-bottom-left-radius: 14px;
  border-bottom-right-radius: 14px;
}

.entity-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 12px 14px;
  box-shadow: 0 1px 2px rgba(0,0,0,0.02);
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.entity-card:hover {
  border-color: #93c5fd;
  box-shadow: 0 4px 12px rgba(59, 130, 246, 0.08);
  transform: translateY(-2px);
}

.entity-card-label {
  font-size: 13px;
  color: #64748b;
  line-height: 1.4;
  word-break: break-all;
}

.entity-card-value {
  font-size: 15px;
  color: #0f172a;
  word-break: break-all;
}

.search-kw-mark {
  background-color: #fef08a;
  color: #854d0e;
  padding: 0 3px;
  border-radius: 3px;
  font-weight: 700;
  box-shadow: 0 1px 2px rgba(0,0,0,0.05);
}

.num-highlight {
  color: #2563eb;
  font-weight: 700;
  font-family: 'SFMono-Regular', Consolas, monospace;
}

.ai-markdown-text { white-space: normal; line-height: 1.7; color: #334155; font-size: 14px; }
.ai-markdown-text :deep(p) { margin: 0 0 8px; }
.ai-markdown-text :deep(p:last-child) { margin-bottom: 0; }
.ai-markdown-text :deep(h1), .ai-markdown-text :deep(h2), .ai-markdown-text :deep(h3) { margin: 0 0 8px; color: #1e293b; line-height: 1.4; font-size: 15px; }
.ai-markdown-text :deep(strong) { color: #0f172a; font-weight: 700; }
.ai-markdown-text :deep(ul), .ai-markdown-text :deep(ol) { margin: 6px 0 6px 16px; padding: 0; }
.ai-markdown-text :deep(li) { margin-bottom: 4px; }
.ai-markdown-text :deep(blockquote) { margin: 8px 0; padding: 8px 12px; border-left: 3px solid #dbeafe; background: #f8fafc; color: #475569; border-radius: 0 8px 8px 0; }
.ai-markdown-text :deep(code) { background: #f1f5f9; color: #1e40af; padding: 2px 5px; border-radius: 4px; font-size: 12px; }
.ai-markdown-text :deep(.code-block) { background: #1e293b; color: #e2e8f0; padding: 12px; border-radius: 8px; overflow-x: auto; margin: 8px 0; font-family: 'SF Mono', Consolas, monospace; font-size: 12px; line-height: 1.5; }
.ai-markdown-text :deep(.code-lang) { display: inline-block; margin-bottom: 8px; padding: 2px 6px; border-radius: 4px; background: rgba(148,163,184,0.2); color: #94a3b8; font-size: 10px; text-transform: uppercase; }
.ai-markdown-text :deep(.table-wrap) { overflow-x: auto; margin: 8px 0; }
.ai-markdown-text :deep(.rich-table) { width: 100%; border-collapse: collapse; font-size: 13px; }
.ai-markdown-text :deep(.rich-table th) { background: #f1f5f9; padding: 8px 12px; border: 1px solid #e2e8f0; font-weight: 600; text-align: left; }
.ai-markdown-text :deep(.rich-table td) { padding: 8px 12px; border: 1px solid #e2e8f0; }

.ai-doc-container { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 6px rgba(0,0,0,0.02);}
.doc-header { background: #f8fafc; padding: 12px 20px; border-bottom: 2px solid #409eff; display: flex; align-items: center; justify-content: space-between;}
.doc-title { font-size: 15px; font-weight: bold; color: #1e293b; display: flex; align-items: center; gap: 8px;}
.doc-meta { font-size: 13px; color: #64748b; }

.formal-doc-table { width: 100%; border-collapse: collapse; font-size: 14px; line-height: 1.6;}
.formal-doc-table tr { border-bottom: 1px solid #f1f5f9; transition: background-color 0.2s;}
.formal-doc-table tr:hover { background-color: #f8fafc;}
.formal-doc-table tr:last-child { border-bottom: none; }
.label-cell { width: 28%; padding: 14px 20px; font-weight: bold; color: #475569; background-color: #fdfdfe; border-right: 1px solid #f1f5f9; vertical-align: top; }
.value-cell { padding: 14px 20px; color: #0f172a; vertical-align: top; }

.entity-groups { display: flex; flex-direction: column; gap: 14px; }
.entity-group-card { border: 1px solid #eef2f7; border-radius: 14px; overflow: hidden; background: #ffffff; }
.entity-group-header { display: flex; align-items: center; justify-content: space-between; padding: 10px 14px; background: #f8fafc; border-bottom: 1px solid #eef2f7; }
.entity-group-name { font-size: 13px; font-weight: 700; color: #334155; }

.file-card-left {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.structured-table-wrap {
  padding: 14px;
  background: #ffffff;
}

.grouped-kv-wrap {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 14px;
}

.entity-subgroup {
  border: 1px solid #eef2f7;
  border-radius: 12px;
  background: #fff;
  overflow: hidden;
}

.entity-subgroup-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 14px;
  background: #f8fbff;
  border-bottom: 1px solid #eef2f7;
}

.entity-subgroup-title {
  font-size: 15px;
  font-weight: 700;
  color: #1e293b;
}

.tag-group { display: flex; flex-wrap: wrap; gap: 6px; }
.entity-chip { border-radius: 4px; font-weight: 500; color: #475569; background: #f1f5f9; border-color: #e2e8f0; }
.entity-chip:hover { color: #409eff; background: #ecf5ff; border-color: #d9ecff; }

.entity-bottom-bar { display: flex; align-items: center; justify-content: space-between; padding: 10px 14px; border-top: 1px solid #f1f5f9; flex-wrap: wrap; gap: 8px; }
.entity-action-btns { display: flex; gap: 8px; }
.db-saved-watermark { display: flex; align-items: center; gap: 6px; font-size: 12px; color: #10b981; background: #ecfdf5; padding: 5px 10px; border-radius: 6px; width: fit-content; font-weight: 600; }

.db-records-list { display: flex; flex-direction: column; gap: 16px; padding: 0 20px 20px 20px;}
.db-record-card { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 16px; transition: all 0.2s; cursor: pointer;}
.db-record-card:hover { border-color: #409eff; box-shadow: 0 4px 12px rgba(64,158,255,0.1); transform: translateY(-2px);}
.record-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 12px;}
.record-prompt { font-weight: 800; color: #1e293b; font-size: 14px; flex: 1; margin-right: 10px; line-height: 1.5;}
.record-source { font-size: 12px; color: #64748b; margin-bottom: 12px; display: flex; align-items: center; gap: 4px;}
.click-to-view { color: #409eff; font-size: 12px; font-weight: bold; text-align: right;}

.detail-prompt-box { background: #f8fafc; padding: 16px; border-radius: 8px; font-size: 15px; color: #1e293b; border-left: 4px solid #409eff; margin-bottom: 20px;}
.detail-content-box { max-height: 50vh; overflow-y: auto; padding-right: 10px;}
.detail-content-box::-webkit-scrollbar { width: 6px; }
.detail-content-box::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 3px; }

.empty-state { height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; color: #94a3b8; text-align: center; line-height: 1.8; }
.empty-icon { font-size: 54px; margin-bottom: 20px; color: #e2e8f0; }

.text-result-file-card {
  border: 1px solid #eef2f7;
  border-radius: 12px;
  padding: 14px 16px;
  background: #ffffff;
  margin-bottom: 14px;
}

.text-result-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.interaction-footer { flex-shrink: 0; display: flex; flex-direction: column; gap: 12px;}
.quick-options { display: flex; flex-wrap: wrap; gap: 12px; padding: 4px; }
.option-chip { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 20px; padding: 8px 16px; font-size: 13px; color: #475569; font-weight: 500; display: flex; align-items: center; gap: 6px; cursor: pointer; white-space: nowrap; transition: all 0.2s; box-shadow: 0 2px 6px rgba(0,0,0,0.02);}
.option-chip:hover { background: #f0f7ff; color: #409eff; border-color: #b3d8ff; transform: translateY(-2px); box-shadow: 0 4px 10px rgba(64,158,255,0.1);}
.add-custom-chip { border-style: dashed !important; color: #86909c !important; background: #f8fafc !important;}
.add-custom-chip:hover { border-color: #409eff !important; color: #409eff !important; background: #f0f7ff !important;}
.chip-icon { font-size: 15px; }
.delete-chip-icon { margin-left: 6px; font-size: 14px; color: #a8abb2; border-radius: 50%; padding: 2px; transition: all 0.2s cubic-bezier(0.25, 0.8, 0.25, 1);}
.delete-chip-icon:hover { background-color: #f56c6c; color: #ffffff; transform: scale(1.1);}

.chat-input-wrapper { position: relative; }
.chat-input-wrapper::before { content: ''; position: absolute; top: -20px; left: 40px; width: 150px; height: 60px; background: radial-gradient(circle, rgba(114, 46, 209, 0.05) 0%, rgba(255,255,255,0) 70%); border-radius: 50%; pointer-events: none; z-index: 0;}
.cyber-input-box { position: relative; z-index: 1; background: #ffffff; border-radius: 16px; padding: 10px 14px; border: 1px solid #f1f5f9; display: flex; align-items: flex-end; gap: 12px; box-shadow: 0 8px 24px -8px rgba(0,0,0,0.06); transition: all 0.3s;}
.cyber-input-box:focus-within { border-color: #c6e2ff; box-shadow: 0 10px 30px -10px rgba(64, 158, 255, 0.12); }
.custom-input { flex: 1; }
.custom-input :deep(.el-textarea__inner) { background: transparent; border: none; box-shadow: none !important; font-size: 15px; padding: 8px 0; color: #0f172a; line-height: 1.6; }
.custom-input :deep(.el-textarea__inner::-webkit-scrollbar) { width: 0;}

.send-btn { height: 38px; width: 38px; border-radius: 10px; padding: 0; font-size: 18px; border: none; background: #3b82f6; transition: all 0.2s;}
.send-btn:not(:disabled):hover { background: #2563eb; }

/* ====================== */
/* 你要的新版 entity 样式 */
/* ====================== */
.single-value-card {
  padding: 18px;
  border: 1px solid #dbeafe;
  background: linear-gradient(180deg, #f8fbff 0%, #ffffff 100%);
  border-radius: 14px;
}

.single-value-title {
  font-size: 14px;
  color: #64748b;
  margin-bottom: 8px;
}

.single-value-number {
  font-size: 32px;
  font-weight: 800;
  color: #1d4ed8;
  margin-bottom: 10px;
}

.single-value-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  font-size: 12px;
  color: #64748b;
}

.grouped-records-wrap {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 14px;
}

.grouped-record-card {
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  background: #ffffff;
  overflow: hidden;
}

.grouped-record-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 14px;
  background: #f8fafc;
  border-bottom: 1px solid #eef2f7;
}

.grouped-record-title {
  font-size: 15px;
  font-weight: 700;
  color: #1e293b;
}

/* 两列键值列表（替代原卡片网格） */
.kv-two-col-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

.kv-row:not(:last-child) {
  border-bottom: 1px solid #f1f5f9;
}

.kv-row:hover {
  background: #f8fafc;
}

.kv-key-cell {
  width: 38%;
  padding: 10px 14px;
  color: #64748b;
  font-weight: 600;
  vertical-align: top;
  border-right: 1px solid #f1f5f9;
  background: #fdfdfe;
  word-break: break-all;
}

.kv-val-cell {
  padding: 10px 14px;
  color: #0f172a;
  vertical-align: top;
  word-break: break-all;
}
</style>
