import re
from datetime import datetime
from sqlalchemy.orm import Session

from ..models import ChatSession, ChatMessage
from . import agent_service
from . import analysis_service as analysis
from . import llm_service
from . import memory_service


def _detect_intent(query: str) -> dict:
    q = query.lower()
    result = {"intent": "unknown", "params": {}}

    if any(k in q for k in ["预测", "预估", "未来", "预计", "forecast"]):
        result["intent"] = "forecast"
    elif any(k in q for k in ["abc", "帕累托", "贡献商品", "核心商品", "商品贡献"]):
        result["intent"] = "abc"
    elif any(k in q for k in ["占比", "饼图", "品类", "各品类"]):
        result["intent"] = "category"
    elif any(k in q for k in ["趋势", "折线", "走势", "变化"]):
        product = _extract_product(q)
        if product:
            result["params"]["product"] = product
            result["intent"] = "product_trend"
        else:
            result["intent"] = "trend"
    elif any(k in q for k in ["排行", "top", "前", "最高", "最多", "热销"]):
        n = _extract_number(q)
        result["params"]["top_n"] = n or 5
        result["intent"] = "ranking"
    elif any(k in q for k in ["最低", "最少", "滞销", "最差"]):
        n = _extract_number(q)
        result["params"]["top_n"] = n or 3
        result["intent"] = "bottom"
    elif any(k in q for k in ["异常", "突增", "突降", "波动"]):
        result["intent"] = "anomaly"
    elif any(k in q for k in ["建议", "策略", "优化", "怎么做", "经营", "提升", "改进"]):
        result["intent"] = "recommendation"
    elif any(k in q for k in ["摘要", "简报", "总结", "概览"]):
        result["intent"] = "summary"
    elif any(k in q for k in ["销售额", "总销售", "总销", "总收入"]):
        result["intent"] = "sales_total"
    elif any(k in q for k in ["订单", "订单数"]):
        result["intent"] = "order_count"
    else:
        product = _extract_product(q)
        if product:
            result["params"]["product"] = product
            result["intent"] = "product_query"

    if result["intent"] in ("sales_total", "order_count", "summary"):
        days = _extract_days(q)
        if days is not None:
            result["params"]["days"] = days
        elif _is_all_scope(q):
            result["params"]["days"] = None

    return result


def _extract_number(text: str) -> int | None:
    match = re.search(r"(\d+)", text)
    return int(match.group(1)) if match else None


def _extract_days(text: str) -> int | None:
    match = re.search(r"(?:近|最近|过去)?\s*(\d+)\s*天", text)
    return int(match.group(1)) if match else None


def _is_all_scope(text: str) -> bool:
    all_keywords = ["全部", "所有", "全量", "总共", "一共", "总共有", "订单总数", "总订单"]
    return any(keyword in text for keyword in all_keywords)


def _extract_product(text: str) -> str | None:
    known = ["蓝牙耳机", "运动T恤", "保温杯", "手机壳", "充电宝", "数据线",
             "鼠标垫", "键盘", "台灯", "收纳盒", "运动鞋", "卫衣",
             "牛肉干", "坚果礼盒", "有机牛奶", "无线鼠标", "护手霜", "帆布包",
             "休闲短裤", "咖啡礼盒"]
    for p in known:
        if p in text:
            return p
    return None


def _build_category_chart(data: list[dict]) -> dict:
    return {
        "tooltip": {"trigger": "item", "formatter": "{b}: ¥{c} ({d}%)"},
        "color": ["#409eff", "#10b981", "#f59e0b", "#722ed1", "#ef4444"],
        "series": [{
            "type": "pie", "radius": ["35%", "60%"], "center": ["50%", "50%"],
            "itemStyle": {"borderRadius": 4, "borderColor": "#fff", "borderWidth": 2},
            "label": {"formatter": "{b}\n{d}%", "fontSize": 11},
            "data": [{"value": item["value"], "name": item["name"]} for item in data]
        }]
    }


