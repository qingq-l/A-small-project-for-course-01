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

        <div v-if="uploadInfo" class="upload-info">
          <el-icon><Document /></el-icon>
          <span>{{ uploadInfo.filename }}</span>
          <el-tag size="small">{{ uploadInfo.row_count }} 行</el-tag>
          <el-tag size="small" type="info">{{ uploadInfo.columns.length }} 列</el-tag>
        </div>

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

    <div class="mapping-section premium-card" v-if="uploadInfo">
      <div class="card-header">
        <el-icon><Connection /></el-icon>
        <span>字段映射</span>
        <el-tag size="small" type="success" style="margin-left: auto;" v-if="hasData">已导入</el-tag>
        <el-tag size="small" type="warning" style="margin-left: auto;" v-else>待导入</el-tag>
      </div>
      <div class="mapping-body">
        <div class="mapping-item" v-for="field in fieldMappings" :key="field.label">
          <span class="field-label">{{ field.label }}</span>
          <el-select v-model="field.column" placeholder="选择对应列" size="small" clearable style="width: 180px;">
            <el-option v-for="col in uploadInfo.columns" :key="col" :label="col" :value="col" />
          </el-select>
        </div>
      </div>
      <div class="mapping-footer">
        <el-button type="primary" @click="applyMapping" :loading="importing">
          <el-icon><Check /></el-icon>{{ hasData ? '重新导入' : '导入数据' }}
        </el-button>
      </div>
    </div>

    <div class="preview-section premium-card" v-if="uploadInfo">
      <div class="card-header">
        <el-icon><View /></el-icon>
        <span>{{ hasData ? '数据预览（已导入）' : '文件预览（原始数据）' }}</span>
        <el-tag size="small" style="margin-left: auto;">{{ previewData.length }} 行</el-tag>
      </div>
      <div class="preview-body">
        <el-table :data="previewData" stripe border size="small" max-height="500" style="width: 100%">
          <el-table-column
            v-for="col in previewColumns"
            :key="col"
            :prop="col"
            :label="col"
            :width="getColumnWidth(col)"
            :min-width="col === '商品名称' ? 150 : undefined"
          />
        </el-table>
      </div>
    </div>

    <div class="empty-state premium-card" v-if="!uploadInfo && !hasData">
      <el-icon :size="64" color="#e2e8f0"><Document /></el-icon>
      <p class="empty-title">暂无数据</p>
      <p class="empty-desc">上传 CSV/Excel 文件或生成样本数据开始分析</p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const hasData = ref(false)
const importing = ref(false)
const uploadInfo = ref(null)
const previewData = ref([])

const notifyDataChanged = () => {
  window.dispatchEvent(new Event('data-changed'))
}

const STANDARD_FIELDS = ['日期', '商品名称', '品类', '销量', '销售额', '单价']
const AUTO_MAP_KEYWORDS = {
  '日期': ['日期', '时间', 'date', 'Date', 'DATE', 'order_date', 'sale_date', '下单时间'],
  '商品名称': ['商品', '产品', '名称', 'product', 'Product', 'item', 'Item', '商品名', '品名'],
  '品类': ['品类', '分类', '类别', 'category', 'Category', '类型'],
  '销量': ['销量', '数量', 'quantity', 'Quantity', 'qty', 'QTY', '销售数量', '订单量'],
  '销售额': ['销售额', '金额', 'amount', 'Amount', 'revenue', 'Revenue', 'total', '总价', '收入'],
  '单价': ['单价', '价格', 'price', 'Price', 'unit_price', '售价']
}

const fieldMappings = ref(
  STANDARD_FIELDS.map(label => ({ label, column: '' }))
)

const previewColumns = computed(() => {
  if (!previewData.value.length) return []
  return Object.keys(previewData.value[0])
})

const getColumnWidth = (col) => {
  const widths = { '日期': 120, '品类': 100, '销量': 80, '销售额': 110, '单价': 80 }
  return widths[col] || undefined
}

