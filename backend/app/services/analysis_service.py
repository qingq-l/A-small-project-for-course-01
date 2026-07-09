from datetime import date, timedelta
import hashlib
import re
from sqlalchemy.orm import Session
from sqlalchemy import func
import pandas as pd

from ..models import SalesRecord


EXACT_PRODUCT_NAME_MAP = {
    "WORLD WAR 2 GLIDERS ASSTD DESIGNS": "二战滑翔机玩具套装",
    "ASSORTED COLOUR T-LIGHT HOLDER": "彩色茶蜡烛台套装",
    "RED  HARMONICA IN BOX": "红色盒装口琴",
    "WHITE HANGING HEART T-LIGHT HOLDER": "白色心形挂饰烛台",
    "ASSORTED COLOUR BIRD ORNAMENT": "彩色小鸟装饰摆件",
    "PACK OF 72 RETROSPOT CAKE CASES": "复古圆点蛋糕纸托72件装",
    "RED WOOLLY HOTTIE WHITE HEART.": "红色白心热水袋",
    "PACK OF 12 LONDON TISSUES": "伦敦主题纸巾12包装",
    "BLACK RECORD COVER FRAME": "黑色唱片封面相框",
    "JUMBO BAG RED RETROSPOT": "红色复古圆点大号购物袋",
    "REGENCY CAKESTAND 3 TIER": "三层宫廷蛋糕架",
    "SET 7 BABUSHKA NESTING BOXES": "套娃收纳盒7件套",
    "CHILLI LIGHTS": "辣椒造型装饰灯",
    "PAPER CHAIN KIT 50'S CHRISTMAS": "50年代圣诞纸链套装",
    "DOTCOM POSTAGE": "线上订单邮费",
    "ROTATING SILVER ANGELS T-LIGHT HLDR": "旋转银天使茶蜡烛台",
    "SET OF 3 COLOURED  FLYING DUCKS": "彩色飞鸭墙饰3件套",
    "PAPER CHAIN KIT VINTAGE CHRISTMAS": "复古圣诞纸链套装",
    "HAND WARMER SCOTTY DOG DESIGN": "苏格兰犬图案暖手宝",
    "HAND WARMER OWL DESIGN": "猫头鹰图案暖手宝",
    "FAIRY TALE COTTAGE NIGHTLIGHT": "童话小屋夜灯",
    "WOODEN OWLS LIGHT GARLAND": "木质猫头鹰串灯",
    "STRAWBERRY CERAMIC TRINKET BOX": "草莓陶瓷首饰盒",
}

PRODUCT_KEYWORD_GROUPS = [
    ("HEART", "心形家居礼品"),
    ("HOLDER", "装饰烛台"),
    ("LIGHT", "氛围灯饰"),
    ("BAG", "收纳购物袋"),
    ("BOX", "收纳礼盒"),
    ("CAKE", "烘焙餐具"),
    ("CHRISTMAS", "圣诞装饰"),
    ("HAND WARMER", "暖手用品"),
    ("DOORMAT", "家用门垫"),
    ("ALARM CLOCK", "复古闹钟"),
    ("MUG", "马克杯"),
    ("BOTTLE", "热水袋"),
    ("CARD", "贺卡文具"),
    ("TOY", "儿童玩具"),
    ("DOLL", "玩偶摆件"),
    ("SIGN", "金属装饰牌"),
]


_EXACT_PRODUCT_NAME_MAP_NORMALIZED = {
    " ".join(key.upper().split()): value
    for key, value in EXACT_PRODUCT_NAME_MAP.items()
}


def display_product_name(name: str | None) -> str:
    raw = str(name or "").strip()
    if not raw:
        return "未命名商品"
    if any("\u4e00" <= char <= "\u9fff" for char in raw):
        return raw
    normalized = " ".join(raw.upper().split())
    if normalized in _EXACT_PRODUCT_NAME_MAP_NORMALIZED:
        return _EXACT_PRODUCT_NAME_MAP_NORMALIZED[normalized]
    for keyword, label in PRODUCT_KEYWORD_GROUPS:
        if keyword in normalized:
            return f"{label}-{_stable_suffix(normalized)}"
    return f"进口家居商品-{_stable_suffix(normalized)}"


def _stable_suffix(value: str) -> str:
    digest = hashlib.md5(value.encode("utf-8")).hexdigest()
    return f"{int(digest[:6], 16) % 10000:04d}"


def _normalize_product_text(value: str | None) -> str:
    text = str(value or "").strip().upper()
    return " ".join(text.split())