def _build_trend_chart(trend: dict) -> dict:
    return {
        "tooltip": {"trigger": "axis"},
        "grid": {"left": 50, "right": 20, "top": 15, "bottom": 30},
        "xAxis": {"type": "category", "data": trend["dates"], "axisLabel": {"fontSize": 11}},
        "yAxis": {"type": "value", "splitLine": {"lineStyle": {"color": "#f1f5f9"}}, "axisLabel": {"fontSize": 11}},
        "series": [{
            "type": "line", "smooth": True, "symbol": "circle", "symbolSize": 6,
            "lineStyle": {"width": 3, "color": "#409eff"},
            "itemStyle": {"color": "#409eff"},
            "areaStyle": {"color": {"type": "linear", "x": 0, "y": 0, "x2": 0, "y2": 1,
                          "colorStops": [{"offset": 0, "color": "rgba(64,158,255,0.2)"}, {"offset": 1, "color": "rgba(64,158,255,0)"}]}},
            "data": trend["sales"] if "sales" in trend else trend.get("quantities", [])
        }]
    }


def _build_pareto_chart(data: dict) -> dict:
    return {
        "tooltip": {"trigger": "axis"},
        "legend": {"data": ["销售额", "累计占比"], "bottom": 0},
        "grid": {"left": 55, "right": 45, "top": 20, "bottom": 55},
        "xAxis": {
            "type": "category",
            "data": data["product_names"],
            "axisLabel": {"fontSize": 10, "rotate": 35},
        },
        "yAxis": [
            {"type": "value", "name": "销售额", "axisLabel": {"formatter": "¥{value}"}},
            {"type": "value", "name": "累计占比", "min": 0, "max": 100, "axisLabel": {"formatter": "{value}%"}},
        ],
        "series": [
            {
                "name": "销售额",
                "type": "bar",
                "data": data["amounts"],
                "itemStyle": {"color": "#409eff", "borderRadius": [4, 4, 0, 0]},
                "barWidth": 16,
            },
            {
                "name": "累计占比",
                "type": "line",
                "yAxisIndex": 1,
                "data": data["cumulative_rates"],
                "smooth": True,
                "symbol": "circle",
                "symbolSize": 5,
                "lineStyle": {"width": 3, "color": "#f59e0b"},
                "itemStyle": {"color": "#f59e0b"},
            },
        ],
    }


def _build_forecast_chart(data: dict) -> dict:
    return {
        "tooltip": {"trigger": "axis"},
        "legend": {"data": ["历史销售额", "预测销售额"], "bottom": 0},
        "grid": {"left": 55, "right": 20, "top": 20, "bottom": 45},
        "xAxis": {
            "type": "category",
            "data": data["combined_dates"],
            "axisLabel": {"fontSize": 10, "rotate": 30},
        },
        "yAxis": {
            "type": "value",
            "axisLabel": {"formatter": "¥{value}"},
            "splitLine": {"lineStyle": {"color": "#f1f5f9"}},
        },
        "series": [
            {
                "name": "历史销售额",
                "type": "line",
                "smooth": True,
                "data": data["actual_series"],
                "lineStyle": {"width": 3, "color": "#409eff"},
                "itemStyle": {"color": "#409eff"},
                "symbol": "circle",
                "symbolSize": 5,
            },
            {
                "name": "预测销售额",
                "type": "line",
                "smooth": True,
                "data": data["forecast_series"],
                "lineStyle": {"width": 3, "type": "dashed", "color": "#f59e0b"},
                "itemStyle": {"color": "#f59e0b"},
                "symbol": "circle",
                "symbolSize": 5,
            },
        ],
    }


def _format_recommendations(items: list[dict], ai_enhanced: str | None = None) -> str:
    if ai_enhanced:
        return "经营建议（AI增强）：\n" + ai_enhanced

    lines = []
    for index, item in enumerate(items, start=1):
        lines.append(
            f"{index}. {item['title']}\n"
            f"依据：{item['evidence']}\n"
            f"建议：{item['suggestion']}"
        )
    return "经营建议：\n" + "\n\n".join(lines)


