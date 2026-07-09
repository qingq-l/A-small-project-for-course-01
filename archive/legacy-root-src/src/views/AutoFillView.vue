<!--
提交版核心代码说明
文件路径: frontend/src/views/AutoFillView.vue
说明: 该文件为项目提交时保留的核心实现，用于供评审阅读。
-->

<template>
  <div class="view-tab3">
    <div class="split-layout">
      <!-- 左侧：模板配置区 -->
      <div class="left-config-panel premium-card">
        <div class="selection-summary" :class="globalState.selectedFiles.length > 0 ? 'is-active' : 'is-empty'">
          <span class="summary-dot"></span>
          <span>
            {{
              globalState.selectedFiles.length > 0
                ? `已锁定 ${globalState.selectedFiles.length} 份底层文档，可直接启动填表`
                : '请先在左侧边栏勾选底层文档，再执行填表'
            }}
          </span>
        </div>

        <div class="step-section">
          <div class="step-title">
            <span class="step-num">1</span>
            <span class="step-text">上传模板</span>
          </div>

          <div class="template-list-wrap" v-if="templateList.length > 0">
            <div class="list-header">
              <span class="list-title">已上传模板</span>
              <el-tag size="small" type="primary" effect="plain">{{ templateList.length }} 个</el-tag>
            </div>

            <div
              v-for="tpl in templateList"
              :key="tpl.template_name"
              class="template-list-card"
              :class="{ active: activeTemplate === tpl.template_name }"
            >
              <div class="template-row-top">
                <div class="template-left">
                  <el-checkbox
                    :model-value="globalState.selectedTemplates.includes(tpl.template_name)"
                    @change="val => toggleTemplateSelection(tpl.template_name, val)"
                  />
                  <div class="template-meta">
                    <div class="template-name">{{ tpl.template_name }}</div>
                  </div>
                </div>

                <div class="template-actions">
                  <el-button size="small" text @click="toggleTemplateEditor(tpl.template_name)">
                    {{ editingTemplate === tpl.template_name ? '收起要求' : '编辑要求' }}
                  </el-button>
                  <el-button size="small" text @click="previewFile(tpl.template_name)">预览</el-button>
                  <el-button size="small" text type="danger" @click="removeTemplate(tpl.template_name)">删除</el-button>
                </div>
              </div>

              <div class="template-row-bottom" v-if="globalState.templateRunSummaryMap[tpl.template_name]">
                最近结果：
                {{ globalState.templateRunSummaryMap[tpl.template_name].resultFilename || '暂无' }}
              </div>

              <div class="template-inline-editor" v-if="editingTemplate === tpl.template_name">
                <div class="summary-title-row">
                  <span class="summary-title">{{ tpl.template_name }}</span>
                  <el-tag size="small" type="primary" effect="plain">当前编辑</el-tag>
                </div>

                <div class="prompt-chips">
                  <span class="chip" @click="setTemplateRequirement(tpl.template_name, '请全面提取匹配的字段并填入表格。')">
                    <el-icon><MagicStick /></el-icon> 全量提取
                  </span>
                  <span class="chip" @click="setTemplateRequirement(tpl.template_name, '只提取 2021 年之后的数据项目。')">
                    <el-icon><Filter /></el-icon> 过滤年份
                  </span>
                  <span class="chip" @click="setTemplateRequirement(tpl.template_name, '遇到缺失数据统一填写为“无”。')">
                    <el-icon><EditPen /></el-icon> 缺失兜底
                  </span>
                </div>

                <div class="chat-input-area cyber-input-box">
                  <el-input
                    :model-value="getTemplateRequirement(tpl.template_name)"
                    @update:model-value="val => setTemplateRequirement(tpl.template_name, val)"
                    type="textarea"
                    :rows="4"
                    placeholder="告诉系统这个模板怎么填（例如：只填南京相关数据；遇到缺失填无；金额大于5000才保留）"
                    resize="none"
                    class="custom-input"
                  />
                </div>

                <div
                  class="summary-message"
                  v-if="globalState.templateRunSummaryMap[tpl.template_name]"
                  style="margin-top: 8px;"
                >
                  {{ globalState.templateRunSummaryMap[tpl.template_name].message }}
                </div>
              </div>
            </div>
          </div>

          <div class="upload-wrapper upload-wrapper-after-list">
            <el-upload
              class="cyber-upload"
              drag
              action="#"
              :http-request="uploadTemplate"
              :show-file-list="false"
              accept=".xlsx,.xls,.docx"
            >
              <el-icon class="el-icon--upload tech-icon"><DocumentAdd /></el-icon>
              <div class="el-upload__text">
                将空表模板拖拽至此，或 <em class="highlight-text">点击上传</em>
              </div>
            </el-upload>
          </div>
        </div>

        <div class="action-board">
          <el-button
            class="launch-btn"
            :class="{ 'is-running': isRunning, 'is-finished': isFinished }"
            :disabled="isRunning || (!isFinished && (globalState.selectedTemplates.length === 0 || globalState.selectedFiles.length === 0))"
            @click="isFinished ? resetPipeline() : startFillTask()"
          >
            <el-icon v-if="isFinished" class="btn-icon"><RefreshRight /></el-icon>
            <el-icon v-else-if="isRunning" class="spin-icon btn-icon"><Loading /></el-icon>
            <el-icon v-else class="btn-icon"><Lightning /></el-icon>

            <span class="btn-text">
              {{
                isFinished
                  ? '填报完毕！开启新任务'
                  : (
                      globalState.selectedFiles.length === 0
                        ? '请先在侧边栏勾选底层数据源'
                        : (
                            globalState.selectedTemplates.length === 0
                              ? '请至少选择一个模板'
                              : (isRunning ? `执行中... 耗时: ${formattedTime}` : '启动智能填表')
                          )
                    )
              }}
            </span>
          </el-button>
        </div>

        <div class="terminal-container" ref="terminalRef">
          <div class="terminal-header">
            <div class="mac-dots"><span></span><span></span><span></span></div>
            <div class="terminal-title">Execution Logs</div>
          </div>

          <div class="terminal-body">
            <div v-if="terminalLogs.length === 0" class="terminal-empty">等待系统输入流...</div>
            <div v-for="(log, idx) in terminalLogs" :key="idx" class="log-line">
              <span class="log-time">[{{ log.time }}]</span>
              <span class="log-level" :class="log.level">[{{ log.level }}]</span>
              <span class="log-msg" v-html="log.msg"></span>
            </div>
            <div v-if="isRunning" class="cursor-blink">_</div>
          </div>

          <el-progress
            v-if="isRunning || isFinished"
            :percentage="progress"
            :status="isFinished ? 'success' : ''"
            :show-text="false"
            :stroke-width="3"
            class="terminal-progress"
          />
        </div>
      </div>

      <!-- 右侧：结果区 + 预览区 -->
      <div class="right-preview-panel premium-card">
        <div class="result-zone">
          <div class="list-header compact-header">
          
            <span class="list-title">填报结果</span>
            <el-tag size="small" type="success" effect="plain">{{ resultFiles.length }} 个</el-tag>
          </div>

          <div v-if="resultFiles.length === 0" class="result-empty-tip">
            暂无填报结果，执行填表后会在这里展示。
          </div>

          <div v-else class="result-card-list">
            <div v-for="item in resultFiles" :key="item.filename" class="result-card">
              <div class="result-card-main">
                <div class="result-name">{{ item.filename }}</div>
                <div class="result-sub">
                  原模板：{{ item.sourceTemplate || '未知模板' }}
                </div>
              </div>

              <div class="result-actions">
                <el-button size="small" text @click="previewFile(item.filename)">预览</el-button>
                <el-button size="small" text type="success" @click="downloadResultFile(item.filename)">下载</el-button>
                <el-button size="small" text type="danger" @click="deleteResultFile(item.filename)">删除</el-button>
              </div>
            </div>
          </div>
        </div>

        <div class="fill-result-summary" v-if="globalState.lastFillResult">
          <div class="summary-title-row">
            <span class="summary-title">最近一次填报结果</span>
            <el-tag size="small" type="success" effect="plain">已完成</el-tag>
          </div>

          <div class="summary-meta">
            <span>模板：{{ globalState.lastFillResult.templateName }}</span>
            <span>结果文件：{{ globalState.lastFillResult.resultFilename }}</span>
          </div>

          <div class="summary-message">
            {{ globalState.lastFillResult.message }}
          </div>
        </div>

        <div class="preview-body" v-loading="isRunning" element-loading-text="系统正在执行填表，请稍候...">
          <div v-if="!currentPreviewFile" class="empty-state">
            <el-icon class="empty-icon"><Grid /></el-icon>
            <p>请选择模板或结果文件进行预览</p>
          </div>

          <div v-else-if="previewState.status === 'loading'" class="preview-status-card">
            <el-icon class="is-loading"><Loading /></el-icon>
            <p>正在加载 {{ currentPreviewFile }} 的预览内容...</p>
          </div>

          <div v-else-if="previewState.status === 'error'" class="preview-status-card is-error">
            <el-icon><WarningFilled /></el-icon>
            <p>{{ previewState.error }}</p>
          </div>

          <vue-office-docx v-else-if="previewState.kind === 'docx'" :src="previewState.src" class="office-viewer" />
          <vue-office-excel v-else-if="previewState.kind === 'excel'" :src="previewState.src" class="office-viewer" />
          <iframe v-else-if="previewState.kind === 'pdf'" :src="previewState.src" class="preview-iframe"></iframe>
          <div v-else-if="previewState.kind === 'text'" class="text-preview markdown-body" v-html="previewState.html"></div>

          <div v-else class="empty-state unsupported-state">
            <div class="file-type-icon"><el-icon><Document /></el-icon></div>
            <h3 class="file-name-display">{{ currentPreviewFile }}</h3>
            <div class="unsupported-tip-box">
              <p><strong>⚠️ 当前格式不支持内嵌预览</strong></p>
              <p>你仍然可以下载到本地查看。</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, reactive, watch, onBeforeUnmount } from 'vue'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'
