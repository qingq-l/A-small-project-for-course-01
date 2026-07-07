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
          accept=".csv,.xlsx,.xls,.txt,.tsv"
        >
          <el-icon class="upload-icon"><UploadFilled /></el-icon>
          <div class="upload-text">
            将 CSV / Excel 文件拖拽至此，或 <em>点击浏览</em>
          </div>
          <div class="upload-hint">支持 .csv, .xlsx, .xls, .txt, .tsv 格式</div>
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
      <div class="mapping-alerts" v-if="mappingWarnings.length">
        <el-alert
          v-for="warning in mappingWarnings"
          :key="warning"
          :title="warning"
          type="warning"
          show-icon
          :closable="false"
        />
      </div>
      <div class="mapping-body">
        <div class="mapping-item" v-for="field in fieldMappings" :key="field.key">
          <div class="field-meta">
            <span class="field-label">{{ field.label }}</span>
            <el-tag size="small" :type="field.required ? 'danger' : 'info'" effect="plain">
              {{ field.required ? '必填' : '可选' }}
            </el-tag>
            <span class="field-desc">{{ field.description }}</span>
          </div>
          <el-select v-model="field.column" placeholder="选择对应列" size="small" clearable style="width: 180px;" @change="refreshMappingWarnings">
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

    <div class="quality-section premium-card" v-if="hasData && qualityReport">
      <div class="card-header">
        <el-icon><DataAnalysis /></el-icon>
        <span>数据质量评分</span>
        <el-tag size="small" :type="qualityTagType" style="margin-left: auto;">{{ qualityReport.level }}</el-tag>
      </div>
      <div class="quality-body">
        <div class="quality-score">
          <el-progress
            type="dashboard"
            :percentage="qualityReport.score"
            :color="qualityScoreColor"
            :width="120"
          />
          <div class="quality-score-desc">
            <div class="quality-score-title">{{ qualityReport.score }} 分</div>
            <div class="quality-score-sub">共 {{ qualityReport.total_records }} 条记录，发现 {{ qualityReport.issue_count }} 类问题</div>
          </div>
        </div>

        <div class="quality-checks">
          <div class="quality-check" v-for="check in qualityReport.checks" :key="check.name">
            <span>{{ check.name }}</span>
            <strong>{{ check.value }}</strong>
          </div>
        </div>

        <div class="quality-issues">
          <div class="quality-issue" v-for="issue in qualityReport.issues" :key="issue.title">
            <div class="issue-main">
              <el-tag size="small" :type="getSeverityType(issue.severity)">{{ severityTextMap[issue.severity] }}</el-tag>
              <span>{{ issue.title }}</span>
            </div>
            <div class="issue-meta">{{ issue.count }} 条，占比 {{ issue.ratio }}%</div>
            <div class="issue-suggestion">{{ issue.suggestion }}</div>
          </div>
          <div class="quality-ok" v-if="qualityReport.issues.length === 0">
            <el-icon><CircleCheck /></el-icon>
            <span>{{ qualityReport.suggestions[0] }}</span>
          </div>
        </div>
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
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const hasData = ref(false)
const importing = ref(false)
const uploadInfo = ref(null)
const previewData = ref([])
const qualityReport = ref(null)
const fieldDefinitions = ref([])
const fieldMappings = ref([])
const mappingWarnings = ref([])
const canImportMapping = ref(false)
let mappingCheckRequestId = 0

const notifyDataChanged = () => {
  window.dispatchEvent(new Event('data-changed'))
}

const resetFieldMappings = (fields = fieldDefinitions.value) => {
  fieldMappings.value = fields.map(field => ({ ...field, column: '' }))
}

const previewColumns = computed(() => {
  if (!previewData.value.length) return []
  return Object.keys(previewData.value[0])
})

const qualityScoreColor = computed(() => {
  const score = qualityReport.value?.score || 0
  if (score >= 90) return '#10b981'
  if (score >= 75) return '#409eff'
  if (score >= 60) return '#f59e0b'
  return '#f56c6c'
})

const qualityTagType = computed(() => {
  const score = qualityReport.value?.score || 0
  if (score >= 90) return 'success'
  if (score >= 75) return 'primary'
  if (score >= 60) return 'warning'
  return 'danger'
})

