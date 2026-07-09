import random
import csv
from datetime import date, timedelta
from pathlib import Path
from sqlalchemy import func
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
DEFAULT_PREVIEW_LIMIT = 100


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


def reset_to_default_demo_dataset(db: Session, dataset_path: str) -> int:
    path = Path(dataset_path)
    if not path.exists():
        return 0

    records = []
    with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            product_name = str(row.get("product_name", "")).strip()
            if not product_name:
                continue

            records.append(SalesRecord(
                date=date.fromisoformat(str(row["date"]).strip()),
                product_name=product_name,
                category=str(row.get("category") or "未分类").strip() or "未分类",
                quantity=int(float(row["quantity"])),
                amount=float(row["amount"]),
                unit_price=float(row["unit_price"]),
            ))

    if not records:
        return 0

    db.query(SalesRecord).delete()
    db.add_all(records)
    db.commit()
    return len(records)


def get_data_status(db: Session) -> dict:
    total = db.query(SalesRecord).count()
    product_count = db.query(SalesRecord.product_name).distinct().count() if total > 0 else 0
    category_count = db.query(SalesRecord.category).distinct().count() if total > 0 else 0
    start_date, end_date = db.query(func.min(SalesRecord.date), func.max(SalesRecord.date)).one() if total > 0 else (None, None)
    date_span_days = (end_date - start_date).days + 1 if start_date and end_date else 0
    return {
        "loaded": total > 0,
        "total_records": total,
        "product_count": product_count,
        "category_count": category_count,
        "start_date": str(start_date) if start_date else None,
        "end_date": str(end_date) if end_date else None,
        "latest_date": str(end_date) if end_date else None,
        "date_span_days": date_span_days,
        "field_count": len(COLUMNS) if total > 0 else 0,
        "columns": COLUMNS if total > 0 else [],
    }


def get_preview_data(db: Session, limit: int | None = DEFAULT_PREVIEW_LIMIT) -> list[dict]:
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


