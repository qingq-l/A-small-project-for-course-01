<template>
  <div class="dashboard-view">
    <div class="metrics-row">
      <div class="metric-card premium-card" v-for="metric in metricIcons" :key="metric.label">
        <div class="metric-icon" :style="{ background: metric.bgColor }">
          <el-icon :size="24" :color="metric.color"><component :is="metric.icon" /></el-icon>
        </div>
        <div class="metric-info">
          <div class="metric-value">{{ metric.value }}</div>
          <div class="metric-label">{{ metric.label }}</div>
        </div>
        <div class="metric-change" :class="metric.trend">
          {{ metric.change }}
        </div>
      </div>
    </div>

    <div class="charts-row">
      <div class="chart-card premium-card trend-chart">
        <div class="card-header">
          <el-icon><TrendCharts /></el-icon>
          <span>销售额趋势（全文件，{{ trendData.granularity_label || '自动粒度' }}）</span>
          <div class="header-actions">
            <el-tag size="small" effect="plain">截至 {{ dataAsOfText }}</el-tag>
          </div>
        </div>
        <div class="chart-body">
          <EChart :option="trendOption" />
        </div>
      </div>

      <div class="chart-card premium-card pie-chart">
        <div class="card-header">
          <el-icon><PieChart /></el-icon>
          <span>品类销售占比</span>
        </div>
        <div class="chart-body">
          <EChart :option="pieOption" />
        </div>
      </div>
    </div>

    <div class="forecast-row">
      <div class="forecast-chart premium-card">
        <div class="card-header">
          <el-icon><DataLine /></el-icon>
          <span>样本后续 {{ forecastSummary.horizon }}{{ forecastSummary.horizon_unit || '期' }}销售模拟预测</span>
          <el-tag size="small" type="warning" effect="plain" style="margin-left: auto;">
            {{ forecastSummary.confidence }}可信度
          </el-tag>
        </div>
        <div class="chart-body">
          <EChart :option="forecastOption" />
        </div>
      </div>

      <div class="forecast-summary premium-card">
        <div class="card-header">
          <el-icon><Aim /></el-icon>
          <span>预测结论</span>
        </div>
        <div class="forecast-summary-body">
          <div class="forecast-main-value">¥{{ formatNumber(forecastSummary.predicted_total) }}</div>
          <div class="forecast-main-label">按{{ forecastSummary.granularity_label || '自动粒度' }}从样本最新日期后推 {{ forecastSummary.horizon }}{{ forecastSummary.horizon_unit || '期' }}</div>
          <div class="forecast-insights">
            <div class="forecast-insight">
              <span>预计单周期</span>
              <strong>¥{{ formatNumber(forecastSummary.period_average ?? forecastSummary.daily_average) }}</strong>
            </div>
            <div class="forecast-insight">
              <span>趋势方向</span>
              <strong :class="forecastSummary.trend">{{ trendTextMap[forecastSummary.trend] || '平稳' }}</strong>
            </div>
            <div class="forecast-insight">
              <span>模型说明</span>
              <strong>趋势+均值</strong>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="bottom-row">
      <div class="rank-card premium-card">
        <div class="card-header">
          <el-icon><Trophy /></el-icon>
          <span>热销 Top10</span>
        </div>
        <div class="rank-list-wrapper">
          <div class="rank-list" ref="rankListRef">
            <div class="rank-item" v-for="(item, index) in displayProducts" :key="item.name + index">
              <span class="rank-index" :class="{ 'top-3': item.rank <= 3 }">{{ item.rank }}</span>
              <span class="rank-name">{{ item.name }}</span>
              <div class="rank-bar-wrapper">
                <div class="rank-bar" :style="{ width: item.percent + '%', background: item.rank <= 3 ? 'linear-gradient(90deg, #409eff, #722ed1)' : '#e2e8f0' }"></div>
              </div>
              <span class="rank-sales">{{ item.sales }} 件</span>
            </div>
          </div>
        </div>
      </div>

      <div class="table-card premium-card">
        <div class="card-header">
          <el-icon><Grid /></el-icon>
          <span>样本记录明细</span>
          <el-tag size="small" effect="plain" style="margin-left: auto;">最新 20 条</el-tag>
        </div>
        <div class="table-body">
          <el-table :data="tableData" stripe size="small" max-height="280" style="width: 100%" :default-sort="{ prop: 'quantity', order: 'descending' }">
            <el-table-column prop="date" label="日期" width="110" />
            <el-table-column prop="product" label="商品" min-width="130" />
            <el-table-column prop="category" label="品类" width="90" />
            <el-table-column prop="quantity" label="销量" width="70" sortable />
            <el-table-column prop="amount" label="销售额" width="100" sortable :sort-method="(a, b) => a.raw_amount - b.raw_amount" />
          </el-table>
        </div>
      </div>
    </div>

    <div class="abc-row">
      <div class="abc-chart premium-card">
        <div class="card-header">
          <el-icon><Histogram /></el-icon>
          <span>商品贡献 ABC / 帕累托分析</span>
          <el-tag size="small" effect="plain" style="margin-left: auto;" v-if="abcData.total_products">
            {{ abcDisplayText }}
          </el-tag>
        </div>
        <div class="chart-body">
          <EChart :option="paretoOption" />
        </div>
      </div>

      <div class="abc-summary premium-card">
        <div class="card-header">
          <el-icon><DataAnalysis /></el-icon>
          <span>经营分层建议</span>
        </div>
        <div class="abc-summary-body">
          <div class="abc-levels">
            <div
              :class="['abc-level', 'level-a', { active: activeAbcLevel === 'A' }]"
              role="button"
              @click="activeAbcLevel = 'A'"
            >
              <span class="level-name">A 类</span>
              <strong>{{ abcData.summary.A || 0 }}</strong>
              <span>核心贡献</span>
            </div>
            <div
              :class="['abc-level', 'level-b', { active: activeAbcLevel === 'B' }]"
              role="button"
              @click="activeAbcLevel = 'B'"
            >
              <span class="level-name">B 类</span>
              <strong>{{ abcData.summary.B || 0 }}</strong>
              <span>潜力培育</span>
            </div>
            <div
              :class="['abc-level', 'level-c', { active: activeAbcLevel === 'C' }]"
              role="button"
              @click="activeAbcLevel = 'C'"
            >
              <span class="level-name">C 类</span>
              <strong>{{ abcData.summary.C || 0 }}</strong>
              <span>动销优化</span>
            </div>
          </div>

          <div class="abc-filter-header">
            <span>{{ activeAbcLevel }} 类商品明细</span>
            <el-tag size="small" :type="getLevelTagType(activeAbcLevel)" effect="plain">
              展示 {{ abcFilteredItems.length }} / {{ abcActiveTotal }} 项
            </el-tag>
          </div>

          <div class="abc-products">
            <div class="abc-product" v-for="item in abcFilteredItems" :key="`${item.level}-${item.raw_product || item.product}`">
              <div class="abc-product-main">
                <el-tag size="small" :type="getLevelTagType(item.level)">{{ item.level }}</el-tag>
                <span>{{ item.product }}</span>
              </div>
              <div class="abc-product-stats">
                <span>{{ item.category || '未分类' }}</span>
                <span>¥{{ formatNumber(item.amount) }}</span>
                <span>{{ item.quantity || 0 }} 件</span>
              </div>
              <div class="abc-product-meta">
                <span>贡献 {{ item.contribution_rate }}%</span>
                <span>累计 {{ item.cumulative_rate }}%</span>
              </div>
            </div>
            <div class="abc-empty" v-if="abcFilteredItems.length === 0">暂无 {{ activeAbcLevel }} 类商品明细</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import axios from 'axios'