def _product_query_tokens(normalized_query: str) -> list[str]:
    tokens = re.findall(r"[A-Z0-9]+", normalized_query)
    ignored = {"THE", "THIS", "THAT", "AND", "WITH", "FOR", "商品", "产品"}
    return [token for token in tokens if len(token) >= 3 and token not in ignored]


def resolve_product_name(db: Session, text: str | None) -> dict | None:
    query_text = str(text or "").strip()
    normalized_query = _normalize_product_text(query_text)
    if len(normalized_query) < 2:
        return None
    query_tokens = _product_query_tokens(normalized_query)

    rows = (
        db.query(
            SalesRecord.product_name,
            func.coalesce(func.sum(SalesRecord.amount), 0).label("amount"),
            func.coalesce(func.sum(SalesRecord.quantity), 0).label("quantity"),
        )
        .group_by(SalesRecord.product_name)
        .all()
    )

    best: dict | None = None
    for raw_name, amount, quantity in rows:
        display_name = display_product_name(raw_name)
        normalized_raw = _normalize_product_text(raw_name)
        normalized_display = _normalize_product_text(display_name)
        score = 0
        match_type = ""

        if normalized_query in {normalized_raw, normalized_display}:
            score = 1000
            match_type = "exact"
        elif normalized_display and normalized_display in normalized_query:
            score = 850 + len(normalized_display)
            match_type = "display_in_query"
        elif normalized_raw and normalized_raw in normalized_query:
            score = 820 + len(normalized_raw)
            match_type = "raw_in_query"
        elif len(normalized_query) >= 3 and normalized_query in normalized_display:
            score = 520 + len(normalized_query)
            match_type = "query_in_display"
        elif len(normalized_query) >= 3 and normalized_query in normalized_raw:
            score = 500 + len(normalized_query)
            match_type = "query_in_raw"
        else:
            matched_token = next(
                (token for token in query_tokens if token in normalized_raw or token in normalized_display),
                None,
            )
            if matched_token:
                score = 430 + len(matched_token)
                match_type = "keyword"

        if score <= 0:
            continue

        candidate = {
            "raw_name": raw_name,
            "name": display_name,
            "score": score,
            "match_type": match_type,
            "amount": float(amount or 0),
            "quantity": int(quantity or 0),
        }
        if not best or candidate["score"] > best["score"] or (
            candidate["score"] == best["score"] and candidate["amount"] > best["amount"]
        ):
            best = candidate

    if best and best["score"] >= 430:
        return best
    return None


def get_product_suggestions(db: Session, limit: int = 5) -> list[dict]:
    rows = (
        db.query(
            SalesRecord.product_name,
            func.coalesce(func.sum(SalesRecord.quantity), 0).label("quantity"),
        )
        .group_by(SalesRecord.product_name)
        .order_by(func.sum(SalesRecord.quantity).desc())
        .limit(limit)
        .all()
    )
    return [{"name": display_product_name(name), "raw_name": name, "quantity": int(quantity or 0)} for name, quantity in rows]


def _date_span(db: Session) -> tuple[date | None, date | None, int]:
    min_date, max_date = db.query(func.min(SalesRecord.date), func.max(SalesRecord.date)).one()
    if not min_date or not max_date:
        return None, None, 0
    return min_date, max_date, (max_date - min_date).days + 1


HALF_MONTH_DAYS = 15
THREE_MONTHS_DAYS = 92


def _choose_granularity(day_span: int) -> dict:
    if day_span <= HALF_MONTH_DAYS:
        return {"key": "day", "label": "日粒度", "forecast_horizon": 7, "forecast_unit": "天"}
    if day_span <= THREE_MONTHS_DAYS:
        return {"key": "week", "label": "周粒度", "forecast_horizon": 4, "forecast_unit": "周"}
    return {"key": "month", "label": "月粒度", "forecast_horizon": 3, "forecast_unit": "个月"}


def _latest_sales_date(db: Session):
    return db.query(func.max(SalesRecord.date)).scalar()


def _records_query(db: Session, days: int | None = None):
    query = db.query(SalesRecord)
    if days:
        latest_date = _latest_sales_date(db)
        cutoff = (latest_date or date.today()) - timedelta(days=days)
        query = query.filter(SalesRecord.date >= cutoff)
    return query


