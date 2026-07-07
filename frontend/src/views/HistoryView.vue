<template>
  <div class="history-view">
    <div class="history-panel premium-card">
      <div class="card-header">
        <el-icon><ChatDotRound /></el-icon>
        <span>对话历史</span>
        <el-input
          v-model="searchQuery"
          placeholder="搜索对话内容..."
          size="small"
          clearable
          class="search-input"
          :prefix-icon="Search"
        />
      </div>

      <div class="history-list">
        <div
          v-for="(session, index) in filteredSessions"
          :key="session.id"
          class="history-item"
          :class="{ active: selectedSession?.id === session.id }"
          @click="selectSession(session)"
        >
          <div class="session-header">
            <span class="session-title">{{ session.title }}</span>
            <div class="session-actions">
              <el-icon
                class="star-icon"
                :class="{ starred: session.starred }"
                @click.stop="toggleStar(index)"
              >
                <StarFilled v-if="session.starred" />
                <Star v-else />
              </el-icon>
              <el-icon class="delete-icon" @click.stop="deleteSession(index)">
                <Delete />
              </el-icon>
            </div>
          </div>
          <div class="session-preview">{{ session.preview }}</div>
          <div class="session-meta">
            <span class="session-time">{{ session.time }}</span>
            <span class="session-count">{{ session.message_count }} 条消息</span>
          </div>
        </div>

        <div class="empty-state" v-if="filteredSessions.length === 0">
          <el-icon :size="48" color="#e2e8f0"><ChatDotRound /></el-icon>
          <p>暂无对话记录</p>
        </div>
      </div>
    </div>

    <div class="detail-panel premium-card" v-if="selectedSession">
      <div class="card-header">
        <el-icon><ChatLineSquare /></el-icon>
        <span>{{ selectedSession.title }}</span>
        <el-tag size="small" style="margin-left: auto;">{{ messages.length }} 条消息</el-tag>
      </div>
      <div class="message-list">
        <div v-if="messagesLoading" class="loading-state">
          <el-icon class="is-loading" :size="24"><Loading /></el-icon>
          <span>加载中...</span>
        </div>
        <template v-else>
          <div
            v-for="msg in messages"
            :key="msg.id"
            :class="['msg-row', msg.role === 'user' ? 'msg-user' : 'msg-ai']"
          >
            <div class="msg-bubble">
              <template v-if="msg.msg_type === 'chart' && msg.chart_data">
                <div class="chart-card">
                  <div class="chart-title">
                    <el-icon><TrendCharts /></el-icon>
                    <span>{{ msg.chart_title || '数据图表' }}</span>
                  </div>
                  <div class="chart-render">
                    <EChart :option="msg.chart_data" />
                  </div>
                </div>
              </template>
              <template v-else-if="msg.msg_type === 'agent' && msg.chart_data?.events">
                <div class="agent-history-card">
                  <div class="agent-history-title">
                    <el-icon><Cpu /></el-icon>
                    <span>经营分析助理</span>
                  </div>

                  <div class="history-report-flow">
                    <div
                      v-for="(block, blockIndex) in getHistoryReportBlocks(msg)"
                      :key="`history-block-${blockIndex}`"
                      :class="['history-report-block', `history-block-${block.type}`]"
                    >
                      <template v-if="block.type === 'text'">
                        <div class="history-event-title" v-if="block.title">{{ block.title }}</div>
                        <div class="history-event-content">{{ block.content }}</div>
                      </template>
                      <template v-else-if="block.type === 'chart'">
                        <div class="history-event-title">{{ block.title || '分析图表' }}</div>
                        <div class="chart-render">
                          <EChart :option="block.option" />
                        </div>
                      </template>
                      <template v-else-if="block.type === 'final'">
                        <div class="history-event-title">综合建议</div>
                        <div class="history-event-content">{{ block.content }}</div>
                      </template>
                    </div>
                  </div>

                  <details class="agent-history-details">
                    <summary>查看执行过程</summary>
                    <div class="agent-history-events">
                      <div
                        v-for="(event, eventIndex) in getHistoryDetailEvents(msg)"
                        :key="`${event.type}-${eventIndex}`"
                        class="agent-history-event"
                      >
                        <div class="history-event-title">{{ event.title }}</div>
                        <div class="history-event-content">{{ formatHistoryEventContent(event) }}</div>
                      </div>
                    </div>
                  </details>
                </div>
              </template>
              <template v-else>
                {{ msg.content }}
              </template>
            </div>
            <div class="msg-time">{{ formatTime(msg.created_at) }}</div>
          </div>
        </template>
      </div>
    </div>

    <div class="report-panel premium-card">
      <div class="card-header">
        <el-icon><Document /></el-icon>
        <span>{{ selectedTemplate ? selectedTemplate.name : '报告生成' }}</span>
        <el-button v-if="selectedTemplate" size="small" text @click="backToTemplates" style="margin-left: auto;">
          <el-icon><Back /></el-icon>返回模板
        </el-button>
      </div>
      <div class="report-body">
        <template v-if="!selectedTemplate">
          <div class="report-templates">
            <div
              class="template-card"
              v-for="tpl in reportTemplates"
              :key="tpl.name"
              @click="selectTemplate(tpl)"
            >
              <el-icon :size="32" :color="tpl.color"><component :is="tpl.icon" /></el-icon>
              <div class="template-info">
                <div class="template-name">{{ tpl.name }}</div>
                <div class="template-desc">{{ tpl.desc }}</div>
              </div>
            </div>
          </div>

          <div class="report-hint">
            <el-icon><InfoFilled /></el-icon>
            <span>{{ selectedSession ? '选择“自定义报告”可将当前对话中的经营分析助理图文结果生成报告' : '选择一个报告模板，系统将自动汇总数据并生成报告' }}</span>
          </div>
        </template>

        <template v-else>
          <div class="report-preview-wrapper">
            <ReportPreview
              ref="reportPreviewRef"
              :template-type="templateTypeMap[selectedTemplate.name]"
              :session-messages="selectedSessionMessages"
            />
          </div>
        </template>

        <div class="report-actions">
          <el-button type="primary" plain :disabled="!selectedTemplate" :loading="exporting" @click="handleExportPDF">
            <el-icon><Download /></el-icon>导出 PDF
          </el-button>
          <el-button plain :disabled="!selectedTemplate" :loading="exporting" @click="handleExportImage">
            <el-icon><Picture /></el-icon>导出长图
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import EChart from '../components/EChart.vue'
import ReportPreview from '../components/ReportPreview.vue'
import { useReportExport } from '../composables/useReportExport'

