import random
from datetime import date, timedelta
from sqlalchemy.orm import Session
from ..models import SalesRecord

PRODUCTS = [
    ("蓝牙耳机 Pro", "电子产品", 300),
    ("运动T恤", "服装", 90),
    ("保温杯", "日用品", 100),
    ("手机壳", "配件", 30),
    ("充电宝", "电子产品", 150),
    ("数据线", "配件", 20),
    ("鼠标垫", "配件", 15),
    ("键盘", "电子产品", 300),
    ("台灯", "日用品", 150),
    ("收纳盒", "日用品", 70),
    ("运动鞋", "服装", 350),
    ("卫衣", "服装", 180),
    ("牛肉干", "食品", 45),
    ("坚果礼盒", "食品", 88),
    ("有机牛奶", "食品", 65),
    ("无线鼠标", "电子产品", 120),
    ("护手霜", "日用品", 35),
    ("帆布包", "配件", 55),
    ("休闲短裤", "服装", 80),
    ("咖啡礼盒", "食品", 128),
]

COLUMNS = ["日期", "商品名称", "品类", "销量", "销售额", "单价"]


def generate_sample_records(db: Session, count: int = 220) -> int:
    db.query(SalesRecord).delete()

    rng = random.Random(42)
    today = date.today()
    records = []

    for _ in range(count):
        name, category, price = rng.choice(PRODUCTS)
        days_ago = rng.randint(0, 59)
        d = today - timedelta(days=days_ago)
        qty = rng.randint(5, 85)
        records.append(SalesRecord(
            date=d,
            product_name=name,
            category=category,
            quantity=qty,
            amount=qty * price,
            unit_price=price,
        ))

    db.add_all(records)
    db.commit()
    return len(records)


def get_data_status(db: Session) -> dict:
    total = db.query(SalesRecord).count()
    return {
        "loaded": total > 0,
        "total_records": total,
        "columns": COLUMNS if total > 0 else [],
    }


def get_preview_data(db: Session, limit: int = 100) -> list[dict]:
    rows = db.query(SalesRecord).order_by(SalesRecord.date.desc()).limit(limit).all()
    return [
        {
            "日期": str(r.date),
            "商品名称": r.product_name,
            "品类": r.category,
            "销量": r.quantity,
            "销售额": r.amount,
            "单价": r.unit_price,
        }
        for r in rows
    ]


def clear_data(db: Session):
    db.query(SalesRecord).delete()
    db.commit()
