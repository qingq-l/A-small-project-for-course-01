import hashlib
import json
import math
import re
from datetime import datetime

from sqlalchemy.orm import Session

from ..models import AnalysisMemory, ChatMessage, ChatSession, PgAnalysisMemory


VECTOR_SIZE = 128


class BaseMemoryStore:
    def index_agent_reply(
        self,
        db: Session,
        session_id: int,
        ai_message: ChatMessage,
        reply: dict,
    ):
        raise NotImplementedError

    def search_memories(self, db: Session, query: str, limit: int = 5):
        raise NotImplementedError


class SQLiteMemoryStore(BaseMemoryStore):
    def index_agent_reply(
        self,
        db: Session,
        session_id: int,
        ai_message: ChatMessage,
        reply: dict,
    ) -> AnalysisMemory | None:
        ensure_memory_table(db)
        document = build_memory_document(db, session_id, ai_message, reply)
        if not document:
            return None

        duplicate = _find_recent_duplicate(
            db,
            session_id,
            document["title"],
            document["summary"],
            document["content"],
        )
        if duplicate:
            duplicate.message_id = ai_message.id
            duplicate.title = document["title"]
            duplicate.summary = document["summary"]
            duplicate.content = document["content"]
            duplicate.keywords = document["keywords"]
            duplicate.embedding = document["embedding"]
            duplicate.created_at = datetime.now()
            db.commit()
            db.refresh(duplicate)
            return duplicate

        memory = AnalysisMemory(
            session_id=session_id,
            message_id=ai_message.id,
            source_type="agent_reply",
            title=document["title"],
            summary=document["summary"],
            content=document["content"],
            keywords=document["keywords"],
            embedding=document["embedding"],
            created_at=datetime.now(),
        )
        db.add(memory)
        db.commit()
        db.refresh(memory)
        return memory

    def search_memories(self, db: Session, query: str, limit: int = 5) -> list[dict]:
        ensure_memory_table(db)
        rows = db.query(AnalysisMemory).order_by(AnalysisMemory.created_at.desc()).limit(80).all()
        if not rows:
            return []

        session_titles = _get_session_titles(db, rows)
        parsed_rows = [_serialize_memory_row(row, session_titles.get(row.session_id, "")) for row in rows]
        return rerank_memory_candidates(query, parsed_rows, limit=limit)


class PgvectorMemoryStore(BaseMemoryStore):
    def __init__(self, engine, session_factory):
        self.engine = engine
        self.session_factory = session_factory
        self._ready = False

    def ensure_ready(self):
        if self._ready:
            return
        with self.engine.begin() as conn:
            conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector")
        PgAnalysisMemory.__table__.create(bind=self.engine, checkfirst=True)
        self._ready = True

    def index_agent_reply(
        self,
        db: Session,
        session_id: int,
        ai_message: ChatMessage,
        reply: dict,
    ):
        document = build_memory_document(db, session_id, ai_message, reply)
        if not document:
            return None

        self.ensure_ready()
        with self.session_factory() as memory_db:
            duplicate = _find_recent_pg_duplicate(
                memory_db,
                session_id,
                document["title"],
                document["summary"],
                document["content"],
            )
            if duplicate:
                duplicate.message_id = ai_message.id
                duplicate.title = document["title"]
                duplicate.summary = document["summary"]
                duplicate.content = document["content"]
                duplicate.keywords = document["keywords"]
                duplicate.embedding = document["embedding"]
                duplicate.created_at = datetime.now()
                memory_db.commit()
                memory_db.refresh(duplicate)
                return duplicate

            memory = PgAnalysisMemory(
                session_id=session_id,
                message_id=ai_message.id,
                source_type="agent_reply",
                title=document["title"],
                summary=document["summary"],
                content=document["content"],
                keywords=document["keywords"],
                embedding=document["embedding"],
                created_at=datetime.now(),
            )
            memory_db.add(memory)
            memory_db.commit()
            memory_db.refresh(memory)
            return memory

    def search_memories(self, db: Session, query: str, limit: int = 5) -> list[dict]:
        self.ensure_ready()
        with self.session_factory() as memory_db:
            query_text = str(query or "").strip()
            if query_text:
                query_vector = _embed_text(query_text)
                rows = (
                    memory_db.query(PgAnalysisMemory)
                    .order_by(PgAnalysisMemory.embedding.cosine_distance(query_vector))
                    .limit(40)
                    .all()
                )
            else:
                rows = (
                    memory_db.query(PgAnalysisMemory)
                    .order_by(PgAnalysisMemory.created_at.desc())
                    .limit(80)
                    .all()
                )
        if not rows:
            return []

        session_titles = _get_session_titles(db, rows)
        parsed_rows = [_serialize_memory_row(row, session_titles.get(row.session_id, "")) for row in rows]
        return rerank_memory_candidates(query, parsed_rows, limit=limit)