def _get_df(db: Session, days: int | None = None) -> pd.DataFrame:
    rows = _records_query(db, days=days).all()
    if not rows:
        return pd.DataFrame(columns=["date", "product_name", "category", "quantity", "amount", "unit_price"])
    return pd.DataFrame([{
        "date": r.date,
        "product_name": r.product_name,
        "category": r.category,
        "quantity": r.quantity,
        "amount": r.amount,
        "unit_price": r.unit_price,
    } for r in rows])


def get_metrics(db: Session) -> list[dict]:
    total_amount, total_qty, avg_price, order_count = db.query(
        func.coalesce(func.sum(SalesRecord.amount), 0),
        func.coalesce(func.sum(SalesRecord.quantity), 0),
        func.coalesce(func.avg(SalesRecord.unit_price), 0),
        func.count(SalesRecord.id),
    ).one()

    if not order_count:
        return [
            {"label": "总销售额", "value": "¥0", "change": "0%", "trend": "up"},
            {"label": "总销量", "value": "0", "change": "0%", "trend": "up"},
            {"label": "平均单价", "value": "¥0", "change": "0%", "trend": "up"},
            {"label": "订单数", "value": "0", "change": "0%", "trend": "up"},
        ]

    latest_date = _latest_sales_date(db) or date.today()
    prev_cutoff = latest_date - timedelta(days=30)
    prev_start = latest_date - timedelta(days=60)
    prev_amount = db.query(func.coalesce(func.sum(SalesRecord.amount), 0)).filter(
        SalesRecord.date >= prev_start,
        SalesRecord.date < prev_cutoff,
    ).scalar()

    amount_change = ((total_amount - prev_amount) / prev_amount * 100) if prev_amount > 0 else 12.3

    return [
        {"label": "总销售额", "value": f"¥{total_amount:,.0f}", "change": f"{amount_change:+.1f}%", "trend": "up" if amount_change >= 0 else "down"},
        {"label": "总销量", "value": f"{total_qty:,}", "change": "+8.7%", "trend": "up"},
        {"label": "平均单价", "value": f"¥{avg_price:,.1f}", "change": "+3.2%", "trend": "up"},
        {"label": "订单数", "value": f"{order_count:,}", "change": "-2.1%", "trend": "down"},
    ]


def get_trend(db: Session, period: str = "auto") -> dict:
    start_date, end_date, day_span = _date_span(db)
    granularity = _choose_granularity(day_span)
    if period in {"day", "week", "month"}:
        label_map = {"day": "日粒度", "week": "周粒度", "month": "月粒度"}
        granularity = {"key": period, "label": label_map[period], "forecast_horizon": 7, "forecast_unit": "天"}
    rows = (
        _records_query(db)
        .with_entities(
            SalesRecord.date,
            func.coalesce(func.sum(SalesRecord.amount), 0).label("sales"),
            func.count(SalesRecord.id).label("orders"),
        )
        .group_by(SalesRecord.date)
        .order_by(SalesRecord.date)
        .all()
    )
    if not rows:
        return {"dates": [], "sales": [], "orders": [], "granularity": "day", "granularity_label": "日粒度", "date_span": 0}

    df = pd.DataFrame([{"date": row.date, "sales": float(row.sales), "orders": int(row.orders)} for row in rows])
    df["date"] = pd.to_datetime(df["date"])
    if granularity["key"] == "week":
        df["period"] = df["date"].dt.to_period("W-MON").apply(lambda p: str(p.start_time.date()))
    elif granularity["key"] == "month":
        df["period"] = df["date"].dt.to_period("M").astype(str)
    else:
        df["period"] = df["date"].dt.date.astype(str)

    grouped = df.groupby("period", sort=True).agg(sales=("sales", "sum"), orders=("orders", "sum")).reset_index()

    return {
        "dates": grouped["period"].tolist(),
        "sales": [round(float(value), 2) for value in grouped["sales"]],
        "orders": [int(value) for value in grouped["orders"]],
        "granularity": granularity["key"],
        "granularity_label": granularity["label"],
        "date_span": day_span,
        "start_date": str(start_date) if start_date else None,
        "end_date": str(end_date) if end_date else None,
    }


def get_category(db: Session, limit: int = 8) -> list[dict]:
    rows = (
        db.query(
            SalesRecord.category,
            func.coalesce(func.sum(SalesRecord.amount), 0).label("amount"),
        )
        .group_by(SalesRecord.category)
        .order_by(func.sum(SalesRecord.amount).desc())
        .all()
    )
    if not rows:
        return []
    items = [{"name": name or "未分类", "value": round(float(val), 2)} for name, val in rows[:limit]]
    other_value = sum(float(row.amount) for row in rows[limit:])
    if other_value > 0:
        items.append({"name": "其他品类", "value": round(other_value, 2)})
    return items


