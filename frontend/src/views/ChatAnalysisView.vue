<template>
  <div class="chat-analysis-view">
    <div class="chat-panel premium-card">
      <div class="panel-header">
        <el-icon class="header-icon"><Service /></el-icon>
        <span class="header-title">销售数据分析助手</span>
        <el-tag size="small" effect="light" class="status-tag">在线</el-tag>
        <el-dropdown trigger="click" @command="handleExport" class="export-dropdown">
          <el-button size="small" text>
            <el-icon><Download /></el-icon>导出
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="pdf">导出为 PDF</el-dropdown-item>
              <el-dropdown-item command="image">导出为长图</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <el-button size="small" text class="cmd-panel-btn" @click="showCmdPanel = !showCmdPanel">
          <el-icon><Menu /></el-icon>指令
        </el-button>
      </div>

      <div class="chat-history" ref="chatHistoryRef">
        <div
          v-for="(msg, index) in messageList"
          :key="index"
          :class="['message-row', msg.role === 'user' ? 'is-user' : 'is-ai']"
        >
          <div v-if="msg.role === 'ai'" class="avatar ai-avatar cyber-avatar"><el-icon><Cpu /></el-icon></div>

          <div
            class="bubble panel-card"
            :class="{ 'agent-bubble': msg.type === 'agent', 'chart-bubble': msg.type === 'chart' }"
          >
            <template v-if="msg.thinking">
              <div class="thinking-dots"><span></span><span></span><span></span></div>
            </template>
            <template v-else-if="msg.type === 'chart'">
              <div class="chart-card">
                <div class="chart-card-header">
                  <el-icon><TrendCharts /></el-icon>
                  <span>{{ msg.chartTitle || '数据图表' }}</span>
                </div>
                <div class="chart-render">
                  <EChart :option="msg.echartOption" />
                </div>
                <div class="chart-card-footer" v-if="msg.content">
                  {{ msg.content }}
                </div>
              </div>
            </template>
            <template v-else-if="msg.type === 'agent'">
              <div class="agent-card">
                <div class="agent-card-header">
                  <div>
                    <div class="agent-title">经营分析助理</div>
                    <div class="agent-subtitle">{{ getAgentSummary(msg) }}</div>
                  </div>
                  <el-tag size="small" type="success" effect="light">已完成</el-tag>
                </div>

                <div class="agent-report-flow">
                  <div
                    v-for="(block, blockIndex) in getAgentReportBlocks(msg)"
                    :key="`agent-block-${blockIndex}`"
                    :class="['agent-report-block', `block-${block.type}`]"
                  >
                    <template v-if="block.type === 'text'">
                      <div class="report-text-title" v-if="block.title">{{ block.title }}</div>
                      <div class="report-text-content">{{ block.content }}</div>
                    </template>
                    <template v-else-if="block.type === 'chart'">
                      <div class="agent-chart-title">
                        <el-icon><TrendCharts /></el-icon>
                        <span>{{ block.title || '分析图表' }}</span>
                      </div>
                      <div class="agent-chart">
                        <EChart :option="block.option" />
                      </div>
                    </template>
                    <template v-else-if="block.type === 'final'">
                      <div class="summary-title">
                        <el-icon><ChatLineSquare /></el-icon>
                        <span>综合建议</span>
                      </div>
                      <div class="summary-content">{{ block.content }}</div>
                    </template>
                  </div>
                </div>

                <div class="agent-detail-toggle">
                  <div class="agent-detail-hint">
                    <el-icon><Cpu /></el-icon>
                    <span>{{ getAgentSummary(msg) }}</span>
                  </div>
                  <el-button size="small" text @click="msg.showAgentDetails = !msg.showAgentDetails">
                    <el-icon><component :is="msg.showAgentDetails ? 'ArrowUp' : 'ArrowDown'" /></el-icon>
                    {{ msg.showAgentDetails ? '收起执行过程' : '查看执行过程' }}
                  </el-button>
                </div>

                <div v-if="msg.showAgentDetails" class="agent-timeline">
                  <div
                    v-for="(event, eventIndex) in getDetailEvents(msg)"
                    :key="`${event.type}-${eventIndex}`"
                    class="agent-event"
                    :class="`event-${event.type}`"
                  >
                    <div class="event-marker">
                      <el-icon><component :is="getEventIcon(event.type)" /></el-icon>
                    </div>
                    <div class="event-body">
                      <div class="event-topline">
                        <span class="event-title">{{ event.title }}</span>
                        <el-tag size="small" :type="getStatusType(event.status)" effect="plain">
                          {{ getStatusText(event.status) }}
                        </el-tag>
                      </div>
                      <div class="event-content">{{ formatEventContent(event) }}</div>

                      <div v-if="event.type === 'plan' && event.steps?.length" class="plan-steps">
                        <div v-for="(step, stepIndex) in event.steps" :key="stepIndex" class="plan-step">
                          <span class="step-index">{{ stepIndex + 1 }}</span>
                          <span>{{ step.title }}</span>
                        </div>
                      </div>

                      <div v-if="event.args" class="event-meta">
                        参数：{{ formatArgs(event.args) }}
                      </div>

                      <div v-if="event.type === 'chart' && event.chart_data" class="agent-chart">
                        <EChart :option="event.chart_data" />
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </template>
            <template v-else>
              {{ msg.content }}
            </template>
          </div>

          <div v-if="msg.role === 'user'" class="avatar user-avatar"><el-icon><User /></el-icon></div>
        </div>
      </div>

      <ChatInput
        v-model="inputQuery"
        :quick-options="quickOptions"
        :disabled="isAiThinking"
        placeholder="输入销售分析问题，或点击快捷指令..."
        @send="sendMessage"
        @use-option="useQuickOption"
        @remove-option="removeOption"
        @show-add="showAddDialog = true"
      />
    </div>

    <el-drawer v-model="showCmdPanel" title="快捷指令面板" direction="rtl" size="300px" :show-close="true" class="cmd-drawer">
      <div class="cmd-categories">
        <div v-for="cat in quickCommands" :key="cat.category" class="cmd-category">
          <div class="cmd-category-title">{{ cat.category }}</div>
          <div class="cmd-items">
            <div
              v-for="item in cat.items"
              :key="item.label"
              class="cmd-item"
              @click="useCmdItem(item.command)"
            >
              <el-icon><component :is="item.icon" /></el-icon>
              <span>{{ item.label }}</span>
            </div>
          </div>
        </div>
      </div>
    </el-drawer>

    <el-dialog v-model="showAddDialog" title="添加自定义分析指令" width="400px" class="custom-dialog">
      <div class="dialog-form">
        <el-input v-model="newOption.label" placeholder="按钮名称 (如：月度销量排行)" maxlength="10" show-word-limit />
        <el-input v-model="newOption.command" type="textarea" :rows="3" placeholder="具体指令 (如：查看样本最新窗口内销量前10的商品)" style="margin-top: 16px;" />
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="showAddDialog = false">取消</el-button>
          <el-button type="primary" @click="saveCustomOption" :disabled="!newOption.label || !newOption.command">
            保存
          </el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'
