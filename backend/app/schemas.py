from pydantic import BaseModel
from datetime import datetime, date
from typing import Optional


class SalesRecordRow(BaseModel):
    date: date
    product_name: str
    category: str
    quantity: int
    amount: float
    unit_price: float


class DataStatus(BaseModel):
    loaded: bool
    total_records: int
    columns: list[str]


class FieldMapping(BaseModel):
    date: str
    product_name: str
    category: str
    quantity: str
    amount: str
    unit_price: str


class MetricItem(BaseModel):
    label: str
    value: str
    change: str
    trend: str


class TrendPoint(BaseModel):
    date: str
    sales: float
    orders: int


class CategoryItem(BaseModel):
    name: str
    value: float


class TopProduct(BaseModel):
    name: str
    sales: int


class TableRecord(BaseModel):
    date: str
    product: str
    category: str
    quantity: int
    amount: str
    raw_amount: float


class ChatSendRequest(BaseModel):
    query: str
    session_id: Optional[int] = None


class ChatMessageResponse(BaseModel):
    id: int
    role: str
    content: str
    msg_type: str
    chart_title: Optional[str] = None
    chart_data: Optional[dict] = None
    created_at: datetime


class ChatSessionResponse(BaseModel):
    id: int
    title: str
    preview: str
    message_count: int
    time: str
    starred: bool


class ChatSendResponse(BaseModel):
    session_id: int
    reply: ChatMessageResponse