import { globalState } from '../store.js'
import { getSessionId } from '../utils/session.js'
import { createPreviewState, loadPreviewAsset, releasePreviewState } from '../utils/filePreview.js'

import VueOfficeDocx from '@vue-office/docx'
import '@vue-office/docx/lib/index.css'
import VueOfficeExcel from '@vue-office/excel'
import '@vue-office/excel/lib/index.css'

import {
  DocumentAdd,
  Document,
  Grid,
  Delete,
  EditPen,
  Lightning,
  Loading,
  Download,
  RefreshRight,
  Filter,
  MagicStick
} from '@element-plus/icons-vue'

const BACKEND_URL = import.meta.env.VITE_API_BASE_URL || ''
const CURRENT_SESSION_ID = getSessionId()

const activeTemplate = ref(localStorage.getItem(`m3_tpl_${CURRENT_SESSION_ID}`) || '')
const editingTemplate = ref('')
const templateList = ref([])
const resultFiles = ref([])

const isRunning = ref(false)
const isFinished = ref(false)
const progress = ref(0)
const timeElapsed = ref(0)
let timerInterval = null

const terminalLogs = ref([])
const terminalRef = ref(null)

const currentPreviewFile = ref('')
const previewState = reactive(createPreviewState())
let previewRequestId = 0