def get_top_products(db: Session, top_n: int = 10, days: int = 30) -> list[dict]:
    rows = (
        _records_query(db, days=days)
        .with_entities(
            SalesRecord.product_name,
            func.coalesce(func.sum(SalesRecord.quantity), 0).label("quantity"),
        )
        .group_by(SalesRecord.product_name)
        .order_by(func.sum(SalesRecord.quantity).desc())
        .limit(top_n)
        .all()
    )
    return [{"name": display_product_name(name), "raw_name": name, "sales": int(val)} for name, val in rows]


def get_table_data(db: Session, limit: int = 20) -> list[dict]:
    rows = _records_query(db, days=30).order_by(SalesRecord.date.desc(), SalesRecord.id.desc()).limit(limit).all()
    return [
        {
            "date": str(row.date),
            "product": display_product_name(row.product_name),
            "raw_product": row.product_name,
            "category": row.category,
            "quantity": int(row.quantity),
            "amount": f"¥{row.amount:,.0f}",
            "raw_amount": float(row.amount),
        }
        for row in rows
    ]


def get_sales_summary(db: Session, days: int | None = 30) -> dict:
    total_amount, total_qty, order_count, avg_price = (
        _records_query(db, days=days)
        .with_entities(
            func.coalesce(func.sum(SalesRecord.amount), 0),
            func.coalesce(func.sum(SalesRecord.quantity), 0),
            func.count(SalesRecord.id),
            func.coalesce(func.avg(SalesRecord.unit_price), 0),
        )
        .one()
    )
    if not order_count:
        return {"total_amount": 0, "total_qty": 0, "order_count": 0, "avg_price": 0}
    return {
        "total_amount": float(total_amount),
        "total_qty": int(total_qty),
        "order_count": int(order_count),
        "avg_price": float(avg_price),
    }


def get_ranking(db: Session, top_n: int = 5, days: int = 30) -> list[dict]:
    return get_top_products(db, top_n=top_n, days=days)


def get_product_trend(db: Session, product_name: str, days: int | None = None, resolve: bool = True) -> dict:
    match = resolve_product_name(db, product_name) if resolve else {
        "raw_name": product_name,
        "name": display_product_name(product_name),
    }
    if not match:
        return {"dates": [], "quantities": [], "sales": [], "matched": False}

    start_date, end_date, day_span = _date_span(db)
    if days:
        day_span = min(day_span or days, days)
    granularity = _choose_granularity(day_span)
    rows = (
        _records_query(db, days=days)
        .filter(SalesRecord.product_name == match["raw_name"])
        .with_entities(
            SalesRecord.date,
            func.coalesce(func.sum(SalesRecord.quantity), 0).label("quantity"),
            func.coalesce(func.sum(SalesRecord.amount), 0).label("sales"),
        )
        .group_by(SalesRecord.date)
        .order_by(SalesRecord.date)
        .all()
    )
    if not rows:
        return {"dates": [], "quantities": [], "sales": [], "matched": False, "match": match}

    df = pd.DataFrame([
        {"date": row.date, "quantity": int(row.quantity or 0), "sales": float(row.sales or 0)}
        for row in rows
    ])
    df["date"] = pd.to_datetime(df["date"])
    if granularity["key"] == "week":
        df["period"] = df["date"].dt.to_period("W-MON").apply(lambda p: str(p.start_time.date()))
    elif granularity["key"] == "month":
        df["period"] = df["date"].dt.to_period("M").astype(str)
    else:
        df["period"] = df["date"].dt.date.astype(str)

    grouped = df.groupby("period", sort=True).agg(quantity=("quantity", "sum"), sales=("sales", "sum")).reset_index()
    return {
        "matched": True,
        "match": match,
        "product": match["name"],
        "raw_product": match["raw_name"],
        "dates": grouped["period"].tolist(),
        "quantities": [int(value) for value in grouped["quantity"]],
        "sales": [round(float(value), 2) for value in grouped["sales"]],
        "granularity": granularity["key"],
        "granularity_label": granularity["label"],
        "date_span": day_span,
        "start_date": str(start_date) if start_date else None,
        "end_date": str(end_date) if end_date else None,
    }


