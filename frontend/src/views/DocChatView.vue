<template>
  <div class="view-tab1">
    
    <div class="preview-panel premium-card">
      
      <div class="panel-header">
        <el-icon class="header-icon"><DocumentChecked /></el-icon>
        <span class="header-title"> AI 深度解析原文</span>
        <el-tag size="small" effect="light" class="status-tag">智能渲染中...</el-tag>
      </div>
      
      <div class="document-content">
        <div class="doc-meta-bar">
          <span class="meta-item">哈姆雷特_哲学困境探析.docx</span>
          <el-divider direction="vertical" />
          <span class="meta-item">共 3,500 字</span>
        </div>

        <h1 class="doc-title">《哈姆雷特》中的生存与毁灭困境探讨</h1>
        <el-divider class="title-divider"><el-icon><StarFilled /></el-icon></el-divider>

        <div class="dynamic-html-container" v-html="currentDocHtml"></div>
        
        <div class="doc-bottom-spacer"></div>
      </div>
    </div>

    <div class="chat-panel premium-card">
      
      <div class="panel-header">
        <el-icon class="header-icon chat-icon"><Service /></el-icon>
        <span class="header-title">排版助手 / 知识问答</span>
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
            <template v-else>
              {{ msg.content }}
            </template>
          </div>
          
          <div v-if="msg.role === 'user'" class="avatar user-avatar"><el-icon><User /></el-icon></div>
        </div>
      </div>

      <div class="interaction-footer">
        
        <div class="quick-options">
          <div 
            v-for="(option, index) in quickOptions" 
            :key="index"
            class="option-chip"
            @click="useQuickOption(option.command)"
          >
            <el-icon class="chip-icon"><component :is="option.icon || 'Star'" /></el-icon>
            {{ option.label }}
            <el-icon class="delete-chip-icon" @click.stop="removeOption(index)"><Close /></el-icon>
          </div>
          
          <div class="option-chip add-custom-chip" @click="showAddDialog = true">
            <el-icon class="chip-icon"><Plus /></el-icon>自定义指令
          </div>
        </div>

        <div class="chat-input-wrapper">
          <div class="chat-input-area cyber-input-box">
            <el-input
              v-model="inputQuery"
              type="textarea"
              :rows="2"
              placeholder="下达排版指令或提问（Shift + Enter 换行）..."
              resize="none"
              class="custom-input"
              @keydown.enter.prevent="sendMessage"
            />
            <el-button 
              type="primary" 
              class="send-btn tech-gradient-btn" 
              :disabled="!inputQuery.trim() || isAiThinking" 
              @click="sendMessage"
            >
              <el-icon><Promotion /></el-icon>
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <el-dialog v-model="showAddDialog" title="✨ 添加专属对话/排版指令" width="400px" class="custom-dialog">
      <div class="dialog-form">
        <el-input v-model="newOption.label" placeholder="按钮名称 (如：提取摘要)" maxlength="10" show-word-limit />
        <el-input v-model="newOption.command" type="textarea" :rows="3" placeholder="具体指令 (如：请帮我提取核心摘要，限200字内)" style="margin-top: 16px;" />
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="showAddDialog = false">取消</el-button>
          <el-button type="primary" @click="saveCustomOption" :disabled="!newOption.label || !newOption.command">
            保存并应用
          </el-button>
        </span>
      </template>
    </el-dialog>

  </div>
</template>

<script setup>
import { ref, nextTick, onMounted } from 'vue'
import { ElMessage } from 'element-plus'

// --- 状态变量定义 ---
const inputQuery = ref('')              // 绑定的聊天输入框内容
const chatHistoryRef = ref(null)        // 聊天区域 DOM 引用，用于自动滚到底部
const isAiThinking = ref(false)         // 控制 AI 思考动画和发送按钮禁用的状态锁

