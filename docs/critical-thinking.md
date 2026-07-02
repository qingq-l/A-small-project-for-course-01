# 批判性思维记录

> 本文件记录开发者对 AI 建议的评估、纠正与反思，体现批判性思维能力。

---

## 记录模板

### YYYY-MM-DD | 主题

#### AI 建议内容
（简述 AI 给出的方案）

#### 评估
- **优点**：
- **不足**：

#### 纠正/改进
（开发者如何纠正或改进 AI 的方案）

#### 反思
（从这个案例中学到什么）

---

## 2026-06-30 | 前后端字段命名不一致

#### AI 建议内容
后端 API 返回的数据使用 Python 的 snake_case 命名（如 `message_count`、`raw_amount`），前端 Vue 模板中使用 JavaScript 惯用的 camelCase（如 `messageCount`、`rawAmount`），AI 在编写前端代码时未做字段名映射。

#### 评估
- **优点**：后端和前端各自遵循了自身语言的命名惯例，代码风格一致
- **不足**：AI 在编写前端对接代码时，直接假设前端字段名与后端一致，导致 HistoryView 的消息计数和 DashboardView 的排序功能在联调时失效

#### 纠正/改进
联调审查阶段发现字段名不匹配，逐一修复：
- `session.messageCount` → `session.message_count`
- `a.rawAmount` → `a.raw_amount`
后续应在前后端对接时建立字段映射表或使用统一的命名约定。

#### 反思
前后端使用不同语言时，命名惯例差异容易被忽视。AI 在分别编写前端和后端代码时各自遵循了语言惯例，但在联调环节缺少交叉检查。今后应在 API 对接时显式核对字段名，或考虑在后端添加 Pydantic 的 `alias` 配置统一输出 camelCase。

---

## 2026-06-30 | 历史页面功能不完整

#### AI 建议内容
HistoryView 的 `selectSession` 函数仅设置了选中索引，没有实际加载消息详情。用户点击会话后右侧面板无任何变化。

#### 评估
- **优点**：会话列表和收藏功能本身实现正确
- **不足**：点击会话后缺少核心交互——展示对话内容。AI 把"选中状态"当作了完整功能，遗漏了用户期望的"查看详情"

#### 纠正/改进
重构 HistoryView：
- 点击会话 → 调用 `GET /api/chat/sessions/{id}` 加载消息
- 右侧面板动态切换：选中时显示对话详情（含图表渲染），未选中时显示报告模板
- 新增删除会话功能

#### 反思
AI 在实现功能时有时只完成了"表面"部分，缺少对用户实际使用场景的完整考虑。应在实现后自问："用户点击后期望看到什么？"

---

## 2026-07-01 | 报告导出页面滚动失效

#### AI 建议内容
实现报告预览功能时，ReportPreview 组件和 HistoryView 面板均设置了 `overflow` 属性，但未正确构建滚动链：`.report-panel` 设置 `overflow: hidden`，子级 `.report-body` 缺少 `overflow: hidden`，导致内层 `.report-preview-wrapper` 的 `overflow-y: auto` 滚动条不生效，月度报告的饼图和排行表格、商品报告的完整内容被截断不可见。同时 detail-panel 和 report-panel 使用 `v-if/v-else` 互斥，选中对话后报告面板消失。

#### 评估
- **优点**：报告模板渲染逻辑、数据获取、导出功能均正确
- **不足**：CSS 滚动链断裂导致内容不可见；布局逻辑未考虑"同时查看对话和生成报告"的场景

#### 纠正/改进
开发者手动测试后发现问题，AI 进行修复：
1. 移除 `v-else` 互斥，两个面板可同时显示
2. `.report-body` 添加 `overflow: hidden`，修复滚动链
3. 移除 ReportPreview 内部多余的 `overflow-y: auto`，消除嵌套双滚动

#### 反思
AI 在实现 CSS 布局时容易忽略 `overflow` 属性的传递链。flex 布局中，子元素要滚动需要先让父元素限制高度（`overflow: hidden` + `flex: 1`）。今后在实现滚动容器时，应从最外层到最内层逐层检查 overflow 设置。此外，AI 在实现前应先考虑用户的完整操作流程，避免 `v-if/v-else` 互斥导致功能不可同时使用的问题。

---

## 2026-07-02 | 语音输入：无法停止与文字重复

#### AI 建议内容
实现 Web Speech API 语音识别时，使用 `continuous: true` + `interimResults: true`，在 `onresult` 中将识别结果追加到 `modelValue`，在 `onend` 中设置 `isRecording = false`。

#### 评估
- **优点**：基本功能可用，中文识别准确率尚可，UI 反馈清晰
- **不足**：
  1. `continuous` 模式下浏览器会自动重启识别，`onend` 触发后又被重启，导致无法通过按钮停止
  2. `interimResults` 是累积性的，每次 `onresult` 将中间结果叠加到已有文本上，造成大量重复

#### 纠正/改进
开发者手动测试后发现问题，AI 修复：
1. 添加 `manualStop` 标志区分手动停止和浏览器自动重启
2. 引入 `baseText` 基线文本，中间结果替换而非叠加

#### 反思
Web Speech API 的 `continuous` 和 `interimResults` 行为与直觉不同。`continuous` 下 `onend` 不代表用户想停止，`interimResults` 每次事件包含的是当前短语的完整中间结果而非增量。AI 在实现 Web API 时应更仔细地查阅文档中的边界行为，而非仅按表面逻辑编码。

---

<!-- 
重点记录以下场景：
1. AI 给出错误或有缺陷的建议时
2. 开发者发现 AI 代码质量问题时
3. 开发者提出比 AI 更优的方案时
4. AI 理解偏差导致返工时
-->
