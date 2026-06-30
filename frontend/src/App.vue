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
import { ref } from 'vue'
// 组件导入逻辑
import SideBar from './components/SideBar.vue'
import DocChatView from './views/DocChatView.vue'
import DataExtractView from './views/DataExtractView.vue'
import AutoFillView from './views/AutoFillView.vue'

// 控制当前激活的业务房间
const activeTab = ref('1')
</script>

<style>
/* =============================================================
   [全局样式重置]
   说明: 确保整个应用撑满屏幕，去掉原生边距，并锁定滚动条
   ============================================================= */
html, body, #app {
  margin: 0 !important;
  padding: 0 !important;
  height: 100vh;
  width: 100vw;
  overflow: hidden; /* 核心：防止外层出现双滚动条 */
  background-color: #f5f7fa; 
}
/* 响应式盒子模型重置 */
* { box-sizing: border-box; }
</style>

<style scoped>
/* =============================================================
   [布局结构样式]
   ============================================================= */
.app-container { display: flex; height: 100%; width: 100%; }
.main-workspace { flex: 1; display: flex; flex-direction: column; overflow: hidden; }

/* 业务选项卡容器 */
.workspace-tabs {
  height: 100%;
  display: flex;
  flex-direction: column;
}

/* =============================================================
   [Tab 头部 UI 定制]
   说明: 这里的样式极其关键，决定了整个页面的高级感
   ============================================================= */
.workspace-tabs :deep(.el-tabs__header) {
  margin-bottom: 0;
  /* 极其微妙的冷灰背景，把下方的纯白画布衬托出来 */
  background-color: #f8fafc; 
  /* 底部增加一条精致的边框和微弱的投影，形成物理高度差 */
  border-bottom: 1px solid #e2e8f0;
  box-shadow: 0 4px 12px -6px rgba(0, 0, 0, 0.05);
  padding: 10px 0 0 0; 
  z-index: 10; 
}

/* 去掉 Element Plus 默认的底部灰线，改用我们自定义的渐变线 */
.workspace-tabs :deep(.el-tabs__nav-wrap::after) { display: none; }

/* =============================================================
   [极具生命力的文字交互]
   说明: 所有的动画都带有物理阻尼感
   ============================================================= */
.workspace-tabs :deep(.el-tabs__item) {
  font-size: 17px; 
  font-weight: 500;
  color: #64748b; /* 默认使用冷石灰，低调内敛 */
  height: 60px;
  line-height: 60px;
  padding: 0 !important; 
  background-color: transparent !important; 
  border: none !important;
  /* 核心：加入极其丝滑的贝塞尔曲线动画 */
  transition: all 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
}

/* 悬浮态：文字微微跳起 */
.workspace-tabs :deep(.el-tabs__item:hover) {
  color: #334155;
  transform: translateY(-2px); 
}

/* 激活态：霸气放大并变深色 */
.workspace-tabs :deep(.el-tabs__item.is-active) {
  color: #0f172a; 
  font-weight: 800;
  font-size: 20px; 
  transform: translateY(0) scale(1.02); 
  letter-spacing: 1px; 
}

/* =============================================================
   [科技感发光底线 - 赛博极光线]
   说明: 赋予激活条发光效果和弹性滑动感
   ============================================================= */
.workspace-tabs :deep(.el-tabs__active-bar) {
  display: block; 
  height: 4px; 
  border-radius: 4px 4px 0 0;
  /* 使用科技感蓝紫渐变 */
  background: linear-gradient(90deg, #409eff 0%, #722ed1 100%);
  /* 灵魂一笔：发光阴影 */
  box-shadow: 0 -2px 10px rgba(64, 158, 255, 0.5);
  transition: transform 0.4s cubic-bezier(0.34, 1.56, 0.64, 1); 
}

/* =============================================================
   [内容画布区样式]
   说明: 给内容区增加内阴影，营造“沉浸式下沉”感
   ============================================================= */
.workspace-tabs :deep(.el-tabs__content) {
  flex: 1;
  padding: 24px;
  background-color: #f1f5f9; /* 极其柔和的极寒灰底色 */
  box-shadow: inset 0 4px 6px -4px rgba(0, 0, 0, 0.02); 
  overflow: hidden; 
}
.workspace-tabs :deep(.el-tab-pane) { height: 100%; }
</style>