// ==========================================
// 左侧文档的动态 HTML 数据源
// ==========================================
// 初始状态：未经过任何 AI 排版的“素颜”文档
const currentDocHtml = ref(`
  <h2 class="doc-subtitle active-subtitle">摘要 (由 AI 自动摘要生成)</h2>
  <p class="doc-paragraph">本文旨在探讨莎士比亚经典悲剧《哈姆雷特》中主人公面临的延宕困境与道德重构。通过对文本中大段内地独白的拆解，我们可以清晰地看到理性的反思是如何阻碍了复仇的行动。</p>
  
  <h2 class="doc-subtitle">一、 延宕的深层动因</h2>
  <p class="doc-paragraph">哈姆雷特的犹豫并非出于懦弱，而是源于对中世纪神权秩序崩塌后的虚无主义恐惧。面对“生存还是毁灭”的终极命题，他的行动被赋予了超越世俗复仇的哲学意义。</p>
  
  <p class="doc-paragraph">“重重顾虑使我们全变成了懦夫，决断的本色被思虑的惨白蒙上了一层阴影。”</p>
  
  <p class="doc-paragraph">这种对“死后未知之境”的敬畏，构成了全剧最具张力的戏剧冲突。他必须在为一个死去的秩序复仇，还是为一个未知的未来重塑秩序之间做出选择...</p>
`)

// --- 模拟数据: 初始聊天记录 ---
// TODO(后端联调): 如果要实现历史会话记忆，这里初始化时需要调用后端接口获取 History Array
const messageList = ref([
  { role: 'ai', content: '您好！我已经完成了左侧文档的基础解析。您可以点击下方的快捷指令，让我为您进行高亮排版或段落重构。' }
])

// ==========================================
// 快捷指令 (Prompt Chips) 逻辑模块
// ==========================================
const showAddDialog = ref(false)
const newOption = ref({ label: '', command: '' })

// 系统默认出厂指令
const defaultOptions = [
  { label: '✂️ 精简冗余文字', command: '帮我删减左侧文档中啰嗦和重复的表述，使排版更紧凑、语言更精炼。', icon: 'Delete' },
  { label: '✍️ 扩写补充段落', command: '请结合上下文逻辑，为当前选中的段落增加更多细节描述和论据支撑。', icon: 'EditPen' },
  { label: '📑 重排为列表', command: '将大段的密集文本进行逻辑拆解，并重新排版为结构清晰的无序列表。', icon: 'Tickets' },
  { label: '✨ 高亮核心金句', command: '找出文档中最具代表性的金句，并应用高亮引用块样式进行视觉强化。', icon: 'MagicStick' }
]

const quickOptions = ref([])

// 初始化: 尝试从 localStorage 恢复用户自定义数据 (信任 v3 本地存储)
onMounted(() => {
  const savedOptions = localStorage.getItem('tab1PromptChips_v3')
  if (savedOptions) {
    quickOptions.value = JSON.parse(savedOptions)
  } else {
    quickOptions.value = [...defaultOptions]
    localStorage.setItem('tab1PromptChips_v3', JSON.stringify(quickOptions.value))
  }
})

const saveCustomOption = () => {
  quickOptions.value.push({ label: newOption.value.label, command: newOption.value.command, icon: 'Star' })
  localStorage.setItem('tab1PromptChips_v3', JSON.stringify(quickOptions.value))
  showAddDialog.value = false
  newOption.value = { label: '', command: '' }
  ElMessage.success('自定义快捷指令添加成功！')
}

const removeOption = (index) => {
  quickOptions.value.splice(index, 1)
  localStorage.setItem('tab1PromptChips_v3', JSON.stringify(quickOptions.value))
  ElMessage.success('指令已永久删除')
}

const useQuickOption = (command) => {
  if (isAiThinking.value) return 
  inputQuery.value = command
  sendMessage() 
}

