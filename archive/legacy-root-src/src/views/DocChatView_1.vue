<!--
提交版核心代码说明
文件路径: frontend/src/views/DocChatView.vue
说明: 该文件为项目提交时保留的核心实现，用于供评审阅读。
-->

<template>
  <div class="view-tab1">
    <div class="split-layout">

      <!-- Left: Preview Panel with Compare Mode -->
      <div class="left-preview-panel premium-card">
        <div class="panel-header">
          <div class="header-title-group">
            <div class="header-title">
              <el-icon><View /></el-icon>
              <span>{{ compareMode ? '文档对比' : '文档预览' }}</span>
            </div>
            <p class="header-caption">{{ compareMode ? compareHint : previewHeadline }}</p>
          </div>

          <div class="header-actions">
            <el-select
              v-model="currentPreviewSelection"
              placeholder="选择要查看的文件"
              size="small"
              class="file-selector"
              @change="handlePreviewChange"
            >
              <el-option v-for="f in workspaceFiles" :key="f.previewId" :label="f.filename" :value="f.previewId">
                <span class="option-left">{{ f.filename }}</span>
                <span class="option-right" :class="f.isOutput ? 'is-output' : 'is-source'">
                  {{ f.isOutput ? '处理结果' : '原始文件' }}
                </span>
              </el-option>
            </el-select>

            <el-tooltip content="对比模式：左侧原文 / 右侧修改后" placement="top">
              <el-button
                :type="compareMode ? 'primary' : 'default'"
                size="small"
                @click="toggleCompare"
                :disabled="!hasOutputForCompare"
                class="compare-toggle-btn"
              >
                <el-icon><Switch /></el-icon>
                {{ compareMode ? '退出对比' : '前后对比' }}
              </el-button>
            </el-tooltip>

            <el-tooltip
              :content="currentPreviewIsOutput ? '删除该处理结果文件' : '原始文件不可在此删除'"
              placement="top"
            >
              <el-button
                v-if="currentPreviewIsOutput"
                type="danger"
                size="small"
                class="delete-btn"
                @click="deleteCurrentOutputFile"
              >
                <el-icon><Delete /></el-icon> 删除
              </el-button>
            </el-tooltip>

            <el-button
              v-if="currentPreviewFile"
              type="success"
              size="small"
              class="download-btn"
              @click="downloadAndBurn"
            >
              <el-icon><Download /></el-icon> 下载
            </el-button>
          </div>
        </div>

        <div class="preview-body" v-loading="isLoadingFiles">
          <!-- Empty State -->
          <div v-if="!currentPreviewFile && !compareMode" class="empty-state">
            <el-icon class="empty-icon"><DocumentChecked /></el-icon>
            <p>在左侧勾选文件即可预览内容<br>AI 处理后可切换「前后对比」模式</p>
          </div>

          <!-- Compare Mode：v-show 保留 DOM，进入/退出均为纯 display 切换，无销毁/重建开销 -->
          <div v-show="compareMode" class="compare-container">
            <div class="compare-pane">
              <div class="compare-pane-header original">
                <el-icon><Document /></el-icon> 原始文件
                <span class="compare-filename">{{ compareSourceFile }}</span>
              </div>
              <div class="compare-pane-body">
                <div v-if="compareSourceState.status === 'loading'" class="preview-status-card">
                  <el-icon class="is-loading"><Loading /></el-icon>
                  <p>正在加载原始文件预览…</p>
                </div>
                <div v-else-if="compareSourceState.status === 'error'" class="preview-status-card is-error">
                  <el-icon><WarningFilled /></el-icon>
                  <p>{{ compareSourceState.error }}</p>
                </div>
                <vue-office-docx v-else-if="compareSourceState.kind === 'docx'" :key="`source-docx-${compareSourceFile}`" :src="compareSourceState.src" :options="docxOptions" class="office-viewer" />
                <vue-office-excel v-else-if="compareSourceState.kind === 'excel'" :key="`source-excel-${compareSourceFile}`" :src="compareSourceState.src" class="office-viewer" />
                <iframe v-else-if="compareSourceState.kind === 'pdf'" :key="`source-pdf-${compareSourceFile}`" :src="compareSourceState.src" class="preview-iframe" title="原始文件"></iframe>
                <div v-else-if="compareSourceState.kind === 'text'" :key="`source-text-${compareSourceFile}`" class="compare-text-preview markdown-body" v-html="compareSourceState.html"></div>
                <div v-else class="preview-status-card">
                  <el-icon><Document /></el-icon>
                  <p>该文件暂不支持内嵌对比预览。</p>
                </div>
              </div>
            </div>
            <div class="compare-divider"></div>
            <div class="compare-pane">
              <div class="compare-pane-header modified">
                <el-icon><DocumentChecked /></el-icon> 处理结果
                <span class="compare-filename">{{ compareOutputFile }}</span>
              </div>
              <div class="compare-pane-body">
                <div v-if="compareOutputState.status === 'loading'" class="preview-status-card">
                  <el-icon class="is-loading"><Loading /></el-icon>
                  <p>正在加载处理结果预览…</p>
                </div>
                <div v-else-if="compareOutputState.status === 'error'" class="preview-status-card is-error">
                  <el-icon><WarningFilled /></el-icon>
                  <p>{{ compareOutputState.error }}</p>
                </div>
                <vue-office-docx v-else-if="compareOutputState.kind === 'docx'" :key="`output-docx-${compareOutputFile}-r${compareOutputRevision}`" :src="compareOutputState.src" :options="docxOptions" class="office-viewer" />
                <vue-office-excel v-else-if="compareOutputState.kind === 'excel'" :key="`output-excel-${compareOutputFile}-r${compareOutputRevision}`" :src="compareOutputState.src" class="office-viewer" />
                <iframe v-else-if="compareOutputState.kind === 'pdf'" :key="`output-pdf-${compareOutputFile}-r${compareOutputRevision}`" :src="compareOutputState.src" class="preview-iframe" title="处理结果"></iframe>
                <div v-else-if="compareOutputState.kind === 'text'" :key="`output-text-${compareOutputFile}-r${compareOutputRevision}`" class="compare-text-preview markdown-body" v-html="compareOutputState.html"></div>
                <div v-else class="preview-status-card">
                  <el-icon><Document /></el-icon>
                  <p>该文件暂不支持内嵌对比预览。</p>
                </div>
              </div>
            </div>
          </div>

          <!-- Single Preview Mode：v-show 保留组件挂载状态，退出对比模式时直接显示，无需重新解析文档 -->
          <div v-show="!compareMode && !!currentPreviewFile" class="single-preview-wrapper">
            <div v-if="previewState.status === 'loading'" class="preview-status-card">
              <el-icon class="is-loading"><Loading /></el-icon>
              <p>正在加载 {{ currentPreviewFile }} 的预览内容…</p>
            </div>
            <div v-else-if="previewState.status === 'error'" class="preview-status-card is-error">
              <el-icon><WarningFilled /></el-icon>
              <p>{{ previewState.error }}</p>
            </div>
            <vue-office-docx
              v-else-if="previewState.kind === 'docx'"
              :key="`single-docx-${currentPreviewRole}-${currentPreviewFile}`"
              :src="previewState.src"
              :options="docxOptions"
              class="office-viewer"
            />
            <vue-office-excel
              v-else-if="previewState.kind === 'excel'"
              :key="`single-excel-${currentPreviewRole}-${currentPreviewFile}`"
              :src="previewState.src"
              class="office-viewer"
            />
            <iframe
              v-else-if="previewState.kind === 'pdf'"
              :key="`single-pdf-${currentPreviewRole}-${currentPreviewFile}`"
              :src="previewState.src"
              class="preview-iframe"
              title="文档预览"
            ></iframe>
            <div v-else-if="previewState.kind === 'text'" :key="`single-text-${currentPreviewRole}-${currentPreviewFile}`" class="text-preview markdown-body" v-html="previewState.html"></div>
            <div v-else class="empty-state unsupported-state">
              <div class="file-type-icon">
                <el-icon><Document /></el-icon>
              </div>
              <h3 class="file-name-display">{{ currentPreviewFile }}</h3>
              <div class="unsupported-tip-box">
                <p><strong>本地环境限制</strong></p>
                <p>该格式暂不支持浏览器内嵌渲染<br>请点击下方按钮下载至本地查看</p>
              </div>
              <el-button type="primary" class="download-btn-large" @click="downloadAndBurn">
                <el-icon><Download /></el-icon> 下载文件
              </el-button>
            </div>
          </div>
        </div>
      </div>

      <!-- Right: Chat Panel -->
      <div class="right-chat-panel premium-card" :class="{ 'is-collapsed': chatCollapsed, 'no-transition': suppressPanelTransition }">

        <!-- 内容区：用 transform 做滑入滑出，GPU 合成层，不触发布局重算 -->
        <div class="chat-panel-content">
          <div class="chat-panel-toolbar">
            <div class="toolbar-title">
              <el-icon><Cpu /></el-icon>
              <span class="toolbar-title-text">文档操作助手</span>
            </div>
            <div class="toolbar-actions">
              <el-button type="danger" plain round size="small" @click="resetSession" :disabled="isThinking" class="reset-btn">
                <el-icon><RefreshLeft /></el-icon> 重置记忆
              </el-button>
              <el-tooltip :content="chatCollapsed ? '展开对话面板' : '收起对话面板'" placement="left">
                <el-button
                  type="default"
                  link
                  size="small"
                  class="collapse-btn"
                  @click="toggleChatCollapse"
                >
                  <el-icon><ArrowRight v-if="!chatCollapsed" /><ArrowLeft v-else /></el-icon>
                </el-button>
              </el-tooltip>
            </div>
          </div>

          <div class="chat-container" ref="chatContainerRef">
            <div v-if="messages.length === 0" class="welcome-screen fade-in">
              <div class="welcome-icon-wrap">
                <el-icon class="welcome-icon"><ChatLineRound /></el-icon>
              </div>
              <h3>全能文档操作助手</h3>
              <p class="welcome-desc">无需点击菜单，用自然语言告诉我您想怎么改</p>
            </div>

            <div class="message-list" v-else>
              <div v-for="(msg, index) in messages" :key="index" :class="['chat-bubble-wrapper', msg.role === 'user' ? 'is-user' : 'is-ai']">
                <div class="avatar" :class="msg.role">
                  <el-icon v-if="msg.role === 'user'"><UserFilled /></el-icon>
                  <el-icon v-else><Cpu /></el-icon>
                </div>
                <div class="bubble-content">
                  <div v-if="msg.isThinking" class="thinking-box">
                    <el-icon class="is-loading"><Loading /></el-icon>
                    <span>执行操作中...</span>
                  </div>
                  <div v-else class="markdown-body" v-html="formatMarkdown(msg.content)"></div>
                  <div v-if="msg.role === 'ai' && !msg.isThinking && msg.elapsed" class="time-badge">
                    <el-icon><Timer /></el-icon> {{ (msg.elapsed / 1000).toFixed(1) }}s
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div class="input-area">
            <div class="shortcut-toolbar">
              <el-button class="shortcut-btn" size="small" @click="fillCommandShortcut('请帮我编辑当前文档的内容：')">
                <el-icon><EditPen /></el-icon> 智能编辑
              </el-button>
              <el-button class="shortcut-btn" size="small" @click="fillCommandShortcut('我想对文档进行排版，要求是：')">
                <el-icon><Brush /></el-icon> 自动排版
              </el-button>
              <el-button class="shortcut-btn" size="small" @click="fillCommandShortcut('帮我调整一下这份文档的格式（如行间距、对齐方式等）：')">
                <el-icon><DocumentCopy /></el-icon> 格式调整
              </el-button>
              <el-button class="shortcut-btn" size="small" @click="fillCommandShortcut('请从文档中提取以下关键数据：')">
                <el-icon><Scissor /></el-icon> 内容提取
              </el-button>
            </div>

            <div class="cyber-input-box" :class="{'is-focused': isInputFocused}">
              <el-input
                v-model="inputMessage" type="textarea" :rows="2"
                placeholder="输入指令 (例：把文档第2段标红并保存...)"
                resize="none" class="custom-input"
                @focus="isInputFocused = true" @blur="isInputFocused = false"
                @keydown.enter.exact.prevent="sendMessage"
              />
              <el-button type="primary" class="send-btn" :disabled="!inputMessage.trim() || isThinking" @click="sendMessage">
                <el-icon v-if="!isThinking"><Promotion /></el-icon>
                <el-icon v-else class="is-loading"><Loading /></el-icon>
              </el-button>
            </div>
          </div>
        </div>

        <!-- 折叠侧边条：transform 滑入配合内容区滑出 -->
        <div class="collapsed-sidebar" @click="toggleChatCollapse">
          <el-icon class="collapsed-icon"><ArrowLeft /></el-icon>
          <span class="collapsed-label">对话助手</span>
          <el-icon class="collapsed-icon"><Cpu /></el-icon>
        </div>
      </div>

    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, watch, reactive, onBeforeUnmount } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import axios from 'axios'
