from sqlalchemy.orm import Session

from . import data_service


FIELD_DEFINITIONS = [
    {
        "key": "date",
        "label": "日期",
        "required": True,
        "description": "订单、成交或销售发生的日期时间。",
        "aliases": ["日期", "date", "下单日期", "销售日期", "时间", "order_date", "order_time", "sale_date", "sale_time", "invoice_date", "invoicedate"],
    },
    {
        "key": "product_name",
        "label": "商品名称",
        "required": True,
        "description": "商品名称、商品描述或 SKU 标题。",
        "aliases": ["商品名称", "商品", "产品名称", "产品", "product", "name", "item", "title", "description", "sku_name", "item_title", "product_title"],
    },
    {
        "key": "category",
        "label": "品类",
        "required": False,
        "description": "商品分类。缺失时会自动填为“未分类”。",
        "aliases": ["品类", "分类", "类别", "category", "cate_name", "category_name", "cate_name_1", "cate_name_2", "cate_name_3"],
    },
    {
        "key": "quantity",
        "label": "销量",
        "required": True,
        "description": "销量、成交件数或订单数量。",
        "aliases": ["销量", "数量", "销售数量", "quantity", "qty", "count", "num", "sales_volume", "order_qty", "units", "units_sold"],
    },
    {
        "key": "amount",
        "label": "销售额",
        "required": False,
        "description": "成交金额。缺失时可由“销量 × 单价”自动计算。",
        "aliases": ["销售额", "金额", "成交金额", "amount", "sales", "revenue", "total", "gmv", "turnover", "payment"],
    },
    {
        "key": "unit_price",
        "label": "单价",
        "required": False,
        "description": "商品单价。缺失时可由“销售额 ÷ 销量”自动估算。",
        "aliases": ["单价", "价格", "售价", "unit_price", "unitprice", "price", "sale_price"],
    },
]

FIELD_ALIASES = {field["label"]: field["aliases"] for field in FIELD_DEFINITIONS}
FIELD_LABELS = {field["key"]: field["label"] for field in FIELD_DEFINITIONS}
FIELD_KEYS = {field["label"]: field["key"] for field in FIELD_DEFINITIONS}


class DataImportAdapter:
    """Adapter for upload parsing, field mapping, cleaning, and import."""

    def parse(self, file_content: bytes, filename: str, temp_id: str) -> dict:
        result = data_service.parse_upload_file(file_content, filename, temp_id)
        mapping_meta = get_mapping_meta(columns=result.get("columns", []))
        result.update(mapping_meta)
        result["can_auto_import"] = mapping_meta["can_import"]
        return result

    def import_records(self, temp_id: str, mapping: dict, db: Session) -> int:
        return data_service.import_with_mapping(temp_id, normalize_mapping(mapping), db)


def get_mapping_fields() -> list[dict]:
    return [
        {
            "key": field["key"],
            "label": field["label"],
            "required": field["required"],
            "description": field["description"],
        }
        for field in FIELD_DEFINITIONS
    ]


def get_standard_columns() -> list[str]:
    return [field["label"] for field in FIELD_DEFINITIONS]


def get_mapping_meta(columns: list[str] | None = None, mapping: dict | None = None) -> dict:
    resolved_mapping = normalize_mapping(mapping) if mapping is not None else {}
    if not resolved_mapping and columns is not None:
        resolved_mapping = suggest_field_mapping(columns)

    return {
        "mapping_fields": get_mapping_fields(),
        "standard_columns": get_standard_columns(),
        "suggested_mapping": resolved_mapping if columns is not None else {},
        "mapping_warnings": get_mapping_warnings(resolved_mapping),
        "can_import": can_import_with_mapping(resolved_mapping),
    }


def suggest_field_mapping(columns: list[str]) -> dict:
    import re

    mapping = {}
    lowered = {str(col).lower(): col for col in columns}
    used_columns = set()
    for field in FIELD_DEFINITIONS:
        target = field["label"]
        match = ""
        for alias in field["aliases"]:
            alias_lower = alias.lower()
            if alias_lower in lowered and lowered[alias_lower] not in used_columns:
                match = lowered[alias_lower]
                break
            fuzzy = next(
                (
                    original
                    for low, original in lowered.items()
                    if original not in used_columns and _matches_alias(low, alias_lower, re)
                ),
                "",
            )
            if fuzzy:
                match = fuzzy
                break
        mapping[target] = match
        if match:
            used_columns.add(match)
    return mapping


def _matches_alias(column_lower: str, alias_lower: str, re_module) -> bool:
    tokens = [token for token in re_module.split(r"[^a-z0-9\u4e00-\u9fff]+", column_lower) if token]
    if alias_lower in tokens:
        return True
    if len(alias_lower) <= 4:
        return False
    return alias_lower in column_lower or column_lower in alias_lower


def normalize_mapping(mapping: dict) -> dict:
    normalized = {}
    for target, source_col in (mapping or {}).items():
        if not source_col:
            continue
        if target in FIELD_KEYS:
            normalized[target] = source_col
            continue
        if target in FIELD_LABELS:
            normalized[FIELD_LABELS[target]] = source_col
    return normalized


def can_import_with_mapping(mapping: dict) -> bool:
    has_date = bool(mapping.get("日期"))
    has_product = bool(mapping.get("商品名称"))
    has_quantity = bool(mapping.get("销量"))
    has_amount = bool(mapping.get("销售额"))
    has_unit_price = bool(mapping.get("单价"))
    return has_date and has_product and has_quantity and (has_amount or has_unit_price)


def get_mapping_warnings(mapping: dict) -> list[str]:
    warnings = []
    required_missing = [field["label"] for field in FIELD_DEFINITIONS if field["required"] and not mapping.get(field["label"])]
    if required_missing:
        warnings.append(f"缺少必需字段：{'、'.join(required_missing)}。")
    if not mapping.get("销售额") and mapping.get("销量") and mapping.get("单价"):
        warnings.append("未匹配到销售额，将按“销量 × 单价”自动计算。")
    if not mapping.get("单价") and mapping.get("销售额") and mapping.get("销量"):
        warnings.append("未匹配到单价，将按“销售额 ÷ 销量”自动估算。")
    if not mapping.get("品类"):
        warnings.append("未匹配到品类，导入后会统一标记为“未分类”。")
    if not (mapping.get("销售额") or mapping.get("单价")):
        warnings.append("销售额和单价至少需要匹配一个，否则无法形成销售分析数据。")
    return warnings