const setActiveTemplate = (name) => {
  activeTemplate.value = name || ''
  if (name) {
    localStorage.setItem(`m3_tpl_${CURRENT_SESSION_ID}`, name)
  } else {
    localStorage.removeItem(`m3_tpl_${CURRENT_SESSION_ID}`)
  }
}

const toggleTemplateEditor = (templateName) => {
  if (editingTemplate.value === templateName) {
    editingTemplate.value = ''
    return
  }
  editingTemplate.value = templateName
  setActiveTemplate(templateName)
}

const getTemplateRequirement = (templateName) => {
  if (!templateName) return ''
  return globalState.templateRequirementMap[templateName] || ''
}

const setTemplateRequirement = (templateName, value) => {
  if (!templateName) return
  globalState.templateRequirementMap[templateName] = value
}

const formattedTime = computed(() => {
  const m = Math.floor(timeElapsed.value / 60).toString().padStart(2, '0')
  const s = (timeElapsed.value % 60).toString().padStart(2, '0')
  return `${m}:${s}`
})

const loadCurrentPreview = async (filename) => {
  const requestId = ++previewRequestId
  releasePreviewState(previewState)
  previewState.filename = filename
  previewState.status = filename ? 'loading' : 'idle'
  previewState.kind = 'none'
  previewState.error = ''

  if (!filename) return

  try {
    const asset = await loadPreviewAsset({
      backendUrl: BACKEND_URL,
      sessionId: CURRENT_SESSION_ID,
      filename
    })

    if (requestId !== previewRequestId) {
      asset.revoke?.()
      return
    }

    previewState.status = 'ready'
    previewState.kind = asset.kind
    previewState.src = asset.src || ''
    previewState.html = asset.html || ''
    previewState.revoke = asset.revoke || null
  } catch (error) {
    if (requestId !== previewRequestId) return
    previewState.status = 'error'
    previewState.kind = 'unsupported'
    previewState.error = error.response?.data?.detail || error.message || '预览加载失败'
  }
}