def ensure_memory_table(db: Session) -> None:
    AnalysisMemory.__table__.create(bind=db.get_bind(), checkfirst=True)


def build_memory_document(
    db: Session,
    session_id: int,
    ai_message: ChatMessage,
    reply: dict,
) -> dict | None:
    if reply.get("msg_type") != "agent":
        return None

    events = (reply.get("chart_data") or {}).get("events", [])
    if not events or _should_skip_index(events):
        return None

    user_msg = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id, ChatMessage.role == "user")
        .order_by(ChatMessage.created_at.desc())
        .first()
    )
    query = user_msg.content if user_msg else ""
    title = _build_title(query, events)
    summary = _build_summary(query, reply.get("content", ""), events)
    payload = _build_memory_payload(query, reply.get("content", ""), events)
    content = json.dumps(payload, ensure_ascii=False)
    search_text = _build_search_text(payload)
    return {
        "session_id": session_id,
        "message_id": ai_message.id,
        "title": title,
        "summary": summary,
        "content": content,
        "keywords": _extract_keywords(search_text),
        "embedding": _embed_text(search_text),
    }


def rerank_memory_candidates(query: str, items: list[dict], limit: int = 5) -> list[dict]:
    query_text = str(query or "").strip()
    if not query_text:
        return _dedupe_search_results(items, limit=limit)

    query_vector = _embed_text(query_text)
    query_tokens = set(_tokenize(query_text))
    scored = []

    for item in items:
        vector_score = _cosine_similarity(query_vector, item.get("_embedding") or [])
        keyword_score = _keyword_overlap(query_tokens, set(item.get("keywords") or []))
        subject_score = _keyword_overlap(query_tokens, _memory_subject_tokens(item))
        focus_score = _focus_score(query_text, item)
        score = vector_score * 0.45 + keyword_score * 0.2 + subject_score * 0.25 + focus_score * 0.1
        if score <= 0:
            continue
        enriched = {**_public_memory_item(item), "score": round(score, 3)}
        scored.append(enriched)

    scored.sort(key=lambda item: (item["score"], item.get("created_at") or ""), reverse=True)
    deduped = _dedupe_search_results(scored, limit=limit)
    return deduped or _dedupe_search_results(items, limit=limit)


def _get_session_titles(db: Session, rows: list[AnalysisMemory]) -> dict[int, str]:
    session_ids = sorted({row.session_id for row in rows if row.session_id})
    if not session_ids:
        return {}
    sessions = db.query(ChatSession).filter(ChatSession.id.in_(session_ids)).all()
    return {session.id: session.title for session in sessions}