import ChatInput from '../components/ChatInput.vue'
import EChart from '../components/EChart.vue'
import { usePromptChips } from '../composables/usePromptChips'
import { useReportExport } from '../composables/useReportExport'

const inputQuery = ref('')
const chatHistoryRef = ref(null)
const isAiThinking = ref(false)
const { exporting, exportToPDF, exportToImage } = useReportExport()

const handleExport = async (command) => {
  const el = chatHistoryRef.value
  if (!el || messageList.value.length <= 1) return ElMessage.warning('暂无对话内容可导出')
  const filename = `对话记录_${new Date().toLocaleDateString('zh-CN')}`
  const success = command === 'pdf'
    ? await exportToPDF(el, filename)
    : await exportToImage(el, filename)
  if (success) ElMessage.success(command === 'pdf' ? 'PDF 导出成功' : '长图导出成功')
}

const defaultOptions = [
  { label: '样本总览', command: '请按数据集最新日期汇总当前销售表现', icon: 'Money' },
  { label: '销量Top5', command: '帮我查看样本最新窗口内销量前5的商品', icon: 'TrendCharts' },
  { label: '品类占比', command: '各品类的销售额占比是多少？', icon: 'PieChart' },
  { label: '销量趋势', command: '请分析数据集最新窗口内的整体销量趋势', icon: 'DataLine' },
  { label: '经营建议', command: '请根据当前销售数据给我经营优化建议', icon: 'Opportunity' },
  { label: '历史复盘', command: '上次红色盒装口琴是怎么分析的？', icon: 'Clock' }
]

const { quickOptions, showAddDialog, newOption, saveCustomOption, removeOption } =
  usePromptChips('salesAnalysisChips_v2', defaultOptions)