const addLog = (msg, level = 'INFO') => {
  const now = new Date()
  const timeStr = `${now.getHours().toString().padStart(2, '0')}:${now.getMinutes().toString().padStart(2, '0')}:${now.getSeconds().toString().padStart(2, '0')}`
  terminalLogs.value.push({ time: timeStr, level, msg })

  nextTick(() => {
    const body = terminalRef.value?.querySelector('.terminal-body')
    if (body) body.scrollTop = body.scrollHeight
  })
}

const previewFile = (filename) => {
  currentPreviewFile.value = filename
}

const fetchTemplateList = async () => {
  try {
    const res = await axios.get(`${BACKEND_URL}/api/v1/module3/list_templates?session_id=${CURRENT_SESSION_ID}`)
    if (res.data.status === 'success') {
      templateList.value = res.data.templates || []

      const validNames = templateList.value.map(t => t.template_name)
      globalState.selectedTemplates = globalState.selectedTemplates.filter(name => validNames.includes(name))

      if (activeTemplate.value && !validNames.includes(activeTemplate.value)) {
        setActiveTemplate('')
      }

      if (!activeTemplate.value && validNames.length > 0) {
        setActiveTemplate(validNames[0])
      }
    }
  } catch (error) {
    console.error('拉取模板列表失败', error)
  }
}

const fetchResultFiles = async () => {
  try {
    const res = await axios.get(`${BACKEND_URL}/api/v1/module/list_files?session_id=${CURRENT_SESSION_ID}&include_outputs=true`)
    if (res.data.status === 'success') {
      const files = res.data.files || []
      resultFiles.value = files
        .filter(f => f.isOutput && f.filename.startsWith('已填报_'))
        .map(f => ({
          ...f,
          sourceTemplate: f.filename.replace(/^已填报_/, '')
        }))
    }
  } catch (error) {
    console.error('刷新结果列表失败', error)
  }
}

const uploadTemplate = async (options) => {
  if (templateList.value.length >= 3) {
    ElMessage.warning('最多上传3个文件哦~~')
    return
  }

  const file = options.file
  const formData = new FormData()
  formData.append('template_file', file)
  formData.append('session_id', CURRENT_SESSION_ID)

  addLog(`尝试挂载模板文件: ${file.name}`, 'SYS')

  try {
    const res = await axios.post(`${BACKEND_URL}/api/v1/module3/upload_template`, formData)
    if (res.data.status === 'success') {
      if (!globalState.templateRequirementMap[file.name]) {
        globalState.templateRequirementMap[file.name] = ''
      }
      if (!globalState.selectedTemplates.includes(file.name)) {
        globalState.selectedTemplates.push(file.name)
      }

      setActiveTemplate(file.name)
      editingTemplate.value = file.name
      currentPreviewFile.value = file.name
      isFinished.value = false

      await fetchTemplateList()

      ElMessage.success('模板挂载成功')
      addLog(`模板 [${file.name}] 挂载成功`, 'SUCCESS')
    }
  } catch (error) {
    ElMessage.error(`上传失败: ${error.response?.data?.detail || error.message}`)
    addLog(`模板挂载失败: ${error.response?.data?.detail || error.message}`, 'ERROR')
  }
}

const toggleTemplateSelection = (templateName, checked) => {
  if (checked) {
    if (globalState.selectedTemplates.includes(templateName)) return
    if (globalState.selectedTemplates.length >= 3) {
      ElMessage.warning('最多建议同时选择 3 个模板')
      return
    }
    globalState.selectedTemplates.push(templateName)
  } else {
    globalState.selectedTemplates = globalState.selectedTemplates.filter(t => t !== templateName)
  }
}

