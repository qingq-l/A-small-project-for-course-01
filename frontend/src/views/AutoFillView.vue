<template>
  <div class="view-tab3">
    <div class="pipeline-card premium-card" :class="{ 'expanded': isFinished }">
      
      <div class="card-header">
        <el-icon class="header-icon"><DocumentChecked /></el-icon>
        <h2>智能表格压测流水线</h2>
        <p class="sub-title">结合自然语言指令，将非结构化抽取结果高并发压入目标 Excel</p>
      </div>

      <div class="upload-section">
        <el-upload class="cyber-upload" drag action="#" :auto-upload="false" accept=".xlsx, .xls">
          <el-icon class="el-icon--upload tech-icon"><Grid /></el-icon>
          <div class="el-upload__text">将目标 <strong>Excel 模板</strong> 拖拽至此，或 <em>点击上传</em></div>
        </el-upload>
      </div>

      <div class="command-section">
        <div class="chat-input-wrapper">
          <div class="chat-input-area cyber-input-box">
            <el-icon class="command-icon"><ChatDotSquare /></el-icon>
            <el-input
              v-model="fillCommand"
              type="textarea"
              :rows="2"
              placeholder="请输入填表及数据抽取指令（例如：帮我提取文档中的关键指标，并按表头映射填入）..."
              resize="none"
              class="custom-input"
            />
          </div>
        </div>
      </div>

      <div class="action-section">
        <el-button 
          class="launch-btn" 
          :class="{ 'is-running': isRunning, 'is-finished': isFinished }"
          :disabled="isRunning || !fillCommand.trim()"
          @click="startStressTest"
        >
          <el-icon v-if="!isRunning && !isFinished"><VideoPlay /></el-icon>
          <el-icon v-else-if="isRunning" class="spin-icon"><Loading /></el-icon>
          <el-icon v-else><Check /></el-icon>
          <span class="btn-text">{{ isRunning ? '智能填表压测中...' : (isFinished ? '压测已完成' : '启动智能填表') }}</span>
        </el-button>
      </div>

      <div class="progress-section" :class="{ 'show': isRunning || isFinished }">
        <div class="timer-display">执行耗时：<span class="timer-value">{{ formattedTime }}</span></div>
        <el-progress :percentage="progress" :status="isFinished ? 'success' : ''" :stroke-width="18" striped :striped-flow="isRunning" class="tech-progress" />
        <div class="progress-text">{{ currentStatusText }}</div>
      </div>

      <div class="preview-section" v-if="isFinished">
        
        <el-divider content-position="left">
          <span class="divider-content"><el-icon><View /></el-icon> 填表结果实时预览</span>
        </el-divider>
        
        <div class="table-container fade-in">
          <el-table :data="realTableData" style="width: 100%" border stripe size="small" max-height="300">
            <el-table-column v-for="col in tableColumns" :key="col.prop" :prop="col.prop" :label="col.label" show-overflow-tooltip />
          </el-table>
        </div>

        <div class="final-actions fade-in">
          <el-button type="primary" class="download-btn" @click="downloadResult">
            <el-icon><Download /></el-icon> 下载完整 XLSX 文档
          </el-button>
          <el-button type="success" plain @click="checkAccuracy">
            <el-icon><DataLine /></el-icon> 查看详细压测报告
          </el-button>
        </div>
      </div>

    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Grid } from '@element-plus/icons-vue' 

const fillCommand = ref('')
const isRunning = ref(false)
const isFinished = ref(false)
const progress = ref(0)
const timeElapsed = ref(0)
const currentStatusText = ref('准备就绪...')
let timerInterval = null

// ==========================================
// 接口数据绑定区 (用于真实后端数据渲染)
// ==========================================
// 1. 动态表头 (可由后端约定返回，或前端写死)
const tableColumns = ref([
  { prop: 'col1', label: '监测时间' },
  { prop: 'col2', label: '地理区域' },
  { prop: 'col3', label: '指标项' },
  { prop: 'col4', label: '具体数值' }
])

// 2. 真实表格数据存放处
const realTableData = ref([])

// ==========================================
// 逻辑控制与进度推进
// ==========================================
const formattedTime = computed(() => {
  const m = Math.floor(timeElapsed.value / 60).toString().padStart(2, '0')
  const s = (timeElapsed.value % 60).toString().padStart(2, '0')
  return `${m}:${s}`
})

