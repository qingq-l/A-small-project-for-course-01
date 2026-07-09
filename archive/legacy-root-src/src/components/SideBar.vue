<!--
提交版核心代码说明
文件路径: frontend/src/components/SideBar.vue
说明: 该文件为项目提交时保留的核心实现，用于供评审阅读。
-->

<template>
  <div class="sidebar" :class="{ 'is-collapsed': sidebarCollapsed, 'no-transition': globalState.suppressSidebarTransition }">

    <!-- ===== 展开状态：完整内容 ===== -->
    <template v-if="!sidebarCollapsed">
      <div class="logo-area">
        <el-icon class="logo-icon"><Platform /></el-icon>
        <h2>Agent 知识库</h2>
        <el-tooltip content="收起侧边栏" placement="right">
          <el-button class="sidebar-toggle-btn" link size="small" @click="sidebarCollapsed = true">
            <el-icon><ArrowLeft /></el-icon>
          </el-button>
        </el-tooltip>
      </div>

      <div class="upload-section">
        <div class="upload-section-header" @click="uploadCollapsed = !uploadCollapsed">
          <div class="upload-section-title">
            <el-icon class="section-icon"><Upload /></el-icon>
            <span>文件上传</span>
          </div>
          <el-icon class="collapse-arrow" :class="{ 'is-collapsed': uploadCollapsed }">
            <ArrowUp />
          </el-icon>
        </div>

        <div class="upload-body" :class="{ 'is-collapsed': uploadCollapsed }">
          <div class="upload-area">
            <el-upload
              class="custom-upload"
              drag
              action="#"
              :http-request="customUpload"
              :before-upload="beforeUpload"
              multiple
              :show-file-list="false"
              accept=".pdf,.docx,.txt,.xlsx,.xls,.md"
            >
              <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
              <div class="el-upload__text">
                拖拽文件到此处，或 <em>点击上传</em>
              </div>
              <template #tip>
                <div class="el-upload__tip">
                  仅支持 PDF、Word (.docx)、Excel (.xlsx)、TXT、MD
                </div>
              </template>
            </el-upload>
          </div>
        </div>
      </div>

      <div class="file-list-area">
        <div class="list-header">
          <span>已上传文档 ({{ fileList.length }})</span>
          <el-button type="danger" link size="small" @click="clearAll" v-if="fileList.length > 0">
            <el-icon><Delete /></el-icon> 清空全部
          </el-button>
        </div>

        <div v-if="fileList.length === 0" class="empty-list">
          暂无文档，请上传
        </div>

        <div v-else class="file-list">
          <el-checkbox-group v-model="globalState.selectedFiles" class="file-checkbox-group">
            <div v-for="(file, index) in fileList" :key="index" class="file-item">
              <el-checkbox :label="file.name" class="file-checkbox">
                <span class="file-name" :title="file.name">{{ file.name }}</span>
              </el-checkbox>
              <div class="file-status-actions">
                <el-tag v-if="file.is_parsed" type="success" size="small" class="status-tag">已解析</el-tag>
                <el-tag v-else type="warning" size="small" class="status-tag">
                  <el-icon class="is-loading"><Loading /></el-icon> 解析中
                </el-tag>
                <el-icon class="delete-icon" @click.stop="removeFile(index, file)"><Close /></el-icon>
              </div>
            </div>
          </el-checkbox-group>
        </div>
      </div>
    </template>

    <!-- ===== 收起状态：竖向细条 ===== -->
    <div v-else class="collapsed-rail" @click="sidebarCollapsed = false">
      <el-tooltip content="展开知识库" placement="right">
        <el-icon class="rail-logo"><Platform /></el-icon>
      </el-tooltip>
      <span class="rail-label">Agent 知识库</span>
      <el-tooltip v-if="fileList.length > 0" :content="`${fileList.length} 个文档`" placement="right">
        <div class="rail-badge">{{ fileList.length }}</div>
      </el-tooltip>
      <el-icon class="rail-arrow"><ArrowRight /></el-icon>
    </div>

  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'
import { globalState } from '../store.js'
import { getSessionId } from '../utils/session.js'

const fileList = ref([])
const uploadCollapsed = ref(false)

// 侧边栏收起状态与 globalState 同步，供对比模式跨组件驱动
const sidebarCollapsed = computed({
  get: () => globalState.sidebarCollapsed,
  set: (val) => { globalState.sidebarCollapsed = val }
})

const BACKEND_URL = import.meta.env.VITE_API_BASE_URL || ''
const CURRENT_SESSION_ID = getSessionId()

let pollTimer = null

