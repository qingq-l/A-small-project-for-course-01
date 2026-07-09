from typing import Any, Callable, Iterator

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..models import SalesRecord
from . import analysis_service as analysis
from . import llm_service
from . import memory_service
from .chart_tools import (
    build_bar_chart,
    build_forecast_chart,
    build_line_chart,
    build_pareto_chart,
    build_pie_chart,
)
from .db_adapter import SalesDatabaseAdapter


class SummaryParams(BaseModel):
    days: int | None = Field(default=30, description="按数据集最新日期回看 N 天；为空表示全量数据")


class RankingParams(BaseModel):
    top_n: int = Field(default=5, ge=1, le=20, description="返回商品数量")
    days: int = Field(default=30, ge=1, le=365, description="按数据集最新日期回看 N 天")


class TrendParams(BaseModel):
    period: str = Field(default="auto", description="趋势粒度；auto 表示按文件时间跨度自动选择")


class ForecastParams(BaseModel):
    history_days: int | None = Field(default=None, description="预测使用的历史天数；为空表示使用全文件时间跨度")
    horizon: int | None = Field(default=None, ge=1, le=30, description="后推模拟周期数；为空表示按文件跨度自动选择")


class ProductParams(BaseModel):
    product: str = Field(default="", description="用户提到的商品名、展示名或商品关键词")
    days: int | None = Field(default=None, description="按数据集最新日期回看 N 天；为空表示全文件时间跨度")


class HistoryRecallParams(BaseModel):
    query: str = Field(default="", description="需要检索的历史分析问题或业务关键词")
    limit: int = Field(default=5, ge=1, le=8, description="返回历史记忆数量")


class EmptyParams(BaseModel):
    pass


def _schema(model: type[BaseModel]) -> dict:
    if hasattr(model, "model_json_schema"):
        return model.model_json_schema()
    return model.schema()


TOOL_SCHEMAS = {
    "sales_summary": SummaryParams,
    "ranking": RankingParams,
    "bottom_products": RankingParams,
    "category_share": EmptyParams,
    "sales_trend": TrendParams,
    "abc_analysis": EmptyParams,
    "forecast": ForecastParams,
    "product_profile": ProductParams,
    "history_recall": HistoryRecallParams,
    "anomaly_detection": EmptyParams,
    "business_recommendation": EmptyParams,
}


TOOL_CATALOG = [
    {
        "name": name,
        "schema": _schema(model),
    }
    for name, model in TOOL_SCHEMAS.items()
]


PLAN_TITLES = {
    "sales_summary": "读取销售总览",
    "ranking": "识别热销商品",
    "bottom_products": "识别低动销商品",
    "category_share": "分析品类结构",
    "sales_trend": "分析销售趋势",
    "abc_analysis": "执行 ABC 贡献分析",
    "forecast": "模拟样本后续销售额",
    "product_profile": "分析单品表现",
    "history_recall": "检索历史分析记忆",
    "anomaly_detection": "检测异常波动",
    "business_recommendation": "生成经营建议",
}


PLAN_CHART_TOOLS = {
    "ranking": "bar",
    "category_share": "pie",
    "sales_trend": "line",
    "abc_analysis": "pareto",
    "forecast": "forecast",
    "product_profile": "product_line",
}


def run_agent(db: Session, query: str, session_id: int | None = None) -> dict:
    adapter = SalesDatabaseAdapter(db)
    events: list[dict] = []

    if not adapter.has_data():
        final = "当前还没有可分析的销售数据。请先在数据管理页上传文件或生成样本数据，然后我就可以按智能分析流程为你拆解问题、生成图表和给出建议。"
        events.append(_event("warning", "数据检查", final, status="blocked"))
        return _reply(final, events, [])

    plan = _build_plan(db, query)
    events.append(_event(
        "plan",
        "分析计划",
        f"我会分 {len(plan)} 步完成这次销售分析。",
        status="ready",
        steps=[{**step, "status": "pending"} for step in plan],
    ))

    observations: list[str] = []
    last_results: dict[str, dict] = {}

    for index, step in enumerate(plan, start=1):
        tool_name = step["tool"]
        params = step.get("params", {})
        events.append(_event(
            "tool_call",
            f"调用工具：{step['title']}",
            step.get("reason", ""),
            status="called",
            tool_name=tool_name,
            args=params,
            step_index=index,
        ))

        try:
            result = _execute_tool(db, tool_name, params)
        except Exception as exc:
            retry_params = _safe_default_params(tool_name)
            events.append(_event(
                "tool_retry",
                f"重试工具：{step['title']}",
                "参数不符合工具要求，已使用安全默认参数重新执行。",
                status="retrying",
                tool_name=tool_name,
                args=retry_params,
                step_index=index,
            ))
            result = _execute_tool(db, tool_name, retry_params)

        last_results[tool_name] = result
        observation = result.get("observation", "工具执行完成。")
        observations.append(observation)
        events.append(_event(
            "tool_result",
            f"观察结果：{step['title']}",
            observation,
            status="done",
            tool_name=tool_name,
            result=result.get("data"),
            step_index=index,
        ))

        chart_event = _build_chart_event(step, result, index)
        if chart_event:
            events.append(chart_event)

    final = _compose_final_answer(query, observations, last_results)
    polished = llm_service.polish_chat_reply(
        query=query,
        intent="agent_analysis",
        base_reply=final,
        data_context={"observations": observations[:8]},
    )
    if polished:
        final = polished

    events.append(_event("final_answer", "分析结论", final, status="done"))
    return _reply(final, events, plan)