import EChart from '../components/EChart.vue'

const metrics = ref([])
const dataStatus = ref({ latest_date: null, total_records: 0 })
const trendData = ref({ dates: [], sales: [], orders: [], granularity_label: '自动粒度' })
const categoryData = ref([])
const topProducts = ref([])
const tableData = ref([])
const abcData = ref({ items: [], level_items: { A: [], B: [], C: [] }, summary: { A: 0, B: 0, C: 0 }, product_names: [], amounts: [], cumulative_rates: [], display_rule: '', display_core_count: 0 })
const activeAbcLevel = ref('A')
const forecastData = ref({
  combined_dates: [],
  actual_series: [],
  forecast_series: [],
  summary: { horizon: 0, horizon_unit: '期', predicted_total: 0, period_average: 0, daily_average: 0, trend: 'flat', confidence: '低', granularity_label: '自动粒度' }
})

const iconMap = { '总销售额': 'Money', '总销量': 'ShoppingCart', '平均单价': 'PriceTag', '订单数': 'Tickets' }
const colorMap = { '总销售额': '#409eff', '总销量': '#10b981', '平均单价': '#722ed1', '订单数': '#f59e0b' }

const metricIcons = computed(() =>
  metrics.value.map(m => ({
    ...m,
    icon: iconMap[m.label] || 'DataLine',
    color: colorMap[m.label] || '#409eff',
    bgColor: (colorMap[m.label] || '#409eff') + '1a'
  }))
)