const severityTextMap = { high: '高', medium: '中', low: '低' }

const getSeverityType = (severity) => {
  if (severity === 'high') return 'danger'
  if (severity === 'medium') return 'warning'
  return 'info'
}

const getColumnWidth = (col) => {
  const widths = { '日期': 120, '品类': 100, '销量': 80, '销售额': 110, '单价': 80 }
  return widths[col] || undefined
}

const buildMappingPayload = () => {
  const mapping = {}
  fieldMappings.value.forEach(field => {
    if (field.column) mapping[field.key] = field.column
  })
  return mapping
}

const refreshMappingWarnings = async (preset = null) => {
  if (preset) {
    mappingWarnings.value = preset.mapping_warnings || []
    canImportMapping.value = Boolean(preset.can_import)
    return preset
  }

  const requestId = ++mappingCheckRequestId
  try {
    const { data } = await axios.post('/api/data/mapping-check', {
      mapping: buildMappingPayload()
    })
    if (requestId !== mappingCheckRequestId) {
      return data
    }
    mappingWarnings.value = data.mapping_warnings || []
    canImportMapping.value = Boolean(data.can_import)
    return data
  } catch (e) {
    if (requestId === mappingCheckRequestId) {
      mappingWarnings.value = ['字段映射校验失败，请稍后重试。']
      canImportMapping.value = false
    }
    return null
  }
}

const canApplyCurrentMapping = () => canImportMapping.value

const applySuggestedMapping = async ({
  suggestedMapping = {},
  columns = [],
  mappingFields = null,
  mappingWarnings: warnings = [],
  canImport = null
}) => {
  if (Array.isArray(mappingFields) && mappingFields.length) {
    fieldDefinitions.value = mappingFields
  }
  resetFieldMappings(fieldDefinitions.value)

  fieldMappings.value.forEach(field => {
    const suggested = suggestedMapping[field.label]
    field.column = columns.includes(suggested) ? suggested : ''
  })

  const hasPreset = Array.isArray(warnings) && typeof canImport === 'boolean'
  if (hasPreset) {
    await refreshMappingWarnings({
      mapping_warnings: warnings,
      can_import: canImport
    })
    return
  }
  await refreshMappingWarnings()
}

const applyDirectMapping = async (columns = []) => {
  resetFieldMappings(fieldDefinitions.value)
  fieldMappings.value.forEach(field => {
    field.column = columns.includes(field.label) ? field.label : ''
  })
  await refreshMappingWarnings()
}

const loadMappingMeta = async () => {
  const { data } = await axios.get('/api/data/mapping-meta')
  fieldDefinitions.value = data.mapping_fields || []
  resetFieldMappings(fieldDefinitions.value)
}

const fetchQuality = async () => {
  try {
    const { data } = await axios.get('/api/data/quality')
    qualityReport.value = data
  } catch (e) {
    qualityReport.value = null
  }
}

const loadExistingData = async () => {
  try {
    await loadMappingMeta()
    const { data: status } = await axios.get('/api/data/status')
    if (!status.loaded) return
    const { data: preview } = await axios.get('/api/data/preview')
    previewData.value = preview
    uploadInfo.value = {
      temp_id: null,
      filename: '当前数据库数据',
      row_count: status.total_records,
      columns: status.columns
    }
    await applyDirectMapping(status.columns || previewColumns.value)
    hasData.value = true
    await fetchQuality()
  } catch (e) {
    console.error('已有数据加载失败', e)
  }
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
    await applySuggestedMapping({
      suggestedMapping: data.suggested_mapping,
      columns: data.columns,
      mappingFields: data.mapping_fields,
      mappingWarnings: data.mapping_warnings,
      canImport: data.can_import ?? data.can_auto_import
    })
    hasData.value = false
    ElMessage.success(`文件解析成功：${data.row_count} 行，${data.columns.length} 列`)
    if (data.can_auto_import && canApplyCurrentMapping()) {
      await applyMapping()
    } else {
      ElMessage.warning('已完成预览和字段识别，请确认映射后手动导入')
    }
  } catch (e) {
    const msg = e.response?.data?.detail || '文件上传失败'
    ElMessage.error(msg)
  }
}

