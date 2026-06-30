# 热销产品销售数据统计分析系统

## 项目概述
基于现有"AI 对话式文档处理系统"前端样式，改造为"热销产品销售数据分析系统"。核心交互沿用对话助手模式，用户通过聊天窗口输入自然语言或点击快捷问题，系统返回分析文本及可视化图表。同时包含独立数据看板、数据上传管理、历史记录、报告导出等页面。

**核心目标**：最大化复用原有前端样式与交互逻辑，后端实现尽量简单，整体实现难度低，但功能呈现丰富。

---

## 技术栈

### 前端（已有基础）
- **框架**: Vue 3（Composition API, `<script setup>`）
- **构建工具**: Vite 7
- **UI 组件库**: Element Plus
- **图标**: @element-plus/icons-vue
- **HTTP**: Axios
- **状态管理**: 暂用 `ref()` + `localStorage`，按需引入 Pinia
- **路由**: 暂用 `el-tabs`，按需引入 Vue Router
- **图表**: ECharts（需新增）
- **报告导出**: html2canvas + jsPDF（需新增）

### 后端（待开发）
- **框架**: Flask (Python) 或 Express (Node.js)
- **数据库**: SQLite 或 JSON 文件存储
- **数据处理**: Pandas (Python) 或 JS 内置统计

---

## 目录结构规划

```
project/
  frontend/               # 前端项目
    src/
      assets/             # 静态资源
      components/         # 公共组件（新增图表卡片等）
      views/              # 页面视图
        DocChatView.vue   # 改造为：对话分析助手（主页面）
        DashboardView.vue # 新增：数据可视化看板
        DataManageView.vue# 新增：数据管理（上传、预览、字段映射）
        HistoryView.vue   # 改造：历史记录与报告导出
      composables/        # 组合式函数（新增）
      stores/             # Pinia 状态管理（新增）
      utils/              # 工具函数
      App.vue             # 根组件（更新导航）
      main.js             # 入口
      router/             # Vue Router（新增）
  backend/                # 后端项目（待创建）
  docs/                   # AI 协作记录与项目文档
```

---

## 编码规范

### 通用
- 使用中文注释，关键逻辑处说明意图
- 组件命名：PascalCase（如 `SalesChart.vue`）
- 函数/变量：camelCase
- CSS 类名：kebab-case，优先使用 Element Plus 主题变量
- 优先复用现有样式，保持视觉一致性

### Vue 组件
- 统一使用 `<script setup>` 语法
- Props 使用 `defineProps` + TypeScript 类型（如有 TS）或运行时声明
- Emit 使用 `defineEmits`
- 组件文件单一职责，超过 300 行考虑拆分

### 新增图表组件
- 封装为独立组件（如 `SalesRankChart.vue`, `TrendLineChart.vue`）
- 接收 `data` prop，内部处理 ECharts option
- 支持 resize 响应式

---

## 功能模块

### 一、智能对话分析助手（主页面，核心复用）
完全复用 `DocChatView.vue` 的聊天界面，扩展消息类型：
- 基础数据查询（总销售额、单商品、最高/最低值）
- 排行与占比（Top N、贡献占比饼图、滞销预警）
- 趋势分析（折线图、环比同比）
- 异常与摘要（阈值判断、文字简报）
- 对话导出为文本/图片
- 流式回复模拟（保留动画效果）

### 二、数据可视化看板（独立页面）
- 核心指标卡片（总销售额、总销量、平均单价、环比增长率）
- 实时热销滚动榜（Top10，动画滚动）
- 趋势大图（折线图）
- 分类对比（饼图/柱状图）
- 数据表格（排序、筛选、分页）
- 与对话联动：点击图表自动发送查询

### 三、数据管理（复用文档上传页样式）
- CSV/Excel 上传，预览前100行
- 数据替换与字段映射
- 内置样本数据集（200条以上）
- 数据清洗提示（缺失值、重复值检测）

### 四、对话历史与报告
- 对话记录列表（复用历史页）
- 星标/收藏对话
- 一键生成分析报告（图文）
- 报告导出 PDF/长图（html2canvas + jsPDF）
- 报告模板（月度销售总结、商品分析报告）

### 五、系统增强（可选）
- 暗黑模式/主题色切换
- 快捷指令面板
- 语音输入（Web Speech API）
- 模拟实时数据（每10秒生成新销售数据）

---

## AI 协作记录要求（课程核心要求）

**重要**：每次与 AI 交互时，需在 `docs/` 目录下同步更新协作记录。

### 记录文件结构
```
docs/
  ai-collaboration-log.md    # 主协作日志（按时间顺序）
  critical-thinking.md       # 批判性思维记录（对 AI 建议的评估与纠正）
  decisions.md               # 技术决策记录（ADR 格式）
```

### 记录内容要求
1. **协作日志** (`ai-collaboration-log.md`)
   - 日期时间
   - 开发者提出的问题/需求
   - AI 给出的建议/方案
   - 开发者的采纳/修改/拒绝决定
   - 最终实现结果

2. **批判性思维** (`critical-thinking.md`)
   - AI 建议的优点与不足
   - 开发者纠正 AI 错误的具体案例
   - 对 AI 生成代码的质量评估
   - 改进思路与反思

3. **技术决策** (`decisions.md`)
   - 使用 ADR（Architecture Decision Record）格式
   - 背景、决策、后果

### Agent 协作时的记录规则
- 当开发者提出需求时，Agent 应在协作日志中追加条目
- 当 Agent 的方案被纠正或拒绝时，记录原因与最终方案
- 当开发者发现 AI 错误时，重点记录在 `critical-thinking.md`
- 每次重大技术决策同步更新 `decisions.md`

---

## 复用分析

| 原模块 | 复用方式 | 改动点 |
|--------|----------|--------|
| DocChatView.vue | 完全复用 UI 结构 | 消息类型支持图表卡片；快捷问题文案替换 |
| SideBar.vue | 改造为全局导航 | 改为路由导航菜单，移除知识库上传 |
| App.vue | 保留布局框架 | 替换为 Vue Router 视图，更新菜单项 |
| 样式/主题 | 直接复用 | 保持一致性，新增图表配色变量 |

---

## 开发优先级

1. **P0**: 对话分析助手（核心功能）+ 后端基础 API
2. **P1**: 数据看板 + 数据管理（上传/样本数据）
3. **P2**: 历史记录与报告导出
4. **P3**: 系统增强功能（暗黑模式、语音输入等）

---

## 常用命令

```bash
# 前端开发
cd frontend
npm install
npm run dev

# 后端开发（待创建）
cd backend
# Python Flask
pip install -r requirements.txt
python app.py
# 或 Node.js
npm install
npm start
```
