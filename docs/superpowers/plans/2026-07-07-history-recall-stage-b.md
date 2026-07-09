# Stage B History Recall Enhancement Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Strengthen `history_recall` so the sales analysis agent can answer cross-session review questions with concrete observations, conclusions, and recommendation comparisons.

**Architecture:** Keep the current SQLite schema unchanged and continue storing memory rows in `analysis_memories`. Enrich the serialized payload inside `content`, improve retrieval scoring in `memory_service`, and teach `agent_service` to organize recalled memories into three user-facing answer modes: latest review, consistency comparison, and similar-case recall.

**Tech Stack:** FastAPI, SQLAlchemy ORM, local SQLite memory store, Vue 3, Element Plus, built-in `unittest`

## Global Constraints

- Do not introduce a database migration for Stage B; continue using `AnalysisMemory.content` as the structured payload carrier.
- Reuse the existing single-agent execution flow and `history_recall` tool entry rather than introducing multi-agent orchestration.
- Keep all user-facing history wording aligned with the current product direction: cross-session review should feel like “经营分析复盘”, not generic vector search.
- Prefer focused backend verification over broad infrastructure changes; add only the minimum new test surface needed for this stage.
- Keep `AGENTS.md` as the long-lived project brief and update stage progress only in `docs/next-phase-goal.md` and collaboration logs.

---

### Task 1: Verify and harden structured memory indexing

**Files:**
- Modify: `backend/app/services/memory_service.py`
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/test_history_recall_stage_b.py`

**Interfaces:**
- Consumes: `index_agent_reply(db: Session, session_id: int, ai_message: ChatMessage, reply: dict) -> AnalysisMemory | None`
- Produces: `search_memories(db: Session, query: str, limit: int = 5) -> list[dict]` returning structured fields including `session_title`, `products`, `categories`, `observations`, `recommendations`, `chart_titles`, `signals`, and `final_answer`

- [ ] **Step 1: Add a focused regression test for structured memory parsing and history-only skip rules**

```python
class HistoryRecallMemoryTests(unittest.TestCase):
    def test_skip_index_when_reply_only_contains_history_recall(self):
        memory = memory_service.index_agent_reply(self.db, self.session.id, self.ai_message, self.history_only_reply)
        self.assertIsNone(memory)

    def test_search_returns_structured_memory_fields(self):
        memory_service.index_agent_reply(self.db, self.session.id, self.ai_message, self.product_reply)
        rows = memory_service.search_memories(self.db, "上次红色盒装口琴是怎么分析的", limit=3)
        self.assertGreaterEqual(len(rows), 1)
        self.assertIn("observations", rows[0])
        self.assertIn("recommendations", rows[0])
        self.assertIn("final_answer", rows[0])
```

- [ ] **Step 2: Run the focused backend test and confirm the current failure surface**

Run: `python -m unittest backend.tests.test_history_recall_stage_b -v`  
Expected: at least one failure if structured output or skip logic is still incomplete

- [ ] **Step 3: Adjust `memory_service.py` only where the test exposes gaps**

```python
def _should_skip_index(events: list[dict]) -> bool:
    tool_results = [event for event in events if event.get("type") == "tool_result"]
    if not tool_results:
        return True
    return all(event.get("tool_name") == "history_recall" for event in tool_results)


def _serialize_memory_row(row: AnalysisMemory, session_title: str) -> dict:
    payload = _parse_memory_content(row.content, row.summary, row.title)
    return {
        "id": row.id,
        "session_id": row.session_id,
        "session_title": session_title,
        "observations": payload.get("observations", []),
        "recommendations": payload.get("recommendations", []),
        "final_answer": payload.get("final_answer", ""),
        ...
    }
```

- [ ] **Step 4: Re-run the focused backend test**

Run: `python -m unittest backend.tests.test_history_recall_stage_b -v`  
Expected: PASS

### Task 2: Teach the agent to answer cross-session review questions

**Files:**
- Modify: `backend/app/services/agent_service.py`
- Test: `backend/tests/test_history_recall_stage_b.py`

**Interfaces:**
- Consumes: `results["history_recall"]["data"]` structured rows from `memory_service.search_memories`
- Produces: `_compose_final_answer(query: str, observations: list[str], results: dict[str, dict]) -> str` that supports:
  - latest detail review
  - recommendation consistency review
  - similar case recall

- [ ] **Step 1: Add failing tests for the three required cross-session question classes**

```python
def test_latest_review_answer_includes_observations(self):
    answer = agent_service._compose_final_answer("上次这个商品是怎么分析的", [], self.history_results)
    self.assertIn("关键观察", answer)

