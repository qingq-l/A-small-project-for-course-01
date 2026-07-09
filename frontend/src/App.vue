<template>
  <div class="app-container">
    <SideBar />

    <main class="main-workspace">
      <section class="workspace-shell">
        <header class="workspace-header">
          <div class="primary-nav" role="tablist" aria-label="核心工作区">
            <button
              v-for="item in primaryViews"
              :key="item.name"
              type="button"
              :class="['nav-button', { active: activeView === item.name }]"
              @click="setActiveView(item.name)"
            >
              <el-icon><component :is="item.icon" /></el-icon>
              <span class="nav-copy">
                <strong>{{ item.label }}</strong>
              </span>
            </button>
          </div>

          <div class="utility-nav">
            <span class="utility-label">辅助工具</span>
            <el-dropdown trigger="click" @command="setActiveView" class="utility-dropdown">
              <button type="button" :class="['tool-trigger', { active: isUtilityActive }]">
                <el-icon><component :is="activeUtilityIcon" /></el-icon>
                <span class="tool-main">
                  <span class="tool-kicker">辅助工具</span>
                  <strong>{{ activeUtilityLabel }}</strong>
                </span>
                <el-icon class="trigger-arrow"><ArrowDown /></el-icon>
              </button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item
                    v-for="item in utilityViews"
                    :key="item.name"
                    :command="item.name"
                  >
                    <el-icon><component :is="item.icon" /></el-icon>
                    <span>{{ item.label }}</span>
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </header>

        <div class="workspace-content">
          <KeepAlive>
            <ChatAnalysisView v-if="activeView === 'chat'" />
            <DashboardView v-else-if="activeView === 'dashboard'" />
          </KeepAlive>
          <DataManageView v-if="activeView === 'data'" />
          <HistoryView v-else-if="activeView === 'history'" />
        </div>
      </section>
    </main>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import SideBar from './components/SideBar.vue'
import ChatAnalysisView from './views/ChatAnalysisView.vue'
import DashboardView from './views/DashboardView.vue'
import DataManageView from './views/DataManageView.vue'
import HistoryView from './views/HistoryView.vue'

const primaryViews = [
  {
    name: 'chat',
    label: '智能分析',
    icon: 'Service',
    component: ChatAnalysisView
  },
  {
    name: 'dashboard',
    label: '数据看板',
    icon: 'TrendCharts',
    component: DashboardView
  }
]

const utilityViews = [
  {
    name: 'data',
    label: '数据管理',
    icon: 'UploadFilled',
    component: DataManageView
  },
  {
    name: 'history',
    label: '历史记录与报告',
    icon: 'Document',
    component: HistoryView
  }
]

const allViews = [...primaryViews, ...utilityViews]
const activeView = ref('chat')

const activeMeta = computed(() => allViews.find(item => item.name === activeView.value) || primaryViews[0])
const isUtilityActive = computed(() => utilityViews.some(item => item.name === activeView.value))
const activeUtilityLabel = computed(() => isUtilityActive.value ? activeMeta.value.label : '数据与报告')
const activeUtilityIcon = computed(() => isUtilityActive.value ? activeMeta.value.icon : 'FolderOpened')

const setActiveView = (name) => {
  activeView.value = name
}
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