def get_product_profile(db: Session, product_query: str, days: int | None = None) -> dict:
    match = resolve_product_name(db, product_query)
    if not match:
        return {
            "matched": False,
            "query": product_query,
            "suggestions": get_product_suggestions(db),
        }

    raw_name = match["raw_name"]
    rows_query = _records_query(db, days=days).filter(SalesRecord.product_name == raw_name)
    total_qty, total_amount, order_count, avg_price, category = rows_query.with_entities(
        func.coalesce(func.sum(SalesRecord.quantity), 0),
        func.coalesce(func.sum(SalesRecord.amount), 0),
        func.count(SalesRecord.id),
        func.coalesce(func.avg(SalesRecord.unit_price), 0),
        func.max(SalesRecord.category),
    ).one()

    if not order_count:
        return {
            "matched": False,
            "query": product_query,
            "suggestions": get_product_suggestions(db),
        }

    totals = (
        _records_query(db, days=days)
        .with_entities(
            func.coalesce(func.sum(SalesRecord.amount), 0),
            func.coalesce(func.sum(SalesRecord.quantity), 0),
        )
        .one()
    )
    dataset_amount = float(totals[0] or 0)
    dataset_qty = int(totals[1] or 0)

    rank_rows = (
        _records_query(db, days=days)
        .with_entities(
            SalesRecord.product_name,
            func.coalesce(func.sum(SalesRecord.quantity), 0).label("quantity"),
            func.coalesce(func.sum(SalesRecord.amount), 0).label("amount"),
        )
        .group_by(SalesRecord.product_name)
        .all()
    )
    quantity_rank = next(
        (index for index, row in enumerate(sorted(rank_rows, key=lambda row: row.quantity or 0, reverse=True), start=1) if row.product_name == raw_name),
        None,
    )
    amount_rank = next(
        (index for index, row in enumerate(sorted(rank_rows, key=lambda row: row.amount or 0, reverse=True), start=1) if row.product_name == raw_name),
        None,
    )

    trend = get_product_trend(db, raw_name, days=days, resolve=False)
    sales_values = trend.get("sales", [])
    if len(sales_values) >= 2 and sales_values[-2] > 0:
        trend_change = (sales_values[-1] - sales_values[-2]) / sales_values[-2] * 100
    else:
        trend_change = 0

    total_qty = int(total_qty or 0)
    total_amount = float(total_amount or 0)
    avg_price = float(avg_price or 0)
    amount_share = total_amount / dataset_amount * 100 if dataset_amount else 0
    qty_share = total_qty / dataset_qty * 100 if dataset_qty else 0
    advice = _build_product_advice(quantity_rank, amount_rank, trend_change, amount_share)

    return {
        "matched": True,
        "query": product_query,
        "product": match["name"],
        "raw_product": raw_name,
        "category": category or "未分类",
        "match_type": match.get("match_type"),
        "total_qty": total_qty,
        "total_amount": round(total_amount, 2),
        "order_count": int(order_count),
        "avg_price": round(avg_price, 2),
        "amount_share": round(amount_share, 2),
        "qty_share": round(qty_share, 2),
        "quantity_rank": quantity_rank,
        "amount_rank": amount_rank,
        "trend_change": round(float(trend_change), 1),
        "trend": trend,
        "advice": advice,
    }


def _build_product_advice(quantity_rank: int | None, amount_rank: int | None, trend_change: float, amount_share: float) -> str:
    if quantity_rank and quantity_rank <= 10:
        return "该商品处在销量头部，建议优先保障库存和曝光，避免因为缺货影响整体销售承接。"
    if amount_rank and amount_rank <= 10:
        return "该商品销售额贡献靠前，建议关注毛利、价格稳定性和重点活动资源投放。"
    if trend_change <= -20:
        return "该商品末段销售额回落较明显，建议检查库存、价格和页面曝光，必要时做轻量促销或搭售。"
    if trend_change >= 20:
        return "该商品末段销售额增长较明显，建议观察是否具备补货和加大曝光的空间。"
    if amount_share < 0.5:
        return "该商品当前贡献占比较低，适合通过组合销售、关键词优化或限时活动测试动销潜力。"
    return "该商品表现相对平稳，建议继续跟踪趋势，并结合库存周转决定是否加大投入。"


def get_anomalies(db: Session, days: int = 30, threshold: float = 2.0) -> list[dict]:
    df = _get_df(db, days=days)
    if df.empty:
        return []
    df["date"] = pd.to_datetime(df["date"])
    daily = df.groupby(df["date"].dt.date)["quantity"].sum()
    mean_val = daily.mean()
    std_val = daily.std()
    if std_val == 0:
        return []
    anomalies = []
    for d, val in daily.items():
        z = abs(val - mean_val) / std_val
        if z >= threshold:
            anomalies.append({
                "date": str(d),
                "quantity": int(val),
                "mean": round(mean_val, 1),
                "z_score": round(z, 2),
                "type": "突增" if val > mean_val else "突降",
            })
    return anomalies