def run_agent_stream(db: Session, query: str, session_id: int | None = None) -> Iterator[dict]:
    """按经营分析助理事件顺序产出流式消息，最终返回完整 reply。"""
    adapter = SalesDatabaseAdapter(db)
    events: list[dict] = []

    if not adapter.has_data():
        final = "当前还没有可分析的销售数据。请先在数据管理页上传文件或生成样本数据，然后我就可以按智能分析流程为你拆解问题、生成图表和给出建议。"
        warning = _event("warning", "数据检查", final, status="blocked")
        events.append(warning)
        yield {"type": "event", "event": warning}
        yield {"type": "complete", "reply": _reply(final, events, [])}
        return

    plan = _build_plan(db, query)
    plan_event = _event(
        "plan",
        "分析计划",
        f"我会分 {len(plan)} 步完成这次销售分析。",
        status="ready",
        steps=[{**step, "status": "pending"} for step in plan],
    )
    events.append(plan_event)
    yield {"type": "event", "event": plan_event}

    observations: list[str] = []
    last_results: dict[str, dict] = {}

    for index, step in enumerate(plan, start=1):
        tool_name = step["tool"]
        params = step.get("params", {})
        call_event = _event(
            "tool_call",
            f"调用工具：{step['title']}",
            step.get("reason", ""),
            status="called",
            tool_name=tool_name,
            args=params,
            step_index=index,
        )
        events.append(call_event)
        yield {"type": "event", "event": call_event}

        try:
            result = _execute_tool(db, tool_name, params)
        except Exception:
            retry_params = _safe_default_params(tool_name)
            retry_event = _event(
                "tool_retry",
                f"重试工具：{step['title']}",
                "参数不符合工具要求，已使用安全默认参数重新执行。",
                status="retrying",
                tool_name=tool_name,
                args=retry_params,
                step_index=index,
            )
            events.append(retry_event)
            yield {"type": "event", "event": retry_event}
            result = _execute_tool(db, tool_name, retry_params)

        last_results[tool_name] = result
        observation = result.get("observation", "工具执行完成。")
        observations.append(observation)
        result_event = _event(
            "tool_result",
            f"观察结果：{step['title']}",
            observation,
            status="done",
            tool_name=tool_name,
            result=result.get("data"),
            step_index=index,
        )
        events.append(result_event)
        yield {"type": "event", "event": result_event}

        chart_event = _build_chart_event(step, result, index)
        if chart_event:
            events.append(chart_event)
            yield {"type": "event", "event": chart_event}

    final = _compose_final_answer(query, observations, last_results)
    polished = llm_service.polish_chat_reply(
        query=query,
        intent="agent_analysis",
        base_reply=final,
        data_context={"observations": observations[:8]},
    )
    if polished:
        final = polished

    final_event = _event("final_answer", "分析结论", final, status="done")
    events.append(final_event)
    yield {"type": "event", "event": final_event}
    yield {"type": "complete", "reply": _reply(final, events, plan)}


def _build_plan(db: Session, query: str) -> list[dict]:
    llm_plan = llm_service.plan_tool_calls(query=query, tool_catalog=TOOL_CATALOG)
    normalized_llm_plan = _normalize_llm_plan(llm_plan)
    if normalized_llm_plan:
        return normalized_llm_plan
    return _build_rule_plan(db, query)