const messageList = ref([
  {
    role: 'ai',
    content: '您好！我是销售数据分析助手。当前演示数据可能来自历史真实样本，我会以“数据集最新日期”为基准分析样本窗口，而不是默认按今天计算。除了当前数据分析，我也支持跨会话历史复盘，比如上次怎么分析、最近几次建议是否一致、有没有类似案例。您可以直接输入问题，或点击下方快捷指令开始。'
  }
])

const useQuickOption = (command) => {
  if (isAiThinking.value) return
  inputQuery.value = command
  sendMessage()
}

const showCmdPanel = ref(false)
const quickCommands = [
  { category: '基础查询', items: [
    { icon: 'Money', label: '销售总览', command: '请按数据集最新日期汇总当前销售表现' },
    { icon: 'Goods', label: '单品查询', command: '帮我查询红色盒装口琴的销售数据' },
    { icon: 'Warning', label: '最高/最低', command: '销售额最高和最低的商品分别是？' },
  ]},
  { category: '排行与占比', items: [
    { icon: 'TrendCharts', label: '销量Top5', command: '帮我查看样本最新窗口内销量前5的商品' },
    { icon: 'PieChart', label: '品类占比', command: '各品类的销售额占比是多少？' },
    { icon: 'Histogram', label: 'ABC贡献', command: '请做一个商品贡献ABC分类和帕累托分析' },
    { icon: 'WarningFilled', label: '低动销预警', command: '样本最新窗口内有哪些商品销量很低？' },
  ]},
  { category: '趋势与异常', items: [
    { icon: 'DataLine', label: '销量趋势', command: '请分析数据集最新窗口内的整体销量趋势' },
    { icon: 'Aim', label: '销售预测', command: '请基于文件时间跨度模拟后续销售额' },
    { icon: 'Histogram', label: '窗口对比', command: '请对比文件内相邻样本窗口的销售额变化' },
    { icon: 'Bell', label: '异常检测', command: '有没有销售数据异常的商品？' },
  ]},
  { category: '经营建议', items: [
    { icon: 'Opportunity', label: '优化建议', command: '请根据当前销售数据给我经营优化建议' },
    { icon: 'Promotion', label: '促销策略', command: '哪些商品适合做促销或组合销售？' },
    { icon: 'GoodsFilled', label: '备货建议', command: '请给出热销商品的库存和备货建议' },
  ]},
  { category: '历史复盘', items: [
    { icon: 'Clock', label: '上次怎么分析', command: '上次红色盒装口琴是怎么分析的？' },
    { icon: 'Refresh', label: '建议是否一致', command: '最近几次对这个品类的建议是否一致？' },
    { icon: 'Document', label: '类似下滑案例', command: '有没有类似的销量下滑案例？' },
  ]}
]

const useCmdItem = (command) => {
  if (isAiThinking.value) return
  inputQuery.value = command
  showCmdPanel.value = false
  sendMessage()
}

const currentSessionId = ref(null)

const getEventIcon = (type) => {
  const icons = {
    plan: 'List',
    tool_call: 'Operation',
    tool_retry: 'Refresh',
    tool_result: 'CircleCheck',
    chart: 'TrendCharts',
    final_answer: 'ChatLineSquare',
    warning: 'WarningFilled'
  }
  return icons[type] || 'Cpu'
}

const getStatusType = (status) => {
  const types = {
    done: 'success',
    called: 'info',
    running: 'warning',
    retrying: 'warning',
    blocked: 'danger',
    ready: 'info'
  }
  return types[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    done: '完成',
    called: '调用',
    running: '执行中',
    retrying: '重试',
    blocked: '阻断',
    ready: '计划'
  }
  return texts[status] || '记录'
}

const formatArgs = (args) => {
  if (!args || Object.keys(args).length === 0) return '默认参数'
  return Object.entries(args).map(([key, value]) => `${key}=${value ?? '全部'}`).join('，')
}

