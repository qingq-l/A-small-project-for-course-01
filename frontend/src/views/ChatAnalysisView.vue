<template>
  <div class="chat-analysis-view">
    <div class="chat-panel premium-card">
      <div class="panel-header">
        <el-icon class="header-icon"><Service /></el-icon>
        <span class="header-title">销售数据分析助手</span>
        <el-tag size="small" effect="light" class="status-tag">在线</el-tag>
      </div>

      <div class="chat-history" ref="chatHistoryRef">
        <div
          v-for="(msg, index) in messageList"
          :key="index"
          :class="['message-row', msg.role === 'user' ? 'is-user' : 'is-ai']"
        >
          <div v-if="msg.role === 'ai'" class="avatar ai-avatar cyber-avatar"><el-icon><Cpu /></el-icon></div>

          <div class="bubble panel-card">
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

    <el-dialog v-model="showAddDialog" title="添加自定义分析指令" width="400px" class="custom-dialog">
      <div class="dialog-form">
        <el-input v-model="newOption.label" placeholder="按钮名称 (如：月度销量排行)" maxlength="10" show-word-limit />
        <el-input v-model="newOption.command" type="textarea" :rows="3" placeholder="具体指令 (如：帮我查看本月销量前10的商品)" style="margin-top: 16px;" />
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
import ChatInput from '../components/ChatInput.vue'
import EChart from '../components/EChart.vue'
import { usePromptChips } from '../composables/usePromptChips'

const inputQuery = ref('')
const chatHistoryRef = ref(null)
const isAiThinking = ref(false)

const defaultOptions = [
  { label: '本月销售额', command: '本月总销售额是多少？', icon: 'Money' },
  { label: '销量Top5', command: '帮我查看本月销量前5的商品', icon: 'TrendCharts' },
  { label: '品类占比', command: '各品类的销售额占比是多少？', icon: 'PieChart' },
  { label: '销量趋势', command: '本月整体销量趋势如何？', icon: 'DataLine' }
]

const { quickOptions, showAddDialog, newOption, saveCustomOption, removeOption } =
  usePromptChips('salesAnalysisChips_v1', defaultOptions)

const messageList = ref([
  {
    role: 'ai',
    content: '您好！我是销售数据分析助手。您可以直接输入问题，或点击下方的快捷指令来分析销售数据。我支持查询销售额、销量排行、趋势分析等功能。'
  }
])

const useQuickOption = (command) => {
  if (isAiThinking.value) return
  inputQuery.value = command
  sendMessage()
}

const currentSessionId = ref(null)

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
    const { data } = await axios.post('/api/chat/send', {
      query,
      session_id: currentSessionId.value
    })
    currentSessionId.value = data.session_id
    const reply = data.reply
    const lastMsg = messageList.value[messageList.value.length - 1]
    lastMsg.thinking = false
    lastMsg.content = reply.content

    if (reply.msg_type === 'chart' && reply.chart_data) {
      lastMsg.type = 'chart'
      lastMsg.chartTitle = reply.chart_title
      lastMsg.echartOption = reply.chart_data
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

.premium-card { background: rgba(255, 255, 255, 0.8) !important; backdrop-filter: blur(10px); border: none !important; border-radius: 20px !important; box-shadow: 0 10px 30px rgba(0, 0, 0, 0.03) !important; height: 100%; min-height: 0; display: flex; flex-direction: column; }

.chat-panel { flex: 1; }

.panel-header { height: 60px; flex-shrink: 0; border-bottom: 1px solid #f1f5f9; display: flex; align-items: center; padding: 0 24px; }
.header-icon { font-size: 20px; color: #1d2129; margin-right: 10px; }
.header-title { font-size: 16px; font-weight: 800; color: #1d2129; letter-spacing: 0.5px; }
.status-tag { margin-left: auto; border-radius: 12px; font-size: 11px; }

.chat-history { flex: 1; padding: 24px; overflow-y: auto; min-height: 0; }
.chat-history::-webkit-scrollbar { width: 0; }
.message-row { display: flex; margin-bottom: 28px; align-items: flex-start; }
.is-user { justify-content: flex-end; }
.is-ai { justify-content: flex-start; }

.avatar { width: 38px; height: 38px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 18px; flex-shrink: 0; }
.ai-avatar { background-color: rgba(255,255,255,0.8); border: 1px solid #f1f5f9; color: #1d2129; margin-right: 14px; box-shadow: 0 2px 8px rgba(0,0,0,0.03); }
.user-avatar { background-color: #f2f3f5; color: #86909c; margin-left: 14px; }
.cyber-avatar :deep(.el-icon) { color: #1d2129; }

.bubble { max-width: 80%; padding: 14px 18px; border-radius: 8px; font-size: 14px; line-height: 1.7; transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1); white-space: pre-wrap; }
.is-ai .bubble { background-color: #ffffff; border: 1px solid #f0f2f5; color: #2c3e50; border-top-left-radius: 0; box-shadow: 0 2px 10px rgba(0,0,0,0.02); }
.is-ai .bubble:hover { transform: translateX(2px); box-shadow: 0 4px 16px rgba(0,0,0,0.04); }
.is-user .bubble { background: linear-gradient(135deg, #334155 0%, #0f172a 100%); color: #ffffff; border-top-right-radius: 0; box-shadow: 0 4px 12px rgba(15, 23, 42, 0.15); }

.thinking-dots { display: flex; gap: 4px; padding: 6px 0; }
.thinking-dots span { width: 6px; height: 6px; background-color: #c0c4cc; border-radius: 50%; display: block; animation: dotsPulse 1.4s infinite ease-in-out; }
.thinking-dots span:nth-child(2) { animation-delay: -1.2s; }
.thinking-dots span:nth-child(3) { animation-delay: -1.0s; }
@keyframes dotsPulse { 0%, 80%, 100% { transform: scale(0); opacity: 0.3; } 40% { transform: scale(1); opacity: 1; } }

.chart-card { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; overflow: hidden; min-width: 400px; }
.chart-card-header { display: flex; align-items: center; gap: 8px; padding: 12px 16px; font-size: 14px; font-weight: 700; color: #1d2129; border-bottom: 1px solid #f1f5f9; }
.chart-render { height: 260px; padding: 8px; }
.chart-card-footer { padding: 12px 16px; font-size: 13px; color: #475569; line-height: 1.6; border-top: 1px solid #f1f5f9; white-space: pre-wrap; }

.custom-dialog :deep(.el-dialog__header) { margin-bottom: 0; padding-bottom: 20px; border-bottom: 1px solid #f1f5f9; }
.custom-dialog :deep(.el-dialog__title) { font-weight: bold; color: #1d2129; }
</style>