def _build_rule_plan(db: Session, query: str) -> list[dict]:
    q = query.lower()
    days = _extract_days(q) or 30
    top_n = _extract_top_n(q) or 5
    plan: list[dict] = []

    def add(tool: str, title: str, reason: str, params: dict | None = None, chart: str | None = None):
        if any(step["tool"] == tool for step in plan):
            return
        plan.append({
            "tool": tool,
            "title": title,
            "reason": reason,
            "params": params or {},
            "chart_tool": chart,
        })

    if _is_history_question(q):
        add(
            "history_recall",
            "检索历史分析记忆",
            "用户正在询问过往分析或类似结论，先从历史记忆中检索相关报告摘要。",
            {"query": query, "limit": 5},
        )
        return plan

    product_match = analysis.resolve_product_name(db, query)
    if product_match:
        add(
            "product_profile",
            "分析单品表现",
            f"识别到用户关注商品「{product_match['name']}」，先查看该商品的销量、销售额、排名和趋势。",
            {"product": product_match["raw_name"], "days": days if _extract_days(q) else None},
            "product_line",
        )
        return plan
    if _looks_like_product_question(q):
        add(
            "product_profile",
            "匹配单品信息",
            "用户的问题像是在查询某个具体商品，但暂未识别到明确商品名，先尝试给出可查询商品示例。",
            {"product": query, "days": days if _extract_days(q) else None},
        )
        return plan

    if _contains(q, ["建议", "策略", "优化", "经营", "备货", "促销"]):
        add("sales_summary", "读取销售总览", "先确认销售规模、销量和订单基线。", {"days": days})
        add("ranking", "识别热销商品", "找出样本窗口内最值得保障供给和曝光的商品。", {"top_n": top_n, "days": days}, "bar")
        add("bottom_products", "识别低动销商品", "发现需要促销、组合销售或复盘的商品。", {"top_n": 3, "days": days})
        add("category_share", "分析品类结构", "判断销售额是否过度集中在少数品类。", {}, "pie")
        add("business_recommendation", "生成经营建议", "结合本地规则输出可执行建议。")
        return plan

    if _contains(q, ["abc", "帕累托", "贡献", "核心商品"]):
        add("abc_analysis", "执行 ABC 贡献分析", "按销售额贡献识别 A/B/C 类商品。", {}, "pareto")
        add("business_recommendation", "补充经营建议", "给出核心商品和长尾商品的处理建议。")
        return plan

    if _contains(q, ["预测", "未来", "预估", "forecast"]):
        add("forecast", "模拟样本后续销售额", "基于样本历史趋势和移动均值估算后续窗口销售额。", {}, "forecast")
        return plan

    if _contains(q, ["品类", "占比", "饼图"]):
        add("category_share", "分析品类占比", "汇总各品类销售额贡献。", {}, "pie")
        return plan

    if _contains(q, ["趋势", "走势", "折线", "变化"]):
        add("sales_trend", "分析销售趋势", "按文件完整时间跨度聚合销售额，并自动选择合适粒度。", {}, "line")
        return plan

    if _contains(q, ["异常", "波动", "突增", "突降"]):
        add("anomaly_detection", "检测异常波动", "识别偏离平均水平较大的销售日期。")
        return plan

    if _contains(q, ["最低", "最少", "滞销"]):
        add("bottom_products", "识别低动销商品", "按销量从低到高找出滞销风险商品。", {"top_n": top_n, "days": days})
        return plan

    if _contains(q, ["排行", "top", "前", "最高", "最多", "热销"]):
        add("ranking", "生成商品销量排行", "按销量聚合商品，找出热销对象。", {"top_n": top_n, "days": days}, "bar")
        return plan

    add("sales_summary", "读取销售总览", "先回答销售规模、销量和订单概况。", {"days": days})
    add("sales_trend", "补充趋势观察", "给出全文件时间跨度内的销售额变化趋势。", {}, "line")
    return plan


def _normalize_llm_plan(raw_plan: list[dict] | None) -> list[dict] | None:
    if not raw_plan or not isinstance(raw_plan, list):
        return None

    normalized_plan: list[dict] = []
    seen_tools = set()

    for item in raw_plan:
        if not isinstance(item, dict):
            return None

        tool_name = str(item.get("tool") or "").strip()
        if not tool_name or tool_name not in TOOL_SCHEMAS or tool_name in seen_tools:
            return None

        schema = TOOL_SCHEMAS[tool_name]
        try:
            parsed = schema(**(item.get("params") or {}))
        except Exception:
            return None

        params = parsed.model_dump() if hasattr(parsed, "model_dump") else parsed.dict()
        normalized_plan.append({
            "tool": tool_name,
            "title": PLAN_TITLES.get(tool_name, tool_name),
            "reason": str(item.get("reason") or "模型已根据当前问题组织该工具步骤。").strip(),
            "params": params,
            "chart_tool": PLAN_CHART_TOOLS.get(tool_name),
        })
        seen_tools.add(tool_name)

    return normalized_plan or None


