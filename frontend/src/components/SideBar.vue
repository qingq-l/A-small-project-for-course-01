<template>
  <aside class="sidebar">
    <div class="sidebar-top">
      <div class="sidebar-header">
        <el-icon class="header-icon"><DataLine /></el-icon>
        <span class="header-title">销售数据分析</span>
      </div>
      <p class="sidebar-desc">智能分析热销产品数据，洞察销售趋势</p>
    </div>

    <div class="stats-section">
      <div class="stat-card">
        <div class="stat-value">{{ stats.totalProducts }}</div>
        <div class="stat-label">商品总数</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">{{ stats.totalOrders }}</div>
        <div class="stat-label">数据总记录</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">{{ stats.dataUpdated }}</div>
        <div class="stat-label">最新日期</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">{{ stats.categoryCount }}</div>
        <div class="stat-label">品类数量</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">{{ stats.dateSpan }}</div>
        <div class="stat-label">覆盖天数</div>
      </div>
    </div>

    <div class="sidebar-footer">
      <div class="theme-toggle" @click="toggleTheme">
        <el-icon><Moon v-if="theme === 'light'" /><Sunny v-else /></el-icon>
        <span>{{ theme === 'light' ? '暗黑模式' : '亮色模式' }}</span>
      </div>
      <div class="system-info">
        <el-icon><InfoFilled /></el-icon>
        <span>数据已就绪，开始对话分析</span>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { reactive, onMounted, onUnmounted } from 'vue'
import axios from 'axios'
import { useTheme } from '../composables/useTheme'

const { theme, toggleTheme } = useTheme()

const stats = reactive({
  totalProducts: '-',
  totalOrders: '-',
  dataUpdated: '-',
  categoryCount: '-',
  dateSpan: '-'
})

const fetchStats = async () => {
  try {
    const { data } = await axios.get('/api/data/status')
    if (data.loaded) {
      stats.totalProducts = String(data.product_count)
      stats.totalOrders = String(data.total_records)
      stats.dataUpdated = data.latest_date || '-'
      stats.categoryCount = String(data.category_count ?? 0)
      stats.dateSpan = data.date_span_days ? `${data.date_span_days}天` : '-'
    } else {
      stats.totalProducts = '0'
      stats.totalOrders = '0'
      stats.dataUpdated = '无数据'
      stats.categoryCount = '0'
      stats.dateSpan = '0天'
    }
  } catch {
    stats.totalProducts = '-'
    stats.totalOrders = '-'
    stats.dataUpdated = '-'
    stats.categoryCount = '-'
    stats.dateSpan = '-'
  }
}

let timer = null
const onDataChanged = () => fetchStats()

onMounted(() => {
  fetchStats()
  timer = setInterval(fetchStats, 15000)
  window.addEventListener('data-changed', onDataChanged)
})
onUnmounted(() => {
  if (timer) clearInterval(timer)
  window.removeEventListener('data-changed', onDataChanged)
})
</script>

<style scoped>
.sidebar { width: 340px; height: 100%; background: var(--sidebar-bg); border-right: 1px solid var(--border-color); padding: 24px; display: flex; flex-direction: column; box-sizing: border-box; box-shadow: 4px 0 20px rgba(0, 0, 0, 0.02); z-index: 10; position: relative; overflow: hidden; transition: background 0.3s, border-color 0.3s; }
.sidebar::before { content: ''; position: absolute; top: -50px; right: -50px; width: 200px; height: 200px; background: radial-gradient(circle, rgba(114, 46, 209, 0.05) 0%, rgba(255,255,255,0) 70%); border-radius: 50%; pointer-events: none; }
.sidebar-top { flex-shrink: 0; position: relative; z-index: 1; }
.sidebar-header { display: flex; align-items: center; margin-bottom: 12px; }
.header-icon { font-size: 24px; color: #409eff; margin-right: 10px; padding: 6px; background: var(--sidebar-stat-bg); border-radius: 8px; box-shadow: 0 2px 6px rgba(64,158,255,0.1); }
.header-title { font-size: 19px; font-weight: 800; color: var(--text-primary); letter-spacing: 0.5px; }
.sidebar-desc { font-size: 13px; color: var(--text-muted); line-height: 1.6; margin: 0 0 28px 0; }

.stats-section { display: flex; flex-direction: column; gap: 12px; position: relative; z-index: 1; flex: 1; }
.stat-card { background-color: var(--sidebar-stat-bg); backdrop-filter: blur(4px); border: 1px solid var(--border-color); border-radius: 12px; padding: 18px 20px; transition: all 0.2s; }
.stat-card:hover { background-color: var(--sidebar-stat-hover); border-color: #c6e2ff; box-shadow: 0 4px 12px rgba(64,158,255,0.08); transform: translateX(2px); }
.stat-value { font-size: 24px; font-weight: 800; color: var(--text-primary); margin-bottom: 4px; }
.stat-label { font-size: 13px; color: var(--text-muted); }

.sidebar-footer { flex-shrink: 0; position: relative; z-index: 1; margin-top: 20px; display: flex; flex-direction: column; gap: 10px; }
.theme-toggle { display: flex; align-items: center; gap: 8px; font-size: 13px; color: var(--text-muted); background: var(--sidebar-stat-bg); padding: 12px 16px; border-radius: 10px; cursor: pointer; transition: all 0.2s; }
.theme-toggle:hover { background: var(--sidebar-stat-hover); color: #409eff; }
.system-info { display: flex; align-items: center; gap: 8px; font-size: 13px; color: var(--text-muted); background: var(--sidebar-stat-bg); padding: 12px 16px; border-radius: 10px; }
.system-info .el-icon { color: #10b981; }

@media (max-width: 1100px) {
  .sidebar {
    width: 280px;
    padding: 20px;
  }

  .header-title {
    font-size: 17px;
  }

  .stat-card {
    padding: 14px 16px;
  }
}

@media (max-width: 820px) {
  .sidebar {
    display: none;
  }
}
</style>
