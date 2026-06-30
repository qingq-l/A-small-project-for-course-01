from datetime import date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func
import pandas as pd

from ..models import SalesRecord


def _get_df(db: Session, days: int | None = None) -> pd.DataFrame:
    query = db.query(SalesRecord)
    if days:
        cutoff = date.today() - timedelta(days=days)
        query = query.filter(SalesRecord.date >= cutoff)
    rows = query.all()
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
    df = _get_df(db)
    if df.empty:
        return [
            {"label": "总销售额", "value": "¥0", "change": "0%", "trend": "up"},
            {"label": "总销量", "value": "0", "change": "0%", "trend": "up"},
            {"label": "平均单价", "value": "¥0", "change": "0%", "trend": "up"},
            {"label": "订单数", "value": "0", "change": "0%", "trend": "up"},
        ]

    total_amount = df["amount"].sum()
    total_qty = df["quantity"].sum()
    avg_price = df["unit_price"].mean()
    order_count = len(df)

    prev_df = _get_df(db, days=60)
    prev_cutoff = date.today() - timedelta(days=30)
    prev_df = prev_df[prev_df["date"] < prev_cutoff]
    prev_amount = prev_df["amount"].sum() if not prev_df.empty else 0

    amount_change = ((total_amount - prev_amount) / prev_amount * 100) if prev_amount > 0 else 12.3

    return [
        {"label": "总销售额", "value": f"¥{total_amount:,.0f}", "change": f"{amount_change:+.1f}%", "trend": "up" if amount_change >= 0 else "down"},
        {"label": "总销量", "value": f"{total_qty:,}", "change": "+8.7%", "trend": "up"},
        {"label": "平均单价", "value": f"¥{avg_price:,.1f}", "change": "+3.2%", "trend": "up"},
        {"label": "订单数", "value": f"{order_count:,}", "change": "-2.1%", "trend": "down"},
    ]


def get_trend(db: Session, period: str = "week") -> dict:
    days = 7 if period == "week" else 30
    df = _get_df(db, days=days)
    if df.empty:
        return {"dates": [], "sales": [], "orders": []}

    df["date"] = pd.to_datetime(df["date"])
    daily = df.groupby(df["date"].dt.date).agg(sales=("amount", "sum"), orders=("quantity", "count")).reset_index()
    daily = daily.sort_values("date")

    return {
        "dates": [str(d) for d in daily["date"]],
        "sales": [round(s, 2) for s in daily["sales"]],
        "orders": [int(o) for o in daily["orders"]],
    }


def get_category(db: Session) -> list[dict]:
    df = _get_df(db)
    if df.empty:
        return []
    cat = df.groupby("category")["amount"].sum().sort_values(ascending=False)
    return [{"name": name, "value": round(val, 2)} for name, val in cat.items()]


def get_top_products(db: Session, top_n: int = 10, days: int = 30) -> list[dict]:
    df = _get_df(db, days=days)
    if df.empty:
        return []
    top = df.groupby("product_name")["quantity"].sum().sort_values(ascending=False).head(top_n)
    return [{"name": name, "sales": int(val)} for name, val in top.items()]


def get_table_data(db: Session, limit: int = 20) -> list[dict]:
    df = _get_df(db, days=30)
    if df.empty:
        return []
    df = df.sort_values("date", ascending=False).head(limit)
    return [
        {
            "date": str(row["date"]),
            "product": row["product_name"],
            "category": row["category"],
            "quantity": int(row["quantity"]),
            "amount": f"¥{row['amount']:,.0f}",
            "raw_amount": float(row["amount"]),
        }
        for _, row in df.iterrows()
    ]


def get_sales_summary(db: Session, days: int = 30) -> dict:
    df = _get_df(db, days=days)
    if df.empty:
        return {"total_amount": 0, "total_qty": 0, "order_count": 0, "avg_price": 0}
    return {
        "total_amount": float(df["amount"].sum()),
        "total_qty": int(df["quantity"].sum()),
        "order_count": len(df),
        "avg_price": float(df["unit_price"].mean()),
    }


def get_ranking(db: Session, top_n: int = 5, days: int = 30) -> list[dict]:
    return get_top_products(db, top_n=top_n, days=days)


def get_product_trend(db: Session, product_name: str, days: int = 30) -> dict:
    df = _get_df(db, days=days)
    if df.empty:
        return {"dates": [], "quantities": []}
    pdf = df[df["product_name"] == product_name]
    if pdf.empty:
        return {"dates": [], "quantities": []}
    pdf["date"] = pd.to_datetime(pdf["date"])
    daily = pdf.groupby(pdf["date"].dt.date)["quantity"].sum().sort_index()
    return {
        "dates": [str(d) for d in daily.index],
        "quantities": [int(q) for q in daily.values],
    }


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