def test_consistency_review_compares_recommendations(self):
    answer = agent_service._compose_final_answer("最近几次对这个品类的建议是否一致", [], self.category_history_results)
    self.assertTrue("一致" in answer or "分歧" in answer)

def test_similar_case_answer_mentions_reference_case(self):
    answer = agent_service._compose_final_answer("有没有类似的销量下滑案例", [], self.anomaly_history_results)
    self.assertIn("类似案例", answer)
```

- [ ] **Step 2: Run the focused backend test to confirm the answer formatter is still too weak**

Run: `python -m unittest backend.tests.test_history_recall_stage_b -v`  
Expected: failures in the new answer-format tests

- [ ] **Step 3: Implement dedicated history answer helpers in `agent_service.py`**

```python
def _compose_final_answer(query: str, observations: list[str], results: dict[str, dict]) -> str:
    memories = results.get("history_recall", {}).get("data") or []
    if memories:
        return _compose_history_recall_answer(query, memories)
    ...


def _compose_history_recall_answer(query: str, memories: list[dict]) -> str:
    if _is_consistency_review(query):
        return _build_consistency_answer(memories)
    if _is_similar_case_review(query):
        return _build_similar_case_answer(memories)
    return _build_latest_review_answer(memories)
```

- [ ] **Step 4: Expand history query detection only enough to support Stage B phrasing**

```python
def _is_history_question(text: str) -> bool:
    return _contains(text, [
        "上次", "之前", "以前", "历史", "类似", "回顾", "复盘",
        "记得", "有没有分析过", "最近几次", "是否一致", "案例"
    ])
```

- [ ] **Step 5: Re-run the focused backend test**

Run: `python -m unittest backend.tests.test_history_recall_stage_b -v`  
Expected: PASS

### Task 3: Make the capability visible in the product surface

**Files:**
- Modify: `frontend/src/views/ChatAnalysisView.vue`
- Modify: `docs/agent-demo-script.md`

**Interfaces:**
- Consumes: existing quick-command structure in the chat view and the current demo script sections
- Produces: visible “历史复盘” prompts and a demo path that covers the three required question classes

- [ ] **Step 1: Add a new quick-command category for history review prompts**

```javascript
{ category: '历史复盘', items: [
  { icon: 'Clock', label: '上次怎么分析', command: '上次红色盒装口琴是怎么分析的？' },
  { icon: 'RefreshRight', label: '建议是否一致', command: '最近几次对这个品类的建议是否一致？' },
  { icon: 'DocumentCopy', label: '类似下滑案例', command: '有没有类似的销量下滑案例？' },
]}
```

- [ ] **Step 2: Expand the demo script with a three-question history-memory sequence**

```markdown
## 历史记忆演示

1. 先做一次单品分析和一次品类/异常分析，形成可召回样本。
2. 依次提问：
   - 上次红色盒装口琴是怎么分析的？
   - 最近几次对这个品类的建议是否一致？
   - 有没有类似的销量下滑案例？
3. 讲解 Agent 不只返回标题，还会提炼关键观察、建议共识和相似案例。
```

- [ ] **Step 3: Build the frontend to catch syntax regressions**

Run: `npm.cmd run build`  
Expected: build succeeds

### Task 4: Verify, then synchronize stage documents

**Files:**
- Modify: `docs/next-phase-goal.md`
- Modify: `docs/ai-collaboration-log.md`

**Interfaces:**
- Consumes: successful backend test evidence and frontend build evidence
- Produces: Stage B progress notes, verification evidence, and collaboration history aligned with the new memory capability

- [ ] **Step 1: Run backend compile verification**

Run: `python -m compileall app`  
Expected: compile succeeds without syntax errors

- [ ] **Step 2: Run the focused backend history-recall tests**

Run: `python -m unittest backend.tests.test_history_recall_stage_b -v`  
Expected: PASS

- [ ] **Step 3: Update `docs/next-phase-goal.md` with Stage B execution or completion status**

```markdown
#### 本轮完成情况

- [x] 历史记忆已按用户问题、观察、图表和建议做结构化沉淀
- [x] `history_recall` 可回答“上次怎么分析”“建议是否一致”“类似案例”三类复盘问题
- [x] 对话页快捷指令与演示脚本已补齐历史复盘入口
```

- [ ] **Step 4: Append a collaboration-log entry with requirement, solution, decision, and verification evidence**

```markdown
## 2026-07-07 13:xx Stage B 历史记忆增强

- 需求：增强 `history_recall` 的跨会话复盘能力
- 方案：结构化沉淀记忆 + 三类历史回答组织 + 前端演示入口补齐
- 决策：继续复用 SQLite 表结构，不引入迁移
- 验证：`python -m unittest backend.tests.test_history_recall_stage_b -v`，`npm.cmd run build`
```