def get_data_quality(db: Session) -> dict:
    rows = db.query(SalesRecord).all()
    total = len(rows)
    if total == 0:
        return {
            "score": 0,
            "level": "暂无数据",
            "total_records": 0,
            "issue_count": 0,
            "issues": [],
            "suggestions": ["请先上传销售数据或生成样本数据。"],
            "checks": [],
        }

    issues = []
    suggestions = []
    deductions = 0

    def add_issue(title: str, count: int, severity: str, suggestion: str, weight: float):
        nonlocal deductions
        if count <= 0:
            return
        ratio = count / total
        deductions += min(weight, ratio * weight * 3)
        issues.append({
            "title": title,
            "count": count,
            "severity": severity,
            "ratio": round(ratio * 100, 1),
            "suggestion": suggestion,
        })
        suggestions.append(suggestion)

    missing_category = sum(1 for r in rows if not r.category or r.category == "未分类")
    invalid_quantity = sum(1 for r in rows if r.quantity is None or r.quantity <= 0)
    invalid_amount = sum(1 for r in rows if r.amount is None or r.amount < 0)
    invalid_price = sum(1 for r in rows if r.unit_price is None or r.unit_price < 0)
    amount_mismatch = sum(
        1 for r in rows
        if r.unit_price and r.quantity and abs((r.unit_price * r.quantity) - r.amount) > max(1, r.amount * 0.05)
    )

    seen = set()
    duplicate_count = 0
    for r in rows:
        key = (r.date, r.product_name, r.category, r.quantity, round(r.amount, 2))
        if key in seen:
            duplicate_count += 1
        seen.add(key)

    amounts = sorted(float(r.amount) for r in rows if r.amount is not None)
    outlier_count = 0
    if len(amounts) >= 8:
        q1 = amounts[len(amounts) // 4]
        q3 = amounts[len(amounts) * 3 // 4]
        iqr = q3 - q1
        if iqr > 0:
            lower = max(0, q1 - 1.5 * iqr)
            upper = q3 + 1.5 * iqr
            outlier_count = sum(1 for val in amounts if val < lower or val > upper)

    dates = sorted({r.date for r in rows})
    date_span = (dates[-1] - dates[0]).days + 1 if dates else 0
    covered_days = len(dates)
    coverage_ratio = covered_days / date_span if date_span else 1
    sparse_days = max(date_span - covered_days, 0) if date_span >= 7 and coverage_ratio < 0.65 else 0

    add_issue("品类缺失或未分类", missing_category, "medium", "建议补全商品品类，提升品类占比和结构分析准确性。", 14)
    add_issue("销量异常", invalid_quantity, "high", "建议检查销量为空、为零或负数的记录。", 22)
    add_issue("销售额异常", invalid_amount, "high", "建议检查销售额为空或负数的记录。", 22)
    add_issue("单价异常", invalid_price, "medium", "建议检查单价为空或负数的记录。", 12)
    add_issue("销售额与销量单价不一致", amount_mismatch, "medium", "建议核对销售额是否等于销量乘以单价，必要时统一计算口径。", 16)
    add_issue("疑似重复记录", duplicate_count, "medium", "建议确认重复订单是否为真实多笔交易，避免重复统计。", 14)
    add_issue("销售额离群点", outlier_count, "low", "建议复核销售额异常高或异常低的记录，确认是否为促销或录入错误。", 10)
    add_issue("日期覆盖不连续", sparse_days, "low", "建议补齐缺失日期或确认无销售日期，提升趋势和预测稳定性。", 8)

    score = max(0, round(100 - deductions))
    if score >= 90:
        level = "优秀"
    elif score >= 75:
        level = "良好"
    elif score >= 60:
        level = "需关注"
    else:
        level = "风险较高"

    checks = [
        {"name": "记录总数", "value": total},
        {"name": "商品种类", "value": len({r.product_name for r in rows})},
        {"name": "日期覆盖", "value": f"{covered_days}/{date_span} 天" if date_span else "0 天"},
        {"name": "疑似问题", "value": len(issues)},
    ]

    if not suggestions:
        suggestions = ["当前数据质量较好，可直接用于看板分析、对话分析和报告导出。"]

    return {
        "score": score,
        "level": level,
        "total_records": total,
        "issue_count": len(issues),
        "issues": issues,
        "suggestions": list(dict.fromkeys(suggestions))[:5],
        "checks": checks,
    }


def clear_data(db: Session):
    db.query(SalesRecord).delete()
    db.commit()


_temp_store: dict[str, "pd.DataFrame"] = {}


def parse_upload_file(file_content: bytes, filename: str, temp_id: str) -> dict:
    import pandas as pd
    import io

    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext == "csv":
        df = _read_csv_with_fallback(file_content)
    elif ext in ("txt", "tsv"):
        df = _read_csv_with_fallback(file_content, sep="\t")
    elif ext in ("xlsx", "xls"):
        df = pd.read_excel(io.BytesIO(file_content))
    else:
        raise ValueError(f"不支持的文件格式: {ext}，仅支持 csv/xlsx/xls/txt/tsv")

    columns = list(df.columns)
    preview_rows = (
        df.head(DEFAULT_PREVIEW_LIMIT)
        .copy()
        .infer_objects(copy=False)
        .fillna("")
        .to_dict(orient="records")
    )
    row_count = len(df)

    _temp_store[temp_id] = df

    return {
        "columns": columns,
        "preview": preview_rows,
        "row_count": row_count,
        "filename": filename,
    }


def _read_csv_with_fallback(file_content: bytes, sep: str | None = None):
    import pandas as pd
    import io

    read_kwargs = {"sep": sep} if sep else {}
    for encoding in ("utf-8-sig", "utf-8", "gbk"):
        try:
            return pd.read_csv(io.BytesIO(file_content), encoding=encoding, **read_kwargs)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(io.BytesIO(file_content), encoding="utf-8", encoding_errors="replace", **read_kwargs)


def import_with_mapping(temp_id: str, mapping: dict, db: Session) -> dict:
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
    raw_count = len(df)

    df["日期"] = pd.to_datetime(df["日期"], errors="coerce")
    df = df.dropna(subset=["日期"])
    df["日期"] = df["日期"].dt.date

    df["商品名称"] = df["商品名称"].astype(str).str.strip()
    df = df[df["商品名称"] != ""]
    df = df[df["商品名称"] != "nan"]

    df["品类"] = df["品类"].astype(str).str.strip()
    df["品类"] = df["品类"].replace({"": "未分类", "nan": "未分类", "None": "未分类"})

    for num_col in ["销量", "销售额", "单价"]:
        df[num_col] = pd.to_numeric(df[num_col], errors="coerce")

    if df["销售额"].isna().all() and not df["单价"].isna().all():
        df["销售额"] = df["销量"] * df["单价"]

    if df["单价"].isna().all() and not df["销售额"].isna().all():
        df["单价"] = df["销售额"] / df["销量"].replace(0, pd.NA)

    df = df.dropna(subset=["销量", "销售额"])
    df["销量"] = df["销量"].astype(int)
    df["单价"] = df["单价"].fillna(0).astype(float)
    df = df[(df["销量"] > 0) & (df["销售额"] >= 0)]

    skipped_count = raw_count - len(df)
    if df.empty:
        raise ValueError("没有可导入的有效销售记录，请检查字段映射是否正确")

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
    return {
        "count": len(records),
        "skipped_count": skipped_count,
        "message": f"成功导入 {len(records)} 条数据，跳过 {skipped_count} 条无效或非销售记录",
    }
