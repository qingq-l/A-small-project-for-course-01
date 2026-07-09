<template>
  <div class="report-preview">
    <div v-if="loading" class="report-loading">
      <el-icon class="is-loading" :size="24"><Loading /></el-icon>
      <span>报告生成中...</span>
    </div>

    <div v-else ref="reportRef" class="report-content">
      <div class="report-header">
        <h1 class="report-title">{{ reportTitle }}</h1>
        <div class="report-meta">
          <span>生成时间：{{ now }}</span>
          <span>数据来源：热销产品销售数据库</span>
        </div>
      </div>

      <div class="report-divider"></div>

      <template v-if="templateType === 'monthly'">
        <section class="report-section">
          <h2 class="section-title">一、核心指标概览</h2>
          <div class="metrics-grid">
            <div class="metric-item" v-for="m in metrics" :key="m.label">
              <div class="metric-label">{{ m.label }}</div>
              <div class="metric-value">{{ m.value }}</div>
              <div class="metric-change" :class="m.trend">{{ m.change }}</div>
            </div>
          </div>
        </section>

        <section class="report-section">
          <h2 class="section-title">二、销售趋势分析</h2>
          <p class="section-desc">按文件时间跨度自动选择粒度的销售额与订单数变化趋势</p>
          <div class="chart-container">
            <EChart :option="trendOption" />
          </div>
        </section>

        <section class="report-section">
          <h2 class="section-title">三、品类销售占比</h2>
          <p class="section-desc">各品类销售额在总体中的占比</p>
          <div class="chart-container">
            <EChart :option="pieOption" />
          </div>
        </section>

        <section class="report-section">
          <h2 class="section-title">四、热销商品排行</h2>
          <table class="report-table">
            <thead>
              <tr><th>排名</th><th>商品名称</th><th>销量（件）</th><th>占比</th></tr>
            </thead>
            <tbody>
              <tr v-for="(item, i) in topProducts" :key="item.name">
                <td class="rank-cell" :class="{ 'top-3': i < 3 }">{{ i + 1 }}</td>
                <td>{{ item.name }}</td>
                <td>{{ item.sales }}</td>
                <td>{{ totalSales ? ((item.sales / totalSales) * 100).toFixed(1) + '%' : '-' }}</td>
              </tr>
            </tbody>
          </table>
        </section>
      </template>

      <template v-else-if="templateType === 'product'">
        <section class="report-section">
          <h2 class="section-title">一、商品销售排行</h2>
          <p class="section-desc">按销量排序的商品 Top10</p>
          <div class="chart-container">
            <EChart :option="barOption" />
          </div>
        </section>

        <section class="report-section">
          <h2 class="section-title">二、品类结构分析</h2>
          <div class="chart-container">
            <EChart :option="pieOption" />
          </div>
        </section>

        <section class="report-section">
          <h2 class="section-title">三、样本窗口销售明细</h2>
          <table class="report-table">
            <thead>
              <tr><th>日期</th><th>商品</th><th>品类</th><th>销量</th><th>销售额</th></tr>
            </thead>
            <tbody>
              <tr v-for="(row, i) in tableData" :key="i">
                <td>{{ row.date }}</td>
                <td>{{ row.product }}</td>
                <td>{{ row.category }}</td>
                <td>{{ row.quantity }}</td>
                <td>{{ row.amount }}</td>
              </tr>
            </tbody>
          </table>
        </section>
      </template>

      <template v-else-if="templateType === 'custom'">
        <section class="report-section">
          <h2 class="section-title">对话分析报告</h2>
          <p class="section-desc">基于与数据分析助手的对话记录生成</p>
        </section>

        <section class="report-section">
          <h2 class="section-title">对话记录</h2>
          <div class="chat-record">
            <div
              v-for="msg in sessionMessages"
              :key="msg.id"
              :class="['record-row', msg.role === 'user' ? 'is-user' : 'is-ai']"
            >
              <div class="record-role">{{ msg.role === 'user' ? '用户' : '分析助手' }}</div>
              <div class="record-content">
                <template v-if="msg.msg_type === 'chart' && msg.chart_data">
                  <div class="record-chart-title">{{ msg.chart_title || '数据图表' }}</div>
                  <div class="chart-container chart-small">
                    <EChart :option="msg.chart_data" />
                  </div>
                </template>
                <template v-else-if="msg.msg_type === 'agent' && msg.chart_data?.events">
                  <div class="assistant-report">
                    <div class="assistant-report-title">经营分析助理</div>
                    <div
                      v-for="(block, blockIndex) in getAssistantReportBlocks(msg)"
                      :key="`assistant-report-${msg.id}-${blockIndex}`"
                      :class="['assistant-block', `assistant-block-${block.type}`]"
                    >
                      <template v-if="block.type === 'text'">
                        <div class="assistant-block-title" v-if="block.title">{{ block.title }}</div>
                        <p class="assistant-block-text">{{ block.content }}</p>
                      </template>
                      <template v-else-if="block.type === 'chart'">
                        <div class="assistant-block-title">{{ block.title || '分析图表' }}</div>
                        <div class="chart-container chart-small">
                          <EChart :option="block.option" />
                        </div>
                      </template>
                      <template v-else-if="block.type === 'final'">
                        <div class="assistant-final-title">综合建议</div>
                        <p class="assistant-block-text">{{ block.content }}</p>
                      </template>
                    </div>
                  </div>
                </template>
                <template v-else>{{ msg.content }}</template>
              </div>
            </div>
          </div>
        </section>

        <section class="report-section" v-if="hasChartMessages">
          <h2 class="section-title">分析图表汇总</h2>
          <div class="charts-grid">
            <div v-for="(item, index) in chartMessages" :key="`chart-summary-${index}`" class="chart-grid-item">
              <div class="chart-grid-title">{{ item.title }}</div>
              <div class="chart-container chart-small">
                <EChart :option="item.option" />
              </div>
            </div>
          </div>
        </section>
      </template>

      <div class="report-divider"></div>
      <div class="report-footer">
        <span>热销产品销售数据统计分析报告</span>
        <span>— 本报告由系统自动生成 —</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, nextTick } from 'vue'