// ==========================================
// 核心逻辑: 发送消息与模拟后端流式/动态 HTML 返回
// ==========================================
const sendMessage = () => {
  // 1. 防抖与空值拦截
  if (!inputQuery.value.trim() || isAiThinking.value) return
  
  // 2. 将用户输入推入聊天列表，并缓存查询字符串
  const queryToBackend = inputQuery.value
  messageList.value.push({ role: 'user', content: queryToBackend })
  inputQuery.value = '' 
  scrollToBottom()      

  // 3. 锁定状态，渲染 AI "思考中..." 的动画骨架
  isAiThinking.value = true
  messageList.value.push({ role: 'ai', content: '', thinking: true })
  scrollToBottom()

  // -------------------------------------------------------------
  // TODO(后端联调关键点): 
  // axios.post('/api/v1/document/chat', { query: queryToBackend, doc_id: "xxx" })
  //   .then(res => {
  //      const data = res.data.data;
  //      const lastMsg = messageList.value[messageList.value.length - 1]
  //      lastMsg.thinking = false;
  //      lastMsg.content = data.reply; // 填入右侧聊天框
  //      
  //      // 如果后端判定需要重绘左侧文档，则返回 updated_doc_html
  //      if (data.updated_doc_html) {
  //         currentDocHtml.value = data.updated_doc_html; // 瞬间刷新左侧文档！
  //      }
  //      isAiThinking.value = false;
  //      scrollToBottom();
  //   })
  // -------------------------------------------------------------

  // 模拟后端延时处理与动态 HTML 替换效果
  setTimeout(() => {
    const lastMsg = messageList.value[messageList.value.length - 1]
    lastMsg.thinking = false 
    
    // 如果触发了高亮相关的指令，则模拟后端返回全新的 HTML 结构
    if (queryToBackend.includes('高亮') || queryToBackend.includes('金句')) {
      lastMsg.content = '好的，已经为您抓取了核心金句，并应用了具备“赛博光晕”的全新引用高亮样式。' 
      
      // 核心演示：模拟后端返回带有 class="doc-highlight-box cyber-glow" 的全新 HTML！
      currentDocHtml.value = `
        <h2 class="doc-subtitle active-subtitle">摘要 (由 AI 自动摘要生成)</h2>
        <p class="doc-paragraph">本文旨在探讨莎士比亚经典悲剧《哈姆雷特》中主人公面临的延宕困境与道德重构。通过对文本中大段内地独白的拆解，我们可以清晰地看到理性的反思是如何阻碍了复仇的行动。</p>
        
        <h2 class="doc-subtitle">一、 延宕的深层动因</h2>
        <p class="doc-paragraph">哈姆雷特的犹豫并非出于懦弱，而是源于对中世纪神权秩序崩塌后的虚无主义恐惧。面对“生存还是毁灭”的终极命题，他的行动被赋予了超越世俗复仇的哲学意义。</p>
        
        <div class="doc-highlight-box cyber-glow">
          <div class="quote-icon-svg">❝</div>
          <p>“重重顾虑使我们全变成了懦夫，决断的本色被思虑的惨白蒙上了一层阴影。”</p>
        </div>
        
        <p class="doc-paragraph">这种对“死后未知之境”的敬畏，构成了全剧最具张力的戏剧冲突。他必须在为一个死去的秩序复仇，还是为一个未知的未来重塑秩序之间做出选择...</p>
      `
    } else {
      lastMsg.content = `收到排版指令：“${queryToBackend}”。模型正在修改左侧文档的渲染树，请稍候...` 
    }
    
    isAiThinking.value = false
    scrollToBottom()
  }, 1500)
}

// 辅助函数: 让聊天记录区始终保持滚动在最底部
const scrollToBottom = async () => {
  await nextTick() 
  if (chatHistoryRef.value) {
    chatHistoryRef.value.scrollTop = chatHistoryRef.value.scrollHeight
  }
}
</script>

<style scoped>
/* =============================================================
 CSS 样式区 
 说明: 以下样式基本不需要后端关注。包含了 Flex 布局、渐变背景、
 呼吸动画、阴影细节等前端视觉实现逻辑。
============================================================= */

/* 整体分栏布局 */
.view-tab1 { display: flex; height: 100%; gap: 28px; box-sizing: border-box; overflow: hidden; }

/* 通用高级卡片（物理悬浮感背景模糊） */
.premium-card { background: rgba(255, 255, 255, 0.8) !important; backdrop-filter: blur(10px); border: none !important; border-radius: 20px !important; box-shadow: 0 10px 30px rgba(0, 0, 0, 0.03) !important; height: 100%; min-height: 0; display: flex; flex-direction: column; }

.preview-panel { flex: 6.2; } 
.chat-panel { flex: 3.8; }