import { getSessionId } from '../utils/session.js'
import { formatRichText } from '../utils/richText.js'
import { createPreviewState, loadPreviewAsset, releasePreviewState } from '../utils/filePreview.js'

import VueOfficeDocx from '@vue-office/docx'
import '@vue-office/docx/lib/index.css'
import VueOfficeExcel from '@vue-office/excel'
import '@vue-office/excel/lib/index.css'
import { globalState } from '../store.js'

const BACKEND_URL = import.meta.env.VITE_API_BASE_URL || ''
const CURRENT_SESSION_ID = getSessionId()

// @vue-office/docx 渲染选项：
// ignoreWidth=true 不将 Word 页面物理宽度固定写入 section.style.width，
// 让文档随容器宽度流式排列，横版文档不超出预览区
// ignoreHeight=true 不固定最小高度，让内容自然撑开容器
const docxOptions = {
  ignoreWidth: false,   // 保留 Word 页面宽度（用于正确渲染列宽/图片定位），由外层 overflow:auto 滚动
  ignoreHeight: true,   // 不固定最小高度，随内容自动增长
}

// -- Preview State --
const workspaceFiles = ref([])
const isLoadingFiles = ref(false)
const currentPreviewFile = ref('')
const currentPreviewSelection = ref('')
const currentPreviewRole = ref('source')
const previewState = reactive(createPreviewState())