def _execute_tool(db: Session, tool_name: str, params: dict) -> dict:
    schema = TOOL_SCHEMAS[tool_name]
    parsed = schema(**params)
    args = parsed.model_dump() if hasattr(parsed, "model_dump") else parsed.dict()
    return TOOL_HANDLERS[tool_name](db, **args)


def _tool_sales_summary(db: Session, days: int | None = 30) -> dict:
    data = analysis.get_sales_summary(db, days=days)
    scope = "全量数据" if days is None else f"截至数据最新日期的近{days}天"
    return {
        "data": data,
        "observation": (
            f"先看整体盘面：{scope}累计销售额为 ¥{data['total_amount']:,.0f}，"
            f"共售出 {data['total_qty']:,} 件商品，形成 {data['order_count']} 笔记录，"
            f"平均单价约 ¥{data['avg_price']:,.1f}。这个规模可以作为后续判断热销、滞销和备货优先级的基线。"
        ),
    }


def _tool_ranking(db: Session, top_n: int = 5, days: int = 30) -> dict:
    data = analysis.get_ranking(db, top_n=top_n, days=days)
    names = "、".join(item["name"] for item in data[:3]) or "暂无"
    return {
        "data": data,
        "observation": (
            f"热销端主要集中在 {names}。这些商品是样本近{days}天窗口内最能承接需求的主力款，"
            f"建议优先保障库存、页面曝光和活动资源。下面的排行图可以直观看出头部商品的销量差距。"
        ),
    }


def _tool_bottom_products(db: Session, top_n: int = 3, days: int = 30) -> dict:
    all_data = analysis.get_ranking(db, top_n=100, days=days)
    data = sorted(all_data, key=lambda item: item["sales"])[:top_n]
    names = "、".join(item["name"] for item in data[:3]) or "暂无"
    return {
        "data": data,
        "observation": (
            f"另一侧需要关注低动销商品：{names}。这类商品不一定要马上下架，"
            f"但适合检查价格、库存位置和曝光入口，也可以尝试与热销商品做组合销售。"
        ),
    }


def _tool_category_share(db: Session) -> dict:
    data = analysis.get_category(db)
    if not data:
        return {"data": [], "observation": "暂无品类数据。"}
    total = sum(item["value"] for item in data)
    top = data[0]
    share = top["value"] / total * 100 if total else 0
    return {
        "data": data,
        "observation": (
            f"从品类结构看，{top['name']} 是当前贡献最高的品类，销售额占比约 {share:.1f}%。"
            f"如果这个占比持续偏高，后续经营上既要守住优势品类，也要留意过度依赖单一品类的风险。"
        ),
    }


def _tool_sales_trend(db: Session, period: str = "auto") -> dict:
    data = analysis.get_trend(db, period=period)
    if not data.get("dates"):
        return {"data": data, "observation": "暂无趋势数据。"}
    max_sales = max(data["sales"])
    min_sales = min(data["sales"])
    return {
        "data": data,
        "observation": (
            f"趋势部分覆盖文件中 {data.get('date_span', len(data['dates']))} 天跨度，当前按{data.get('granularity_label', '自动粒度')}展示，"
            f"单周期最高销售额约 ¥{max_sales:,.0f}，最低约 ¥{min_sales:,.0f}。如果高低点差距较大，说明样本窗口内销售受活动、库存或流量波动影响较明显。"
        ),
    }


def _tool_abc_analysis(db: Session) -> dict:
    data = analysis.get_abc_analysis(db)
    summary = data.get("summary", {})
    return {
        "data": data,
        "observation": f"ABC 分类结果：A 类 {summary.get('A', 0)} 个，B 类 {summary.get('B', 0)} 个，C 类 {summary.get('C', 0)} 个。",
    }