.workspace-shell {
  height: 100%;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.workspace-header {
  flex-shrink: 0;
  display: grid;
  grid-template-columns: minmax(0, 8fr) minmax(180px, 2fr);
  align-items: center;
  gap: 0;
  background:
    radial-gradient(circle at top left, rgba(191, 219, 254, 0.32), transparent 36%),
    linear-gradient(180deg, var(--tabs-header-bg), var(--tabs-header-bg));
  border-bottom: 1px solid var(--border-color);
  box-shadow: 0 4px 12px -6px rgba(0, 0, 0, 0.05);
  min-height: 60px;
  padding: 8px 12px 0;
  z-index: 10;
  transition: background-color 0.3s, border-color 0.3s;
}

.primary-nav {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  align-items: center;
  gap: 0;
  min-width: 0;
  width: 100%;
  padding: 0;
}

.nav-button,
.tool-trigger {
  position: relative;
  border: none;
  color: var(--text-secondary);
  border-radius: 0;
  cursor: pointer;
  transition: color 0.2s ease, font-size 0.2s ease, background-color 0.2s ease;
  font-family: inherit;
}

.nav-button {
  min-width: 0;
  width: 100%;
  height: 52px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 0 10px;
  text-align: left;
  background: transparent;
  box-shadow: none;
}

.nav-button .el-icon {
  font-size: 17px;
  color: var(--text-muted);
  transition: color 0.2s ease;
}

.nav-copy {
  min-width: 0;
  display: flex;
  align-items: center;
}

.nav-copy strong {
  font-size: 20px;
  line-height: 1.2;
  color: var(--text-muted);
  font-weight: 600;
  white-space: nowrap;
  transition: color 0.2s ease, font-size 0.2s ease, font-weight 0.2s ease;
}

.nav-button:hover,
.tool-trigger:hover {
  color: var(--text-secondary);
  background: transparent;
}

.nav-button:hover .el-icon,
.tool-trigger:hover .el-icon,
.nav-button:hover .nav-copy strong,
.tool-trigger:hover .tool-main strong,
.tool-trigger:hover .tool-kicker {
  color: var(--text-secondary);
}

.nav-button.active,
.tool-trigger.active {
  background: transparent;
  box-shadow: none;
  color: var(--text-primary);
}

.nav-button::after,
.tool-trigger::after {
  content: '';
  position: absolute;
  left: 18%;
  right: 18%;
  bottom: 0;
  height: 3px;
  border-radius: 3px 3px 0 0;
  background: linear-gradient(90deg, #409eff 0%, #722ed1 100%);
  opacity: 0;
  transform: scaleX(0.72);
  transition: opacity 0.22s ease, transform 0.22s ease;
}

.nav-button.active::after,
.tool-trigger.active::after {
  opacity: 1;
  transform: scaleX(1);
}

.nav-button.active .el-icon,
.tool-trigger.active .el-icon,
.tool-trigger.active .trigger-arrow {
  color: #409eff !important;
}

.nav-button.active .nav-copy strong,
.tool-trigger.active .tool-kicker,
.tool-trigger.active .tool-main strong {
  color: var(--text-primary);
  font-weight: 800;
}

.nav-button.active .nav-copy strong {
  font-size: 20px;
}

.utility-nav {
  min-width: 0;
  width: 100%;
  display: flex;
  align-items: center;
  gap: 8px;
}

.utility-nav :deep(.utility-dropdown) {
  width: 100%;
}

.utility-label {
  display: none;
}

.tool-trigger {
  height: 52px;
  width: 100%;
  display: inline-flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 0 10px;
  text-align: left;
  white-space: nowrap;
  background: transparent;
  box-shadow: none;
}

.tool-trigger .el-icon {
  color: var(--text-muted);
  flex-shrink: 0;
  transition: color 0.2s ease;
}

.tool-main {
  min-width: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  line-height: 1.1;
}

.tool-kicker {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-muted);
  transition: color 0.2s ease;
}

.tool-main strong {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 14px;
  color: var(--text-muted);
  font-weight: 600;
  transition: color 0.2s ease, font-weight 0.2s ease;
}

.trigger-arrow {
  font-size: 12px;
  color: var(--text-muted) !important;
}

.workspace-content {
  flex: 1;
  min-width: 0;
  padding: 16px 20px 20px;
  background-color: var(--tabs-content-bg);
  box-shadow: inset 0 4px 6px -4px rgba(0, 0, 0, 0.02);
  overflow: hidden;
  transition: background-color 0.3s;
}

@media (max-width: 1100px) {
  .workspace-header {
    grid-template-columns: minmax(0, 7fr) minmax(168px, 3fr);
    padding: 8px 10px 0;
  }

  .workspace-content {
    padding: 14px;
  }
}

@media (max-width: 820px) {
  .workspace-header {
    align-items: stretch;
    grid-template-columns: 1fr;
  }

  .primary-nav {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .nav-button {
    min-width: 0;
  }

  .utility-nav {
    justify-content: space-between;
  }
}
</style>