def _serialize_memory_row(row: AnalysisMemory, session_title: str) -> dict:
    payload = _parse_memory_content(row.content, row.summary, row.title)
    return {
        "id": row.id,
        "session_id": row.session_id,
        "session_title": session_title,
        "message_id": row.message_id,
        "title": row.title,
        "summary": row.summary,
        "query": payload.get("query", ""),
        "focus_type": payload.get("focus_type", "general_review"),
        "products": payload.get("products", []),
        "categories": payload.get("categories", []),
        "observations": payload.get("observations", []),
        "recommendation_titles": payload.get("recommendation_titles", []),
        "recommendations": payload.get("recommendations", []),
        "chart_titles": payload.get("chart_titles", []),
        "signals": payload.get("signals", []),
        "tool_names": payload.get("tool_names", []),
        "final_answer": payload.get("final_answer", ""),
        "keywords": row.keywords or [],
        "_embedding": _normalize_embedding(row.embedding),
        "score": 0.0,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def _should_skip_index(events: list[dict]) -> bool:
    tool_results = [event for event in events if event.get("type") == "tool_result"]
    if not tool_results:
        return True
    return all(event.get("tool_name") == "history_recall" for event in tool_results)


def _build_title(query: str, events: list[dict]) -> str:
    final_event = next((event for event in reversed(events) if event.get("type") == "final_answer"), None)
    if query:
        return query[:36] + ("..." if len(query) > 36 else "")
    if final_event:
        content = final_event.get("content", "")
        return content[:36] + ("..." if len(content) > 36 else "")
    return "历史经营分析"


def _build_summary(query: str, final: str, events: list[dict]) -> str:
    tool_results = [
        event.get("content", "")
        for event in events
        if event.get("type") == "tool_result" and event.get("content")
    ]
    chart_titles = [
        event.get("chart_title") or event.get("title", "")
        for event in events
        if event.get("type") == "chart"
    ]
    parts = []
    if query:
        parts.append(f"用户问题：{query}")
    if tool_results:
        parts.append("关键观察：" + "；".join(tool_results[:3]))
    if chart_titles:
        parts.append("生成图表：" + "、".join(chart_titles[:3]))
    if final:
        parts.append("结论：" + final[:180])
    return "\n".join(parts)


def _build_memory_payload(query: str, final: str, events: list[dict]) -> dict:
    tool_results = [event for event in events if event.get("type") == "tool_result"]
    chart_titles = [
        event.get("chart_title") or event.get("title", "")
        for event in events
        if event.get("type") == "chart" and (event.get("chart_title") or event.get("title"))
    ]
    tool_names = [event.get("tool_name", "") for event in tool_results if event.get("tool_name")]
    products: list[str] = []
    categories: list[str] = []
    observations: list[str] = []
    recommendation_titles: list[str] = []
    recommendations: list[str] = []
    signals: list[str] = []

    for event in tool_results:
        content = str(event.get("content", "")).strip()
        if content:
            observations.append(content)

        result = event.get("result")
        tool_name = event.get("tool_name")

        if tool_name == "product_profile" and isinstance(result, dict):
            _append_if_present(products, result.get("product"))
            _append_if_present(products, result.get("raw_product"))
            _append_if_present(categories, result.get("category"))
            _append_if_present(recommendations, result.get("advice"))
        elif tool_name in {"ranking", "bottom_products"} and isinstance(result, list):
            for item in result[:5]:
                _append_if_present(products, item.get("name"))
                _append_if_present(products, item.get("raw_name"))
        elif tool_name == "category_share" and isinstance(result, list):
            for item in result[:5]:
                _append_if_present(categories, item.get("name"))
        elif tool_name == "business_recommendation" and isinstance(result, list):
            for item in result[:5]:
                _append_if_present(recommendation_titles, item.get("title"))
                _append_if_present(recommendations, item.get("suggestion"))
                _append_if_present(signals, item.get("evidence"))
        elif tool_name == "abc_analysis" and isinstance(result, dict):
            for product_name in result.get("product_names", [])[:5]:
                _append_if_present(products, product_name)
        elif tool_name == "anomaly_detection" and isinstance(result, list):
            for item in result[:5]:
                _append_if_present(signals, item.get("type"))
                _append_if_present(signals, item.get("date"))
        elif tool_name == "forecast" and isinstance(result, dict):
            summary = result.get("summary", {})
            _append_if_present(signals, summary.get("trend"))
            _append_if_present(signals, summary.get("confidence"))

    if not recommendations and final:
        for line in _split_text_lines(final):
            if any(keyword in line for keyword in ["建议", "优先", "补货", "促销", "曝光", "排查", "观察"]):
                _append_if_present(recommendations, line)

    return {
        "version": 2,
        "query": query,
        "focus_type": _infer_focus_type(query, tool_names),
        "tool_names": _unique_list(tool_names),
        "products": _unique_list(products),
        "categories": _unique_list(categories),
        "observations": _unique_list(observations)[:5],
        "recommendation_titles": _unique_list(recommendation_titles)[:5],
        "recommendations": _unique_list(recommendations)[:5],
        "chart_titles": _unique_list(chart_titles)[:5],
        "signals": _unique_list(signals)[:6],
        "final_answer": final,
    }


def _parse_memory_content(content: str, summary: str, title: str) -> dict:
    raw = str(content or "").strip()
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict) and parsed.get("version"):
                return parsed
        except json.JSONDecodeError:
            pass

    query = ""
    final_answer = ""
    observations = []
    chart_titles = []
    for line in _split_text_lines(summary):
        if line.startswith("用户问题："):
            query = line.replace("用户问题：", "", 1).strip()
        elif line.startswith("关键观察："):
            observations.extend(part.strip() for part in line.replace("关键观察：", "", 1).split("；") if part.strip())
        elif line.startswith("生成图表："):
            chart_titles.extend(part.strip() for part in line.replace("生成图表：", "", 1).split("、") if part.strip())
        elif line.startswith("结论："):
            final_answer = line.replace("结论：", "", 1).strip()

    if not final_answer:
        final_answer = raw or summary

    return {
        "version": 1,
        "query": query,
        "focus_type": "general_review",
        "tool_names": [],
        "products": [],
        "categories": [],
        "observations": observations[:5],
        "recommendation_titles": [],
        "recommendations": [],
        "chart_titles": chart_titles[:5],
        "signals": [],
        "final_answer": final_answer,
        "title": title,
    }