def _tool_forecast(db: Session, history_days: int | None = None, horizon: int | None = None) -> dict:
    data = analysis.get_sales_forecast(db, history_days=history_days, horizon=horizon)
    summary = data.get("summary", {})
    unit = summary.get("horizon_unit", "天")
    horizon_value = summary.get("horizon", horizon or 0)
    return {
        "data": data,
        "observation": (
            f"按{summary.get('granularity_label', '自动粒度')}建模，从数据集最新日期后推{horizon_value}{unit}的模拟预测销售额约 ¥{summary.get('predicted_total', 0):,.0f}，"
            f"单周期均值约 ¥{summary.get('period_average', 0):,.0f}，可信度 {summary.get('confidence', '未知')}。"
        ),
    }


def _tool_product_profile(db: Session, product: str = "", days: int | None = None) -> dict:
    data = analysis.get_product_profile(db, product_query=product, days=days)
    if not data.get("matched"):
        suggestions = "、".join(item["name"] for item in data.get("suggestions", [])[:5]) or "暂无"
        return {
            "data": data,
            "observation": f"没有匹配到明确的单个商品。可以尝试输入更完整的商品名，例如：{suggestions}。",
        }

    trend = data.get("trend", {})
    period_count = len(trend.get("dates", []))
    rank_text = []
    if data.get("quantity_rank"):
        rank_text.append(f"销量排名第 {data['quantity_rank']} 位")
    if data.get("amount_rank"):
        rank_text.append(f"销售额排名第 {data['amount_rank']} 位")
    rank_part = "，".join(rank_text) or "排名信息暂不可用"
    return {
        "data": data,
        "observation": (
            f"单品「{data['product']}」在样本窗口内销售额为 ¥{data['total_amount']:,.0f}，"
            f"销量 {data['total_qty']:,} 件，平均单价约 ¥{data['avg_price']:,.2f}，{rank_part}。"
            f"该商品销售额占全局约 {data['amount_share']}%，趋势图覆盖 {period_count} 个{trend.get('granularity_label', '周期')}。"
            f"{data['advice']}"
        ),
    }


def _tool_history_recall(db: Session, query: str = "", limit: int = 5) -> dict:
    data = memory_service.search_memories(db, query=query, limit=limit)
    if not data:
        return {
            "data": [],
            "observation": "暂时没有检索到相关历史分析。可以先完成几次经营分析，系统会自动沉淀可回忆的分析摘要。",
        }

    top = data[0]
    titles = "、".join(item["title"] for item in data[:3])
    top_observation = _first_meaningful_text(top.get("observations", []))
    top_recommendation = _first_meaningful_text(top.get("recommendations", []))
    detail_parts = []
    if top_observation:
        detail_parts.append(f"最值得参考的观察是：{top_observation}")
    if top_recommendation:
        detail_parts.append(f"可复用的建议是：{top_recommendation}")
    return {
        "data": data,
        "observation": (
            f"已从历史分析记忆中找到 {len(data)} 条相关记录，最相关的是「{top['title']}」。"
            f"可参考的历史主题包括：{titles}。"
            + (" ".join(detail_parts) if detail_parts else "")
        ),
    }


def _tool_anomaly_detection(db: Session) -> dict:
    data = analysis.get_anomalies(db)
    if not data:
        return {"data": [], "observation": "暂未发现显著异常波动。"}
    first = data[0]
    return {
        "data": data,
        "observation": f"检测到 {len(data)} 个异常点，最明显的是 {first['date']} 的{first['type']}波动。",
    }


def _tool_business_recommendation(db: Session) -> dict:
    data = analysis.get_business_recommendations(db)
    if not data:
        return {"data": [], "observation": "暂无足够数据生成经营建议。"}
    titles = "、".join(item["title"] for item in data[:3])
    return {
        "data": data,
        "observation": f"结合前面的数据，我把建议收敛为 {len(data)} 个方向，重点是：{titles}。",
    }


TOOL_HANDLERS: dict[str, Callable[..., dict]] = {
    "sales_summary": _tool_sales_summary,
    "ranking": _tool_ranking,
    "bottom_products": _tool_bottom_products,
    "category_share": _tool_category_share,
    "sales_trend": _tool_sales_trend,
    "abc_analysis": _tool_abc_analysis,
    "forecast": _tool_forecast,
    "product_profile": _tool_product_profile,
    "history_recall": _tool_history_recall,
    "anomaly_detection": _tool_anomaly_detection,
    "business_recommendation": _tool_business_recommendation,
}