import axios from 'axios'
import EChart from './EChart.vue'

const props = defineProps({
  templateType: { type: String, required: true },
  sessionMessages: { type: Array, default: () => [] }
})

const reportRef = ref(null)
const loading = ref(false)
const metrics = ref([])
const trendData = ref({ dates: [], sales: [], orders: [] })
const categoryData = ref([])
const topProducts = ref([])
const tableData = ref([])

const reportTitleMap = {
  monthly: '月度销售总结报告',
  product: '商品分析报告',
  custom: '自定义分析报告'
}
const reportTitle = computed(() => reportTitleMap[props.templateType] || '分析报告')

const now = computed(() => {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
})

const totalSales = computed(() => topProducts.value.reduce((s, p) => s + p.sales, 0))

const chartMessages = computed(() => {
  const items = []
  for (const msg of props.sessionMessages) {
    if (msg.msg_type === 'chart' && msg.chart_data) {
      items.push({ title: msg.chart_title || '数据图表', option: msg.chart_data })
    }
    if (msg.msg_type === 'agent' && msg.chart_data?.events) {
      for (const block of getAssistantReportBlocks(msg)) {
        if (block.type === 'chart') {
          items.push({ title: block.title || '分析图表', option: block.option })
        }
      }
    }
  }
  return items
})
const hasChartMessages = computed(() => chartMessages.value.length > 0)

const getAssistantReportBlocks = (msg) => {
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

const trendOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  legend: { data: ['销售额', '订单数'], bottom: 0, textStyle: { fontSize: 11 } },
  grid: { left: 50, right: 15, top: 15, bottom: 42 },
  xAxis: { type: 'category', data: trendData.value.dates, axisLabel: { fontSize: 11, hideOverlap: true } },
  yAxis: { type: 'value', axisLabel: { fontSize: 11 } },
  series: [
    { name: '销售额', type: 'line', smooth: true, data: trendData.value.sales, lineStyle: { width: 2, color: '#409eff' }, itemStyle: { color: '#409eff' }, areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: 'rgba(64,158,255,0.2)' }, { offset: 1, color: 'rgba(64,158,255,0)' }] } } },
    { name: '订单数', type: 'line', smooth: true, data: trendData.value.orders, lineStyle: { width: 2, color: '#722ed1', type: 'dashed' }, itemStyle: { color: '#722ed1' } }
  ]
}))

const pieOption = computed(() => ({
  tooltip: { trigger: 'item', formatter: '{b}: ¥{c} ({d}%)' },
  legend: { bottom: 0, textStyle: { fontSize: 11 } },
  color: ['#409eff', '#10b981', '#f59e0b', '#722ed1', '#ef4444'],
  series: [{
    type: 'pie', radius: ['35%', '60%'], center: ['50%', '42%'],
    itemStyle: { borderRadius: 4, borderColor: '#fff', borderWidth: 2 },
    label: { formatter: '{b}\n{d}%', fontSize: 11 },
    data: categoryData.value
  }]
}))

const barOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  grid: { left: 100, right: 20, top: 10, bottom: 20 },
  xAxis: { type: 'value', axisLabel: { fontSize: 11 } },
  yAxis: { type: 'category', data: [...topProducts.value].reverse().map(p => p.name), axisLabel: { fontSize: 11 } },
  series: [{
    type: 'bar', data: [...topProducts.value].reverse().map(p => p.sales),
    itemStyle: { borderRadius: [0, 4, 4, 0], color: { type: 'linear', x: 0, y: 0, x2: 1, y2: 0, colorStops: [{ offset: 0, color: '#409eff' }, { offset: 1, color: '#722ed1' }] } },
    barWidth: 16
  }]
}))