const trendOption = computed(() => ({
  tooltip: { trigger: 'axis', backgroundColor: 'rgba(255,255,255,0.96)', borderColor: '#e2e8f0', textStyle: { color: '#1d2129', fontSize: 12 } },
  legend: { data: ['销售额', '订单数'], bottom: 0, textStyle: { color: '#64748b', fontSize: 11 }, itemWidth: 16, itemHeight: 8 },
  grid: { left: 50, right: 15, top: 15, bottom: 36 },
  xAxis: { type: 'category', data: trendData.value.dates, axisLine: { lineStyle: { color: '#e2e8f0' } }, axisLabel: { color: '#94a3b8', fontSize: 11 } },
  yAxis: [
    { type: 'value', name: '销售额', axisLine: { show: false }, splitLine: { lineStyle: { color: '#f1f5f9' } }, axisLabel: { color: '#94a3b8', formatter: v => v >= 10000 ? (v / 10000).toFixed(1) + 'w' : v } },
    { type: 'value', name: '订单数', axisLine: { show: false }, splitLine: { show: false }, axisLabel: { color: '#94a3b8' } }
  ],
  series: [
    { name: '销售额', type: 'line', smooth: true, data: trendData.value.sales, lineStyle: { width: 3, color: '#409eff' }, itemStyle: { color: '#409eff' }, areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: 'rgba(64,158,255,0.25)' }, { offset: 1, color: 'rgba(64,158,255,0.02)' }] } }, symbol: 'circle', symbolSize: 6 },
    { name: '订单数', type: 'line', smooth: true, yAxisIndex: 1, data: trendData.value.orders, lineStyle: { width: 2, color: '#722ed1', type: 'dashed' }, itemStyle: { color: '#722ed1' }, symbol: 'circle', symbolSize: 4 }
  ]
}))