def _build_search_text(payload: dict) -> str:
    fragments = [
        payload.get("query", ""),
        payload.get("focus_type", ""),
        payload.get("final_answer", ""),
        " ".join(payload.get("products", [])),
        " ".join(payload.get("categories", [])),
        " ".join(payload.get("observations", [])),
        " ".join(payload.get("recommendation_titles", [])),
        " ".join(payload.get("recommendations", [])),
        " ".join(payload.get("chart_titles", [])),
        " ".join(payload.get("signals", [])),
    ]
    return "\n".join(fragment for fragment in fragments if fragment)


def _find_recent_duplicate(
    db: Session,
    session_id: int,
    title: str,
    summary: str,
    content: str,
) -> AnalysisMemory | None:
    recent_rows = (
        db.query(AnalysisMemory)
        .filter(AnalysisMemory.session_id == session_id)
        .order_by(AnalysisMemory.created_at.desc())
        .limit(5)
        .all()
    )
    target_signature = _memory_signature(title, summary)
    target_content = _normalize_text(content)
    for row in recent_rows:
        same_signature = _memory_signature(row.title, row.summary) == target_signature
        same_content = _normalize_text(row.content) == target_content
        if same_signature and same_content:
            return row
    return None


def _find_recent_pg_duplicate(
    db: Session,
    session_id: int,
    title: str,
    summary: str,
    content: str,
):
    recent_rows = (
        db.query(PgAnalysisMemory)
        .filter(PgAnalysisMemory.session_id == session_id)
        .order_by(PgAnalysisMemory.created_at.desc())
        .limit(5)
        .all()
    )
    target_signature = _memory_signature(title, summary)
    target_content = _normalize_text(content)
    for row in recent_rows:
        same_signature = _memory_signature(row.title, row.summary) == target_signature
        same_content = _normalize_text(row.content) == target_content
        if same_signature and same_content:
            return row
    return None


def _dedupe_search_results(items: list[dict], limit: int) -> list[dict]:
    results = []
    seen = set()
    for item in items:
        signature = _memory_signature(item.get("title"), item.get("summary"))
        if signature in seen:
            continue
        seen.add(signature)
        results.append(
            {
                **_public_memory_item(item),
                "score": round(float(item.get("score", 0.0) or 0.0), 3),
            }
        )
        if len(results) >= limit:
            break
    return results


def _public_memory_item(item: dict) -> dict:
    return {key: value for key, value in item.items() if not key.startswith("_")}


def _normalize_embedding(value) -> list[float]:
    if value is None:
        return []
    if hasattr(value, "tolist"):
        return value.tolist()
    return list(value)


def _memory_signature(title: str | None, summary: str | None) -> str:
    return f"{_normalize_text(title)}::{_normalize_text(summary)}"


def _memory_subject_tokens(item: dict) -> set[str]:
    fragments = []
    fragments.extend(item.get("products", []))
    fragments.extend(item.get("categories", []))
    fragments.extend(item.get("recommendation_titles", []))
    fragments.extend(item.get("signals", []))
    fragments.extend(item.get("tool_names", []))
    return set(_tokenize(" ".join(fragment for fragment in fragments if fragment)))