// -- Compare Mode --
const compareMode = ref(false)
const compareSourceFile = ref('')
const compareOutputFile = ref('')
const compareSourceState = reactive(createPreviewState())
const compareOutputState = reactive(createPreviewState())
// 每次强制刷新 output 预览时递增，确保 vue-office 组件 key 变化、强制重新挂载渲染
const compareOutputRevision = ref(0)

// -- Chat Panel Collapse --
const chatCollapsed = ref(false)
// 退出对比模式时需瞬间展开面板而非动画，否则 300ms 布局过渡每帧重排文档预览区造成卡顿
const suppressPanelTransition = ref(false)
const toggleChatCollapse = () => { chatCollapsed.value = !chatCollapsed.value }
const lastGeneratedPair = reactive({
  source: '',
  output: ''
})
const previewRequestIds = {
  single: 0,
  source: 0,
  output: 0
}

const normalizeWorkspaceFiles = (files = []) =>
  files.map(f => ({
    filename: f.filename,
    isOutput: Boolean(f.isOutput),
    previewId: `${f.isOutput ? 'output' : 'source'}::${f.filename}`
  }))

const buildPreviewSelection = (filename = '', isOutput = false) =>
  filename ? `${isOutput ? 'output' : 'source'}::${filename}` : ''

const parsePreviewSelection = (selection = '') => {
  const [role = 'source', ...rest] = String(selection).split('::')
  return {
    filename: rest.join('::'),
    isOutput: role === 'output'
  }
}

const setCurrentPreview = (filename = '', isOutput = false) => {
  currentPreviewFile.value = filename
  currentPreviewRole.value = isOutput ? 'output' : 'source'
  currentPreviewSelection.value = buildPreviewSelection(filename, isOutput)
}

const sourceFiles = computed(() => workspaceFiles.value.filter(file => !file.isOutput))
const outputFiles = computed(() => workspaceFiles.value.filter(file => file.isOutput))

const getSourceStem = (filename = '') => filename.replace(/\.[^.]+$/, '')

const findSourceMatchForOutput = (outputFilename = '') => {
  if (!outputFilename) return ''

  const exact = sourceFiles.value.find(file => file.filename === outputFilename)
  if (exact) return exact.filename

  const matched = sourceFiles.value.find(file => {
    const sourceName = file.filename
    const sourceStem = getSourceStem(sourceName)
    return outputFilename.includes(sourceName) || (sourceStem && outputFilename.includes(sourceStem))
  })

  return matched?.filename || ''
}

const findOutputMatchForSource = (sourceFilename = '') => {
  if (!sourceFilename) return ''

  const sourceStem = getSourceStem(sourceFilename)
  const matched = outputFiles.value.find(file => {
    const outputName = file.filename
    return outputName === sourceFilename || outputName.includes(sourceFilename) || (sourceStem && outputName.includes(sourceStem))
  })

  return matched?.filename || ''
}

const getSelectedSourceFile = () => {
  const availableNames = sourceFiles.value.map(file => file.filename)
  return [...(globalState.selectedFiles || [])]
    .reverse()
    .find(name => availableNames.includes(name)) || ''
}

const getActiveSourceFile = () => {
  const current = workspaceFiles.value.find(file => file.filename === currentPreviewFile.value)
  if (current && currentPreviewRole.value !== 'output' && !current.isOutput) return current.filename
  if (lastGeneratedPair.source && sourceFiles.value.some(file => file.filename === lastGeneratedPair.source)) {
    return lastGeneratedPair.source
  }
  return getSelectedSourceFile() || sourceFiles.value[0]?.filename || ''
}

const resolveComparePair = () => {
  const hasStableSource = lastGeneratedPair.source && sourceFiles.value.some(file => file.filename === lastGeneratedPair.source)
  const hasStableOutput = lastGeneratedPair.output && outputFiles.value.some(file => file.filename === lastGeneratedPair.output)

  if (hasStableSource && hasStableOutput) {
    return {
      source: lastGeneratedPair.source,
      output: lastGeneratedPair.output
    }
  }

  const current = workspaceFiles.value.find(file => file.filename === currentPreviewFile.value)
  if (currentPreviewRole.value === 'output' && current?.filename) {
    return {
      source: findSourceMatchForOutput(current.filename),
      output: current.filename
    }
  }

  const source = current?.filename || getActiveSourceFile()
  return {
    source,
    output: findOutputMatchForSource(source)
  }
}