const getAgentReportBlocks = (msg) => {
  const blocks = []
  for (const event of msg.agentEvents || []) {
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

const getDetailEvents = (msg) =>
  (msg.agentEvents || []).filter(event => event.type !== 'chart' && event.type !== 'final_answer')

const getAgentSummary = (msg) => {
  const events = msg.agentEvents || []
  const toolCount = events.filter(event => event.type === 'tool_call').length
  const chartCount = events.filter(event => event.type === 'chart').length
  return `已调用 ${toolCount} 个分析工具，生成 ${chartCount} 张图表；详细执行过程可按需展开`
}

const formatEventContent = (event) => {
  if (event.type === 'tool_retry') {
    return '参数不符合工具要求，系统已自动改用安全默认参数重新执行。'
  }
  return event.content
}

const getWebSocketUrl = () => {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${protocol}//${window.location.host}/api/chat/stream`
}

const ensureAgentMessage = (msg) => {
  msg.thinking = false
  msg.type = 'agent'
  msg.agentEvents = msg.agentEvents || []
  msg.agentPlan = msg.agentPlan || []
  msg.showAgentDetails = false
}

const applyReplyToMessage = (msg, reply) => {
  msg.thinking = false
  msg.content = reply.content

  if (reply.msg_type === 'chart' && reply.chart_data) {
    msg.type = 'chart'
    msg.chartTitle = reply.chart_title
    msg.echartOption = reply.chart_data
  } else if (reply.msg_type === 'agent' && reply.chart_data) {
    msg.type = 'agent'
    msg.agentEvents = reply.chart_data.events || []
    msg.agentPlan = reply.chart_data.plan || []
    msg.showAgentDetails = false
  }
}

const sendMessageByHttp = async (query, targetMsg) => {
  const { data } = await axios.post('/api/chat/send', {
    query,
    session_id: currentSessionId.value
  })
  currentSessionId.value = data.session_id
  applyReplyToMessage(targetMsg, data.reply)
}

const streamChatMessage = (query, targetMsg) => new Promise((resolve, reject) => {
  let opened = false
  let receivedAny = false
  let completed = false
  const ws = new WebSocket(getWebSocketUrl())
  const openTimer = window.setTimeout(() => {
    if (!opened) {
      ws.close()
      reject(new Error('WebSocket 连接超时'))
    }
  }, 5000)

  ws.onopen = () => {
    opened = true
    window.clearTimeout(openTimer)
    ws.send(JSON.stringify({ query, session_id: currentSessionId.value }))
  }

  ws.onmessage = async (event) => {
    const data = JSON.parse(event.data)

    if (data.type === 'session') {
      currentSessionId.value = data.session_id
      return
    }

    if (data.type === 'event') {
      receivedAny = true
      ensureAgentMessage(targetMsg)
      targetMsg.agentEvents.push(data.event)
      if (data.event.type === 'plan' && data.event.steps) {
        targetMsg.agentPlan = data.event.steps
      }
      if (data.event.type === 'final_answer') {
        targetMsg.content = data.event.content
      }
      await scrollToBottom()
      return
    }

    if (data.type === 'complete') {
      completed = true
      currentSessionId.value = data.session_id
      applyReplyToMessage(targetMsg, data.reply)
      await scrollToBottom()
      ws.close()
      resolve(true)
      return
    }

    if (data.type === 'error') {
      targetMsg.thinking = false
      targetMsg.content = data.message || '流式分析失败，请稍后重试。'
      ws.close()
      resolve(false)
    }
  }

  ws.onerror = () => {
    window.clearTimeout(openTimer)
    if (!receivedAny) {
      reject(new Error('WebSocket 连接失败'))
    }
  }

  ws.onclose = () => {
    window.clearTimeout(openTimer)
    if (!completed && !receivedAny) {
      reject(new Error('WebSocket 已关闭'))
    } else if (!completed) {
      resolve(true)
    }
  }
})

const sendMessage = async () => {
  if (!inputQuery.value.trim() || isAiThinking.value) return

  const query = inputQuery.value
  messageList.value.push({ role: 'user', content: query })
  inputQuery.value = ''
  scrollToBottom()

  isAiThinking.value = true
  messageList.value.push({ role: 'ai', content: '', thinking: true })
  scrollToBottom()

  try {
    const lastMsg = messageList.value[messageList.value.length - 1]
    try {
      await streamChatMessage(query, lastMsg)
    } catch {
      await sendMessageByHttp(query, lastMsg)
    }
  } catch (e) {
    const lastMsg = messageList.value[messageList.value.length - 1]
    lastMsg.thinking = false
    lastMsg.content = '抱歉，服务连接失败，请确认后端是否已启动（端口 8000）。'
  }

  isAiThinking.value = false
  scrollToBottom()
}

const scrollToBottom = async () => {
  await nextTick()
  if (chatHistoryRef.value) {
    chatHistoryRef.value.scrollTop = chatHistoryRef.value.scrollHeight
  }
}
</script>

<style scoped>
.chat-analysis-view { display: flex; height: 100%; box-sizing: border-box; overflow: hidden; }

.premium-card { background: var(--bg-card) !important; backdrop-filter: blur(10px); border: none !important; border-radius: 20px !important; box-shadow: var(--shadow-card) !important; height: 100%; min-height: 0; display: flex; flex-direction: column; transition: background 0.3s; }

.chat-panel { flex: 1; }

.panel-header { height: 60px; flex-shrink: 0; border-bottom: 1px solid var(--border-light); display: flex; align-items: center; padding: 0 24px; }
.header-icon { font-size: 20px; color: var(--text-primary); margin-right: 10px; }
.header-title { font-size: 16px; font-weight: 800; color: var(--text-primary); letter-spacing: 0.5px; }
.status-tag { margin-left: auto; border-radius: 12px; font-size: 11px; }
.export-dropdown { margin-left: 8px; }

.chat-history { flex: 1; padding: 24px; overflow-y: auto; min-height: 0; }
.chat-history::-webkit-scrollbar { width: 0; }
.message-row { display: flex; margin-bottom: 28px; align-items: flex-start; }
.is-user { justify-content: flex-end; }
.is-ai { justify-content: flex-start; }

.avatar { width: 38px; height: 38px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 18px; flex-shrink: 0; }
.ai-avatar { background-color: var(--bg-card); border: 1px solid var(--border-light); color: var(--text-primary); margin-right: 14px; box-shadow: 0 2px 8px rgba(0,0,0,0.03); }
.user-avatar { background-color: var(--bg-hover); color: var(--text-muted); margin-left: 14px; }
.cyber-avatar :deep(.el-icon) { color: var(--text-primary); }

.bubble { max-width: 80%; min-width: 0; overflow: hidden; padding: 14px 18px; border-radius: 8px; font-size: 14px; line-height: 1.7; transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1); white-space: pre-wrap; }
.is-ai .bubble { background-color: var(--bubble-ai-bg); border: 1px solid var(--bubble-ai-border); color: var(--text-secondary); border-top-left-radius: 0; box-shadow: 0 2px 10px rgba(0,0,0,0.02); }
.is-ai .bubble:hover { transform: translateX(2px); box-shadow: var(--shadow-hover); }
.is-user .bubble { background: var(--bubble-user-bg); color: #ffffff; border-top-right-radius: 0; box-shadow: 0 4px 12px rgba(15, 23, 42, 0.15); }
.agent-bubble { width: min(920px, 92%); max-width: 92%; }
.chart-bubble { width: min(720px, 92%); max-width: 92%; }

.thinking-dots { display: flex; gap: 4px; padding: 6px 0; }
.thinking-dots span { width: 6px; height: 6px; background-color: var(--text-placeholder); border-radius: 50%; display: block; animation: dotsPulse 1.4s infinite ease-in-out; }
.thinking-dots span:nth-child(2) { animation-delay: -1.2s; }
.thinking-dots span:nth-child(3) { animation-delay: -1.0s; }
@keyframes dotsPulse { 0%, 80%, 100% { transform: scale(0); opacity: 0.3; } 40% { transform: scale(1); opacity: 1; } }

.chart-card { width: 100%; min-width: 0; background: var(--chart-card-bg); border: 1px solid var(--chart-card-border); border-radius: 12px; overflow: hidden; }
.chart-card-header { display: flex; align-items: center; gap: 8px; padding: 12px 16px; font-size: 14px; font-weight: 700; color: var(--text-primary); border-bottom: 1px solid var(--border-light); }
.chart-render { height: 260px; padding: 8px; }
.chart-card-footer { padding: 12px 16px; font-size: 13px; color: var(--text-tertiary); line-height: 1.6; border-top: 1px solid var(--border-light); white-space: pre-wrap; }

.agent-card { width: 100%; min-width: 0; white-space: normal; }
.agent-card-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; padding-bottom: 14px; border-bottom: 1px solid var(--border-light); margin-bottom: 14px; }
.agent-title { font-size: 15px; font-weight: 800; color: var(--text-primary); line-height: 1.3; }
.agent-subtitle { margin-top: 2px; font-size: 12px; color: var(--text-muted); }
.agent-report-flow { display: flex; flex-direction: column; gap: 14px; margin-bottom: 12px; }
.agent-report-block { min-width: 0; }
.block-text { padding: 0 2px; }
.report-text-title { font-size: 13px; font-weight: 800; color: var(--text-primary); margin-bottom: 4px; }
.report-text-content { font-size: 14px; color: var(--text-secondary); line-height: 1.85; white-space: pre-wrap; }
.block-chart { border: 1px solid var(--border-light); border-radius: 12px; background: var(--chart-card-bg); overflow: hidden; }
.block-final { border: 1px solid rgba(16, 185, 129, 0.18); border-radius: 12px; padding: 14px 16px; background: linear-gradient(135deg, rgba(16, 185, 129, 0.08), rgba(64, 158, 255, 0.05)); }
.agent-summary-card { border: 1px solid var(--border-light); border-radius: 12px; padding: 14px 16px; background: var(--chart-card-bg); margin-bottom: 12px; }
.summary-title { display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 800; color: var(--text-primary); margin-bottom: 8px; }
.summary-title .el-icon { color: #10b981; }
.summary-content { font-size: 14px; color: var(--text-secondary); line-height: 1.8; white-space: pre-wrap; }
.agent-chart-title { display: flex; align-items: center; gap: 8px; padding: 10px 12px; font-size: 13px; font-weight: 800; color: var(--text-primary); border-bottom: 1px solid var(--border-light); }
.agent-chart-title .el-icon { color: #409eff; }
.agent-detail-toggle { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding-top: 2px; margin-bottom: 8px; border-top: 1px dashed var(--border-light); }
.agent-detail-hint { display: flex; align-items: center; gap: 6px; color: var(--text-muted); font-size: 12px; line-height: 1.5; padding-top: 8px; }
.agent-detail-toggle :deep(.el-button) { color: var(--text-muted); font-size: 12px; }
.agent-timeline { display: flex; flex-direction: column; gap: 12px; }
.agent-event { display: grid; grid-template-columns: 30px 1fr; gap: 10px; }
.event-marker { width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; background: var(--bg-tag); color: #409eff; border: 1px solid var(--border-light); margin-top: 2px; }
.event-body { border: 1px solid var(--border-light); border-radius: 8px; padding: 10px 12px; background: var(--chart-card-bg); }
.event-topline { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 6px; }
.event-title { font-size: 13px; font-weight: 700; color: var(--text-primary); }
.event-content { font-size: 13px; color: var(--text-secondary); line-height: 1.6; white-space: pre-wrap; overflow-wrap: anywhere; }
.plan-steps { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 8px; margin-top: 10px; }
.plan-step { display: flex; align-items: center; gap: 8px; padding: 8px 10px; border-radius: 8px; background: var(--bg-hover); color: var(--text-secondary); font-size: 12px; }
.step-index { width: 20px; height: 20px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; background: #409eff; color: #fff; font-size: 11px; font-weight: 700; flex-shrink: 0; }
.event-meta { margin-top: 8px; padding: 6px 8px; border-radius: 6px; background: var(--bg-hover); color: var(--text-muted); font-size: 12px; }
.agent-chart { height: 260px; margin-top: 10px; border-radius: 8px; background: var(--bg-card); border: 1px solid var(--border-light); overflow: hidden; }
.event-final_answer .event-marker { color: #10b981; background: rgba(16, 185, 129, 0.1); }
.event-warning .event-marker, .event-tool_retry .event-marker { color: #f59e0b; background: rgba(245, 158, 11, 0.1); }

@media (max-width: 768px) {
  .bubble,
  .agent-bubble,
  .chart-bubble { width: auto; max-width: calc(100vw - 78px); }
  .agent-card { min-width: 0; width: 100%; }
  .plan-steps { grid-template-columns: 1fr; }
  .agent-chart { height: 220px; }
}

.custom-dialog :deep(.el-dialog__header) { margin-bottom: 0; padding-bottom: 20px; border-bottom: 1px solid var(--border-light); }
.custom-dialog :deep(.el-dialog__title) { font-weight: bold; color: var(--text-primary); }

.cmd-panel-btn { margin-left: 4px; }

.cmd-categories { display: flex; flex-direction: column; gap: 20px; }
.cmd-category-title { font-size: 13px; font-weight: 700; color: var(--text-muted); margin-bottom: 10px; padding-left: 4px; }
.cmd-items { display: flex; flex-direction: column; gap: 6px; }
.cmd-item { display: flex; align-items: center; gap: 10px; padding: 10px 14px; border-radius: 10px; cursor: pointer; font-size: 14px; color: var(--text-secondary); transition: all 0.2s; border: 1px solid var(--border-light); }
.cmd-item:hover { background: var(--chip-hover-bg); border-color: #409eff; color: #409eff; transform: translateX(2px); }
.cmd-item .el-icon { font-size: 16px; color: #409eff; }
</style>