const removeTemplate = async (templateName) => {
  try {
    await ElMessageBox.confirm(
      `确认删除模板「${templateName}」吗？\n注意：这不会自动删除已经生成的结果文件。`,
      '删除模板',
      { type: 'warning' }
    )
  } catch {
    return
  }

  addLog(`请求删除模板：${templateName}`, 'WARN')

  try {
    await axios.delete(
      `${BACKEND_URL}/api/v1/module3/delete_template?session_id=${CURRENT_SESSION_ID}&template_filename=${encodeURIComponent(templateName)}`
    )

    delete globalState.templateRequirementMap[templateName]
    delete globalState.templateRunSummaryMap[templateName]
    globalState.selectedTemplates = globalState.selectedTemplates.filter(t => t !== templateName)

    if (activeTemplate.value === templateName) {
      const remain = templateList.value.filter(t => t.template_name !== templateName)
      setActiveTemplate(remain.length > 0 ? remain[0].template_name : '')
    }

    if (editingTemplate.value === templateName) {
      editingTemplate.value = ''
    }

    if (currentPreviewFile.value === templateName) {
      currentPreviewFile.value = resultFiles.value.length > 0 ? resultFiles.value[0].filename : ''
    }

    await fetchTemplateList()
    ElMessage.success('模板已删除')
    addLog(`模板 [${templateName}] 已删除`, 'SUCCESS')
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '删除模板失败')
    addLog(`模板删除失败：${error.response?.data?.detail || error.message}`, 'ERROR')
  }
}

const downloadResultFile = (filename) => {
  const url = `${BACKEND_URL}/api/v1/module/download?session_id=${CURRENT_SESSION_ID}&filename=${encodeURIComponent(filename)}`
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
}

const deleteResultFile = async (filename) => {
  try {
    await ElMessageBox.confirm(
      `确认删除结果文件「${filename}」吗？`,
      '删除结果',
      { type: 'warning' }
    )
  } catch {
    return
  }

  try {
    await axios.delete(
      `${BACKEND_URL}/api/v1/module3/delete_result?session_id=${CURRENT_SESSION_ID}&result_filename=${encodeURIComponent(filename)}`
    )

    if (currentPreviewFile.value === filename) {
      currentPreviewFile.value = ''
    }

    await fetchResultFiles()
    ElMessage.success('结果文件已删除')
    addLog(`结果文件 [${filename}] 已删除`, 'SUCCESS')
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '删除结果失败')
    addLog(`结果删除失败：${error.response?.data?.detail || error.message}`, 'ERROR')
  }
}

const runSingleTemplate = async (templateName) => {
  const formData = new FormData()
  formData.append('session_id', CURRENT_SESSION_ID)
  formData.append('template_filename', templateName)
  formData.append('extra_requirement', getTemplateRequirement(templateName))
  formData.append('selected_files', JSON.stringify(globalState.selectedFiles))

  const res = await axios.post(`${BACKEND_URL}/api/v1/module3/execute_fill`, formData)

  globalState.lastFillResult = {
    templateName,
    requirement: getTemplateRequirement(templateName),
    resultFilename: res.data.result_filename,
    message: res.data.message,
    finishedAt: Date.now()
  }

  globalState.templateRunSummaryMap[templateName] = {
    status: 'done',
    resultFilename: res.data.result_filename,
    message: res.data.message,
    requirement: getTemplateRequirement(templateName),
    finishedAt: Date.now()
  }

  return res.data
}

const runBatchTemplates = async () => {
  const templateJobs = globalState.selectedTemplates.map(name => ({
    template_filename: name,
    extra_requirement: getTemplateRequirement(name)
  }))

  const formData = new FormData()
  formData.append('session_id', CURRENT_SESSION_ID)
  formData.append('template_jobs', JSON.stringify(templateJobs))
  formData.append('selected_files', JSON.stringify(globalState.selectedFiles))

  const res = await axios.post(`${BACKEND_URL}/api/v1/module3/execute_fill_batch`, formData)

  const results = res.data.results || []
  results.forEach(item => {
    globalState.templateRunSummaryMap[item.template_filename] = {
      status: item.status,
      resultFilename: item.result_filename || '',
      message: item.message || '',
      requirement: getTemplateRequirement(item.template_filename),
      finishedAt: Date.now()
    }
  })

  const firstSuccess = results.find(r => r.status === 'success')
  if (firstSuccess) {
    globalState.lastFillResult = {
      templateName: firstSuccess.template_filename,
      requirement: getTemplateRequirement(firstSuccess.template_filename),
      resultFilename: firstSuccess.result_filename,
      message: `批量执行完成：成功 ${res.data.success_count} 个，失败 ${res.data.failed_count} 个`,
      finishedAt: Date.now()
    }
  }

  return res.data
}