const pieOption = computed(() => ({
  tooltip: { trigger: 'item', backgroundColor: 'rgba(255,255,255,0.96)', borderColor: '#e2e8f0', textStyle: { color: '#1d2129', fontSize: 12 }, formatter: '{b}: ¥{c} ({d}%)' },
  legend: { bottom: 0, textStyle: { color: '#64748b', fontSize: 11 }, itemWidth: 12, itemHeight: 12, itemGap: 12 },
  color: ['#409eff', '#10b981', '#f59e0b', '#722ed1', '#ef4444'],
  series: [{ type: 'pie', radius: ['38%', '62%'], center: ['50%', '42%'], avoidLabelOverlap: true, itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 }, label: { show: true, formatter: '{d}%', fontSize: 11, color: '#475569' }, emphasis: { label: { show: true, fontSize: 13, fontWeight: 'bold' }, itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,0,0,0.15)' } }, data: categoryData.value }]
}))

const forecastOption = computed(() => ({
  tooltip: { trigger: 'axis', backgroundColor: 'rgba(255,255,255,0.96)', borderColor: '#e2e8f0', textStyle: { color: '#1d2129', fontSize: 12 } },
  legend: { data: ['历史销售额', '预测销售额'], bottom: 4, textStyle: { color: '#64748b', fontSize: 11 } },
  grid: { left: 56, right: 18, top: 18, bottom: 78 },
  xAxis: {
    type: 'category',
    data: forecastData.value.combined_dates,
    axisLine: { lineStyle: { color: '#e2e8f0' } },
    axisLabel: { color: '#94a3b8', fontSize: 10, rotate: 35, margin: 14, hideOverlap: true }
  },
  yAxis: {
    type: 'value',
    axisLine: { show: false },
    splitLine: { lineStyle: { color: '#f1f5f9' } },
    axisLabel: { color: '#94a3b8', formatter: v => v >= 10000 ? (v / 10000).toFixed(1) + 'w' : v }
  },
  series: [
    { name: '历史销售额', type: 'line', smooth: true, data: forecastData.value.actual_series, lineStyle: { width: 3, color: '#409eff' }, itemStyle: { color: '#409eff' }, symbol: 'circle', symbolSize: 5 },
    { name: '预测销售额', type: 'line', smooth: true, data: forecastData.value.forecast_series, lineStyle: { width: 3, color: '#f59e0b', type: 'dashed' }, itemStyle: { color: '#f59e0b' }, symbol: 'circle', symbolSize: 5 }
  ]
}))

const paretoOption = computed(() => ({
  tooltip: { trigger: 'axis', backgroundColor: 'rgba(255,255,255,0.96)', borderColor: '#e2e8f0', textStyle: { color: '#1d2129', fontSize: 12 } },
  legend: { data: ['销售额', '累计占比'], bottom: 4, textStyle: { color: '#64748b', fontSize: 11 } },
  grid: { left: 56, right: 48, top: 18, bottom: 96 },
  xAxis: {
    type: 'category',
    data: abcData.value.product_names,
    axisLine: { lineStyle: { color: '#e2e8f0' } },
    axisLabel: {
      color: '#94a3b8',
      fontSize: 10,
      rotate: 45,
      margin: 16,
      interval: 0,
      hideOverlap: true,
      formatter: value => value && value.length > 8 ? `${value.slice(0, 8)}...` : value
    }
  },
  yAxis: [
    { type: 'value', name: '销售额', axisLine: { show: false }, splitLine: { lineStyle: { color: '#f1f5f9' } }, axisLabel: { color: '#94a3b8', formatter: v => v >= 10000 ? (v / 10000).toFixed(1) + 'w' : v } },
    { type: 'value', name: '累计占比', min: 0, max: 100, axisLine: { show: false }, splitLine: { show: false }, axisLabel: { color: '#94a3b8', formatter: '{value}%' } }
  ],
  series: [
    { name: '销售额', type: 'bar', data: abcData.value.amounts, itemStyle: { color: '#409eff', borderRadius: [4, 4, 0, 0] }, barWidth: 12 },
    { name: '累计占比', type: 'line', yAxisIndex: 1, data: abcData.value.cumulative_rates, smooth: true, symbol: 'circle', symbolSize: 5, lineStyle: { width: 3, color: '#f59e0b' }, itemStyle: { color: '#f59e0b' } }
  ]
}))

const maxSales = computed(() => topProducts.value.length ? topProducts.value[0].sales : 1)
const displayProducts = computed(() =>
  topProducts.value.map((item, index) => ({
    ...item, rank: index + 1,
    percent: Math.round((item.sales / maxSales.value) * 100)
  }))
)

const abcLevelItems = computed(() => abcData.value.level_items?.[activeAbcLevel.value] || abcData.value.items.filter(item => item.level === activeAbcLevel.value))
const abcFilteredItems = computed(() => abcLevelItems.value)
const abcActiveTotal = computed(() => abcData.value.summary?.[activeAbcLevel.value] || 0)
const forecastSummary = computed(() => forecastData.value.summary)
const trendTextMap = { up: '上升', down: '下降', flat: '平稳' }
const dataAsOfText = computed(() => dataStatus.value.latest_date || '数据最新日期')
const abcDisplayText = computed(() => `核心商品视图 ${abcData.value.display_core_count || abcData.value.product_names.length} 项`)

const formatNumber = (value) => Number(value || 0).toLocaleString('zh-CN', { maximumFractionDigits: 0 })

const getLevelTagType = (level) => {
  if (level === 'A') return 'success'
  if (level === 'B') return 'warning'
  return 'info'
}

let scrollTimer = null
const rankListRef = ref(null)

const fetchAll = async () => {
  try {
    const [statusRes, metricsRes, trendRes, catRes, topRes, tableRes, abcRes, forecastRes] = await Promise.all([
      axios.get('/api/data/status'),
      axios.get('/api/dashboard/metrics'),
      axios.get('/api/dashboard/trend'),
      axios.get('/api/dashboard/category'),
      axios.get('/api/dashboard/top10'),
      axios.get('/api/dashboard/table'),
      axios.get('/api/dashboard/abc?chart_limit=40&item_limit=180'),
      axios.get('/api/dashboard/forecast')
    ])
    dataStatus.value = statusRes.data
    metrics.value = metricsRes.data
    trendData.value = trendRes.data
    categoryData.value = catRes.data
    topProducts.value = topRes.data
    tableData.value = tableRes.data
    abcData.value = abcRes.data
    forecastData.value = forecastRes.data
  } catch (e) {
    console.error('看板数据加载失败', e)
  }
}

const onDataChanged = () => fetchAll()

onMounted(() => {
  fetchAll()
  window.addEventListener('data-changed', onDataChanged)
})

onUnmounted(() => {
  if (scrollTimer) clearInterval(scrollTimer)
  window.removeEventListener('data-changed', onDataChanged)
})
</script>

<style scoped>
.dashboard-view { height: 100%; display: flex; flex-direction: column; gap: 20px; overflow-y: auto; }
.dashboard-view::-webkit-scrollbar { width: 6px; }
.dashboard-view::-webkit-scrollbar-thumb { background: var(--border-color); border-radius: 3px; }

.premium-card { background: var(--bg-card); backdrop-filter: blur(10px); border-radius: 16px; box-shadow: var(--shadow-card); transition: background 0.3s; }

.metrics-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; flex-shrink: 0; }
.metric-card { display: flex; align-items: center; padding: 20px; gap: 14px; transition: all 0.2s; }
.metric-card:hover { transform: translateY(-2px); box-shadow: var(--shadow-hover); }
.metric-icon { width: 48px; height: 48px; border-radius: 12px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.metric-info { flex: 1; }
.metric-value { font-size: 22px; font-weight: 800; color: var(--text-primary); }
.metric-label { font-size: 13px; color: var(--text-muted); margin-top: 2px; }
.metric-change { font-size: 13px; font-weight: 600; padding: 4px 8px; border-radius: 8px; }
.metric-change.up { color: #10b981; background: rgba(16,185,129,0.1); }
.metric-change.down { color: #f56c6c; background: rgba(245,108,108,0.1); }

.charts-row { display: flex; gap: 16px; height: 340px; flex-shrink: 0; }
.chart-card { display: flex; flex-direction: column; overflow: hidden; }
.trend-chart { flex: 2; }
.pie-chart { flex: 1; }
.card-header { display: flex; align-items: center; gap: 8px; padding: 16px 20px; font-size: 15px; font-weight: 700; color: var(--text-primary); border-bottom: 1px solid var(--border-light); flex-shrink: 0; }
.header-actions { margin-left: auto; display: flex; gap: 6px; }
.period-tag { cursor: pointer; border-radius: 10px; font-size: 12px; transition: all 0.2s; }
.period-tag.active { background: #409eff; color: #fff; border-color: #409eff; }
.chart-body { flex: 1; min-height: 200px; padding: 8px; }

.bottom-row { display: flex; gap: 16px; height: 340px; flex-shrink: 0; }
.rank-card { flex: 1; overflow: hidden; display: flex; flex-direction: column; }
.rank-list-wrapper { flex: 1; overflow-y: auto; padding: 8px 20px; }
.rank-list-wrapper::-webkit-scrollbar { width: 3px; }
.rank-list-wrapper::-webkit-scrollbar-thumb { background: rgba(0,0,0,0.08); border-radius: 3px; }
.rank-item { display: flex; align-items: center; padding: 8px 0; gap: 10px; }
.rank-index { width: 24px; height: 24px; border-radius: 6px; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 700; color: var(--text-placeholder); background: var(--bg-hover); flex-shrink: 0; }
.rank-index.top-3 { background: linear-gradient(135deg, #409eff, #722ed1); color: #ffffff; }
.rank-name { font-size: 13px; color: var(--text-secondary); width: 100px; flex-shrink: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.rank-bar-wrapper { flex: 1; height: 8px; background: var(--bg-hover); border-radius: 4px; overflow: hidden; }
.rank-bar { height: 100%; border-radius: 4px; transition: width 0.6s ease; }
.rank-sales { font-size: 12px; font-weight: 600; color: #409eff; width: 60px; text-align: right; flex-shrink: 0; }

.table-card { flex: 2; overflow: hidden; display: flex; flex-direction: column; }
.table-body { flex: 1; padding: 12px 16px; }

.forecast-row { display: flex; gap: 16px; min-height: 360px; flex-shrink: 0; }
.forecast-chart { flex: 2; display: flex; flex-direction: column; overflow: hidden; }
.forecast-chart .chart-body { min-height: 280px; padding: 10px 12px 16px; }
.forecast-summary { flex: 1; display: flex; flex-direction: column; overflow: hidden; }
.forecast-summary-body { flex: 1; padding: 22px; display: flex; flex-direction: column; justify-content: center; }
.forecast-main-value { font-size: 30px; font-weight: 800; color: var(--text-primary); margin-bottom: 6px; }
.forecast-main-label { font-size: 13px; color: var(--text-muted); margin-bottom: 22px; }
.forecast-insights { display: flex; flex-direction: column; gap: 10px; }
.forecast-insight { display: flex; align-items: center; justify-content: space-between; padding: 12px 14px; border-radius: 10px; background: var(--bg-hover); border: 1px solid var(--border-light); }
.forecast-insight span { font-size: 13px; color: var(--text-muted); }
.forecast-insight strong { font-size: 14px; color: var(--text-primary); }
.forecast-insight strong.up { color: #10b981; }
.forecast-insight strong.down { color: #f56c6c; }
.forecast-insight strong.flat { color: #409eff; }

.abc-row { display: flex; gap: 16px; height: 720px; flex-shrink: 0; }
.abc-chart { flex: 2; display: flex; flex-direction: column; overflow: hidden; }
.abc-chart .chart-body { min-height: 0; padding: 10px 12px 14px; }
.abc-summary { flex: 1; display: flex; flex-direction: column; overflow: hidden; }
.abc-summary-body { flex: 1; padding: 14px 16px; display: flex; flex-direction: column; gap: 12px; min-height: 0; }
.abc-levels { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; flex-shrink: 0; }
.abc-level { border: 1px solid var(--border-light); border-radius: 10px; padding: 10px 8px; display: flex; flex-direction: column; align-items: center; gap: 4px; background: var(--bg-hover); cursor: pointer; transition: all 0.2s; }
.abc-level:hover { border-color: #409eff; transform: translateY(-1px); }
.abc-level.active { border-color: #409eff; background: rgba(64, 158, 255, 0.08); box-shadow: 0 6px 14px rgba(64, 158, 255, 0.12); }
.abc-level strong { font-size: 22px; color: var(--text-primary); line-height: 1; }
.abc-level span { font-size: 11px; color: var(--text-placeholder); }
.abc-level .level-name { font-size: 13px; font-weight: 700; }
.level-a .level-name { color: #10b981; }
.level-b .level-name { color: #f59e0b; }
.level-c .level-name { color: #64748b; }
.abc-filter-header { display: flex; align-items: center; justify-content: space-between; gap: 10px; color: var(--text-primary); font-size: 13px; font-weight: 800; }
.abc-products { flex: 1; min-height: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; padding-right: 2px; }
.abc-products::-webkit-scrollbar { width: 3px; }
.abc-products::-webkit-scrollbar-thumb { background: rgba(0,0,0,0.08); border-radius: 3px; }
.abc-product { padding: 10px 12px; border: 1px solid var(--border-light); border-radius: 10px; background: var(--bg-card-solid); }
.abc-product-main { display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 700; color: var(--text-secondary); margin-bottom: 6px; }
.abc-product-main span:last-child { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.abc-product-stats { display: grid; grid-template-columns: 1fr auto auto; gap: 8px; align-items: center; margin-bottom: 6px; font-size: 12px; color: var(--text-muted); }
.abc-product-stats span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.abc-product-meta { display: flex; justify-content: space-between; gap: 10px; font-size: 12px; color: var(--text-placeholder); }
.abc-empty { text-align: center; color: var(--text-placeholder); font-size: 13px; padding: 28px 0; }
</style>
