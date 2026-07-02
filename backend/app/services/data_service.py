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
    product_count = db.query(SalesRecord.product_name).distinct().count() if total > 0 else 0
    latest = db.query(SalesRecord.date).order_by(SalesRecord.date.desc()).first() if total > 0 else None
    return {
        "loaded": total > 0,
        "total_records": total,
        "product_count": product_count,
        "latest_date": str(latest[0]) if latest else None,
        "columns": COLUMNS if total > 0 else [],
    }


def get_preview_data(db: Session, limit: int | None = None) -> list[dict]:
    query = db.query(SalesRecord).order_by(SalesRecord.date.desc())
    if limit:
        query = query.limit(limit)
    rows = query.all()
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


_temp_store: dict[str, "pd.DataFrame"] = {}


def parse_upload_file(file_content: bytes, filename: str, temp_id: str) -> dict:
    import pandas as pd
    import io

    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext == "csv":
        df = pd.read_csv(io.BytesIO(file_content))
    elif ext in ("xlsx", "xls"):
        df = pd.read_excel(io.BytesIO(file_content))
    else:
        raise ValueError(f"不支持的文件格式: {ext}，仅支持 csv/xlsx/xls")

    columns = list(df.columns)
    preview_rows = df.head(20).fillna("").to_dict(orient="records")
    row_count = len(df)

    _temp_store[temp_id] = df

    return {
        "columns": columns,
        "preview": preview_rows,
        "row_count": row_count,
        "filename": filename,
    }


def import_with_mapping(temp_id: str, mapping: dict, db: Session) -> int:
    import pandas as pd

    df = _temp_store.get(temp_id)
    if df is None:
        raise ValueError("临时数据已过期，请重新上传文件")
    df = df.copy()

    rename_map = {}
    for standard_field, source_col in mapping.items():
        if source_col and source_col in df.columns:
            rename_map[source_col] = standard_field

    df = df.rename(columns=rename_map)

    required = ["日期", "商品名称", "品类", "销量", "销售额", "单价"]
    for field in required:
        if field not in df.columns:
            df[field] = ""

    df = df[required].copy()

    df["日期"] = pd.to_datetime(df["日期"], errors="coerce")
    df = df.dropna(subset=["日期"])
    df["日期"] = df["日期"].dt.date

    df["商品名称"] = df["商品名称"].astype(str).str.strip()
    df = df[df["商品名称"] != ""]
    df = df[df["商品名称"] != "nan"]

    df["品类"] = df["品类"].astype(str).str.strip()
    df["品类"] = df["品类"].replace("nan", "未分类")

    for num_col in ["销量", "销售额", "单价"]:
        df[num_col] = pd.to_numeric(df[num_col], errors="coerce")
    df = df.dropna(subset=["销量", "销售额"])
    df["销量"] = df["销量"].astype(int)
    df["单价"] = df["单价"].fillna(0).astype(float)

    db.query(SalesRecord).delete()

    records = []
    for _, row in df.iterrows():
        records.append(SalesRecord(
            date=row["日期"],
            product_name=row["商品名称"],
            category=row["品类"],
            quantity=row["销量"],
            amount=float(row["销售额"]),
            unit_price=float(row["单价"]),
        ))

    db.add_all(records)
    db.commit()
    return len(records)