def _build_chart_event(step: dict, result: dict, step_index: int) -> dict | None:
    chart_tool = step.get("chart_tool")
    data = result.get("data")
    if not chart_tool or not data:
        return None

    title = "数据图表"
    option: dict[str, Any] | None = None

    if chart_tool == "pie":
        title = "品类销售额占比"
        option = build_pie_chart(data)
    elif chart_tool == "bar":
        title = "商品销量排行"
        option = build_bar_chart(
            [item["name"] for item in data],
            [item["sales"] for item in data],
            "销量",
        )
    elif chart_tool == "line":
        title = "销售额趋势"
        option = build_line_chart(data.get("dates", []), data.get("sales", []), "销售额")
    elif chart_tool == "pareto":
        title = "商品销售额帕累托分析"
        option = build_pareto_chart(data)
    elif chart_tool == "forecast":
        title = "样本后续销售额模拟预测"
        option = build_forecast_chart(data)
    elif chart_tool == "product_line":
        trend = data.get("trend", {})
        if trend.get("dates"):
            title = f"{data.get('product', '单品')}销售额趋势"
            option = build_line_chart(trend.get("dates", []), trend.get("sales", []), "销售额")

    if not option:
        return None

    return _event(
        "chart",
        title,
        "图表工具已根据分析结果生成可视化。",
        status="done",
        chart_title=title,
        chart_data=option,
        tool_name=f"{chart_tool}_chart_tool",
        step_index=step_index,
    )


def _compose_final_answer(query: str, observations: list[str], results: dict[str, dict]) -> str:
    memories = results.get("history_recall", {}).get("data") or []
    if memories:
        return _compose_history_recall_answer(query, memories)

    product_profile = results.get("product_profile", {}).get("data")
    if product_profile and product_profile.get("matched"):
        return (
            f"这次单品分析的重点是「{product_profile['product']}」。"
            f"它在样本窗口内累计销售额 ¥{product_profile['total_amount']:,.0f}，"
            f"销量 {product_profile['total_qty']:,} 件，销售额排名第 {product_profile.get('amount_rank') or '暂无'} 位。"
            f"从趋势和贡献看，建议是：{product_profile['advice']}"
        )
    if product_profile and not product_profile.get("matched"):
        suggestions = "、".join(item["name"] for item in product_profile.get("suggestions", [])[:5]) or "热销商品名称"
        return f"这次没有匹配到明确的单个商品。建议输入更完整的商品名，或者先试试这些当前样本里的商品：{suggestions}。"

    recommendations = results.get("business_recommendation", {}).get("data") or []
    if recommendations:
        first = recommendations[0]
        advice_lines = [f"- {item['title']}：{item['suggestion']}" for item in recommendations[:3]]
        return (
            f"综合来看，这次分析的核心不是单纯看哪个商品卖得最多，而是把热销、低动销和品类结构放在一起判断。"
            f"当前最优先的动作是「{first['title']}」：{first['suggestion']}\n\n"
            "后续可以按这几个方向执行：\n" + "\n".join(advice_lines)
        )

    if observations:
        return (
            "综合来看，本次分析已经完成。整体数据、关键变化和可视化结果已经按顺序整理在上方，"
            "可以优先关注波动较大的指标，再结合图表判断是否需要进一步查看单品或品类明细。"
        )

    return "本次智能分析已完成，但当前数据不足以形成更明确的经营建议。"


def _reply(final: str, events: list[dict], plan: list[dict]) -> dict:
    return {
        "content": final,
        "msg_type": "agent",
        "chart_title": "智能分析过程",
        "chart_data": {
            "events": events,
            "plan": plan,
            "tool_catalog": TOOL_CATALOG,
        },
    }


def _event(event_type: str, title: str, content: str, status: str = "done", **extra) -> dict:
    event = {
        "type": event_type,
        "title": title,
        "content": content,
        "status": status,
    }
    event.update(extra)
    return event


def _contains(text: str, keywords: list[str]) -> bool:
    return any(keyword in text for keyword in keywords)


def _extract_number(text: str) -> int | None:
    import re

    match = re.search(r"(\d+)", text)
    return int(match.group(1)) if match else None


