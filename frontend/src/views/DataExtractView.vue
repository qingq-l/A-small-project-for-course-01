<template>
  <div class="view-tab2">
    
    <div class="display-canvas premium-card">
      <div class="canvas-header">
        <el-icon class="canvas-icon"><Monitor /></el-icon>
        <span class="canvas-title">动态数据展示区</span>
        <el-tag size="small" type="info" effect="plain" class="status-tag">
          {{ displayMode === 'empty' ? '等待指令' : '解析完成' }}
        </el-tag>
      </div>

      <div class="canvas-body" ref="canvasBodyRef">
        
        <div v-if="displayMode === 'empty' && !isExtracting" class="empty-state">
          <el-icon class="empty-icon"><MagicStick /></el-icon>
          <p>画布准备就绪<br/>请点击下方快捷键，或输入自然语言指令进行数据抽取</p>
        </div>

        <div v-if="isExtracting" class="loading-state">
          <div class="cyber-scanner"></div>
          <p class="loading-text">神经元网络深度解析中...</p>
        </div>

        <div v-if="displayMode === 'cards' && !isExtracting" class="cards-grid">
          <div v-for="(item, index) in extractedCards" :key="index" class="data-card" :style="{ animationDelay: `${index * 0.05}s` }">
            <div class="card-top">
              <span class="entity-type">{{ item.type }}</span>
              <el-tag :type="item.confidence > 0.9 ? 'success' : 'warning'" size="small" class="confidence-tag">
                {{ (item.confidence * 100).toFixed(1) }}%
              </el-tag>
            </div>
            <div class="entity-value" :class="{'is-long': item.value.length > 15}">{{ item.value }}</div>
            <div class="card-bottom"><el-icon><Document /></el-icon> {{ item.source }}</div>
          </div>
          
          <div class="action-bar-inline">
            <span class="stats">成功提取 <strong class="highlight-num">{{ extractedCards.length }}</strong> 个高置信度实体</span>
            <el-button type="success" class="sync-btn success-gradient-btn" @click="syncToDb">融合入库</el-button>
          </div>
        </div>

        <div v-if="displayMode === 'text' && !isExtracting" class="text-result-box">
          <div class="text-header"><el-icon><ChatDotRound /></el-icon> AI 分析结果：</div>
          <div class="text-content" v-html="extractedText"></div>
        </div>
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
          <el-icon class="chip-icon"><Plus /></el-icon> 自定义指令
        </div>
      </div>

      <div class="chat-input-wrapper">
        <div class="chat-input-area cyber-input-box">
          <el-input
            v-model="inputCommand"
            type="textarea"
            :rows="2"
            placeholder="输入自然语言指令（例如：帮我把这份合同里的违约金条款单独提炼出来）..."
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

    <el-dialog v-model="showAddDialog" title="✨ 添加自定义快捷指令" width="400px" class="custom-dialog">
      <div class="dialog-form">
        <el-input v-model="newOption.label" placeholder="按钮显示名称 (如：提取所有人名)" maxlength="10" show-word-limit />
        <el-input v-model="newOption.command" type="textarea" :rows="3" placeholder="具体发送给大模型的指令内容..." style="margin-top: 16px;" />
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="showAddDialog = false">取消</el-button>
          <el-button type="primary" @click="saveCustomOption" :disabled="!newOption.label || !newOption.command">保存并应用</el-button>
        </span>
      </template>
    </el-dialog>

  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'

// --- 核心状态 ---
const inputCommand = ref('')         // 绑定的输入指令
const isExtracting = ref(false)      // 控制扫描动画的锁
const displayMode = ref('empty')     // 当前画布状态 ['empty', 'cards', 'text']

// --- 数据承载对象 ---
const extractedCards = ref([])       // 用于存放后端返回的卡片数组
const extractedText = ref('')        // 用于存放后端返回的文本报告

// --- 快捷指令逻辑 (完全信任本地存储 v3) ---
const showAddDialog = ref(false)
const newOption = ref({ label: '', command: '' })

const defaultOptions = [
  { label: '提取关键实体', command: '提取本文档中的核心机构、金额和日期实体', icon: 'Location' },
  { label: '总结文档风险', command: '用一段话总结这份合同中存在的潜在法务风险', icon: 'Warning' },
  { label: '梳理时间节点', command: '按时间顺序列出文档中提到的所有关键里程碑', icon: 'Clock' }
]
const quickOptions = ref([])

