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
        <div class="stat-label">订单总数</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">{{ stats.dataUpdated }}</div>
        <div class="stat-label">数据更新</div>
      </div>
    </div>

    <div class="sidebar-footer">
      <div class="system-info">
        <el-icon><InfoFilled /></el-icon>
        <span>数据已就绪，开始对话分析</span>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { reactive } from 'vue'

const stats = reactive({
  totalProducts: '128',
  totalOrders: '2,456',
  dataUpdated: '今日'
})
</script>

<style scoped>
.sidebar { width: 340px; height: 100%; background: linear-gradient(145deg, #f0f4ff 0%, #e6eefe 50%, #f3f0ff 100%); border-right: 1px solid rgba(255, 255, 255, 0.6); padding: 24px; display: flex; flex-direction: column; box-sizing: border-box; box-shadow: 4px 0 20px rgba(0, 0, 0, 0.02); z-index: 10; position: relative; overflow: hidden; }
.sidebar::before { content: ''; position: absolute; top: -50px; right: -50px; width: 200px; height: 200px; background: radial-gradient(circle, rgba(114, 46, 209, 0.05) 0%, rgba(255,255,255,0) 70%); border-radius: 50%; pointer-events: none; }
.sidebar-top { flex-shrink: 0; position: relative; z-index: 1; }
.sidebar-header { display: flex; align-items: center; margin-bottom: 12px; }
.header-icon { font-size: 24px; color: #409eff; margin-right: 10px; padding: 6px; background: rgba(255,255,255,0.8); border-radius: 8px; box-shadow: 0 2px 6px rgba(64,158,255,0.1); }
.header-title { font-size: 19px; font-weight: 800; color: #2c3e50; letter-spacing: 0.5px; }
.sidebar-desc { font-size: 13px; color: #64748b; line-height: 1.6; margin: 0 0 28px 0; }

.stats-section { display: flex; flex-direction: column; gap: 12px; position: relative; z-index: 1; flex: 1; }
.stat-card { background-color: rgba(255, 255, 255, 0.6); backdrop-filter: blur(4px); border: 1px solid rgba(255,255,255,0.8); border-radius: 12px; padding: 18px 20px; transition: all 0.2s; }
.stat-card:hover { background-color: rgba(255, 255, 255, 0.9); border-color: #c6e2ff; box-shadow: 0 4px 12px rgba(64,158,255,0.08); transform: translateX(2px); }
.stat-value { font-size: 24px; font-weight: 800; color: #1d2129; margin-bottom: 4px; }
.stat-label { font-size: 13px; color: #64748b; }

.sidebar-footer { flex-shrink: 0; position: relative; z-index: 1; margin-top: 20px; }
.system-info { display: flex; align-items: center; gap: 8px; font-size: 13px; color: #64748b; background: rgba(255,255,255,0.5); padding: 12px 16px; border-radius: 10px; }
.system-info .el-icon { color: #10b981; }
</style>