def process_chat(db: Session, query: str, session_id: int | None = None) -> dict:
    session_id = create_user_message(db, query, session_id)

    reply = agent_service.run_agent(db, query, session_id=session_id)
    ai_msg = save_ai_reply(db, session_id, reply)
    memory_service.index_agent_reply(db, session_id, ai_msg, reply)

    return {
        "session_id": session_id,
        "reply": {
            "id": ai_msg.id,
            "role": ai_msg.role,
            "content": ai_msg.content,
            "msg_type": ai_msg.msg_type,
            "chart_title": ai_msg.chart_title,
            "chart_data": ai_msg.chart_data,
            "created_at": ai_msg.created_at.isoformat() if ai_msg.created_at else None,
        }
    }


def create_user_message(db: Session, query: str, session_id: int | None = None) -> int:
    if session_id is None:
        title = query[:20] + ("..." if len(query) > 20 else "")
        session = ChatSession(title=title, created_at=datetime.now())
        db.add(session)
        db.flush()
        session_id = session.id

    user_msg = ChatMessage(
        session_id=session_id, role="user", content=query,
        msg_type="text", created_at=datetime.now()
    )
    db.add(user_msg)
    db.commit()
    return session_id


def save_ai_reply(db: Session, session_id: int, reply: dict) -> ChatMessage:
    ai_msg = ChatMessage(
        session_id=session_id, role="ai", content=reply["content"],
        msg_type=reply.get("msg_type", "text"),
        chart_title=reply.get("chart_title"),
        chart_data=reply.get("chart_data"),
        created_at=datetime.now()
    )
    db.add(ai_msg)
    db.commit()
    db.refresh(ai_msg)
    return ai_msg


def format_chat_reply(ai_msg: ChatMessage) -> dict:
    return {
        "id": ai_msg.id,
        "role": ai_msg.role,
        "content": ai_msg.content,
        "msg_type": ai_msg.msg_type,
        "chart_title": ai_msg.chart_title,
        "chart_data": ai_msg.chart_data,
        "created_at": ai_msg.created_at.isoformat() if ai_msg.created_at else None,
    }