const hasOutputForCompare = computed(() => {
  const pair = resolveComparePair()
  return Boolean(pair.source && pair.output)
})

const previewHeadline = computed(() => {
  if (!currentPreviewFile.value) return '未选择文件'
  return currentPreviewRole.value === 'output' ? '当前查看处理结果' : '当前查看原始文件'
})

const compareHint = computed(() => {
  if (!compareMode.value) return ''
  return '左侧展示原始文件，右侧展示最近一次处理结果。'
})

const resetPreviewState = (state, filename = '') => {
  releasePreviewState(state)
  state.filename = filename
  state.status = filename ? 'loading' : 'idle'
  state.kind = filename ? 'none' : 'none'
  state.error = ''
}

const setPreviewError = (state, filename, error) => {
  state.filename = filename
  state.status = 'error'
  state.kind = 'unsupported'
  state.error = error?.response?.data?.detail || error?.message || '预览加载失败'
}

const loadPreviewInto = async (state, filename, requestKey, options = {}) => {
  const requestId = ++previewRequestIds[requestKey]
  resetPreviewState(state, filename)

  if (!filename) return

  try {
    const asset = await loadPreviewAsset({
      backendUrl: BACKEND_URL,
      sessionId: CURRENT_SESSION_ID,
      filename,
      preferOutput: options.preferOutput
    })

    if (requestId !== previewRequestIds[requestKey]) {
      asset.revoke?.()
      return
    }

    state.filename = filename
    state.status = 'ready'
    state.kind = asset.kind
    state.src = asset.src || ''
    state.html = asset.html || ''
    state.error = ''
    state.revoke = asset.revoke || null
  } catch (error) {
    if (requestId !== previewRequestIds[requestKey]) return
    setPreviewError(state, filename, error)
  }
}

const clearComparePreview = () => {
  compareSourceFile.value = ''
  compareOutputFile.value = ''
  previewRequestIds.source += 1
  previewRequestIds.output += 1
  resetPreviewState(compareSourceState)
  resetPreviewState(compareOutputState)
}

const applyComparePair = ({ source = '', output = '', enterCompare = false, forceReload = false } = {}) => {
  const prevSource = compareSourceFile.value
  const prevOutput = compareOutputFile.value

  compareSourceFile.value = source
  compareOutputFile.value = output

  if (source && output) {
    lastGeneratedPair.source = source
    lastGeneratedPair.output = output
  }

  if (enterCompare) {
    compareMode.value = Boolean(source && output)
  }

  // 若已在对比模式，且文件名未变（覆盖写入场景），Vue watch 感知不到变化，需手动强制刷新
  if (compareMode.value && (forceReload || (source === prevSource && output === prevOutput))) {
    compareOutputRevision.value++   // ← key 变化，强制 vue-office 组件重新挂载
    if (source) loadPreviewInto(compareSourceState, source, 'source', { preferOutput: false })
    if (output) loadPreviewInto(compareOutputState, output, 'output', { preferOutput: true })
  }
}

const toggleCompare = () => {
  if (compareMode.value) {
    compareMode.value = false
    clearComparePreview()
    // 同时禁用两侧面板的过渡动画，确保左右同步瞬间到位，不产生先后错位感
    suppressPanelTransition.value = true
    globalState.suppressSidebarTransition = true
    nextTick(() => {
      chatCollapsed.value = false
      globalState.sidebarCollapsed = false
      // 等浏览器完成本次渲染后再解除禁用，后续手动收起/展开恢复正常动画
      requestAnimationFrame(() => {
        suppressPanelTransition.value = false
        globalState.suppressSidebarTransition = false
      })
    })
    return
  }

  const pair = resolveComparePair()
  if (!pair.source || !pair.output) {
    ElMessage.info('需要同时有原始文件和处理结果才能对比')
    return
  }

  setCurrentPreview(pair.source, false)
  applyComparePair({ source: pair.source, output: pair.output, enterCompare: true })
  chatCollapsed.value = true             // 进入对比：收起右侧对话助手
  globalState.sidebarCollapsed = true    // 进入对比：收起左侧知识库
}

const syncPreviewFile = ({ preferSelected = false } = {}) => {
  const availableNames = workspaceFiles.value.map(file => file.filename)
  if (availableNames.length === 0) {
    setCurrentPreview('', false)
    return
  }

  const sourceNames = sourceFiles.value.map(file => file.filename)
  const selectedSource = getSelectedSourceFile()
  const hasCurrentSelection = workspaceFiles.value.some(file => file.previewId === currentPreviewSelection.value)

  if (hasCurrentSelection && !preferSelected) {
    return
  }

  if (preferSelected && selectedSource) {
    setCurrentPreview(selectedSource, false)
    return
  }

  if (!sourceNames.includes(currentPreviewFile.value)) {
    setCurrentPreview(selectedSource || lastGeneratedPair.source || sourceNames[0] || '', false)
  }
}

const fetchWorkspaceFiles = async () => {
  isLoadingFiles.value = true
  try {
    const res = await axios.get(`${BACKEND_URL}/api/v1/module/list_files?session_id=${CURRENT_SESSION_ID}&include_outputs=true`)
    if (res.data.status === 'success') {
      workspaceFiles.value = normalizeWorkspaceFiles(res.data.files || []).filter(file => {
        if (!file.isOutput) return true
        return !file.filename.startsWith('已填报_')
      })
      if (lastGeneratedPair.output && !workspaceFiles.value.some(file => file.isOutput && file.filename === lastGeneratedPair.output)) {
        lastGeneratedPair.source = ''
        lastGeneratedPair.output = ''
      }
      syncPreviewFile()
    }
  } catch (error) {
    console.error("刷新成果列表失败", error)
  } finally {
    isLoadingFiles.value = false
  }
}

const fetchChatHistory = async () => {
  try {
    const res = await axios.get(`${BACKEND_URL}/api/v1/module1/chat/history?session_id=${CURRENT_SESSION_ID}`)
    if (res.data.status === 'success' && res.data.history.length > 0) {
      messages.value = res.data.history
      scrollToBottom()
    }
  } catch (error) {
    console.error("拉取聊天历史失败", error)
  }
}

// -- 删除处理结果文件 --
const currentPreviewIsOutput = computed(() => currentPreviewRole.value === 'output')