const searchQuery = ref('')
const selectedSession = ref(null)
const sessions = ref([])
const messages = ref([])
const messagesLoading = ref(false)

const reportTemplates = ref([
  { name: '月度销售总结', desc: '汇总当月销售数据、趋势和排行', icon: 'Calendar', color: '#409eff' },
  { name: '商品分析报告', desc: '单品深度分析，含趋势和占比', icon: 'Goods', color: '#10b981' },
  { name: '自定义报告', desc: '基于当前选中的对话图文结果生成报告', icon: 'Setting', color: '#722ed1' }
])

const templateTypeMap = {
  '月度销售总结': 'monthly',
  '商品分析报告': 'product',
  '自定义报告': 'custom'
}

const selectedTemplate = ref(null)
const reportPreviewRef = ref(null)
const selectedSessionMessages = ref([])
const { exporting, exportToPDF, exportToImage } = useReportExport()

const filteredSessions = computed(() => {
  if (!searchQuery.value) return sessions.value
  const q = searchQuery.value.toLowerCase()
  return sessions.value.filter(s =>
    s.title.toLowerCase().includes(q) || s.preview.toLowerCase().includes(q)
  )
})

const formatTime = (isoStr) => {
  if (!isoStr) return ''
  const d = new Date(isoStr)
  return d.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

const getHistoryReportBlocks = (msg) => {
  const blocks = []
  for (const event of msg.chart_data?.events || []) {
    if (event.type === 'tool_result') {
      blocks.push({
        type: 'text',
        title: event.title?.replace('观察结果：', ''),
        content: event.content
      })
    } else if (event.type === 'chart' && event.chart_data) {
      blocks.push({
        type: 'chart',
        title: event.chart_title || event.title,
        option: event.chart_data
      })
    } else if (event.type === 'final_answer') {
      blocks.push({
        type: 'final',
        content: event.content || msg.content
      })
    }
  }

  if (!blocks.some(block => block.type === 'final') && msg.content) {
    blocks.push({ type: 'final', content: msg.content })
  }
  return blocks
}

const getHistoryDetailEvents = (msg) =>
  (msg.chart_data?.events || []).filter(event => event.type !== 'chart' && event.type !== 'final_answer')

const formatHistoryEventContent = (event) => {
  if (event.type === 'tool_retry') {
    return '参数不符合工具要求，系统已自动改用安全默认参数重新执行。'
  }
  return event.content
}

const selectSession = async (session) => {
  selectedSession.value = session
  messagesLoading.value = true
  messages.value = []
  try {
    const { data } = await axios.get(`/api/chat/sessions/${session.id}`)
    messages.value = data
  } catch (e) {
    console.error('消息加载失败', e)
    messages.value = []
  }
  messagesLoading.value = false
  if (selectedTemplate.value?.name === '自定义报告') {
    selectedSessionMessages.value = messages.value
  }
}

const toggleStar = async (index) => {
  const session = sessions.value[index]
  try {
    const { data } = await axios.patch(`/api/chat/sessions/${session.id}/star`)
    session.starred = data.starred
  } catch (e) {
    console.error('收藏操作失败', e)
  }
}

const deleteSession = async (index) => {
  const session = sessions.value[index]
  try {
    await ElMessageBox.confirm('确定删除该对话记录？', '确认删除', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await axios.delete(`/api/chat/sessions/${session.id}`)
    sessions.value.splice(index, 1)
    if (selectedSession.value?.id === session.id) {
      selectedSession.value = null
      messages.value = []
    }
    ElMessage.success('对话已删除')
  } catch (e) {
    if (e !== 'cancel') console.error('删除失败', e)
  }
}

const selectTemplate = async (tpl) => {
  selectedTemplate.value = tpl
  if (tpl.name === '自定义报告' && selectedSession.value) {
    try {
      const { data } = await axios.get(`/api/chat/sessions/${selectedSession.value.id}`)
      selectedSessionMessages.value = data
    } catch (e) {
      selectedSessionMessages.value = []
    }
  } else if (tpl.name === '自定义报告') {
    selectedSessionMessages.value = []
    ElMessage.warning('请先在左侧选择一条对话记录')
  }
}

const backToTemplates = () => {
  selectedTemplate.value = null
  selectedSessionMessages.value = []
}

const handleExportPDF = async () => {
  const el = reportPreviewRef.value?.reportRef
  if (!el) return ElMessage.warning('报告尚未生成完毕')
  const success = await exportToPDF(el, selectedTemplate.value.name)
  if (success) ElMessage.success('PDF 导出成功')
}

const handleExportImage = async () => {
  const el = reportPreviewRef.value?.reportRef
  if (!el) return ElMessage.warning('报告尚未生成完毕')
  const success = await exportToImage(el, selectedTemplate.value.name)
  if (success) ElMessage.success('长图导出成功')
}

onMounted(async () => {
  try {
    const { data } = await axios.get('/api/chat/sessions')
    sessions.value = data
  } catch (e) {
    console.error('对话历史加载失败', e)
  }
})
</script>

<style scoped>
.history-view { height: 100%; display: flex; gap: 20px; }

.premium-card { background: var(--bg-card); backdrop-filter: blur(10px); border-radius: 16px; box-shadow: var(--shadow-card); display: flex; flex-direction: column; transition: background 0.3s; }

.card-header { display: flex; align-items: center; gap: 8px; padding: 16px 20px; font-size: 15px; font-weight: 700; color: var(--text-primary); border-bottom: 1px solid var(--border-light); flex-shrink: 0; }
.search-input { margin-left: auto; width: 200px; }

.history-panel { width: 340px; flex-shrink: 0; overflow: hidden; }
.history-list { flex: 1; overflow-y: auto; padding: 12px; }
.history-list::-webkit-scrollbar { width: 4px; }
.history-list::-webkit-scrollbar-thumb { background: rgba(0,0,0,0.1); border-radius: 4px; }

.history-item { padding: 16px; border-radius: 12px; cursor: pointer; transition: all 0.2s; margin-bottom: 8px; border: 1px solid transparent; }
.history-item:hover { background: var(--bg-hover); border-color: var(--border-color); }
.history-item.active { background: var(--bg-tag); border-color: #b3d8ff; }

.session-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 6px; }
.session-title { font-size: 14px; font-weight: 700; color: var(--text-primary); }
.session-actions { display: flex; gap: 6px; align-items: center; }
.star-icon { font-size: 16px; color: #c0c4cc; cursor: pointer; transition: all 0.2s; }
.star-icon.starred { color: #f59e0b; }
.star-icon:hover { transform: scale(1.2); }
.delete-icon { font-size: 14px; color: #c0c4cc; cursor: pointer; transition: all 0.2s; }
.delete-icon:hover { color: #f56c6c; }

.session-preview { font-size: 13px; color: var(--text-muted); line-height: 1.5; margin-bottom: 8px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.session-meta { display: flex; gap: 12px; font-size: 12px; color: var(--text-placeholder); }

.detail-panel { flex: 1; overflow: hidden; }
.message-list { flex: 1; overflow-y: auto; padding: 16px; }
.message-list::-webkit-scrollbar { width: 4px; }
.message-list::-webkit-scrollbar-thumb { background: rgba(0,0,0,0.1); border-radius: 4px; }

.loading-state { display: flex; align-items: center; justify-content: center; gap: 8px; padding: 40px 0; color: var(--text-placeholder); }

.msg-row { margin-bottom: 16px; }
.msg-user { display: flex; flex-direction: column; align-items: flex-end; }
.msg-ai { display: flex; flex-direction: column; align-items: flex-start; }

.msg-bubble { max-width: 75%; padding: 12px 16px; border-radius: 12px; font-size: 14px; line-height: 1.7; white-space: pre-wrap; }
.msg-user .msg-bubble { background: var(--bubble-user-bg); color: #fff; border-top-right-radius: 0; }
.msg-ai .msg-bubble { background: var(--bubble-ai-bg); border: 1px solid var(--bubble-ai-border); color: var(--text-secondary); border-top-left-radius: 0; box-shadow: 0 2px 8px rgba(0,0,0,0.02); }

.msg-time { font-size: 11px; color: var(--text-placeholder); margin-top: 4px; padding: 0 4px; }

.chart-card { background: var(--chart-card-bg); border: 1px solid var(--chart-card-border); border-radius: 8px; overflow: hidden; min-width: 350px; }
.chart-title { display: flex; align-items: center; gap: 6px; padding: 10px 12px; font-size: 13px; font-weight: 600; color: var(--text-primary); border-bottom: 1px solid var(--border-light); }
.chart-render { height: 220px; padding: 6px; }

.agent-history-card { min-width: 380px; max-width: 620px; white-space: normal; }
.agent-history-title { display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 700; color: var(--text-primary); padding-bottom: 10px; border-bottom: 1px solid var(--border-light); margin-bottom: 10px; }
.history-report-flow { display: flex; flex-direction: column; gap: 10px; margin-bottom: 10px; }
.history-report-block { min-width: 0; }
.history-block-text { padding: 0 2px; }
.history-block-chart { border: 1px solid var(--border-light); border-radius: 8px; background: var(--chart-card-bg); overflow: hidden; }
.history-block-final { padding: 10px 12px; border-radius: 8px; background: var(--chart-card-bg); border: 1px solid var(--border-light); }
.agent-history-details { border-top: 1px solid var(--border-light); padding-top: 8px; }
.agent-history-details summary { cursor: pointer; font-size: 12px; color: var(--text-muted); user-select: none; }
.agent-history-details summary:hover { color: #409eff; }
.agent-history-events { display: flex; flex-direction: column; gap: 10px; }
.agent-history-event { border: 1px solid var(--border-light); border-radius: 8px; padding: 10px 12px; background: var(--chart-card-bg); }
.history-event-title { font-size: 13px; font-weight: 700; color: var(--text-primary); margin-bottom: 4px; }
.history-event-content { font-size: 12px; color: var(--text-secondary); line-height: 1.6; white-space: pre-wrap; }

.report-panel { flex: 1; overflow: hidden; }
.report-body { flex: 1; padding: 20px; display: flex; flex-direction: column; gap: 20px; overflow: hidden; }

.report-templates { display: flex; flex-direction: column; gap: 12px; }
.template-card { display: flex; align-items: center; gap: 16px; padding: 16px; border: 1px solid var(--border-color); border-radius: 12px; cursor: pointer; transition: all 0.2s; }
.template-card:hover { border-color: #409eff; background: var(--bg-hover); transform: translateX(2px); }
.template-name { font-size: 14px; font-weight: 700; color: var(--text-primary); }
.template-desc { font-size: 12px; color: var(--text-muted); margin-top: 2px; }

.report-hint { display: flex; align-items: center; gap: 8px; padding: 12px 16px; background: var(--bg-tag); border-radius: 10px; font-size: 13px; color: #409eff; }

.report-actions { display: flex; gap: 12px; margin-top: auto; padding-top: 16px; border-top: 1px solid var(--border-light); }

.report-preview-wrapper { flex: 1; overflow-y: auto; min-height: 0; }
.report-preview-wrapper::-webkit-scrollbar { width: 4px; }
.report-preview-wrapper::-webkit-scrollbar-thumb { background: rgba(0,0,0,0.1); border-radius: 4px; }

.empty-state { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 60px 0; color: var(--text-placeholder); }
.empty-state p { margin: 12px 0 0 0; font-size: 14px; }
</style>