def _handle_intent(db: Session, intent: dict, query: str) -> dict:
    action = intent["intent"]
    params = intent["params"]

    def get_scope_summary():
        days = params.get("days", 30)
        scope_text = "全量数据" if days is None else f"近{days}天"
        return analysis.get_sales_summary(db, days=days), scope_text

    def finalize(reply: dict, data_context: dict | None = None, enable_polish: bool = True) -> dict:
        if enable_polish and reply.get("content"):
            polished = llm_service.polish_chat_reply(
                query=query,
                intent=action,
                base_reply=reply["content"],
                data_context=data_context or {},
            )
            if polished:
                reply["content"] = polished
        return reply

    if action == "category":
        data = analysis.get_category(db)
        if not data:
            return finalize({"content": "暂无数据，请先上传数据或生成样本数据。"}, enable_polish=False)
        total = sum(d["value"] for d in data)
        desc = "、".join(f"{d['name']}（{d['value']/total*100:.0f}%）" for d in data[:3])
        return finalize({
            "content": f"各品类销售占比：{desc}。",
            "msg_type": "chart", "chart_title": "各品类销售额占比",
            "chart_data": _build_category_chart(data)
        }, {"category": data, "total_amount": total})

    elif action == "forecast":
        data = analysis.get_sales_forecast(db)
        if not data["history_dates"]:
            return finalize({"content": "暂无数据，请先上传数据或生成样本数据后再进行销售预测。"}, enable_polish=False)
        summary = data["summary"]
        trend_text = {"up": "上升", "down": "下降", "flat": "平稳"}.get(summary["trend"], "平稳")
        return finalize({
            "content": (
                f"按{summary.get('granularity_label', '自动粒度')}从数据集最新日期后推 {summary['horizon']}{summary.get('horizon_unit', '期')}的模拟预测销售额约为 ¥{summary['predicted_total']:,.0f}，"
                f"单周期均值约 ¥{summary.get('period_average', summary.get('daily_average', 0)):,.0f}，趋势判断为{trend_text}，"
                f"预测可信度：{summary['confidence']}。"
            ),
            "msg_type": "chart",
            "chart_title": "样本后续销售额模拟预测",
            "chart_data": _build_forecast_chart(data),
        }, {"forecast_summary": summary})

    elif action == "abc":
        data = analysis.get_abc_analysis(db)
        if not data["items"]:
            return finalize({"content": "暂无数据，请先上传数据或生成样本数据。"}, enable_polish=False)
        summary = data["summary"]
        a_items = [item for item in data["items"] if item["level"] == "A"]
        top_names = "、".join(item["product"] for item in a_items[:3]) or "暂无"
        return finalize({
            "content": (
                f"ABC 商品贡献分析：A 类 {summary['A']} 个、B 类 {summary['B']} 个、C 类 {summary['C']} 个。"
                f"A 类核心商品包括：{top_names}，建议优先保障库存和推广资源。"
            ),
            "msg_type": "chart",
            "chart_title": "商品销售额帕累托分析",
            "chart_data": _build_pareto_chart(data),
        }, {"abc_summary": summary, "top_a_products": a_items[:5]})

    elif action == "trend":
        data = analysis.get_trend(db)
        if not data["dates"]:
            return finalize({"content": "暂无趋势数据，请先上传数据或生成样本数据。"}, enable_polish=False)
        return finalize({
            "content": f"全文件销售额走势按{data.get('granularity_label', '自动粒度')}展示：最高 ¥{max(data['sales']):,.0f}，最低 ¥{min(data['sales']):,.0f}。",
            "msg_type": "chart", "chart_title": "全文件销售额趋势",
            "chart_data": _build_trend_chart(data)
        }, {"trend": data})

    elif action == "product_trend":
        product = params["product"]
        data = analysis.get_product_trend(db, product)
        if not data["dates"]:
            return finalize({"content": f"未找到 {product} 的销售数据。"}, enable_polish=False)
        return finalize({
            "content": f"{product} 在样本窗口内的销量走势，共 {len(data['dates'])} 天数据。",
            "msg_type": "chart", "chart_title": f"{product} 销量趋势",
            "chart_data": _build_trend_chart({"dates": data["dates"], "sales": data["quantities"]})
        }, {"product": product, "trend": data})

    elif action == "ranking":
        top_n = params.get("top_n", 5)
        data = analysis.get_ranking(db, top_n=top_n)
        if not data:
            return finalize({"content": "暂无排行数据，请先上传数据或生成样本数据。"}, enable_polish=False)
        lines = [f"{i+1}. {item['name']} — {item['sales']:,} 件" for i, item in enumerate(data)]
        return finalize({"content": f"销量前{top_n}的商品：\n" + "\n".join(lines)}, {"ranking": data, "top_n": top_n})

    elif action == "bottom":
        top_n = params.get("top_n", 3)
        all_data = analysis.get_ranking(db, top_n=100)
        if not all_data:
            return finalize({"content": "暂无数据。"}, enable_polish=False)
        bottom = sorted(all_data, key=lambda x: x["sales"])[:top_n]
        lines = [f"{i+1}. {item['name']} — {item['sales']:,} 件" for i, item in enumerate(bottom)]
        return finalize({"content": f"销量最低的{top_n}款商品（滞销预警）：\n" + "\n".join(lines)}, {"bottom_products": bottom, "top_n": top_n})

    elif action == "anomaly":
        data = analysis.get_anomalies(db)
        if not data:
            return finalize({"content": "样本窗口内销售数据平稳，未发现异常波动。"})
        lines = [f"• {a['date']}：销量 {a['quantity']} 件（{a['type']}，偏离均值 {a['z_score']} 倍标准差）" for a in data[:5]]
        return finalize({"content": "检测到以下异常数据点：\n" + "\n".join(lines)}, {"anomalies": data[:5]})

    elif action == "recommendation":
        items = analysis.get_business_recommendations(db)
        if not items:
            return finalize({"content": "暂无数据，建议先上传销售数据或生成样本数据后再获取经营建议。"}, enable_polish=False)
        context = analysis.get_recommendation_context(db)
        ai_enhanced = llm_service.enhance_recommendations(query, context, items)
        return {"content": _format_recommendations(items, ai_enhanced=ai_enhanced)}

    elif action == "summary":
        s, scope_text = get_scope_summary()
        if s["order_count"] == 0:
            return finalize({"content": "暂无数据，请先上传数据或生成样本数据。"}, enable_polish=False)
        return finalize({"content": f"{scope_text}销售简报：\n总销售额 ¥{s['total_amount']:,.0f}，共 {s['order_count']} 笔订单，累计销量 {s['total_qty']:,} 件，平均单价 ¥{s['avg_price']:,.1f}。"}, {**s, "scope": scope_text})

    elif action == "sales_total":
        s, scope_text = get_scope_summary()
        return finalize({"content": f"{scope_text}总销售额为 ¥{s['total_amount']:,.0f}，共 {s['order_count']} 笔订单，平均客单价 ¥{s['avg_price']:,.1f}。"}, {**s, "scope": scope_text})

    elif action == "order_count":
        s, scope_text = get_scope_summary()
        return finalize({"content": f"{scope_text}共完成 {s['order_count']} 笔订单，总销量 {s['total_qty']:,} 件。"}, {**s, "scope": scope_text})

    elif action == "product_query":
        product = params["product"]
        trend = analysis.get_product_trend(db, product)
        if not trend["dates"]:
            return finalize({"content": f"未找到 {product} 的销售数据。"}, enable_polish=False)
        total_qty = sum(trend["quantities"])
        return finalize({"content": f"{product} 在样本窗口内共售出 {total_qty} 件，覆盖 {len(trend['dates'])} 天。"}, {"product": product, "total_qty": total_qty, "days": len(trend["dates"])})

    else:
        return finalize({"content": "收到您的问题：" + query + "。我支持查询销售额、销量排行、趋势分析、品类占比、异常检测等功能，请尝试更具体的提问。"}, enable_polish=False)