const applyMapping = async () => {
  if (!uploadInfo.value) return

  const mapping = buildMappingPayload()
  await refreshMappingWarnings()

  if (!canApplyCurrentMapping()) {
    ElMessage.warning('至少需要映射日期、商品名称、销量，并提供销售额或单价')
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
    await fetchQuality()
    mappingWarnings.value = data.skipped_count > 0 ? [`导入时跳过 ${data.skipped_count} 条无效或非销售记录。`] : []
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
    const { data: sampleResult } = await axios.post('/api/data/sample')
    const { data: preview } = await axios.get('/api/data/preview')
    previewData.value = preview
    const previewFieldColumns = preview.length ? Object.keys(preview[0]) : fieldDefinitions.value.map(field => field.label)
    uploadInfo.value = {
      temp_id: null,
      filename: '样本数据',
      row_count: sampleResult.count,
      columns: previewFieldColumns
    }
    await applyDirectMapping(previewFieldColumns)
    hasData.value = true
    await fetchQuality()
    ElMessage.success(`已生成并加载 ${sampleResult.count} 条样本数据`)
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
    qualityReport.value = null
    resetFieldMappings()
    mappingWarnings.value = []
    canImportMapping.value = false
    ElMessage.success('数据已清空')
    notifyDataChanged()
  } catch (e) {
    ElMessage.error('清空失败')
  }
}

onMounted(loadExistingData)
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

.mapping-alerts { padding: 14px 20px 0; display: flex; flex-direction: column; gap: 8px; }
.mapping-body { padding: 20px; display: flex; flex-wrap: wrap; gap: 16px; }
.mapping-item { display: flex; align-items: center; gap: 12px; padding: 12px; background: var(--bg-hover); border: 1px solid var(--border-light); border-radius: 12px; }
.field-meta { display: grid; grid-template-columns: auto auto; align-items: center; gap: 4px 8px; min-width: 220px; }
.field-label { font-size: 14px; color: var(--text-tertiary); font-weight: 700; }
.field-desc { grid-column: 1 / -1; font-size: 12px; color: var(--text-muted); line-height: 1.5; }
.mapping-footer { padding: 12px 20px 20px; display: flex; justify-content: flex-end; border-top: 1px solid var(--border-light); }

.quality-body { padding: 20px; display: grid; grid-template-columns: 280px 1fr 1.4fr; gap: 18px; align-items: stretch; }
.quality-score { display: flex; align-items: center; gap: 14px; padding: 14px; background: var(--bg-hover); border: 1px solid var(--border-light); border-radius: 12px; }
.quality-score-title { font-size: 22px; font-weight: 800; color: var(--text-primary); margin-bottom: 4px; }
.quality-score-sub { font-size: 12px; line-height: 1.6; color: var(--text-muted); }
.quality-checks { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
.quality-check { display: flex; flex-direction: column; justify-content: center; gap: 6px; padding: 12px 14px; background: var(--bg-hover); border: 1px solid var(--border-light); border-radius: 10px; }
.quality-check span { font-size: 12px; color: var(--text-muted); }
.quality-check strong { font-size: 16px; color: var(--text-primary); }
.quality-issues { max-height: 190px; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; }
.quality-issues::-webkit-scrollbar { width: 3px; }
.quality-issues::-webkit-scrollbar-thumb { background: rgba(0,0,0,0.08); border-radius: 3px; }
.quality-issue { padding: 10px 12px; border: 1px solid var(--border-light); border-radius: 10px; background: var(--bg-card-solid); }
.issue-main { display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 700; color: var(--text-secondary); }
.issue-meta { font-size: 12px; color: var(--text-placeholder); margin-top: 5px; }
.issue-suggestion { font-size: 12px; color: var(--text-muted); line-height: 1.6; margin-top: 4px; }
.quality-ok { display: flex; align-items: center; gap: 8px; justify-content: center; height: 100%; min-height: 120px; color: #10b981; font-size: 14px; background: rgba(16,185,129,0.08); border-radius: 10px; border: 1px solid rgba(16,185,129,0.16); }

.preview-body { padding: 16px; overflow-x: auto; }

.empty-state { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 300px; }
.empty-title { font-size: 18px; font-weight: 700; color: var(--text-muted); margin: 16px 0 4px 0; }
.empty-desc { font-size: 14px; color: var(--text-placeholder); margin: 0; }
</style>