const startFillTask = async () => {
  if (globalState.selectedFiles.length === 0 || globalState.selectedTemplates.length === 0) return

  isRunning.value = true
  isFinished.value = false
  progress.value = 0
  timeElapsed.value = 0
  terminalLogs.value = []

  addLog('初始化智能填表引擎...', 'SYS')
  addLog(`锁定源文件数量：<strong style="color:#d97706">${globalState.selectedFiles.length}</strong>`, 'INFO')
  addLog(`锁定模板数量：<strong style="color:#2563eb">${globalState.selectedTemplates.length}</strong>`, 'INFO')

  timerInterval = setInterval(() => timeElapsed.value++, 1000)

  const progressInterval = setInterval(() => {
    if (progress.value < 85) progress.value += Math.floor(Math.random() * 5) + 2
    if (progress.value === 10) addLog('启动结构化探测...', 'INFO')
    else if (progress.value === 30) addLog('唤醒模型并分析映射要求...', 'SYS')
    else if (progress.value === 60) addLog('执行字段对齐与模板写回...', 'INFO')
  }, 800)

  try {
    if (globalState.selectedTemplates.length === 1) {
      const templateName = globalState.selectedTemplates[0]
      const data = await runSingleTemplate(templateName)

      clearInterval(progressInterval)
      progress.value = 100
      isFinished.value = true

      addLog(`✅ 模板 [${templateName}] 填报完成：<strong style="color:#059669">${data.result_filename}</strong>`, 'SUCCESS')
      currentPreviewFile.value = data.result_filename
      setActiveTemplate(templateName)

      await fetchResultFiles()
      ElMessage.success('填报完成')
    } else {
      const batchData = await runBatchTemplates()

      clearInterval(progressInterval)
      progress.value = 100
      isFinished.value = true

      const results = batchData.results || []
      results.forEach(item => {
        if (item.status === 'success') {
          addLog(`✅ 模板 [${item.template_filename}] 填报完成：<strong style="color:#059669">${item.result_filename}</strong>`, 'SUCCESS')
        } else {
          addLog(`⚠️ 模板 [${item.template_filename}] 填报失败：${item.message}`, 'WARN')
        }
      })

      const firstSuccess = results.find(r => r.status === 'success')
      if (firstSuccess) {
        currentPreviewFile.value = firstSuccess.result_filename
        setActiveTemplate(firstSuccess.template_filename)
      }

      await fetchResultFiles()
      ElMessage.success(`批量填报完成：成功 ${batchData.success_count} 个，失败 ${batchData.failed_count} 个`)
    }
  } catch (error) {
    clearInterval(progressInterval)
    addLog(`执行失败：${error.response?.data?.detail || error.message}`, 'ERROR')
    ElMessage.error(error.response?.data?.detail || '执行失败')
  } finally {
    clearInterval(timerInterval)
    isRunning.value = false
  }
}

const resetPipeline = () => {
  isFinished.value = false
  progress.value = 0
  timeElapsed.value = 0
  terminalLogs.value = []
  addLog('已重置任务状态，可继续执行下一轮填表', 'SYS')
}

onMounted(async () => {
  await fetchTemplateList()
  await fetchResultFiles()

  if (!currentPreviewFile.value) {
    if (activeTemplate.value) {
      currentPreviewFile.value = activeTemplate.value
    } else if (resultFiles.value.length > 0) {
      currentPreviewFile.value = resultFiles.value[0].filename
    }
  }
})

watch(
  () => currentPreviewFile.value,
  (filename) => {
    loadCurrentPreview(filename)
  },
  { immediate: true }
)

onBeforeUnmount(() => {
  releasePreviewState(previewState)
})
</script>

<style scoped>
.view-tab3 {
  display: flex;
  flex-direction: column;
  height: 100%;
  gap: 0;
  box-sizing: border-box;
  overflow: hidden;
  padding: 0;
}

.split-layout {
  display: flex;
  gap: 16px;
  flex: 1;
  min-height: 0;
}

.premium-card {
  background: #ffffff;
  border-radius: 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04), 0 4px 12px rgba(0, 0, 0, 0.02);
  border: 1px solid #e8ecf1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.left-config-panel {
  flex: 1;
  min-width: 410px;
  max-width: 500px;
  padding: 20px;
  display: flex;
  flex-direction: column;
}

.right-preview-panel {
  flex: 2;
  display: flex;
  flex-direction: column;
  background: #fdfdfe;
}

.selection-summary {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
  padding: 10px 14px;
  border-radius: 14px;
  font-size: 12px;
  font-weight: 600;
  line-height: 1.5;
}