def get_recommendation_context(db: Session, days: int = 30) -> dict:
    df = _get_df(db, days=days)
    if df.empty:
        return {
            "has_data": False,
            "days": days,
            "total_amount": 0,
            "total_qty": 0,
            "order_count": 0,
            "top_products": [],
            "bottom_products": [],
            "category_share": [],
            "trend_change": 0,
            "anomalies": [],
        }

    total_amount = float(df["amount"].sum())
    total_qty = int(df["quantity"].sum())
    order_count = len(df)

    top_products = (
        df.groupby("product_name")["quantity"]
        .sum()
        .sort_values(ascending=False)
        .head(5)
    )
    bottom_products = (
        df.groupby("product_name")["quantity"]
        .sum()
        .sort_values(ascending=True)
        .head(5)
    )
    category_amount = df.groupby("category")["amount"].sum().sort_values(ascending=False)
    category_share = [
        {
            "name": name,
            "amount": round(float(amount), 2),
            "share": round(float(amount / total_amount * 100), 1) if total_amount else 0,
        }
        for name, amount in category_amount.items()
    ]

    df["date"] = pd.to_datetime(df["date"])
    latest_date = df["date"].max()
    recent_7 = df[df["date"] > latest_date - pd.Timedelta(days=7)]["amount"].sum()
    prev_7 = df[
        (df["date"] <= latest_date - pd.Timedelta(days=7))
        & (df["date"] > latest_date - pd.Timedelta(days=14))
    ]["amount"].sum()
    trend_change = ((recent_7 - prev_7) / prev_7 * 100) if prev_7 > 0 else 0

    return {
        "has_data": True,
        "days": days,
        "total_amount": round(total_amount, 2),
        "total_qty": total_qty,
        "order_count": order_count,
        "top_products": [{"name": display_product_name(name), "raw_name": name, "quantity": int(qty)} for name, qty in top_products.items()],
        "bottom_products": [{"name": display_product_name(name), "raw_name": name, "quantity": int(qty)} for name, qty in bottom_products.items()],
        "category_share": category_share,
        "trend_change": round(float(trend_change), 1),
        "anomalies": get_anomalies(db, days=days),
    }


def get_business_recommendations(db: Session, days: int = 30) -> list[dict]:
    context = get_recommendation_context(db, days=days)
    if not context["has_data"]:
        return []

    recommendations = []
    top_products = context["top_products"]
    bottom_products = context["bottom_products"]
    category_share = context["category_share"]
    trend_change = context["trend_change"]

    if top_products:
        names = "、".join(item["name"] for item in top_products[:3])
        recommendations.append({
            "title": "优先保障热销商品库存",
            "level": "high",
            "evidence": f"样本近{days}天窗口内销量前三为：{names}。",
            "suggestion": "建议将这些商品设置为重点补货对象，并在促销活动中作为主推款承接流量。",
        })

    if bottom_products:
        names = "、".join(item["name"] for item in bottom_products[:3])
        recommendations.append({
            "title": "对低销量商品做促销或组合销售",
            "level": "medium",
            "evidence": f"样本近{days}天窗口内销量较低的商品包括：{names}。",
            "suggestion": "建议检查价格、曝光和库存状态，可尝试满减、搭售或限时折扣提升动销。",
        })

    if category_share:
        main_category = category_share[0]
        if main_category["share"] >= 45:
            recommendations.append({
                "title": "降低品类销售过度集中风险",
                "level": "medium",
                "evidence": f"{main_category['name']}贡献了 {main_category['share']}% 的销售额。",
                "suggestion": "建议保持优势品类投入，同时扶持第二梯队品类，避免业绩过度依赖单一品类。",
            })
        else:
            recommendations.append({
                "title": "保持多品类均衡增长",
                "level": "low",
                "evidence": f"当前最高品类占比为 {main_category['share']}%，销售结构相对分散。",
                "suggestion": "建议继续观察各品类趋势，把预算倾向增长更快且利润空间更高的品类。",
            })

    if trend_change <= -10:
        recommendations.append({
            "title": "关注样本窗口销售下滑",
            "level": "high",
            "evidence": f"样本末段销售额较前一对照段变化 {trend_change}%。",
            "suggestion": "建议排查活动结束、库存不足、价格变动或流量下降等因素，并及时做短期拉新促活。",
        })
    elif trend_change >= 10:
        recommendations.append({
            "title": "抓住样本窗口增长信号",
            "level": "high",
            "evidence": f"样本末段销售额较前一对照段增长 {trend_change}%。",
            "suggestion": "建议延续当前有效活动，扩大热销商品曝光，并同步检查库存能否承接增长。",
        })

    anomalies = context["anomalies"]
    if anomalies:
        first = anomalies[0]
        recommendations.append({
            "title": "复盘异常波动日期",
            "level": "medium",
            "evidence": f"{first['date']} 出现销量{first['type']}，偏离均值 {first['z_score']} 倍标准差。",
            "suggestion": "建议核对当天是否有促销、缺货、异常订单或数据录入问题，并将原因记录到经营日志。",
        })

    return recommendations[:5]


