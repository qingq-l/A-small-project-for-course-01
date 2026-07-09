<!--
提交版核心代码说明
文件路径: frontend/src/App.vue
说明: 该文件为项目提交时保留的核心实现，用于供评审阅读。
-->

<template>
  <div class="app-container">
    <SideBar />

    <main class="main-workspace">
      <el-tabs v-model="activeTab" class="workspace-tabs" stretch>
        
        <el-tab-pane label="文档智能交互" name="1">
          <DocChatView />
        </el-tab-pane>
        
        <el-tab-pane label="信息深度抽取" name="2">
          <DataExtractView />
        </el-tab-pane>
        
        <el-tab-pane label="智能表格压测" name="3">
          <AutoFillView />
        </el-tab-pane>

      </el-tabs>
    </main>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
// 组件导入逻辑
import SideBar from './components/SideBar.vue'
import DocChatView from './views/DocChatView.vue'
import DataExtractView from './views/DataExtractView.vue'
import AutoFillView from './views/AutoFillView.vue'

// 🌟 1. 初始化时，优先从浏览器缓存中读取上次停留的页面，如果没存过，默认进入模块 '1'
const activeTab = ref(localStorage.getItem('smart_doc_active_tab') || '1')

// 🌟 2. 监听器：一旦用户点击切换了 Tab，立刻把最新的页面编号存进缓存
watch(activeTab, (newVal) => {
  localStorage.setItem('smart_doc_active_tab', newVal)
})
</script>

<style>
:root {
  --accent-color: #2563eb;
  --accent-soft: #eff6ff;
  --accent-border: #bfdbfe;
  --surface-base: #ffffff;
  --surface-muted: #f8fafc;
  --surface-subtle: #eef3f8;
  --text-strong: #0f172a;
  --text-main: #334155;
  --text-muted: #64748b;
  --shell-border: rgba(148, 163, 184, 0.18);
  --shell-shadow: 0 18px 40px rgba(15, 23, 42, 0.06);
}

/* =============================================================
   [全局样式重置]
   说明: 确保整个应用撑满屏幕，去掉原生边距，并锁定滚动条
   ============================================================= */
html, body, #app {
  margin: 0 !important;
  padding: 0 !important;
  height: 100vh;
  width: 100vw;
  overflow: hidden;
  background:
    radial-gradient(circle at top left, rgba(219, 234, 254, 0.72), transparent 28%),
    radial-gradient(circle at bottom right, rgba(226, 232, 240, 0.9), transparent 32%),
    linear-gradient(180deg, #f8fbff 0%, #eef3f8 100%);
  color: var(--text-main);
  font-family: 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', sans-serif;
}
/* 响应式盒子模型重置 */
* { box-sizing: border-box; }
</style>

<style scoped>
/* [布局结构样式] */
.app-container { display: flex; height: 100%; width: 100%; padding: 14px 16px 16px 14px; gap: 14px; }
.main-workspace {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 0;
}

/* 业务选项卡容器 */
.workspace-tabs {
  height: 100%;
  display: flex;
  flex-direction: column;
  border: 1px solid var(--shell-border);
  border-radius: 26px;
  overflow: hidden;
  box-shadow: var(--shell-shadow);
  background: rgba(255, 255, 255, 0.72);
  backdrop-filter: blur(10px);
}

/* [Tab 头部] */
.workspace-tabs :deep(.el-tabs__header) {
  margin-bottom: 0;
  background:
    radial-gradient(circle at top left, rgba(191, 219, 254, 0.35), transparent 35%),
    linear-gradient(180deg, #fbfdff, #f5f8fc);
  border-bottom: 1px solid rgba(226, 232, 240, 0.9);
  padding: 10px 10px 0 10px;
  z-index: 10;
}

/* 去掉 Element Plus 默认的底部灰线，改用我们自定义的渐变线 */
.workspace-tabs :deep(.el-tabs__nav-wrap::after) { display: none; }

/* [Tab 文字] */
.workspace-tabs :deep(.el-tabs__item) {
  font-size: 14px;
  font-weight: 600;
  color: #64748b;
  height: 50px;
  line-height: 50px;
  padding: 0 4px !important;
  background-color: transparent !important;
  border: none !important;
  transition: color 0.2s ease;
}
.workspace-tabs :deep(.el-tabs__item:hover) { color: #475569; }
.workspace-tabs :deep(.el-tabs__item.is-active) { color: #0f172a; font-weight: 700; font-size: 15px; }

/* [激活底线] */
.workspace-tabs :deep(.el-tabs__active-bar) {
  display: block;
  height: 3px;
  border-radius: 3px 3px 0 0;
  background: var(--accent-color);
  transition: transform 0.25s ease;
}

/* [内容区] */
.workspace-tabs :deep(.el-tabs__content) {
  flex: 1;
  padding: 20px;
  background: linear-gradient(180deg, rgba(244, 248, 252, 0.78), rgba(241, 245, 249, 0.86));
  overflow: hidden;
}
.workspace-tabs :deep(.el-tab-pane) { height: 100%; }

@media (max-width: 900px) {
  .main-workspace { padding: 10px 10px 10px 0; }
  .workspace-tabs { border-radius: 20px; }
  .workspace-tabs :deep(.el-tabs__content) { padding: 14px; }
}
</style>