const fetchData = async () => {
  if (props.templateType === 'custom') return
  loading.value = true
  try {
    const requests = [
      axios.get('/api/dashboard/top10'),
      axios.get('/api/dashboard/category')
    ]
    if (props.templateType === 'monthly') {
      requests.push(
        axios.get('/api/dashboard/metrics'),
        axios.get('/api/dashboard/trend')
      )
    }
    if (props.templateType === 'product') {
      requests.push(axios.get('/api/dashboard/table?limit=30'))
    }

    const results = await Promise.all(requests)
    topProducts.value = results[0].data
    categoryData.value = results[1].data

    if (props.templateType === 'monthly') {
      metrics.value = results[2].data
      trendData.value = results[3].data
    }
    if (props.templateType === 'product') {
      tableData.value = results[2].data
    }
  } catch (e) {
    console.error('报告数据加载失败', e)
  }
  loading.value = false
  await nextTick()
}

onMounted(fetchData)
watch(() => props.templateType, fetchData)

defineExpose({ reportRef })
</script>

<style scoped>
.report-preview { padding: 16px; }

.report-loading { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; padding: 60px 0; color: var(--text-placeholder); font-size: 14px; }

.report-content { background: var(--bg-card-solid); border-radius: 12px; padding: 40px 32px; box-shadow: var(--shadow-card); transition: background 0.3s; }

.report-header { text-align: center; margin-bottom: 24px; }
.report-title { font-size: 22px; font-weight: 800; color: var(--text-primary); margin: 0 0 12px 0; }
.report-meta { display: flex; justify-content: center; gap: 24px; font-size: 12px; color: var(--text-placeholder); }

.report-divider { height: 1px; background: linear-gradient(90deg, transparent, var(--border-color), transparent); margin: 24px 0; }

.report-section { margin-bottom: 28px; }
.section-title { font-size: 16px; font-weight: 700; color: var(--text-primary); margin: 0 0 8px 0; padding-left: 12px; border-left: 3px solid #409eff; }
.section-desc { font-size: 13px; color: var(--text-muted); margin: 0 0 16px 0; padding-left: 15px; }

.metrics-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 12px; }
.metric-item { text-align: center; padding: 16px 12px; background: var(--bg-hover); border-radius: 8px; border: 1px solid var(--border-light); }
.metric-label { font-size: 12px; color: var(--text-muted); margin-bottom: 6px; }
.metric-value { font-size: 18px; font-weight: 800; color: var(--text-primary); }
.metric-change { font-size: 12px; font-weight: 600; margin-top: 4px; }
.metric-change.up { color: #10b981; }
.metric-change.down { color: #f56c6c; }

.chart-container { width: 100%; height: 240px; }
.chart-small { height: 180px; }

.report-table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 12px; }
.report-table th { background: var(--table-header-bg); padding: 10px 12px; text-align: left; font-weight: 600; color: var(--text-tertiary); border-bottom: 2px solid var(--border-color); }
.report-table td { padding: 8px 12px; border-bottom: 1px solid var(--table-border); color: var(--text-secondary); }
.report-table tr:hover td { background: var(--table-hover-bg); }
.rank-cell { font-weight: 700; color: var(--text-placeholder); width: 50px; }
.rank-cell.top-3 { color: #409eff; }

.chat-record { display: flex; flex-direction: column; gap: 16px; margin-top: 12px; }
.record-row { display: flex; gap: 12px; }
.record-role { flex-shrink: 0; width: 60px; font-size: 12px; font-weight: 700; padding-top: 4px; text-align: right; }
.is-user .record-role { color: #409eff; }
.is-ai .record-role { color: #10b981; }
.record-content { flex: 1; font-size: 13px; line-height: 1.7; color: var(--text-secondary); white-space: pre-wrap; }
.record-chart-title { font-size: 13px; font-weight: 600; color: var(--text-primary); margin-bottom: 8px; }
.assistant-report { display: flex; flex-direction: column; gap: 12px; white-space: normal; }
.assistant-report-title { font-size: 14px; font-weight: 800; color: var(--text-primary); padding-bottom: 8px; border-bottom: 1px solid var(--border-light); }
.assistant-block { break-inside: avoid; page-break-inside: avoid; }
.assistant-block-text { margin: 0; font-size: 13px; line-height: 1.8; color: var(--text-secondary); white-space: pre-wrap; }
.assistant-block-title { font-size: 13px; font-weight: 700; color: var(--text-primary); margin-bottom: 6px; }
.assistant-block-chart { background: var(--bg-hover); border: 1px solid var(--border-light); border-radius: 8px; padding: 10px; }
.assistant-block-final { background: var(--bg-hover); border: 1px solid var(--border-light); border-radius: 8px; padding: 12px; }
.assistant-final-title { font-size: 13px; font-weight: 800; color: var(--text-primary); margin-bottom: 6px; }

.charts-grid { display: grid; grid-template-columns: 1fr; gap: 20px; margin-top: 12px; }
.chart-grid-item { background: var(--bg-hover); border-radius: 8px; padding: 12px; border: 1px solid var(--border-light); }
.chart-grid-title { font-size: 13px; font-weight: 600; color: var(--text-primary); margin-bottom: 8px; }

.report-footer { text-align: center; font-size: 12px; color: var(--text-placeholder); display: flex; flex-direction: column; gap: 4px; padding-top: 8px; }
</style>