onMounted(() => {
  const savedOptions = localStorage.getItem('customPromptChips_v3')
  if (savedOptions) {
    quickOptions.value = JSON.parse(savedOptions)
  } else {
    quickOptions.value = [...defaultOptions]
    localStorage.setItem('customPromptChips_v3', JSON.stringify(quickOptions.value))
  }
})

const saveCustomOption = () => {
  quickOptions.value.push({ label: newOption.value.label, command: newOption.value.command, icon: 'Star' })
  localStorage.setItem('customPromptChips_v3', JSON.stringify(quickOptions.value))
  showAddDialog.value = false
  newOption.value = { label: '', command: '' } 
  ElMessage.success('自定义快捷指令添加成功！')
}

const removeOption = (index) => {
  quickOptions.value.splice(index, 1) 
  localStorage.setItem('customPromptChips_v3', JSON.stringify(quickOptions.value)) 
  ElMessage.success('指令已永久删除')
}

const useQuickOption = (command) => {
  if (isExtracting.value) return 
  inputCommand.value = command
  executeCommand() 
}

// ==========================================
// 核心逻辑: 执行大模型抽取指令
// ==========================================
const executeCommand = () => {
  if (!inputCommand.value.trim() || isExtracting.value) return
  
  const cmd = inputCommand.value
  inputCommand.value = ''        // 清空输入
  isExtracting.value = true      // 开启扫描动画
  displayMode.value = 'empty'    // 隐藏原有结果

  // -------------------------------------------------------------
  // TODO(后端联调关键点):
  // 这里需要使用 axios 向后端发送 POST 请求:
  //
  // axios.post('/api/v1/extract', { command: cmd })
  //   .then(res => {
  //      const data = res.data.data;
  //      if (data.display_mode === 'cards') {
  //         extractedCards.value = data.result; // 将后端数组塞入响应式变量
  //         displayMode.value = 'cards';
  //      } else if (data.display_mode === 'text') {
  //         extractedText.value = data.result;  // 将后端 HTML 字符串塞入
  //         displayMode.value = 'text';
  //      }
  //      isExtracting.value = false;
  //   })
  //   .catch(err => {
  //      isExtracting.value = false;
  //      ElMessage.error('抽取失败，请稍后重试');
  //   })
  // -------------------------------------------------------------

  // 以下为前端模拟延时逻辑
  setTimeout(() => {
    if (cmd.includes('实体')) {
      // 模拟返回卡片数据
      extractedCards.value = [
        { type: '甲方机构', value: '星辰科技(深圳)有限公司', confidence: 0.98, source: '合同首段' },
        { type: '乙方机构', value: '量子云计算集团', confidence: 0.95, source: '合同首段' },
        { type: '交易总金额', value: '¥ 12,500,000.00', confidence: 0.99, source: '第三条款' }
      ]
      displayMode.value = 'cards'
    } else {
      // 模拟返回文本数据
      extractedText.value = `<p>收到您的专属指令分析请求。针对内容：<strong>${cmd}</strong>，系统已完成深度扫描并生成报告...</p>`
      displayMode.value = 'text'
    }
    isExtracting.value = false
    ElMessage.success('AI 解析完成！')
  }, 1500)
}

// 模拟入库操作
const syncToDb = () => {
  // TODO(后端联调): 真实场景下，需将 extractedCards.value 提交给后端的保存接口
  ElMessage({ message: '结构化数据已成功融合入库！', type: 'success' })
}
</script>