const autoMapColumns = (columns) => {
  fieldMappings.value.forEach(field => {
    const keywords = AUTO_MAP_KEYWORDS[field.label] || []
    const matched = columns.find(col => {
      const lower = col.toLowerCase()
      return keywords.some(kw => lower === kw.toLowerCase() || lower.includes(kw.toLowerCase()))
    })
    field.column = matched || ''
  })
}

const handleFileChange = async (uploadFile) => {
  const formData = new FormData()
  formData.append('file', uploadFile.raw)
  try {
    const { data } = await axios.post('/api/data/upload', formData)
    uploadInfo.value = {
      temp_id: data.temp_id,
      filename: data.filename,
      row_count: data.row_count,
      columns: data.columns
    }
    previewData.value = data.preview
    autoMapColumns(data.columns)
    hasData.value = false
    ElMessage.success(`文件解析成功：${data.row_count} 行，${data.columns.length} 列`)
    await applyMapping()
  } catch (e) {
    const msg = e.response?.data?.detail || '文件上传失败'
    ElMessage.error(msg)
  }
}

const applyMapping = async () => {
  if (!uploadInfo.value) return

  const mapping = {}
  fieldMappings.value.forEach(f => {
    if (f.column) mapping[f.label] = f.column
  })

  if (!mapping['日期'] || !mapping['商品名称']) {
    ElMessage.warning('至少需要映射"日期"和"商品名称"字段')
    return
  }

  importing.value = true
  try {
    const { data } = await axios.post('/api/data/apply-mapping', {
      temp_id: uploadInfo.value.temp_id,
      mapping
    })
    hasData.value = true
    const { data: dbPreview } = await axios.get('/api/data/preview')
    previewData.value = dbPreview
    ElMessage.success(data.message)
    notifyDataChanged()
  } catch (e) {
    const msg = e.response?.data?.detail || '导入失败'
    ElMessage.error(msg)
  } finally {
    importing.value = false
  }
}

const generateSample = async () => {
  try {
    await axios.post('/api/data/sample')
    const { data: preview } = await axios.get('/api/data/preview')
    previewData.value = preview
    uploadInfo.value = {
      temp_id: null,
      filename: '样本数据',
      row_count: preview.length,
      columns: STANDARD_FIELDS
    }
    fieldMappings.value.forEach(f => { f.column = f.label })
    hasData.value = true
    ElMessage.success(`已生成并加载 ${preview.length} 条样本数据`)
    notifyDataChanged()
  } catch (e) {
    ElMessage.error('数据生成失败，请确认后端已启动')
  }
}

const clearData = async () => {
  try {
    await axios.delete('/api/data/clear')
    hasData.value = false
    uploadInfo.value = null
    previewData.value = []
    fieldMappings.value.forEach(f => { f.column = '' })
    ElMessage.success('数据已清空')
    notifyDataChanged()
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
.upload-info { display: flex; align-items: center; gap: 8px; padding: 10px 16px; background: var(--bg-hover); border-radius: 10px; font-size: 14px; color: var(--text-secondary); }
.upload-actions { display: flex; gap: 12px; }

.mapping-body { padding: 20px; display: flex; flex-wrap: wrap; gap: 16px; }
.mapping-item { display: flex; align-items: center; gap: 10px; }
.field-label { font-size: 14px; color: var(--text-tertiary); font-weight: 600; min-width: 70px; }
.mapping-footer { padding: 12px 20px 20px; display: flex; justify-content: flex-end; border-top: 1px solid var(--border-light); }

.preview-body { padding: 16px; overflow-x: auto; }

.empty-state { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 300px; }
.empty-title { font-size: 18px; font-weight: 700; color: var(--text-muted); margin: 16px 0 4px 0; }
.empty-desc { font-size: 14px; color: var(--text-placeholder); margin: 0; }
</style>
