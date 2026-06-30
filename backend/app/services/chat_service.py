import re
from datetime import datetime
from sqlalchemy.orm import Session

from ..models import ChatSession, ChatMessage
from . import analysis_service as analysis


def _detect_intent(query: str) -> dict:
    q = query.lower()
    result = {"intent": "unknown", "params": {}}

    if any(k in q for k in ["占比", "饼图", "品类", "各品类"]):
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

    return result


def _extract_number(text: str) -> int | None:
    match = re.search(r"(\d+)", text)
    return int(match.group(1)) if match else None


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


def process_chat(db: Session, query: str, session_id: int | None = None) -> dict:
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

    intent = _detect_intent(query)
    reply = _handle_intent(db, intent, query)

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


def _handle_intent(db: Session, intent: dict, query: str) -> dict:
    action = intent["intent"]
    params = intent["params"]

    if action == "category":
        data = analysis.get_category(db)
        if not data:
            return {"content": "暂无数据，请先上传数据或生成样本数据。"}
        total = sum(d["value"] for d in data)
        desc = "、".join(f"{d['name']}（{d['value']/total*100:.0f}%）" for d in data[:3])
        return {
            "content": f"各品类销售占比：{desc}。",
            "msg_type": "chart", "chart_title": "各品类销售额占比",
            "chart_data": _build_category_chart(data)
        }

    elif action == "trend":
        data = analysis.get_trend(db, period="week")
        if not data["dates"]:
            return {"content": "暂无趋势数据，请先上传数据或生成样本数据。"}
        return {
            "content": f"近7天销售额走势：最高 ¥{max(data['sales']):,.0f}，最低 ¥{min(data['sales']):,.0f}。",
            "msg_type": "chart", "chart_title": "近7天销售额趋势",
            "chart_data": _build_trend_chart(data)
        }

    elif action == "product_trend":
        product = params["product"]
        data = analysis.get_product_trend(db, product)
        if not data["dates"]:
            return {"content": f"未找到 {product} 的销售数据。"}
        return {
            "content": f"{product} 近期销量走势，共 {len(data['dates'])} 天数据。",
            "msg_type": "chart", "chart_title": f"{product} 销量趋势",
            "chart_data": _build_trend_chart({"dates": data["dates"], "sales": data["quantities"]})
        }

    elif action == "ranking":
        top_n = params.get("top_n", 5)
        data = analysis.get_ranking(db, top_n=top_n)
        if not data:
            return {"content": "暂无排行数据，请先上传数据或生成样本数据。"}
        lines = [f"{i+1}. {item['name']} — {item['sales']:,} 件" for i, item in enumerate(data)]
        return {"content": f"销量前{top_n}的商品：\n" + "\n".join(lines)}

    elif action == "bottom":
        top_n = params.get("top_n", 3)
        all_data = analysis.get_ranking(db, top_n=100)
        if not all_data:
            return {"content": "暂无数据。"}
        bottom = sorted(all_data, key=lambda x: x["sales"])[:top_n]
        lines = [f"{i+1}. {item['name']} — {item['sales']:,} 件" for i, item in enumerate(bottom)]
        return {"content": f"销量最低的{top_n}款商品（滞销预警）：\n" + "\n".join(lines)}

    elif action == "anomaly":
        data = analysis.get_anomalies(db)
        if not data:
            return {"content": "近期销售数据平稳，未发现异常波动。"}
        lines = [f"• {a['date']}：销量 {a['quantity']} 件（{a['type']}，偏离均值 {a['z_score']} 倍标准差）" for a in data[:5]]
        return {"content": "检测到以下异常数据点：\n" + "\n".join(lines)}

    elif action == "summary":
        s = analysis.get_sales_summary(db)
        if s["order_count"] == 0:
            return {"content": "暂无数据，请先上传数据或生成样本数据。"}
        return {"content": f"近30天销售简报：\n总销售额 ¥{s['total_amount']:,.0f}，共 {s['order_count']} 笔订单，累计销量 {s['total_qty']:,} 件，平均单价 ¥{s['avg_price']:,.1f}。"}

    elif action == "sales_total":
        s = analysis.get_sales_summary(db)
        return {"content": f"近30天总销售额为 ¥{s['total_amount']:,.0f}，共 {s['order_count']} 笔订单，平均客单价 ¥{s['avg_price']:,.1f}。"}

    elif action == "order_count":
        s = analysis.get_sales_summary(db)
        return {"content": f"近30天共完成 {s['order_count']} 笔订单，总销量 {s['total_qty']:,} 件。"}

    elif action == "product_query":
        product = params["product"]
        trend = analysis.get_product_trend(db, product)
        if not trend["dates"]:
            return {"content": f"未找到 {product} 的销售数据。"}
        total_qty = sum(trend["quantities"])
        return {"content": f"{product} 近期共售出 {total_qty} 件，覆盖 {len(trend['dates'])} 天。"}

    else:
        return {"content": "收到您的问题：" + query + "。我支持查询销售额、销量排行、趋势分析、品类占比、异常检测等功能，请尝试更具体的提问。"}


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