const fetchFileList = async () => {
  try {
    const res = await axios.get(`${BACKEND_URL}/api/v1/module/list_files?session_id=${CURRENT_SESSION_ID}`)
    if (res.data.status === 'success') {
      fileList.value = res.data.files.map(f => ({
        name: f.filename,
        is_parsed: f.is_parsed
      }))

      globalState.selectedFiles = globalState.selectedFiles.filter(name =>
        fileList.value.some(f => f.name === name)
      )

      const hasPendingFiles = fileList.value.some(f => !f.is_parsed)
      if (hasPendingFiles) {
        startPolling()
      } else {
        stopPolling()
      }
    }
  } catch (error) {
    console.error("获取文件列表失败：", error)
  }
}

const startPolling = () => {
  if (!pollTimer) {
    pollTimer = setInterval(() => { fetchFileList() }, 3000)
  }
}

const stopPolling = () => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

onMounted(() => { fetchFileList() })
onUnmounted(() => { stopPolling() })

const ALLOWED_EXTENSIONS = new Set(['pdf', 'docx', 'txt', 'xlsx', 'xls', 'md'])
const ALLOWED_LABEL = 'PDF、Word (.docx)、Excel (.xlsx/.xls)、TXT、Markdown (.md)'

const beforeUpload = (file) => {
  const ext = file.name.split('.').pop()?.toLowerCase() || ''
  if (!ALLOWED_EXTENSIONS.has(ext)) {
    ElMessage.error(`不支持上传「.${ext}」格式文件，仅支持：${ALLOWED_LABEL}`)
    return false // 阻止上传
  }
  return true
}