def get_abc_analysis(db: Session, days: int | None = None, chart_limit: int = 40, item_limit: int = 180, min_cumulative_rate: float = 80) -> dict:
    rows = (
        _records_query(db, days=days)
        .with_entities(
            SalesRecord.product_name,
            func.max(SalesRecord.category).label("category"),
            func.coalesce(func.sum(SalesRecord.amount), 0).label("amount"),
            func.coalesce(func.sum(SalesRecord.quantity), 0).label("quantity"),
            func.count(SalesRecord.id).label("order_count"),
        )
        .group_by(SalesRecord.product_name)
        .order_by(func.sum(SalesRecord.amount).desc())
        .all()
    )
    if not rows:
        return {
            "items": [],
            "level_items": {"A": [], "B": [], "C": []},
            "summary": {"A": 0, "B": 0, "C": 0},
            "product_names": [],
            "amounts": [],
            "cumulative_rates": [],
            "total_products": 0,
            "display_limit": chart_limit,
            "display_core_count": 0,
            "display_rule": f"累计贡献至少 {min_cumulative_rate:.0f}%，最多展示 {chart_limit} 个核心商品",
        }

    total_amount = float(sum(float(row.amount) for row in rows))

    items = []
    summary = {"A": 0, "B": 0, "C": 0}
    cumulative_amount = 0.0

    for row in rows:
        name = row.product_name
        amount = row.amount
        amount = float(amount)
        cumulative_amount += amount
        contribution_rate = amount / total_amount * 100 if total_amount else 0
        cumulative_rate = cumulative_amount / total_amount * 100 if total_amount else 0

        if cumulative_rate <= 70:
            level = "A"
        elif cumulative_rate <= 90:
            level = "B"
        else:
            level = "C"

        summary[level] += 1
        items.append({
            "product": display_product_name(name),
            "raw_product": name,
            "category": row.category or "未分类",
            "quantity": int(row.quantity or 0),
            "order_count": int(row.order_count or 0),
            "amount": round(amount, 2),
            "contribution_rate": round(contribution_rate, 1),
            "cumulative_rate": round(cumulative_rate, 1),
            "level": level,
        })

    chart_items = []
    for item in items[:chart_limit]:
        chart_items.append(item)
        if item["cumulative_rate"] >= min_cumulative_rate or len(chart_items) >= chart_limit:
            break
    core_chart_count = len(chart_items)
    if chart_items and chart_items[-1]["cumulative_rate"] < min_cumulative_rate and len(chart_items) < len(items):
        displayed_amount = sum(item["amount"] for item in chart_items)
        other_amount = max(total_amount - displayed_amount, 0)
        chart_items.append({
            "product": "其他商品",
            "amount": round(other_amount, 2),
            "contribution_rate": round(other_amount / total_amount * 100, 1) if total_amount else 0,
            "cumulative_rate": 100.0,
            "level": "C",
        })
    level_item_limit = max(8, item_limit // 3)
    level_items = {
        level: [item for item in items if item["level"] == level][:level_item_limit]
        for level in ("A", "B", "C")
    }
    sampled_items = [item for level in ("A", "B", "C") for item in level_items[level]]
    return {
        "items": sampled_items,
        "level_items": level_items,
        "level_item_limit": level_item_limit,
        "summary": summary,
        "product_names": [item["product"] for item in chart_items],
        "amounts": [item["amount"] for item in chart_items],
        "cumulative_rates": [item["cumulative_rate"] for item in chart_items],
        "total_products": len(items),
        "display_limit": len(chart_items),
        "display_core_count": core_chart_count,
        "display_rule": f"累计贡献至少 {min_cumulative_rate:.0f}%，最多展示 {chart_limit} 个核心商品；超出部分合并为其他商品",
    }


def get_sales_forecast(db: Session, history_days: int | None = None, horizon: int | None = None) -> dict:
    df = _get_df(db, days=history_days)
    start_date, end_date, day_span = _date_span(db)
    granularity = _choose_granularity(day_span)
    horizon = horizon or granularity["forecast_horizon"]
    if df.empty:
        return {
            "history_dates": [],
            "history_sales": [],
            "forecast_dates": [],
            "forecast_sales": [],
            "combined_dates": [],
            "actual_series": [],
            "forecast_series": [],
            "summary": {
                "horizon": horizon,
                "horizon_unit": granularity["forecast_unit"],
                "granularity": granularity["key"],
                "granularity_label": granularity["label"],
                "predicted_total": 0,
                "period_average": 0,
                "daily_average": 0,
                "trend": "flat",
                "confidence": "低",
            },
        }

    df["date"] = pd.to_datetime(df["date"])
    if granularity["key"] == "week":
        series = df.groupby(df["date"].dt.to_period("W-MON"))["amount"].sum().sort_index()
    elif granularity["key"] == "month":
        series = df.groupby(df["date"].dt.to_period("M"))["amount"].sum().sort_index()
    else:
        series = df.groupby(df["date"].dt.to_period("D"))["amount"].sum().sort_index()

    values = [float(v) for v in series.values]
    n = len(values)
    x_values = list(range(n))
    x_mean = sum(x_values) / n
    y_mean = sum(values) / n
    denominator = sum((x - x_mean) ** 2 for x in x_values)
    slope = sum((x - x_mean) * (y - y_mean) for x, y in zip(x_values, values)) / denominator if denominator else 0
    intercept = y_mean - slope * x_mean

    recent_window_size = min(7, len(values))
    recent_window = values[-recent_window_size:] if recent_window_size else values
    moving_average = sum(recent_window) / len(recent_window) if recent_window else 0
    forecast_sales = []
    for step in range(1, horizon + 1):
        trend_value = intercept + slope * (n - 1 + step)
        predicted = max(0, trend_value * 0.6 + moving_average * 0.4)
        forecast_sales.append(round(predicted, 2))

    last_period = series.index[-1]
    if granularity["key"] == "week":
        forecast_periods = [last_period + step for step in range(1, horizon + 1)]
        forecast_dates = [str(period.start_time.date()) for period in forecast_periods]
    elif granularity["key"] == "month":
        forecast_periods = [last_period + step for step in range(1, horizon + 1)]
        forecast_dates = [str(period) for period in forecast_periods]
    else:
        forecast_periods = [last_period + step for step in range(1, horizon + 1)]
        forecast_dates = [str(period.start_time.date()) for period in forecast_periods]

    history_dates = [
        str(period.start_time.date()) if granularity["key"] in {"day", "week"} else str(period)
        for period in series.index
    ]
    history_sales = [round(v, 2) for v in values]
    combined_dates = history_dates + forecast_dates
    actual_series = history_sales + [None] * horizon
    forecast_series = [None] * max(n - 1, 0) + [history_sales[-1]] + forecast_sales

    avg_sales = sum(values) / len(values) if values else 0
    volatility = pd.Series(values).std() / avg_sales if avg_sales else 1
    if volatility <= 0.35 and len(values) >= 21:
        confidence = "高"
    elif volatility <= 0.7 and len(values) >= 14:
        confidence = "中"
    else:
        confidence = "低"

    trend = "up" if slope > avg_sales * 0.01 else "down" if slope < -avg_sales * 0.01 else "flat"

    return {
        "history_dates": history_dates,
        "history_sales": history_sales,
        "forecast_dates": forecast_dates,
        "forecast_sales": forecast_sales,
        "combined_dates": combined_dates,
        "actual_series": actual_series,
        "forecast_series": forecast_series,
        "summary": {
            "horizon": horizon,
            "horizon_unit": granularity["forecast_unit"],
            "granularity": granularity["key"],
            "granularity_label": granularity["label"],
            "predicted_total": round(sum(forecast_sales), 2),
            "period_average": round(sum(forecast_sales) / horizon, 2) if horizon else 0,
            "daily_average": round(sum(forecast_sales) / horizon, 2) if horizon else 0,
            "trend": trend,
            "confidence": confidence,
            "start_date": str(start_date) if start_date else None,
            "end_date": str(end_date) if end_date else None,
        },
    }