const deleteCurrentOutputFile = async () => {
  if (!currentPreviewIsOutput.value || !currentPreviewFile.value) return
  const filename = currentPreviewFile.value
  try {
    await ElMessageBox.confirm(
      `确定要删除处理结果「${filename}」吗？此操作不可恢复。`,
      '删除处理结果',
      { confirmButtonText: '确认删除', cancelButtonText: '取消', type: 'warning' }
    )
  } catch {
    return // 用户取消
  }
  try {
    await axios.delete(`${BACKEND_URL}/api/v1/module/delete_output`, {
      params: { session_id: CURRENT_SESSION_ID, filename }
    })
    ElMessage.success(`已删除：${filename}`)
    if (compareMode.value) {
      compareMode.value = false
      clearComparePreview()
    }
    setCurrentPreview('', false)
    await fetchWorkspaceFiles()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '删除失败')
  }
}

onMounted(() => {
  fetchWorkspaceFiles()
  fetchChatHistory()
})

const handlePreviewChange = (val) => {
  const { filename, isOutput } = parsePreviewSelection(val)
  setCurrentPreview(filename, isOutput)
  if (compareMode.value) {
    compareMode.value = false
    clearComparePreview()
  }
}

const downloadAndBurn = () => {
  const filename = compareMode.value ? compareOutputFile.value : currentPreviewFile.value;
  if (!filename) return;
  const url = `${BACKEND_URL}/api/v1/module/download_and_burn?session_id=${CURRENT_SESSION_ID}&filename=${encodeURIComponent(filename)}`;
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);

  ElMessage.success('文件下载中...');
  setTimeout(() => {
    setCurrentPreview('', false);
    fetchWorkspaceFiles();
  }, 2000);
}

// -- Chat State --
const messages = ref([])
const inputMessage = ref('')
const isThinking = ref(false)
const chatContainerRef = ref(null)
const isInputFocused = ref(false)

const formatMarkdown = (text) => formatRichText(text)

const scrollToBottom = () => {
  nextTick(() => {
    if (chatContainerRef.value) chatContainerRef.value.scrollTo({ top: chatContainerRef.value.scrollHeight, behavior: 'smooth' })
  })
}

const sendMessage = async () => {
  if (!inputMessage.value.trim() || isThinking.value) return
  if ((globalState.selectedFiles || []).length === 0) {
    ElMessage.warning('请先在左侧边栏勾选模块一要使用的源文件')
    return
  }
  const userText = inputMessage.value
  const activeSourceFile = getActiveSourceFile()
  inputMessage.value = ''

  messages.value.push({ role: 'user', content: userText })
  scrollToBottom()

  const aiMsgIndex = messages.value.length
  messages.value.push({ role: 'ai', content: '', isThinking: true })
  isThinking.value = true
  scrollToBottom()

  try {
    const res = await axios.post(`${BACKEND_URL}/api/v1/module1/chat`, {
      session_id: CURRENT_SESSION_ID,
      message: userText,
      selected_files: globalState.selectedFiles || [],
      active_file: activeSourceFile
    })
    messages.value[aiMsgIndex] = { role: 'ai', content: res.data.reply, isThinking: false, elapsed: res.data.elapsed_ms }

    if (res.data.primary_output_file) {
      await fetchWorkspaceFiles()
      const source = res.data.source_file || activeSourceFile || findSourceMatchForOutput(res.data.primary_output_file)
      const output = res.data.primary_output_file
      if (source && output) {
        setCurrentPreview(source, false)
        applyComparePair({ source, output, enterCompare: true, forceReload: true })
        chatCollapsed.value = true              // AI处理完成：收起右侧对话助手
        globalState.sidebarCollapsed = true     // AI处理完成：收起左侧知识库
        ElMessage.success('文档处理完成，已按当前文件展示前后对比')
      }
      return
    }

    if(res.data.reply.includes('复制') || res.data.reply.includes('保存') || res.data.reply.includes('修改') || res.data.reply.includes('排版') || res.data.reply.includes('调整')) {
      await fetchWorkspaceFiles()
      const latestOutput = [...workspaceFiles.value].reverse().find(file => file.isOutput)
      if(latestOutput) {
        if (compareMode.value) {
          // 已在对比模式：强制刷新右侧 output 面板（文件名可能未变但内容已更新）
          const source = compareSourceFile.value || getActiveSourceFile()
          applyComparePair({ source, output: latestOutput.filename, enterCompare: true, forceReload: true })
        } else {
          setCurrentPreview(latestOutput.filename, true)
        }
        ElMessage.success('文档处理完成，已展示最新结果')
      }
    }
  } catch (error) {
    messages.value[aiMsgIndex] = { role: 'ai', content: `**Agent 执行异常:** ${error.response?.data?.detail || error.message}`, isThinking: false, elapsed: 0 }
  } finally {
    isThinking.value = false; scrollToBottom()
  }
}

const fillCommandShortcut = (text) => {
  inputMessage.value = text;
  isInputFocused.value = true;
  ElMessage.info('请在输入框后继续补充您的具体要求');
}

const resetSession = async () => {
  try {
    await axios.post(`${BACKEND_URL}/api/v1/module1/session/reset`, { session_id: CURRENT_SESSION_ID })
    messages.value = []
    setCurrentPreview('', false)
    lastGeneratedPair.source = ''
    lastGeneratedPair.output = ''
    compareMode.value = false
    clearComparePreview()
    ElMessage.success('Agent 记忆已清空')
  } catch (error) { ElMessage.error('重置失败') }
}

// Watch sidebar selection: auto-preview selected file
watch(
  () => [...(globalState.selectedFiles || [])],
  async () => {
    await fetchWorkspaceFiles()
    syncPreviewFile({ preferSelected: true })
  }
)

watch(
  () => [currentPreviewFile.value, currentPreviewRole.value],
  ([filename, role]) => {
    // 不加 compareMode 守卫：v-show 方案下单预览组件始终挂载，
    // 需要持续更新 previewState，确保退出对比时内容即时可见
    loadPreviewInto(previewState, filename, 'single', { preferOutput: role === 'output' })
  },
  { immediate: true }
)

watch(
  () => [compareMode.value, compareSourceFile.value, compareOutputFile.value],
  ([enabled, source, output]) => {
    if (!enabled) return
    loadPreviewInto(compareSourceState, source, 'source', { preferOutput: false })
    loadPreviewInto(compareOutputState, output, 'output', { preferOutput: true })
  },
  { immediate: true }
)

