<template>
  <div class="data-manage-view">
    <div class="upload-section premium-card">
      <div class="card-header">
        <el-icon><UploadFilled /></el-icon>
        <span>数据上传</span>
      </div>
      <div class="upload-body">
        <el-upload
          class="data-upload"
          drag
          action="#"
          multiple
          :auto-upload="false"
          :show-file-list="false"
          :on-change="handleFileChange"
          accept=".csv,.xlsx,.xls"
        >
          <el-icon class="upload-icon"><UploadFilled /></el-icon>
          <div class="upload-text">
            将 CSV / Excel 文件拖拽至此，或 <em>点击浏览</em>
          </div>
          <div class="upload-hint">支持 .csv, .xlsx, .xls 格式</div>
        </el-upload>

        <div class="upload-actions">
          <el-button type="primary" plain @click="generateSample">
            <el-icon><MagicStick /></el-icon>生成样本数据
          </el-button>
          <el-button plain @click="clearData" :disabled="!hasData">
            <el-icon><Delete /></el-icon>清空数据
          </el-button>
        </div>
      </div>
    </div>

    <div class="mapping-section premium-card" v-if="hasData">
      <div class="card-header">
        <el-icon><Connection /></el-icon>
        <span>字段映射</span>
      </div>
      <div class="mapping-body">
        <div class="mapping-item" v-for="field in fieldMappings" :key="field.label">
          <span class="field-label">{{ field.label }}</span>
          <el-select v-model="field.column" placeholder="选择对应列" size="small" style="width: 180px;">
            <el-option v-for="col in availableColumns" :key="col" :label="col" :value="col" />
          </el-select>
        </div>
      </div>
    </div>

    <div class="preview-section premium-card" v-if="hasData">
      <div class="card-header">
        <el-icon><View /></el-icon>
        <span>数据预览（前100行）</span>
        <el-tag size="small" style="margin-left: auto;">显示前100行 / 共 {{ previewData.length }} 行</el-tag>
      </div>
      <div class="preview-body">
        <el-table :data="previewData.slice(0, 100)" stripe border size="small" max-height="400" style="width: 100%">
          <el-table-column prop="日期" label="日期" width="120" />
          <el-table-column prop="商品名称" label="商品名称" min-width="150" />
          <el-table-column prop="品类" label="品类" width="100" />
          <el-table-column prop="销量" label="销量" width="80" align="right" />
          <el-table-column prop="销售额" label="销售额" width="110" align="right" />
          <el-table-column prop="单价" label="单价" width="80" align="right" />
        </el-table>
      </div>
    </div>

    <div class="empty-state premium-card" v-if="!hasData">
      <el-icon :size="64" color="#e2e8f0"><Document /></el-icon>
      <p class="empty-title">暂无数据</p>
      <p class="empty-desc">上传 CSV/Excel 文件或生成样本数据开始分析</p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const hasData = ref(false)
const availableColumns = ref([])
const previewData = ref([])

const fieldMappings = ref([
  { label: '日期', column: '' },
  { label: '商品名称', column: '' },
  { label: '品类', column: '' },
  { label: '销量', column: '' },
  { label: '销售额', column: '' },
  { label: '单价', column: '' }
])

const handleFileChange = async (uploadFile) => {
  const formData = new FormData()
  formData.append('file', uploadFile.raw)
  try {
    await axios.post('/api/data/upload', formData)
    ElMessage.success(`文件 ${uploadFile.name} 已上传`)
  } catch (e) {
    ElMessage.error('文件上传失败')
  }
}

const generateSample = async () => {
  try {
    await axios.post('/api/data/sample')
    const { data: preview } = await axios.get('/api/data/preview')
    availableColumns.value = ['日期', '商品名称', '品类', '销量', '销售额', '单价']
    previewData.value = preview

    fieldMappings.value.forEach(f => {
      if (availableColumns.value.includes(f.label)) {
        f.column = f.label
      }
    })

    hasData.value = true
    ElMessage.success(`已生成并加载 ${previewData.value.length} 条样本数据`)
  } catch (e) {
    ElMessage.error('数据生成失败，请确认后端已启动')
  }
}

const clearData = async () => {
  try {
    await axios.delete('/api/data/clear')
    hasData.value = false
    availableColumns.value = []
    previewData.value = []
    ElMessage.success('数据已清空')
  } catch (e) {
    ElMessage.error('清空失败')
  }
}
</script>

<style scoped>
.data-manage-view { height: 100%; display: flex; flex-direction: column; gap: 20px; overflow-y: auto; }
.data-manage-view::-webkit-scrollbar { width: 6px; }
.data-manage-view::-webkit-scrollbar-thumb { background: var(--border-color); border-radius: 3px; }

.premium-card { background: var(--bg-card); backdrop-filter: blur(10px); border-radius: 16px; box-shadow: var(--shadow-card); transition: background 0.3s; }

.card-header { display: flex; align-items: center; gap: 8px; padding: 16px 20px; font-size: 15px; font-weight: 700; color: var(--text-primary); border-bottom: 1px solid var(--border-light); }

.upload-body { padding: 24px; display: flex; flex-direction: column; align-items: center; gap: 20px; }
.data-upload :deep(.el-upload-dragger) { background: var(--bg-hover); border: 2px dashed var(--border-color); border-radius: 16px; padding: 40px 20px; transition: all 0.3s; }
.data-upload :deep(.el-upload-dragger:hover) { border-color: #409eff; background: var(--chip-hover-bg); transform: translateY(-2px); box-shadow: 0 8px 20px rgba(64,158,255,0.1); }
.upload-icon { font-size: 48px; color: #409eff; margin-bottom: 12px; }
.upload-text { font-size: 15px; color: var(--text-tertiary); }
.upload-text em { color: #409eff; font-weight: 700; font-style: normal; }
.upload-hint { font-size: 12px; color: var(--text-placeholder); margin-top: 8px; }
.upload-actions { display: flex; gap: 12px; }

.mapping-body { padding: 20px; display: flex; flex-wrap: wrap; gap: 16px; }
.mapping-item { display: flex; align-items: center; gap: 10px; }
.field-label { font-size: 14px; color: var(--text-tertiary); font-weight: 600; min-width: 70px; }

.preview-body { padding: 16px; overflow-x: auto; }

.empty-state { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 300px; }
.empty-title { font-size: 18px; font-weight: 700; color: var(--text-muted); margin: 16px 0 4px 0; }
.empty-desc { font-size: 14px; color: var(--text-placeholder); margin: 0; }
</style>