def _extract_top_n(text: str) -> int | None:
    import re

    patterns = [
        r"(?:top|前)\s*(\d+)",
        r"(\d+)\s*(?:个|款|名)?\s*(?:商品)?\s*(?:排行|排名)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return min(max(int(match.group(1)), 1), 20)
    return None


def _extract_days(text: str) -> int | None:
    import re

    match = re.search(r"(?:最近|近|过去)?\s*(\d+)\s*天", text)
    return int(match.group(1)) if match else None


def _looks_like_product_question(text: str) -> bool:
    if _contains(text, ["哪些", "排行", "排名", "top", "前", "最高", "最低", "热销", "滞销", "品类", "abc", "帕累托"]):
        return False
    return _contains(text, ["单品", "具体商品", "这个商品", "该商品", "商品的销售", "产品的销售", "查询"]) and _contains(
        text,
        ["商品", "产品", "销售", "销量", "销售额", "表现", "趋势", "走势", "数据"],
    )


def _is_history_question(text: str) -> bool:
    return _contains(
        text,
        [
            "上次",
            "之前",
            "以前",
            "历史",
            "类似",
            "相似",
            "回顾",
            "复盘",
            "记得",
            "有没有分析过",
            "最近几次",
            "是否一致",
            "案例",
        ],
    )


def _compose_history_recall_answer(query: str, memories: list[dict]) -> str:
    if _is_consistency_review(query):
        return _build_consistency_review_answer(_select_consistency_memories(memories))
    if _is_similar_case_review(query):
        return _build_similar_case_answer(_select_similar_case_memories(memories))
    return _build_latest_review_answer(memories)


def _build_latest_review_answer(memories: list[dict]) -> str:
    top = memories[0]
    lines = [f"我找回了最近一次最相关的历史分析「{_memory_label(top)}」。"]

    session_title = str(top.get("session_title") or "").strip()
    if session_title:
        lines.append(f"它来自历史会话「{session_title}」。")

    key_observations = _take_texts(top.get("observations", []), limit=2)
    if key_observations:
        lines.append("关键观察：" + "；".join(_sentence_text(text) for text in key_observations) + "。")

    chart_titles = _take_texts(top.get("chart_titles", []), limit=2)
    if chart_titles:
        lines.append("当时重点查看了：" + "、".join(_sentence_text(text) for text in chart_titles) + "。")

    recommendations = _take_texts(top.get("recommendations", []), limit=2)
    if recommendations:
        lines.append("当时给出的建议：" + "；".join(_sentence_text(text) for text in recommendations) + "。")

    final_answer = str(top.get("final_answer") or "").strip()
    if final_answer:
        lines.append(f"结论可以概括为：{_sentence_text(final_answer)}。")

    return "\n".join(lines)


def _build_consistency_review_answer(memories: list[dict]) -> str:
    recent = memories[:3]
    titles = "、".join(_unique_memory_labels(recent))
    recommendation_lists = [_take_texts(item.get("recommendations", []), limit=3) for item in recent]
    repeated, differing = _compare_recommendations(recommendation_lists)
    lines = [f"我回看了最近几次相关复盘，主要参考的是：{titles}。"]

    if len(recent) == 1:
        lines.append("目前只找到 1 条直接相关的历史复盘，还不足以判断建议是否长期一致。")
    elif repeated:
        lines.append("结论上看，这几次建议整体比较一致。")
        lines.append("重复出现的动作包括：" + "；".join(_sentence_text(text) for text in repeated[:3]) + "。")
    elif any(recommendation_lists):
        lines.append("结论上看，这几次建议不算完全一致，更像是在同一方向下调整执行重点。")
        lines.append("差异主要体现在：" + "；".join(_sentence_text(text) for text in differing[:3]) + "。")
    else:
        lines.append("这些历史记录里缺少足够明确的建议字段，目前更适合先参考观察结论。")

    supporting_observations = _take_texts(
        [text for item in recent for text in item.get("observations", [])],
        limit=2,
    )
    if supporting_observations:
        lines.append("支撑这些建议的共同观察是：" + "；".join(_sentence_text(text) for text in supporting_observations) + "。")

    return "\n".join(lines)


def _build_similar_case_answer(memories: list[dict]) -> str:
    similar = memories[:3]
    top = similar[0]
    lines = [f"我找到了 {len(similar)} 个可参考的类似案例，其中最接近的是「{_memory_label(top)}」。"]

    signals = _take_texts(top.get("signals", []), limit=3)
    if signals:
        lines.append("它当时暴露出的信号包括：" + "、".join(_sentence_text(text) for text in signals) + "。")

    top_observations = _take_texts(top.get("observations", []), limit=2)
    if top_observations:
        lines.append("案例里的关键观察是：" + "；".join(_sentence_text(text) for text in top_observations) + "。")

    top_recommendations = _take_texts(top.get("recommendations", []), limit=2)
    if top_recommendations:
        lines.append("当时采取或建议的动作是：" + "；".join(_sentence_text(text) for text in top_recommendations) + "。")

    if len(similar) > 1:
        extra_titles = "、".join(_unique_memory_labels(similar[1:]))
        if extra_titles:
            lines.append(f"另外还能参考：{extra_titles}。")

    final_answer = str(top.get("final_answer") or "").strip()
    if final_answer:
        lines.append(f"如果套回当前问题，这个案例最值得借鉴的结论是：{_sentence_text(final_answer)}。")

    return "\n".join(lines)


def _is_consistency_review(query: str) -> bool:
    text = str(query or "")
    return _contains(text, ["最近几次", "是否一致", "一致", "相同", "不同", "变化", "对比"])


def _is_similar_case_review(query: str) -> bool:
    text = str(query or "")
    return _contains(text, ["类似", "相似", "案例", "下滑", "突降", "异常"])


def _compare_recommendations(recommendation_lists: list[list[str]]) -> tuple[list[str], list[str]]:
    normalized_to_original: dict[str, str] = {}
    counts: dict[str, int] = {}

    for recs in recommendation_lists:
        seen_in_single_memory = set()
        for rec in recs:
            normalized = _normalize_compare_text(rec)
            if not normalized or normalized in seen_in_single_memory:
                continue
            seen_in_single_memory.add(normalized)
            normalized_to_original.setdefault(normalized, rec.strip())
            counts[normalized] = counts.get(normalized, 0) + 1

    repeated = [normalized_to_original[key] for key, count in counts.items() if count >= 2]
    differing = [normalized_to_original[key] for key, count in counts.items() if count == 1]
    return repeated, differing


def _select_consistency_memories(memories: list[dict]) -> list[dict]:
    preferred = [
        item
        for item in memories
        if item.get("recommendations")
        and item.get("focus_type") in {"business_review", "category_review", "abc_review", "ranking_review"}
    ]
    if len(preferred) >= 2:
        return preferred

    fallback = [item for item in memories if item.get("recommendations")]
    return fallback or memories


def _select_similar_case_memories(memories: list[dict]) -> list[dict]:
    preferred = [
        item
        for item in memories
        if item.get("focus_type") == "anomaly_review"
        or _memory_matches_keywords(item, ["下滑", "突降", "异常", "回落", "波动"])
    ]
    return preferred or memories


def _memory_matches_keywords(item: dict, keywords: list[str]) -> bool:
    fragments = [
        item.get("title", ""),
        item.get("summary", ""),
        item.get("final_answer", ""),
        " ".join(item.get("signals", [])),
        " ".join(item.get("observations", [])),
    ]
    text = "\n".join(fragment for fragment in fragments if fragment)
    return any(keyword in text for keyword in keywords)


def _memory_label(item: dict) -> str:
    products = _take_texts(item.get("products", []), limit=1)
    if products:
        return f"{products[0]}单品分析"

    categories = _take_texts(item.get("categories", []), limit=1)
    if categories:
        return f"{categories[0]}经营复盘"

    title = str(item.get("title") or "").strip()
    session_title = str(item.get("session_title") or "").strip()
    if title and not title.startswith(("请", "帮我", "有没有", "上次", "最近几次")):
        if any(keyword in title for keyword in ["复盘", "分析", "案例"]) and len(title) <= 24:
            return title

    if session_title and not session_title.startswith("测试"):
        return session_title

    return title or "历史分析"


def _unique_memory_labels(memories: list[dict]) -> list[str]:
    labels = []
    seen = set()
    for item in memories:
        label = _memory_label(item)
        normalized = _normalize_compare_text(label)
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        labels.append(label)
    return labels


def _take_texts(values: list[str], limit: int = 2) -> list[str]:
    results = []
    seen = set()
    for value in values:
        text = str(value or "").strip()
        normalized = _normalize_compare_text(text)
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        results.append(text)
        if len(results) >= limit:
            break
    return results


def _first_meaningful_text(values: list[str]) -> str:
    texts = _take_texts(values, limit=1)
    return texts[0] if texts else ""


def _normalize_compare_text(text: str) -> str:
    return "".join(str(text or "").strip().split())


def _sentence_text(text: str) -> str:
    return str(text or "").strip().rstrip("。；，,;")


def _safe_default_params(tool_name: str) -> dict:
    defaults = {
        "sales_summary": {"days": 30},
        "ranking": {"top_n": 5, "days": 30},
        "bottom_products": {"top_n": 3, "days": 30},
        "sales_trend": {},
        "forecast": {},
        "product_profile": {"product": ""},
        "history_recall": {"query": "", "limit": 5},
    }
    return defaults.get(tool_name, {})