def _focus_score(query: str, item: dict) -> float:
    query_text = str(query or "")
    score = 0.0
    focus_type = item.get("focus_type", "")
    if any(keyword in query_text for keyword in ["上次", "之前", "以前", "怎么分析"]):
        score += 0.05
    if "品类" in query_text and focus_type in {"category_review", "business_review"}:
        score += 0.1
    if "建议" in query_text and item.get("recommendations"):
        score += 0.06
    if any(keyword in query_text for keyword in ["一致", "相同", "不同", "变化", "最近几次", "对比"]) and item.get("recommendations"):
        score += 0.08
    if any(keyword in query_text for keyword in ["类似", "案例", "下滑", "突降", "异常"]):
        if focus_type in {"anomaly_review", "business_review", "trend_review", "product_review"}:
            score += 0.08
        if any(keyword in " ".join(item.get("signals", [])) for keyword in ["下滑", "突降", "异常", "回落", "波动"]):
            score += 0.08
    if item.get("products") and any(product and product in query_text for product in item["products"][:3]):
        score += 0.12
    if item.get("categories") and any(category and category in query_text for category in item["categories"][:3]):
        score += 0.08
    if focus_type == "product_review" and any(keyword in query_text for keyword in ["商品", "单品", "这个商品"]):
        score += 0.05
    return min(score, 0.25)


def _infer_focus_type(query: str, tool_names: list[str]) -> str:
    if "product_profile" in tool_names:
        return "product_review"
    if "anomaly_detection" in tool_names:
        return "anomaly_review"
    if "forecast" in tool_names:
        return "forecast_review"
    if "abc_analysis" in tool_names:
        return "abc_review"
    if "sales_trend" in tool_names:
        return "trend_review"
    if "category_share" in tool_names:
        return "category_review"
    if "ranking" in tool_names or "bottom_products" in tool_names:
        return "ranking_review"
    if "business_recommendation" in tool_names:
        return "business_review"
    if "history_recall" in tool_names:
        return "history_review"

    lowered = str(query or "").lower()
    if any(keyword in lowered for keyword in ["商品", "单品", "product"]):
        return "product_review"
    if any(keyword in lowered for keyword in ["异常", "下滑", "突降", "波动"]):
        return "anomaly_review"
    return "general_review"


def _split_text_lines(text: str) -> list[str]:
    return [line.strip(" -•\t") for line in str(text or "").splitlines() if line.strip()]


def _append_if_present(target: list[str], value: str | None) -> None:
    text = str(value or "").strip()
    if text:
        target.append(text)


def _unique_list(values: list[str]) -> list[str]:
    seen = set()
    result = []
    for value in values:
        normalized = _normalize_text(value)
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        result.append(str(value).strip())
    return result


def _normalize_text(text: str | None) -> str:
    return " ".join(str(text or "").strip().lower().split())


def _tokenize(text: str) -> list[str]:
    normalized = str(text or "").lower()
    tokens = re.findall(r"[a-z0-9_]+|[\u4e00-\u9fff]{2,}", normalized)
    chinese = "".join(re.findall(r"[\u4e00-\u9fff]", normalized))
    tokens.extend(chinese[index:index + 2] for index in range(max(len(chinese) - 1, 0)))
    tokens.extend(chinese[index:index + 3] for index in range(max(len(chinese) - 2, 0)))
    stopwords = {"这个", "那个", "一下", "分析", "查询", "数据", "商品", "销售", "结果"}
    return [token for token in tokens if len(token) >= 2 and token not in stopwords]


def _extract_keywords(text: str, limit: int = 24) -> list[str]:
    tokens = _tokenize(text)
    counts: dict[str, int] = {}
    for token in tokens:
        counts[token] = counts.get(token, 0) + 1
    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [token for token, _ in ordered[:limit]]


def _embed_text(text: str) -> list[float]:
    vector = [0.0] * VECTOR_SIZE
    for token in _tokenize(text):
        digest = hashlib.md5(token.encode("utf-8")).hexdigest()
        index = int(digest[:8], 16) % VECTOR_SIZE
        sign = 1 if int(digest[8:10], 16) % 2 == 0 else -1
        vector[index] += sign
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [round(value / norm, 6) for value in vector]


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    return max(0.0, sum(a * b for a, b in zip(left, right)))


def _keyword_overlap(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / max(len(left), 1)