.selection-summary.is-active {
  background: #f0faf4;
  color: #2d7a4f;
  border: 1px solid #c6e7d3;
}

.selection-summary.is-empty {
  background: #fdf5f5;
  color: #a14242;
  border: 1px solid #edc9c9;
}

.summary-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.selection-summary.is-active .summary-dot {
  background: #10b981;
}

.selection-summary.is-empty .summary-dot {
  background: #ef4444;
}

.step-section {
  width: 100%;
  margin-bottom: 16px;
  flex-shrink: 0;
}

.step-title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.step-num {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: #1e293b;
  color: #fff;
  font-size: 12px;
  font-weight: 900;
  display: flex;
  align-items: center;
  justify-content: center;
}

.step-text {
  font-size: 14px;
  font-weight: bold;
  color: #1e293b;
}

.cyber-upload :deep(.el-upload-dragger) {
  background-color: #f8fafc;
  border: 2px dashed #cbd5e1;
  border-radius: 12px;
  padding: 6px 10px;
  min-height: 50px;
  transition: all 0.3s;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.cyber-upload :deep(.el-upload-dragger:hover) {
  background-color: #f0f7ff;
  border-color: #409eff;
}

.cyber-upload :deep(.el-upload__text) {
  margin: 0;
  line-height: 1.4;
  font-size: 14px;
}

.tech-icon {
  font-size: 0.2px !important;
  color: #94a3b8 !important;
  margin-bottom: 4px;
}

.highlight-text {
  color: #409eff;
  font-style: normal;
  font-weight: bold;
}

.upload-wrapper-after-list {
  margin-top:6px;
}

.template-list-wrap,
.result-zone {
  margin-top: 8px;
}

.list-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.compact-header {
  margin-bottom: 6px;
}

.list-title {
  font-size: 15px;
  font-weight: 700;
  color: #1e293b;
}

.template-list-card,
.result-card,
.template-job-card,
.fill-result-summary {
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  background: #fff;
  padding: 12px;
}

.template-list-card {
  margin-bottom: 8px;
}

.template-list-card.active {
  border-color: #60a5fa;
  box-shadow: 0 0 0 2px rgba(96, 165, 250, 0.12);
}

.template-row-top,
.result-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.template-left {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.template-meta {
  min-width: 0;
}

.template-name,
.result-name {
  font-size: 14px;
  font-weight: 700;
  color: #1e293b;
  word-break: break-all;
}

.result-sub,
.template-row-bottom {
  font-size: 12px;
  color: #64748b;
  margin-top: 4px;
}

.template-actions,
.result-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

.template-inline-editor {
  margin-top: 10px;
  padding: 12px 12px 10px;
  border-top: 1px dashed #dbeafe;
  background: #f8fbff;
  border-radius: 10px;
}

.summary-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.summary-title {
  font-size: 14px;
  font-weight: 700;
  color: #1e293b;
}

.summary-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  font-size: 13px;
  color: #64748b;
  margin-bottom: 8px;
}

.summary-message {
  font-size: 13px;
  color: #334155;
  line-height: 1.6;
}

.prompt-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 6px 0 8px;
}

.chip {
  font-size: 11px;
  color: #475569;
  background: #ffffff;
  padding: 4px 10px;
  border-radius: 12px;
  cursor: pointer;
  border: 1px solid #e2e8f0;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.chip:hover {
  background: #f0f7ff;
  color: #409eff;
  border-color: #b3d8ff;
}

.cyber-input-box {
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 12px;
  padding: 10px;
  box-shadow: inset 0 2px 4px rgba(0,0,0,0.01);
}

.custom-input :deep(.el-textarea__inner) {
  border: none;
  padding: 0;
  color: #1e293b;
  font-size: 13px;
  line-height: 1.5;
  background: transparent;
  box-shadow: none !important;
}

.action-board {
  margin-bottom: 12px;
  flex-shrink: 0;
}

.launch-btn {
  width: 100%;
  height: 46px;
  border-radius: 12px;
  border: none;
  font-size: 14px;
  font-weight: 600;
  color: white;
  background: #475569;
  transition: all 0.2s;
  cursor: pointer;
}

.launch-btn:hover:not(:disabled) {
  background: #546478;
}

.launch-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.launch-btn.is-running {
  background: #6b7f96;
  cursor: not-allowed;
}

.launch-btn.is-finished {
  background: #0f766e;
  color: white;
}