onBeforeUnmount(() => {
  releasePreviewState(previewState)
  releasePreviewState(compareSourceState)
  releasePreviewState(compareOutputState)
})
</script>

<style scoped>
.view-tab1 { display: flex; flex-direction: column; height: 100%; gap: 0; box-sizing: border-box; overflow: hidden; padding: 0; }
.split-layout { display: flex; gap: 18px; flex: 1; min-height: 0; }

.premium-card {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(247, 250, 252, 0.98));
  border-radius: 22px;
  box-shadow: 0 14px 40px rgba(15, 23, 42, 0.05);
  border: 1px solid rgba(148, 163, 184, 0.2);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* ================= Left Preview ================= */
.left-preview-panel { flex: 2; display: flex; flex-direction: column; }

.panel-header {
  background:
    radial-gradient(circle at top left, rgba(191, 219, 254, 0.35), transparent 42%),
    linear-gradient(180deg, #fbfdff, #f5f8fc);
  padding: 16px 18px 14px;
  border-bottom: 1px solid rgba(226, 232, 240, 0.9);
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 12px;
}
.header-title-group { display: flex; flex-direction: column; gap: 4px; }
.header-title { font-size: 13px; font-weight: 700; color: #0f172a; display: flex; align-items: center; gap: 8px; letter-spacing: 0.02em; }
.header-caption { margin: 0; font-size: 12px; color: #64748b; line-height: 1.5; }
.header-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.file-selector { width: 240px; }
.option-left { float: left; max-width: 130px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.option-right { float: right; font-size: 12px; font-weight: 600; }
.option-right.is-output { color: #0f766e; }
.option-right.is-source { color: #64748b; }

.compare-toggle-btn {
  font-size: 12px;
  border-radius: 999px;
  border-color: #cbd5e1;
}

.download-btn {
  font-weight: 600;
  border-radius: 999px;
  background: #0f766e;
  border-color: #0f766e;
  color: #fff;
}
.download-btn:hover { background: #115e59; border-color: #115e59; }

.delete-btn {
  font-weight: 600;
  border-radius: 999px;
}

.preview-body { flex: 1; display: flex; flex-direction: column; position: relative; background: linear-gradient(180deg, #eef3f8, #f7fafc); overflow: hidden; min-height: 0; }
.empty-state { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; color: #94a3b8; font-size: 13px; line-height: 1.6; }
.empty-icon { font-size: 52px; color: #cbd5e1; margin-bottom: 14px; }

/* 单预览包裹层：撑满 preview-body 剩余空间，内部子元素按 flex 列排列 */
.single-preview-wrapper {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}

.preview-status-card {
  margin: auto;
  width: min(440px, calc(100% - 40px));
  padding: 28px 24px;
  border-radius: 20px;
  border: 1px solid rgba(203, 213, 225, 0.9);
  background: rgba(255, 255, 255, 0.92);
  color: #475569;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  text-align: center;
  box-shadow: 0 18px 36px rgba(148, 163, 184, 0.14);
}
.preview-status-card :deep(svg) { font-size: 24px; color: #2563eb; }
.preview-status-card.is-error :deep(svg) { color: #dc2626; }
.preview-status-card p { margin: 0; line-height: 1.6; }

/* ═══════════════════════════════════════════════════════
   office-viewer：Word / Excel 文档渲染容器
   修复目标：
   1. 图片完整显示：docxjs 在 section 上内联了 overflow:hidden，
      必须用 !important 强制覆盖为 visible，否则图片超出 section 边界时被截断
   2. 横版文档可完整滚动查看：外层 overflow:auto，内容按页面实际宽度展开
   ═══════════════════════════════════════════════════════ */
.office-viewer {
  width: 100%;
  height: 100%;
  overflow: auto;
  background: #f5f5f5;
  box-sizing: border-box;
}

/* docxjs 渲染的根容器 */
.office-viewer :deep(.vue-office-docx) {
  height: auto;
  min-height: 100%;
}

/* ★ 核心修复：docxjs 给每个 section（即每页）设了 overflow:hidden 内联样式，
   这会截断超出页面边框的图片和浮动内容。
   必须用 !important 覆盖，让图片/浮动元素可以溢出 section 后由外层容器统一滚动 */
.office-viewer :deep(section) {
  overflow: visible !important;
}

/* 图片：取消宽度上限，按 Word 中设置的实际尺寸显示 */
.office-viewer :deep(img) {
  max-width: none !important;
  height: auto;
  display: inline-block;
}

/* 表格：横版文档里的宽表格按内容自然展开，不强制压缩到容器宽度 */
.office-viewer :deep(table) {
  width: auto !important;
  table-layout: auto !important;
}
.office-viewer :deep(td),
.office-viewer :deep(th) {
  white-space: nowrap;
  min-width: 40px;
}
.preview-iframe { width: 100%; height: 100%; border: none; background: #ffffff; }
.text-preview,
.compare-text-preview {
  height: 100%;
  overflow: auto;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.96), rgba(248, 250, 252, 0.98));
  padding: 24px 28px;
}

.unsupported-state { background: #ffffff; margin: 40px; border-radius: 16px; border: 1px solid #e2e8f0; padding: 40px; }
.file-type-icon { font-size: 56px; color: #6b7280; margin-bottom: 12px; }
.file-name-display { font-size: 18px; color: #1e293b; margin-bottom: 12px; font-weight: 700; }
.unsupported-tip-box { background: #fafbfc; padding: 14px 18px; border-radius: 10px; border-left: 3px solid #e5a836; text-align: left; margin-bottom: 20px; color: #475569; font-size: 13px; }
.unsupported-tip-box p { margin: 4px 0; }
.download-btn-large { height: 44px; padding: 0 32px; font-size: 14px; border-radius: 10px; font-weight: 600; }

/* ================= Compare Mode ================= */
.compare-container {
  display: flex;
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

.compare-pane {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  overflow: hidden;
}
.compare-divider { width: 1px; background: linear-gradient(180deg, transparent, #d7e1ec 16%, #d7e1ec 84%, transparent); flex-shrink: 0; }
.compare-pane-header {
  padding: 10px 16px;
  font-size: 12px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 6px;
  border-bottom: 1px solid #e8ecf1;
  flex-shrink: 0;
}
.compare-pane-header.original { background: #fff7ed; color: #9a3412; }
.compare-pane-header.modified { background: #ecfeff; color: #155e75; }
.compare-filename { font-weight: 400; color: #64748b; margin-left: 4px; font-size: 11px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* compare-pane-body：统一管理横/竖滚动 */
.compare-pane-body {
  flex: 1;
  overflow: auto;
  background: #f5f5f5;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

/* 对比模式下 office-viewer 铺满 pane，内容撑开后由 compare-pane-body 滚动 */
.compare-pane-body .office-viewer {
  flex: 1;
  overflow: visible;
  min-height: 0;
  height: auto;
  background: transparent;
}

/* Excel viewer 保持宽度自适应 */
.compare-pane-body .office-viewer :deep(.vue-office-excel),
.compare-pane-body .office-viewer :deep(.luckysheet-grid-container),
.compare-pane-body .office-viewer :deep(canvas) {
  width: 100% !important;
  max-width: 100% !important;
}

/* ================= Right Chat Panel ================= */
.right-chat-panel {
  flex: 1;
  min-width: 340px;
  max-width: 430px;
  display: flex;
  flex-direction: column;
  /* 外层只做布局尺寸切换，不加 transition，避免每帧重排左侧文档预览区 */
  transition: none;
  overflow: hidden;
  position: relative;
}

/* 折叠态：外层尺寸瞬间到位（一次性重排），视觉动画由内层 transform 负责 */
.right-chat-panel.is-collapsed {
  flex: 0 0 44px;
  min-width: 44px;
  max-width: 44px;
}

/* 退出对比模式时已是瞬间切换，no-transition 在此仅作保留无副作用 */
.right-chat-panel.no-transition {
  transition: none !important;
}

/* ── 内容区：transform 滑入滑出，GPU 合成层，零布局重排 ── */
.chat-panel-content {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  transform: translateX(0);
  transition: transform 0.28s cubic-bezier(0.4, 0, 0.2, 1);
  /* 提示浏览器提前创建合成层 */
  will-change: transform;
}

.right-chat-panel.is-collapsed .chat-panel-content {
  /* 向右滑出，仅露出 44px 折叠条（100% - 44px） */
  transform: translateX(calc(100% - 44px));
}

/* 退出对比模式：禁用内层 transform 动画，与外层瞬间切换保持一致 */
.right-chat-panel.no-transition .chat-panel-content,
.right-chat-panel.no-transition .collapsed-sidebar {
  transition: none !important;
}

/* In collapsed state, hide everything except the collapsed sidebar — 已由 transform 替代，保留兼容 */
.right-chat-panel.is-collapsed .collapsed-sidebar {
  transform: translateX(0);
  opacity: 1;
  pointer-events: auto;
}

/* 折叠侧边条：绝对定位在右侧，默认滑出到面板外，折叠时滑入 */
.collapsed-sidebar {
  position: absolute;
  right: 0;
  top: 0;
  bottom: 0;
  width: 44px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  cursor: pointer;
  background: linear-gradient(180deg, #fbfdff, #f6f9fc);
  border-radius: 22px;
  padding: 16px 0;
  color: #64748b;
  transform: translateX(100%);
  transition: background 0.2s, color 0.2s, transform 0.28s cubic-bezier(0.4, 0, 0.2, 1);
  will-change: transform;
  pointer-events: none;
}

.collapsed-sidebar:hover {
  background: linear-gradient(180deg, #eff6ff, #dbeafe);
  color: #2563eb;
}

.collapsed-icon {
  font-size: 16px;
}

.collapsed-label {
  writing-mode: vertical-rl;
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.1em;
  user-select: none;
}


.chat-panel-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 18px 14px;
  border-bottom: 1px solid rgba(226, 232, 240, 0.9);
  background:
    radial-gradient(circle at top right, rgba(186, 230, 253, 0.35), transparent 36%),
    linear-gradient(180deg, #fbfdff, #f6f9fc);
  flex-shrink: 0;
}
.toolbar-title { display: inline-flex; align-items: center; gap: 8px; color: #0f172a; font-weight: 700; font-size: 13px; letter-spacing: 0.02em; }
.toolbar-title-text { white-space: nowrap; }
.toolbar-actions { display: inline-flex; align-items: center; gap: 6px; }
.collapse-btn { padding: 4px 6px; color: #64748b; }
.collapse-btn:hover { color: #2563eb; }

.chat-container { flex: 1; overflow-y: auto; padding: 18px; display: flex; flex-direction: column; scroll-behavior: smooth; background: linear-gradient(180deg, rgba(248, 250, 252, 0.65), rgba(255, 255, 255, 0.95)); }
.chat-container::-webkit-scrollbar { width: 4px; }
.chat-container::-webkit-scrollbar-thumb { background: #d1d5db; border-radius: 2px; }

.welcome-screen { height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }
.welcome-icon-wrap { width: 60px; height: 60px; border-radius: 18px; background: linear-gradient(180deg, #eff6ff, #dbeafe); display: flex; align-items: center; justify-content: center; margin-bottom: 16px; box-shadow: inset 0 1px 0 rgba(255,255,255,0.75); }
.welcome-icon { font-size: 28px; color: #2563eb; }
.welcome-screen h3 { font-size: 17px; color: #1e293b; margin: 0 0 8px 0; font-weight: 700; }
.welcome-desc { font-size: 13px; color: #64748b; line-height: 1.5; }

.message-list { display: flex; flex-direction: column; gap: 18px; }
.chat-bubble-wrapper { display: flex; align-items: flex-start; gap: 10px; max-width: 92%; animation: slideUp 0.3s ease forwards; }
.chat-bubble-wrapper.is-user { align-self: flex-end; flex-direction: row-reverse; }
.chat-bubble-wrapper.is-ai { align-self: flex-start; }

.avatar {
  width: 34px; height: 34px; border-radius: 10px;
  display: flex; align-items: center; justify-content: center;
  font-size: 16px; flex-shrink: 0;
}
.avatar.user { background: #1d4ed8; color: white; box-shadow: 0 10px 20px rgba(59, 130, 246, 0.18); }
.avatar.ai { background: #f8fafc; color: #2563eb; border: 1px solid #dbe5ef; }

.bubble-content { padding: 12px 15px; border-radius: 16px; font-size: 13px; line-height: 1.7; max-width: 100%; overflow-x: auto; box-shadow: 0 10px 18px rgba(15, 23, 42, 0.03); }
.is-user .bubble-content { background: linear-gradient(180deg, #eff6ff, #e0ecff); color: #1e293b; border-top-right-radius: 6px; border: 1px solid #cfe0ff; }
.is-ai .bubble-content { background: rgba(255, 255, 255, 0.96); color: #334155; border-top-left-radius: 6px; border: 1px solid #e2e8f0; }

.thinking-box { display: flex; align-items: center; gap: 8px; color: #2563eb; font-weight: 600; font-size: 13px; }
.time-badge { margin-top: 6px; font-size: 11px; color: #94a3b8; display: flex; align-items: center; gap: 4px; justify-content: flex-end; }

/* Markdown styles inside chat bubbles */
.markdown-body :deep(p) { margin: 0 0 8px; }
.markdown-body :deep(p:last-child) { margin-bottom: 0; }
.markdown-body :deep(h1), .markdown-body :deep(h2), .markdown-body :deep(h3) { margin: 0 0 8px; color: #1e293b; line-height: 1.4; font-size: 14px; }
.markdown-body :deep(strong) { color: #0f172a; font-weight: 700; }
.markdown-body :deep(ul), .markdown-body :deep(ol) { margin: 6px 0 6px 16px; padding: 0; }
.markdown-body :deep(li) { margin-bottom: 4px; }
.markdown-body :deep(blockquote) { margin: 8px 0; padding: 8px 12px; border-left: 3px solid #dbeafe; background: #f8fafc; color: #475569; border-radius: 0 8px 8px 0; }
.markdown-body :deep(code) { background: #f1f5f9; color: #1e40af; padding: 2px 5px; border-radius: 4px; font-size: 12px; }
.markdown-body :deep(.code-block) { background: #1e293b; color: #e2e8f0; padding: 12px; border-radius: 8px; overflow-x: auto; margin: 8px 0; font-family: 'SF Mono', Consolas, monospace; font-size: 12px; line-height: 1.5; }
.markdown-body :deep(.code-lang) { display: inline-block; margin-bottom: 8px; padding: 2px 6px; border-radius: 4px; background: rgba(148,163,184,0.2); color: #94a3b8; font-size: 10px; text-transform: uppercase; }
.markdown-body :deep(.table-wrap) { overflow-x: auto; margin: 8px 0; }
.markdown-body :deep(.rich-table) { width: 100%; border-collapse: collapse; font-size: 12px; }
.markdown-body :deep(.rich-table th) { background: #f1f5f9; padding: 6px 10px; border: 1px solid #e2e8f0; font-weight: 600; text-align: left; }
.markdown-body :deep(.rich-table td) { padding: 6px 10px; border: 1px solid #e2e8f0; }
.markdown-body :deep(mark) { background: #fef08a; color: #713f12; padding: 1px 3px; border-radius: 3px; }
.markdown-body :deep(del) { color: #94a3b8; text-decoration: line-through; }
.markdown-body :deep(hr) { border: none; border-top: 1px solid #e2e8f0; margin: 12px 0; }
.markdown-body :deep(a) { color: #2563eb; text-decoration: underline; word-break: break-all; }
.markdown-body :deep(img) { max-width: 100%; border-radius: 6px; margin: 6px 0; }

.input-area { padding: 14px 16px 16px; background: linear-gradient(180deg, #fafcff, #f5f8fb); border-top: 1px solid rgba(226, 232, 240, 0.9); }

.shortcut-toolbar { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
.shortcut-btn {
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid #dbe5ef;
  color: #475569;
  font-size: 12px;
  padding: 4px 10px;
  border-radius: 999px;
  cursor: pointer;
  transition: all 0.2s;
}
.shortcut-btn:hover { background: #eff6ff; color: #2563eb; border-color: #bfdbfe; }

.cyber-input-box {
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 18px;
  padding: 10px 12px;
  display: flex;
  align-items: flex-end;
  gap: 10px;
  transition: all 0.2s;
  box-shadow: 0 12px 24px rgba(148, 163, 184, 0.08);
}
.cyber-input-box.is-focused { border-color: #2563eb; box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.08); }
.custom-input { flex: 1; }
.custom-input :deep(.el-textarea__inner) { background: transparent; border: none; padding: 0; box-shadow: none !important; font-size: 13px; color: #1e293b; line-height: 1.5; }
.custom-input :deep(.el-textarea__inner::-webkit-scrollbar) { width: 0; }

.send-btn {
  width: 38px; height: 38px; border-radius: 12px; border: none;
  font-size: 16px; padding: 0;
  background: linear-gradient(180deg, #2563eb, #1d4ed8);
  transition: all 0.2s;
}
.send-btn:hover:not(:disabled) { background: #2563eb; }

.markdown-body :deep(.preview-plain-text) {
  margin: 0;
  white-space: pre-wrap;
  font-family: 'Consolas', 'SFMono-Regular', monospace;
  font-size: 12px;
  line-height: 1.75;
  color: #334155;
}

.fade-in { animation: fadeIn 0.4s ease forwards; }
@keyframes slideUp { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }

@media (max-width: 1180px) {
  .split-layout { flex-direction: column; }
  .right-chat-panel { max-width: none; min-width: 0; }
}
</style>

<!--
  非 scoped 全局样式：专门覆盖 docxjs/vue-office-docx 动态注入的内联样式。
  Vue 的 :deep() scoped CSS 无法覆盖 docxjs 动态写入的 section.style.overflow，
  因为 docxjs 渲染的 DOM 节点不带 [data-v-xxxx] 属性。
  这里用全局选择器 + !important 强制覆盖。
-->
<style>
/* ★ 核心修复：docxjs 在 renderDefaultStyle() 中注入了如下 CSS：
      section.docx { overflow: hidden; }
   同时在 createPageElement() 中给每页 section 设置了固定 width（来自 pageSize.width）。
   这两点导致：
   a) 图片超出页面边框时被截断（overflow:hidden）
   b) 横版文档的 section 宽度超出容器，无法完整显示

   解决方案：全局覆盖 overflow，由外层 .office-viewer(overflow:auto) 统一滚动 */
.vue-office-docx-main section.docx {
  overflow: visible !important;
}

/* 图片不受 section 边界限制 */
.vue-office-docx-main section.docx img {
  max-width: none !important;
}
</style>
