<template>
  <div class="app-container">
    <SideBar />

    <main class="main-workspace">
      <el-tabs v-model="activeTab" class="workspace-tabs" stretch>

        <el-tab-pane label="对话分析助手" name="1">
          <ChatAnalysisView />
        </el-tab-pane>

        <el-tab-pane label="数据可视化看板" name="2">
          <DashboardView />
        </el-tab-pane>

        <el-tab-pane label="数据管理" name="3">
          <DataManageView />
        </el-tab-pane>

        <el-tab-pane label="历史记录与报告" name="4">
          <HistoryView />
        </el-tab-pane>

      </el-tabs>
    </main>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import SideBar from './components/SideBar.vue'
import ChatAnalysisView from './views/ChatAnalysisView.vue'
import DashboardView from './views/DashboardView.vue'
import DataManageView from './views/DataManageView.vue'
import HistoryView from './views/HistoryView.vue'

const activeTab = ref('1')
</script>

<style>
html, body, #app {
  margin: 0 !important;
  padding: 0 !important;
  height: 100vh;
  width: 100vw;
  overflow: hidden;
  background-color: var(--bg-primary);
  transition: background-color 0.3s;
}
* { box-sizing: border-box; }
</style>

<style scoped>
.app-container { display: flex; height: 100%; width: 100%; min-width: 0; }
.main-workspace { flex: 1; min-width: 0; display: flex; flex-direction: column; overflow: hidden; }

.workspace-tabs {
  height: 100%;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.workspace-tabs :deep(.el-tabs__header) {
  margin-bottom: 0;
  background-color: var(--tabs-header-bg);
  border-bottom: 1px solid var(--border-color);
  box-shadow: 0 4px 12px -6px rgba(0, 0, 0, 0.05);
  padding: 10px 0 0 0;
  z-index: 10;
  transition: background-color 0.3s, border-color 0.3s;
}

.workspace-tabs :deep(.el-tabs__nav-wrap::after) { display: none; }

.workspace-tabs :deep(.el-tabs__item) {
  font-size: 17px;
  font-weight: 500;
  color: var(--tab-color);
  height: 60px;
  line-height: 60px;
  padding: 0 !important;
  background-color: transparent !important;
  border: none !important;
  transition: all 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.workspace-tabs :deep(.el-tabs__item:hover) {
  color: var(--tab-hover-color);
  transform: translateY(-2px);
}

.workspace-tabs :deep(.el-tabs__item.is-active) {
  color: var(--tab-active-color);
  font-weight: 800;
  font-size: 20px;
  transform: translateY(0) scale(1.02);
  letter-spacing: 1px;
}

.workspace-tabs :deep(.el-tabs__active-bar) {
  display: block;
  height: 4px;
  border-radius: 4px 4px 0 0;
  background: linear-gradient(90deg, #409eff 0%, #722ed1 100%);
  box-shadow: 0 -2px 10px rgba(64, 158, 255, 0.5);
  transition: transform 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.workspace-tabs :deep(.el-tabs__content) {
  flex: 1;
  min-width: 0;
  padding: 24px;
  background-color: var(--tabs-content-bg);
  box-shadow: inset 0 4px 6px -4px rgba(0, 0, 0, 0.02);
  overflow: hidden;
  transition: background-color 0.3s;
}
.workspace-tabs :deep(.el-tab-pane) { height: 100%; }

@media (max-width: 1100px) {
  .workspace-tabs :deep(.el-tabs__content) {
    padding: 16px;
  }
}
</style>
