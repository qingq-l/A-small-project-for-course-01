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
- **图表**: ECharts（已封装为 EChart.vue 组件）
- **报告导出**: html2canvas + jsPDF

### 后端（已搭建）
- **框架**: FastAPI (Python)
- **数据库**: SQLite（通过 SQLAlchemy ORM）
- **数据处理**: Pandas（数据聚合、统计分析）
- **文件处理**: openpyxl / python-multipart（Excel/CSV 上传解析）
- **对话分析**: 本地工具调用 + 规则规划，DeepSeek 仅作可选增强

---

## 目录结构规划

```
project/
  frontend/               # 前端项目
    src/
      assets/             # 静态资源
      components/         # 公共组件（ChatInput, EChart, SideBar）
      views/              # 页面视图
        ChatAnalysisView.vue # 对话分析助手（主页面）
        DashboardView.vue    # 数据可视化看板
        DataManageView.vue   # 数据管理（上传、预览、字段映射）
        HistoryView.vue      # 历史记录与报告导出
      composables/        # 组合式函数（usePromptChips）
      stores/             # Pinia 状态管理
      utils/              # 工具函数（sampleData）
      App.vue             # 根组件（SideBar + el-tabs 布局）
      main.js             # 入口（注册 Pinia、Element Plus）
    vite.config.js        # Vite 配置（含 /api 代理）
  backend/                # 后端项目
    app/
      main.py             # FastAPI 入口，CORS 配置
      config.py           # 环境变量配置
      database.py         # SQLAlchemy 引擎和 Session
      models.py           # 数据库模型（3张表）
      schemas.py          # Pydantic 请求/响应模型
      routers/            # API 路由（data, dashboard, chat）
      services/           # 业务逻辑（data_service, analysis_service, chat_service）
    requirements.txt
    .env / .env.example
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

### 配置与代码分离
- 环境变量、密钥、API 地址等禁止写死在代码中
- 后端使用 `.env` 文件 + `python-dotenv` 管理配置，`.env` 加入 `.gitignore`
- 前端环境变量使用 Vite 的 `import.meta.env.VITE_*` 前缀
- 数据库路径、端口号等可变参数统一从环境变量读取
- 提供 `.env.example` 模板文件，说明各变量用途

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
- 趋势分析（折线图、环比同比），默认按文件实际时间跨度自动选择粒度：15 天以内按日，16-92 天按周，92 天以上按月
- 预测分析基于文件时间跨度和数据集最新日期后推模拟，不固定写死为“未来 7 天”
- 真实英文商品数据在展示层生成中文商品名，同时保留 raw_name/raw_product 便于追溯
- 异常与摘要（阈值判断、文字简报）
- 对话导出为文本/图片
- 流式回复模拟（保留动画效果）

### 二、数据可视化看板（独立页面）
- 核心指标卡片（总销售额、总销量、平均单价、环比增长率）
- 实时热销滚动榜（Top10，动画滚动）
- 趋势大图（折线图），覆盖全文件时间跨度并按 15 天以内日粒度、16-92 天周粒度、92 天以上月粒度展示
- 后续销售模拟预测按同一文件跨度规则自动选择预测周期和显示粒度
- 分类对比（饼图/柱状图）
- 商品贡献 ABC / 帕累托分析基于全量商品分层，图表最多展示 80 个核心商品；若仍未覆盖目标贡献率，则合并“其他商品”保证累计占比表达完整
- 数据表格（排序、筛选、分页）
- 与对话联动：点击图表自动发送查询

### 三、数据管理（复用文档上传页样式）
- CSV/Excel/TXT/TSV 上传，预览前100行
- 数据替换与字段映射，字段项由后端适配器下发，支持必填/可选说明
- 支持不同真实文件字段名自动识别，销售额可由“销量 × 单价”派生，单价可由“销售额 ÷ 销量”估算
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

## 当前产品方向

- 当前系统已经从“销售数据问答页”升级为“Agent 化销售分析工作台”。
- 聊天页仍是核心入口，但用户看到的应是“分析任务执行过程”，而不是单纯模板问答。
- 看板、数据管理、历史记录、报告导出和真实数据适配都应继续围绕这个 Agent 主线服务。

---

## 复用与实现倾向

- 优先复用现有聊天页、侧边栏、布局框架和样式体系，不为“看起来像重构”而重做 UI。
- 聊天页、看板页和历史页只接收聚合后的展示数据，避免前端直接处理大批量明细。
- 新增分析能力时，优先扩展现有工具链和适配器边界，不直接引入完整多 Agent / MCP / Worktree 机制。
- 当前阶段目标、已完成能力、路线排序和暂缓范围统一维护在 `docs/next-phase-goal.md`，不要继续把阶段进度堆回 `AGENTS.md`。

---

## 文档分工

- `AGENTS.md`：长期有效的项目背景、编码规范、协作要求和演示口径。
- `docs/next-phase-goal.md`：当前阶段路线、已完成基线、后续目标、暂缓范围和验收标准。
- `docs/decisions.md`：ADR 形式的技术决策记录。
- `docs/ai-collaboration-log.md`：按时间顺序沉淀每次 AI 协作过程。

---

## 性能与演示策略

- 默认演示数据使用 `project_ready_sample_5000.csv`，体现真实订单规模和完整看板效果
- 字段映射适配演示使用 `demo_field_mapping_variant.csv`，字段名不同、缺销售额和品类，用于展示自动映射、销售额派生和缺失品类兜底
- 大数据量场景下，后端优先使用 SQL 聚合，前端仅展示 TopN、分页/限量表格和有限图表点
- ABC / 帕累托分析保留全量分层统计，但图表只展示核心商品前若干项，避免页面渲染大量商品标签
- 面向历史真实数据演示时，页面和对话文案统一使用“数据集最新日期”“样本窗口”“后续模拟预测”等表述，避免暗示数据发生在系统当前日期附近

---

## 常用命令

```bash
# 前端开发
cd frontend
npm install
npm run dev

# 后端开发
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