.panel-header { height: 60px; flex-shrink: 0; border-bottom: 1px solid #f1f5f9; display: flex; align-items: center; padding: 0 24px; background-color: transparent !important; }
.header-icon { font-size: 20px; color: #64748b; margin-right: 10px; }
.chat-icon { color: #1d2129; } 
.header-title { font-size: 16px; font-weight: 800; color: #1d2129; letter-spacing: 0.5px; }
.status-tag { margin-left: auto; border-radius: 12px; font-size: 11px;}

/* 文档预览区基础排版样式 */
.document-content { flex: 1; padding: 30px 40px; overflow-y: auto; min-height: 0; color: #2c3e50; line-height: 2.0; }
.document-content::-webkit-scrollbar { width: 5px; }
.document-content::-webkit-scrollbar-thumb { background: #e2e8f0; border-radius: 3px; }

.doc-meta-bar { display: flex; align-items: center; justify-content: center; font-size: 13px; color: #86909c; margin-bottom: 25px; background: #f8fafc; border-radius: 8px; padding: 8px;}
.meta-item { opacity: 0.8; }

.doc-title { font-size: 28px; font-weight: 900; text-align: center; margin-bottom: 10px; color: #1d2129; letter-spacing: 1px;}
.title-divider { width: 150px; margin: 20px auto 30px auto; }
.title-divider :deep(.el-divider__text) { background: #ffffff; color: #ffd700; font-size: 18px; }

/* 【极其重要的 CSS 穿透修复】
  因为左侧内容的 HTML 是通过 v-html 动态塞进去的，
  Vue 的 scoped 样式默认作用不到这些动态元素上！
  必须使用 :deep() 才能让样式渗透生效。
*/
.dynamic-html-container :deep(.doc-subtitle) { font-size: 19px; font-weight: 800; margin: 30px 0 15px 0; display: inline-block; padding: 4px 12px; border-radius: 4px; background: linear-gradient(90deg, rgba(64,158,255,0.05) 0%, rgba(255,255,255,0) 100%); color: #1d2129;}
.dynamic-html-container :deep(.active-subtitle) { animation: subPule 2s infinite; color: #409eff;}
@keyframes subPule { 0% { opacity: 0.8;} 50% { opacity: 1;} 100% { opacity: 0.8;} }

.dynamic-html-container :deep(.doc-paragraph) { text-indent: 2em; margin-bottom: 18px; font-size: 15px; color: #4e5969; text-align: justify; transition: all 0.3s;}

.dynamic-html-container :deep(.doc-highlight-box) { background: #f7faff; padding: 24px 30px; margin: 30px 0; border-radius: 12px; font-style: normal; color: #2c3e50; font-weight: 500; font-size: 16px; line-height: 1.8; position: relative; overflow: hidden; animation: highlightIn 0.8s cubic-bezier(0.16, 1, 0.3, 1) forwards;}
@keyframes highlightIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

.dynamic-html-container :deep(.cyber-glow::before) { content: ''; position: absolute; top: -10px; right: -10px; width: 50px; height: 50px; background: radial-gradient(circle, rgba(114, 46, 209, 0.08) 0%, rgba(255,255,255,0) 70%); border-radius: 50%; pointer-events: none;}
.dynamic-html-container :deep(.quote-icon-svg) { font-size: 40px; color: rgba(64,158,255,0.15); position: absolute; top: -10px; left: 0px; font-family: serif; line-height: 1;}

.doc-bottom-spacer { height: 40px; }

/* 聊天面板核心样式 */
.chat-history { flex: 1; padding: 24px; overflow-y: auto; background-color: transparent !important; min-height: 0; }
.chat-history::-webkit-scrollbar { width: 0; } 
.message-row { display: flex; margin-bottom: 28px; align-items: flex-start; }
.is-user { justify-content: flex-end; }
.is-ai { justify-content: flex-start; }

.avatar { width: 38px; height: 38px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 18px; flex-shrink: 0;}
.ai-avatar { background-color: rgba(255,255,255,0.8); border: 1px solid #f1f5f9; color: #1d2129; margin-right: 14px; box-shadow: 0 2px 8px rgba(0,0,0,0.03);}
.user-avatar { background-color: #f2f3f5; color: #86909c; margin-left: 14px; }
.cyber-avatar :deep(.el-icon) { color: #1d2129; }

/* 聊天气泡样式 (动态圆角区分左右) */
.bubble { max-width: 80%; padding: 14px 18px; border-radius: 8px; font-size: 14px; line-height: 1.7; transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);}
.is-ai .bubble { background-color: #ffffff; border: 1px solid #f0f2f5; color: #2c3e50; border-top-left-radius: 0; box-shadow: 0 2px 10px rgba(0,0,0,0.02);}
.is-ai .bubble:hover { transform: translateX(2px); box-shadow: 0 4px 16px rgba(0,0,0,0.04);}
.is-user .bubble { background: linear-gradient(135deg, #334155 0%, #0f172a 100%); color: #ffffff; border-top-right-radius: 0; box-shadow: 0 4px 12px rgba(15, 23, 42, 0.15);}

/* AI 思考时的跳动点动画 */
.thinking-dots { display: flex; gap: 4px; padding: 6px 0;}
.thinking-dots span { width: 6px; height: 6px; background-color: #c0c4cc; border-radius: 50%; display: block; animation: dotsPulse 1.4s infinite ease-in-out;}
.thinking-dots span:nth-child(2) { animation-delay: -1.2s;}
.thinking-dots span:nth-child(3) { animation-delay: -1.0s;}
@keyframes dotsPulse { 0%, 80%, 100% { transform: scale(0); opacity: 0.3;} 40% { transform: scale(1); opacity: 1;} }

/* 交互区底座样式 (胶囊 + 输入框) */
.interaction-footer { flex-shrink: 0; display: flex; flex-direction: column; padding-top: 10px; }
.quick-options { display: flex; flex-wrap: wrap; gap: 10px; padding: 0 24px 10px 24px; } 
.option-chip { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 20px; padding: 6px 14px; font-size: 13px; color: #475569; font-weight: 500; display: flex; align-items: center; gap: 6px; cursor: pointer; white-space: nowrap; transition: all 0.2s; box-shadow: 0 2px 6px rgba(0,0,0,0.02);}
.option-chip:hover { background: #f0f7ff; color: #409eff; border-color: #b3d8ff; transform: translateY(-2px); box-shadow: 0 4px 10px rgba(64,158,255,0.1);}

.add-custom-chip { border-style: dashed !important; color: #86909c !important; background: transparent !important; }
.add-custom-chip:hover { border-color: #409eff !important; color: #409eff !important; background: #f0f7ff !important; }
.chip-icon { font-size: 14px; }
.delete-chip-icon { margin-left: 4px; font-size: 14px; color: #a8abb2; border-radius: 50%; padding: 2px; transition: all 0.2s;}
.delete-chip-icon:hover { background-color: #f56c6c; color: #ffffff; transform: scale(1.1); }

.chat-input-wrapper { padding: 0 20px 20px 20px; position: relative; flex-shrink: 0; border-top: 1px solid rgba(0,0,0,0.03);}
.chat-input-wrapper::before { content: ''; position: absolute; top: -30px; left: 30px; width: 150px; height: 80px; background: radial-gradient(circle, rgba(114, 46, 209, 0.04) 0%, rgba(255,255,255,0) 70%); border-radius: 50%; pointer-events: none; z-index: 0;}
.chat-input-area { position: relative; z-index: 1; background-color: #ffffff; border-radius: 12px; padding: 8px 12px; border: 1px solid #f1f5f9; display: flex; align-items: flex-end; gap: 12px; box-shadow: 0 8px 20px -10px rgba(0,0,0,0.05); transition: all 0.3s;}
.chat-input-area:focus-within { border-color: #c6e2ff; box-shadow: 0 10px 30px -10px rgba(64, 158, 255, 0.12); }
.custom-input { flex: 1; }
.custom-input :deep(.el-textarea__inner) { background-color: transparent; border: none; border-radius: 0; box-shadow: none !important; font-size: 14px; padding: 8px 0; color: #0f172a; line-height: 1.6;}
.custom-input :deep(.el-textarea__inner::-webkit-scrollbar) { width: 0;} 

.send-btn { height: 40px; width: 40px; border-radius: 8px; padding: 0; font-size: 20px; border: none; background: linear-gradient(135deg, #334155 0%, #1d2129 100%); transition: all 0.3s;}
.send-btn:not(:disabled):hover { transform: translateY(-2px); box-shadow: 0 6px 16px rgba(15, 23, 42, 0.2); }

/* 弹窗通用样式 */
.custom-dialog :deep(.el-dialog__header) { margin-bottom: 0; padding-bottom: 20px; border-bottom: 1px solid #f1f5f9;}
.custom-dialog :deep(.el-dialog__title) { font-weight: bold; color: #1d2129; }
</style>