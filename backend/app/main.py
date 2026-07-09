from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db, SessionLocal
from .services import memory_service
from .services import data_service
from .routers import data, dashboard, chat


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        data_service.reset_to_default_demo_dataset(db, settings.DEFAULT_DEMO_DATA_PATH)
    finally:
        db.close()
    memory_service.initialize_memory_backend()
    yield


app = FastAPI(
    title="销售数据分析系统",
    description="热销产品销售数据统计分析 API",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(data.router, prefix="/api/data", tags=["数据管理"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["看板数据"])
app.include_router(chat.router, prefix="/api/chat", tags=["对话分析"])


@app.get("/api/health")
def health_check():
    return {"status": "ok", "message": "销售数据分析系统后端运行正常"}
