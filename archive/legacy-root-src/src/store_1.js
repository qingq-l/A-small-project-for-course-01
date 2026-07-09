/*
提交版核心代码说明
文件路径: frontend/src/store.js
说明: 该文件为项目提交时保留的核心实现，用于供评审阅读。
*/

import { reactive } from 'vue'
import { getSessionId } from './utils/session.js'

export const globalState = reactive({
  currentSessionId: getSessionId(),
  selectedFiles: [],

  // 左侧 Agent 知识库侧边栏收起状态（由 DocChatView 对比模式驱动）
  sidebarCollapsed: false,
  // 退出对比模式时两侧面板需要瞬间展开，设为 true 可临时禁用侧边栏过渡动画
  suppressSidebarTransition: false,

  // 模块二
  lastExtractResults: [],

  // 模块三
  lastFillResult: null,
  templateRequirementMap: {},
  templateRunSummaryMap: {},
  selectedTemplates: []
})