const customUpload = async (options) => {
  const file = options.file
  const formData = new FormData()
  formData.append('files', file)
  formData.append('session_id', CURRENT_SESSION_ID)

  fileList.value.push({ name: file.name, is_parsed: false })
  if (!globalState.selectedFiles.includes(file.name)) {
    globalState.selectedFiles.push(file.name)
  }

  try {
    const res = await axios.post(`${BACKEND_URL}/api/v1/module/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    if (res.status === 200) {
      ElMessage.success(`《${file.name}》已进入后台解析！`)
      startPolling()
    }
  } catch (error) {
    fileList.value = fileList.value.filter(f => f.name !== file.name)
    ElMessage.error(`上传失败！`)
  }
}

const removeFile = async (index, file) => {
  try {
    const url = `${BACKEND_URL}/api/v1/module/delete_file?session_id=${CURRENT_SESSION_ID}&filename=${encodeURIComponent(file.name)}`
    const res = await axios.delete(url)
    if (res.status === 200) {
      fileList.value.splice(index, 1)
      globalState.selectedFiles = globalState.selectedFiles.filter(name => name !== file.name)
      ElMessage.success(`已删除！`)
      fetchFileList()
    }
  } catch (error) {
    ElMessage.error("删除失败！")
  }
}

const clearAll = async () => {
  try {
    const res = await axios.delete(`${BACKEND_URL}/api/v1/module/clear_session?session_id=${CURRENT_SESSION_ID}`)
    if (res.status === 200) {
      fileList.value = []
      globalState.selectedFiles = []
      stopPolling()
      ElMessage.success('知识库已清空！')
    }
  } catch (error) {
    ElMessage.error("清空失败！")
  }
}
</script>

<style scoped>
/* ===== 侧边栏外壳 ===== */
.sidebar {
  width: 300px;
  height: 100%;
  background: linear-gradient(180deg, rgba(255,255,255,0.98), rgba(247,250,252,0.98));
  border: 1px solid rgba(148, 163, 184, 0.2);
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  border-radius: 22px;
  box-shadow: 0 14px 40px rgba(15, 23, 42, 0.05);
  overflow: hidden;
  flex-shrink: 0;
  transition: width 0.28s cubic-bezier(0.4, 0, 0.2, 1);
}

.sidebar.is-collapsed {
  width: 48px;
}

/* 退出对比模式时瞬间展开，与右侧聊天面板同步到位 */
.sidebar.no-transition {
  transition: none !important;
}

/* ===== Logo 栏 ===== */
.logo-area {
  height: 56px;
  display: flex;
  align-items: center;
  padding: 0 14px 0 20px;
  border-bottom: 1px solid rgba(226, 232, 240, 0.9);
  background: radial-gradient(circle at top left, rgba(191, 219, 254, 0.3), transparent 50%),
    linear-gradient(180deg, #fbfdff, #f6f9fc);
  flex-shrink: 0;
  gap: 8px;
}
.logo-icon { font-size: 22px; color: #2563eb; flex-shrink: 0; }
.logo-area h2 { font-size: 15px; color: #0f172a; font-weight: 700; letter-spacing: 0.3px; margin: 0; flex: 1; }

.sidebar-toggle-btn {
  padding: 4px 6px;
  color: #94a3b8;
  flex-shrink: 0;
  border-radius: 8px;
}
.sidebar-toggle-btn:hover { color: #2563eb; background: #eff6ff; }

/* ===== 上传区折叠 ===== */
.upload-section {
  border-bottom: 1px solid rgba(226, 232, 240, 0.9);
  flex-shrink: 0;
}
.upload-section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  cursor: pointer;
  user-select: none;
  background: rgba(248, 250, 252, 0.7);
  transition: background 0.2s;
}
.upload-section-header:hover { background: rgba(239, 246, 255, 0.9); }
.upload-section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  font-weight: 700;
  color: #0f172a;
}
.section-icon { font-size: 14px; color: #2563eb; }
.collapse-arrow { font-size: 13px; color: #64748b; transition: transform 0.25s ease; }
.collapse-arrow.is-collapsed { transform: rotate(180deg); }

.upload-body {
  overflow: hidden;
  max-height: 160px;
  opacity: 1;
  transition: max-height 0.3s ease, opacity 0.25s ease;
}
.upload-body.is-collapsed { max-height: 0; opacity: 0; }

.upload-area { padding: 8px 14px 14px; }
.custom-upload :deep(.el-upload-dragger) {
  padding: 14px 10px;
  border-radius: 16px;
  background: rgba(248, 250, 252, 0.8);
  border: 1.5px dashed #cbd5e1;
  transition: all 0.2s;
}
.custom-upload :deep(.el-upload-dragger:hover) { border-color: #2563eb; background: #eff6ff; }
.el-icon--upload { font-size: 28px; color: #94a3b8; margin-bottom: 8px; }
.el-upload__text { font-size: 13px; color: #64748b; }
.el-upload__text em { color: #2563eb; font-style: normal; font-weight: 600; }
.el-upload__tip { font-size: 11px; color: #94a3b8; text-align: center; margin-top: 6px; }

/* ===== 文件列表 ===== */
.file-list-area { flex: 1; display: flex; flex-direction: column; overflow: hidden; }
.list-header {
  padding: 13px 18px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 13px;
  font-weight: 700;
  color: #475569;
  background: rgba(248, 250, 252, 0.6);
  border-bottom: 1px solid rgba(226, 232, 240, 0.7);
  flex-shrink: 0;
}
.empty-list { padding: 30px; text-align: center; color: #94a3b8; font-size: 13px; }

.file-list { flex: 1; overflow-y: auto; padding: 10px 12px 20px; }
.file-list::-webkit-scrollbar { width: 4px; }
.file-list::-webkit-scrollbar-thumb { background: #e2e8f0; border-radius: 999px; }

.file-checkbox-group { display: flex; flex-direction: column; gap: 8px; }
.file-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  background: rgba(255, 255, 255, 0.85);
  border: 1px solid rgba(226, 232, 240, 0.9);
  border-radius: 14px;
  transition: all 0.2s;
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
}
.file-item:hover { background: #eff6ff; border-color: #bfdbfe; box-shadow: 0 4px 12px rgba(37, 99, 235, 0.07); }

.file-checkbox { margin-right: 0; flex: 1; display: flex; align-items: center; overflow: hidden; }
.file-checkbox :deep(.el-checkbox__label) { padding-left: 8px; flex: 1; overflow: hidden; }
.file-name {
  font-size: 13px; color: #334155; font-weight: 500;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; display: block;
}

.file-status-actions { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
.status-tag { border-radius: 999px; }
.delete-icon {
  font-size: 14px; color: #cbd5e1; cursor: pointer;
  padding: 4px; border-radius: 8px; transition: all 0.2s;
}
.delete-icon:hover { color: #f56c6c; background-color: #fee2e2; }

/* ===== 收起后的竖条 ===== */
.collapsed-rail {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 14px;
  flex: 1;
  cursor: pointer;
  padding: 20px 0;
  color: #64748b;
  transition: color 0.2s, background 0.2s;
  background: linear-gradient(180deg, #fbfdff, #f6f9fc);
}
.collapsed-rail:hover { color: #2563eb; background: linear-gradient(180deg, #eff6ff, #dbeafe); }

.rail-logo { font-size: 20px; }

.rail-label {
  writing-mode: vertical-rl;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.12em;
  user-select: none;
  color: inherit;
}

.rail-badge {
  width: 20px;
  height: 20px;
  border-radius: 999px;
  background: #2563eb;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  line-height: 1;
}

.rail-arrow { font-size: 13px; }
</style>