<style scoped>
/* (此处样式基本无需修改，均为 CSS UI 呈现) */
.view-tab2 { display: flex; flex-direction: column; height: 100%; gap: 16px; box-sizing: border-box; overflow: hidden; padding: 0;}
.premium-card { background: rgba(255, 255, 255, 0.8) !important; backdrop-filter: blur(12px); border-radius: 20px; box-shadow: 0 8px 30px rgba(0, 0, 0, 0.03); display: flex; flex-direction: column;}
.display-canvas { flex: 1; min-height: 0; margin-bottom: 4px;}
.canvas-header { height: 56px; flex-shrink: 0; border-bottom: 1px solid #f1f5f9; display: flex; align-items: center; padding: 0 24px;}
.canvas-icon { font-size: 20px; color: #409eff; margin-right: 10px; }
.canvas-title { font-size: 16px; font-weight: 800; color: #1d2129; letter-spacing: 0.5px; }
.status-tag { margin-left: auto; border-radius: 12px; }
.canvas-body { flex: 1; padding: 24px 30px; overflow-y: auto; min-height: 0;}
.canvas-body::-webkit-scrollbar { width: 6px; }
.canvas-body::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 3px; }

.empty-state { height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; color: #94a3b8; text-align: center; line-height: 1.8; }
.empty-icon { font-size: 54px; margin-bottom: 20px; color: #e2e8f0; }

.loading-state { height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.cyber-scanner { width: 150px; height: 150px; border-radius: 50%; border: 2px solid transparent; border-top-color: #409eff; border-bottom-color: #722ed1; animation: spin 1s linear infinite; margin-bottom: 20px; box-shadow: 0 0 20px rgba(64,158,255,0.2);}
@keyframes spin { 100% { transform: rotate(360deg); } }
.loading-text { color: #64748b; font-weight: 500; animation: pulse 1.5s infinite; }
@keyframes pulse { 0%, 100% { opacity: 0.6; } 50% { opacity: 1; } }

.cards-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 20px; }
.data-card { background: #ffffff; border: 1px solid #f1f5f9; border-radius: 12px; padding: 20px; border-left: 4px solid #409eff; box-shadow: 0 4px 12px rgba(0,0,0,0.02); transition: all 0.3s; animation: slideUp 0.5s cubic-bezier(0.16, 1, 0.3, 1) backwards;}
@keyframes slideUp { from { opacity: 0; transform: translateY(15px); } to { opacity: 1; transform: translateY(0); } }
.data-card:hover { transform: translateY(-4px); box-shadow: 0 12px 24px rgba(64,158,255,0.08); border-left-color: #722ed1; }
.card-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.entity-type { font-size: 13px; font-weight: 800; color: #64748b; }
.confidence-tag { font-family: monospace; font-weight: bold; }
.entity-value { font-size: 20px; font-weight: 800; color: #1d2129; word-break: break-all; margin-bottom: 12px; line-height: 1.3; }
.entity-value.is-long { font-size: 15px; font-weight: 500; line-height: 1.5; color: #334155;}
.card-bottom { font-size: 12px; color: #94a3b8; display: flex; align-items: center; border-top: 1px dashed #e2e8f0; padding-top: 10px; }

.action-bar-inline { grid-column: 1 / -1; margin-top: 10px; padding: 16px 24px; background: #f8fafc; border-radius: 12px; display: flex; justify-content: space-between; align-items: center; border: 1px solid #e2e8f0;}
.stats { color: #475569; font-size: 14px; }
.highlight-num { color: #409eff; font-size: 18px; margin: 0 4px; }
.success-gradient-btn { background: linear-gradient(135deg, #10b981 0%, #059669 100%); border: none; font-weight: bold;}

.text-result-box { background: #fdfdfe; border: 1px solid #e2e8f0; border-radius: 12px; padding: 24px 30px; animation: slideUp 0.5s ease backwards; line-height: 1.8; color: #2c3e50; font-size: 15px;}
.text-header { font-size: 18px; font-weight: 800; color: #1d2129; margin-bottom: 16px; display: flex; align-items: center; gap: 8px;}
.text-content :deep(ul) { padding-left: 20px; margin-top: 10px; }
.text-content :deep(li) { margin-bottom: 8px; }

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

.send-btn { height: 44px; width: 44px; border-radius: 12px; padding: 0; font-size: 20px; border: none; background: linear-gradient(135deg, #334155 0%, #1d2129 100%); transition: all 0.3s;}
.send-btn:not(:disabled):hover { transform: translateY(-2px); box-shadow: 0 6px 16px rgba(15, 23, 42, 0.2); }

.custom-dialog :deep(.el-dialog__header) { margin-bottom: 0; padding-bottom: 20px; border-bottom: 1px solid #f1f5f9;}
.custom-dialog :deep(.el-dialog__title) { font-weight: bold; color: #1d2129; }
</style>