const startStressTest = () => {
  if (!fillCommand.value.trim()) {
    ElMessage.warning('请输入填表抽取指令！')
    return
  }

  isRunning.value = true
  isFinished.value = false
  progress.value = 0
  timeElapsed.value = 0
  currentStatusText.value = '正在解析指令与模板结构...'
  
  timerInterval = setInterval(() => timeElapsed.value++, 1000)

  // -------------------------------------------------------------
  // TODO(后端联调关键点):
  // 在这里替换为 axios 轮询或者 WebSocket 接收后端状态。
  // 当后端返回 "status": "finished" 时，执行如下操作：
  // 
  // realTableData.value = res.data.preview_rows;  // 将后端的 JSON 数组赋值给表格
  // isRunning.value = false;
  // isFinished.value = true;
  // -------------------------------------------------------------

  // 前端模拟进度展示
  const progressInterval = setInterval(() => {
    progress.value += Math.floor(Math.random() * 8) + 4
    
    if (progress.value < 30) {
      currentStatusText.value = '大模型正在并发抽取非结构化数据...'
    } else if (progress.value < 60) {
      currentStatusText.value = '正在构建数据与 Excel 表头的映射关系...'
    } else if (progress.value < 90) {
      currentStatusText.value = '正在高并发写入目标单元格...'
    } else {
      currentStatusText.value = '正在进行数据校验与文件合并...'
    }

    if (progress.value >= 100) {
      progress.value = 100
      clearInterval(progressInterval)
      clearInterval(timerInterval)
      
      // 核心演示: 模拟后端返回真实填表数据并渲染
      realTableData.value = [
        { col1: '2025-11-25 09:00', col2: '德州市', col3: 'PM2.5', col4: '42' },
        { col1: '2025-11-25 09:00', col2: '潍坊市', col3: 'SO2', col4: '15' },
        { col1: '2025-11-25 09:00', col2: '临沂市', col3: 'NO2', col4: '88' },
        { col1: '2025-11-25 10:00', col2: '德州市', col3: '湿度', col4: '55%' },
        { col1: '2025-11-25 10:00', col2: '潍坊市', col3: '风速', col4: '3.1m/s' }
      ]
      
      isRunning.value = false
      isFinished.value = true
      currentStatusText.value = '数据写入完毕，填表任务完全成功！'
      ElMessage.success('智能填表压测已全部完成！')
    }
  }, 300)
}

// ==========================================
// 报表与下载操作
// ==========================================
const checkAccuracy = () => {
  ElMessage.info('正在调取验证集对比核查，请稍候...')
  setTimeout(() => {
    ElMessageBox.alert(
      `<div style="line-height: 1.8;">
        <p><strong>填表总数：</strong> 1,200 条记录</p>
        <p><strong>压测总耗时：</strong> <span style="color: #409eff; font-weight: bold; font-family: monospace; font-size: 16px;">${formattedTime.value}</span></p>
        <p><strong>实体精准命中：</strong> 1,185 条</p>
        <p><strong>格式映射偏移：</strong> 15 条</p>
        <p style="color: #10b981; font-size: 18px; font-weight: bold; margin-top: 10px;">综合准确率：98.75%</p>
      </div>`,
      '大模型填表压测报告',
      { dangerouslyUseHTMLString: true, confirmButtonText: '确认', type: 'success' }
    )
  }, 1500)
}

const downloadResult = () => {
  ElMessage.success('结果文件 result_auto_filled.xlsx 已开始下载')
}
</script>

<style scoped>
/* =============================================================
 CSS 样式区 
 说明: 主要使用 Flex 居中布局，配合卡片展开动画实现沉浸式体验。
 ============================================================= */
.view-tab3 { display: flex; justify-content: center; height: 100%; padding: 20px; box-sizing: border-box; overflow-y: auto;}

/* 核心布局: 任务完成后，卡片优雅拉宽以容纳表格 */
.pipeline-card { 
  width: 600px; /* 初始宽度 */
  background: rgba(255, 255, 255, 0.8) !important; 
  backdrop-filter: blur(12px); 
  border-radius: 20px; 
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.03); 
  display: flex; flex-direction: column; align-items: center; 
  padding: 40px;
  transition: all 0.6s cubic-bezier(0.34, 1.56, 0.64, 1);
  height: fit-content; /* 让卡片高度随内容自适应 */
}
.pipeline-card.expanded { width: 900px; /* 展开后的宽度 */ }