.spin-icon {
  animation: spin 2s linear infinite;
}

.terminal-container {
  flex: 1;
  background: #fafafa;
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  box-shadow: inset 0 2px 8px rgba(0,0,0,0.02);
  border: 1px solid #e2e8f0;
  min-height: 150px;
}

.terminal-header {
  background: #f1f5f9;
  padding: 8px 12px;
  display: flex;
  align-items: center;
  gap: 10px;
  border-bottom: 1px solid #e2e8f0;
}

.mac-dots {
  display: flex;
  gap: 5px;
}

.mac-dots span {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.mac-dots span:nth-child(1) { background: #ef4444; }
.mac-dots span:nth-child(2) { background: #f59e0b; }
.mac-dots span:nth-child(3) { background: #10b981; }

.terminal-title {
  color: #64748b;
  font-family: monospace;
  font-size: 11px;
  font-weight: bold;
}

.terminal-body {
  flex: 1;
  padding: 12px;
  overflow-y: auto;
  font-family: 'Courier New', Courier, monospace;
  font-size: 12px;
  color: #334155;
}

.log-line {
  margin-bottom: 4px;
  line-height: 1.4;
}

.log-time {
  color: #94a3b8;
  margin-right: 6px;
}

.log-level {
  margin-right: 6px;
  font-weight: bold;
}

.log-level.INFO { color: #0284c7; }
.log-level.SYS { color: #7e22ce; }
.log-level.SUCCESS { color: #059669; }
.log-level.ERROR { color: #dc2626; }
.log-level.WARN { color: #d97706; }

.cursor-blink {
  display: inline-block;
  width: 6px;
  height: 12px;
  background: #409eff;
  animation: blink 1s infinite step-end;
}

.result-zone {
  padding: 10px 16px 0;
  border-bottom: 1px solid #f1f5f9;
}

.result-empty-tip {
  font-size: 12px;
  color: #94a3b8;
  padding-bottom: 8px;
}

.result-card-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-bottom: 8px;
}

.preview-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  position: relative;
  background: #f1f5f9;
  overflow: hidden;
  min-height: 0;
}

.office-viewer {
  width: 100%;
  height: 100%;
  overflow-y: auto;
  background: #ffffff;
}

.preview-iframe {
  width: 100%;
  height: 100%;
  border: none;
  background: #ffffff;
}

.preview-status-card {
  margin: auto;
  width: min(420px, calc(100% - 40px));
  padding: 24px;
  border-radius: 18px;
  border: 1px solid #dbe5ef;
  background: rgba(255, 255, 255, 0.94);
  color: #475569;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  text-align: center;
  box-shadow: 0 16px 30px rgba(148, 163, 184, 0.12);
}

.preview-status-card :deep(svg) {
  font-size: 22px;
  color: #2563eb;
}

.preview-status-card.is-error :deep(svg) {
  color: #dc2626;
}

.preview-status-card p {
  margin: 0;
  line-height: 1.6;
}

.text-preview {
  height: 100%;
  overflow: auto;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.96), rgba(248, 250, 252, 0.98));
  padding: 24px 28px;
}

.text-preview :deep(.preview-plain-text) {
  margin: 0;
  white-space: pre-wrap;
  font-family: 'Consolas', 'SFMono-Regular', monospace;
  font-size: 12px;
  line-height: 1.75;
  color: #334155;
}

.empty-state {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  color: #94a3b8;
  font-size: 14px;
  line-height: 1.6;
}

.empty-icon {
  font-size: 54px;
  color: #cbd5e1;
  margin-bottom: 16px;
}

.unsupported-state {
  background: #ffffff;
  margin: 40px;
  border-radius: 20px;
  border: 1px solid #e2e8f0;
  box-shadow: 0 10px 30px rgba(0,0,0,0.03);
  padding: 40px;
}

.file-type-icon {
  font-size: 64px;
  color: #10b981;
  margin-bottom: 16px;
}

.file-name-display {
  font-size: 20px;
  color: #1e293b;
  margin-bottom: 16px;
  font-weight: 900;
}

.unsupported-tip-box {
  background: #f8fafc;
  padding: 16px 20px;
  border-radius: 12px;
  border-left: 4px solid #f59e0b;
  text-align: left;
  margin-bottom: 24px;
  color: #475569;
  font-size: 13px;
}

@keyframes spin {
  100% { transform: rotate(360deg); }
}

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0; }
}
</style>