def get_sessions(db: Session) -> list[dict]:
    sessions = db.query(ChatSession).order_by(ChatSession.created_at.desc()).all()
    result = []
    for s in sessions:
        msgs = db.query(ChatMessage).filter(ChatMessage.session_id == s.id).order_by(ChatMessage.created_at).all()
        preview = ""
        for m in msgs:
            if m.role == "user":
                preview = m.content[:50]
                break
        result.append({
            "id": s.id,
            "title": s.title,
            "preview": preview or s.title,
            "message_count": len(msgs),
            "time": s.created_at.strftime("%Y-%m-%d %H:%M"),
            "starred": s.starred,
        })
    return result


def get_session_messages(db: Session, session_id: int) -> list[dict]:
    msgs = db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.created_at).all()
    return [
        {
            "id": m.id, "role": m.role, "content": m.content,
            "msg_type": m.msg_type, "chart_title": m.chart_title,
            "chart_data": m.chart_data, "created_at": m.created_at.isoformat(),
        }
        for m in msgs
    ]


def delete_session(db: Session, session_id: int):
    db.query(ChatSession).filter(ChatSession.id == session_id).delete()
    db.commit()


def toggle_star(db: Session, session_id: int) -> bool:
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        return False
    session.starred = not session.starred
    db.commit()
    return session.starred