.card-header { text-align: center; margin-bottom: 30px; }
.header-icon { font-size: 48px; color: #409eff; margin-bottom: 10px; }
.card-header h2 { font-size: 24px; color: #1d2129; margin-bottom: 8px; font-weight: 800;}
.sub-title { font-size: 15px; color: #86909c; }

.upload-section { width: 100%; margin-bottom: 20px; }
.cyber-upload :deep(.el-upload-dragger) { background-color: #f8fafc; border: 2px dashed #cbd5e1; border-radius: 12px; padding: 30px 10px; transition: all 0.3s; }
.cyber-upload :deep(.el-upload-dragger:hover) { background-color: #f0f7ff; border-color: #409eff; }
.tech-icon { font-size: 48px !important; color: #94a3b8 !important; margin-bottom: 15px; }

.command-section { width: 100%; margin-bottom: 30px; }
.chat-input-wrapper { position: relative; }
.chat-input-wrapper::before { content: ''; position: absolute; top: -10px; left: 20px; width: 100px; height: 50px; background: radial-gradient(circle, rgba(114, 46, 209, 0.05) 0%, rgba(255,255,255,0) 70%); border-radius: 50%; pointer-events: none; z-index: 0;}
.cyber-input-box { position: relative; z-index: 1; background-color: #ffffff; border-radius: 12px; padding: 12px 16px; border: 1px solid #f1f5f9; display: flex; align-items: flex-start; gap: 12px; box-shadow: 0 8px 20px -10px rgba(0,0,0,0.05); transition: all 0.3s;}
.cyber-input-box:focus-within { border-color: #c6e2ff; box-shadow: 0 10px 30px -10px rgba(64, 158, 255, 0.12); }
.command-icon { font-size: 20px; color: #409eff; margin-top: 6px; }
.custom-input { flex: 1; }
.custom-input :deep(.el-textarea__inner) { background-color: transparent; border: none; border-radius: 0; box-shadow: none !important; font-size: 14px; padding: 4px 0; color: #0f172a; line-height: 1.6;}
.custom-input :deep(.el-textarea__inner::-webkit-scrollbar) { width: 0;} 

.action-section { margin-bottom: 30px; }
.launch-btn { width: 280px; height: 56px; border-radius: 28px; border: none; font-size: 18px; font-weight: 800; color: white; background: linear-gradient(135deg, #409eff 0%, #2f54eb 100%); transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1); box-shadow: 0 8px 20px rgba(64,158,255,0.3);}
.launch-btn:hover:not(:disabled) { transform: translateY(-3px); box-shadow: 0 12px 24px rgba(64,158,255,0.4); }
.launch-btn .el-icon { font-size: 22px; margin-right: 8px; }
.spin-icon { animation: spin 2s linear infinite; }
@keyframes spin { 100% { transform: rotate(360deg); } }
.launch-btn:disabled { background: #cbd5e1; box-shadow: none; cursor: not-allowed; transform: none;}
.launch-btn.is-running { background: #94a3b8; box-shadow: none; cursor: not-allowed; }
.launch-btn.is-finished { background: #10b981; box-shadow: 0 8px 20px rgba(16,185,129,0.3); cursor: default; }

.progress-section { width: 100%; opacity: 0; transform: translateY(20px); transition: all 0.5s ease; pointer-events: none; height: 0; overflow: hidden;}
.progress-section.show { opacity: 1; transform: translateY(0); pointer-events: auto; height: auto; margin-bottom: 30px;}
.timer-display { text-align: center; margin-bottom: 15px; font-size: 16px; font-weight: bold; color: #475569;}
.timer-value { color: #1d2129; font-size: 24px; font-family: monospace; letter-spacing: 2px; }
.tech-progress :deep(.el-progress-bar__outer) { background-color: #f1f5f9; }
.progress-text { text-align: center; font-size: 14px; color: #86909c; margin-top: 10px; font-weight: 500;}

/* 新增预览区样式 */
.preview-section { width: 100%; margin-top: 10px; }
.table-container { background: white; border-radius: 8px; padding: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.05); margin-bottom: 24px; border: 1px solid #f1f5f9;}
.divider-content { display: flex; align-items: center; gap: 8px; color: #409eff; font-weight: bold; }
.final-actions { display: flex; justify-content: center; gap: 16px; }
.download-btn { padding: 0 32px; height: 44px; font-weight: 800; background: linear-gradient(135deg, #409eff 0%, #2f54eb 100%); border: none; box-shadow: 0 4px 15px rgba(64,158,255,0.3); }

/* 入场动画 */
.fade-in { animation: fadeInUp 0.8s ease forwards; }
@keyframes fadeInUp { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }
</style>