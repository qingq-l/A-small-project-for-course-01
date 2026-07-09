from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from ..database import get_db
from ..services import analysis_service as analysis

router = APIRouter()


@router.get("/metrics")
def get_metrics(db: Session = Depends(get_db)):
    return analysis.get_metrics(db)


@router.get("/trend")
def get_trend(period: str = Query("auto", pattern="^(auto|day|week|month)$"), db: Session = Depends(get_db)):
    return analysis.get_trend(db, period=period)


@router.get("/category")
def get_category(db: Session = Depends(get_db)):
    return analysis.get_category(db)


@router.get("/top10")
def get_top10(db: Session = Depends(get_db)):
    return analysis.get_top_products(db, top_n=10)


@router.get("/table")
def get_table(limit: int = Query(20, le=100), db: Session = Depends(get_db)):
    return analysis.get_table_data(db, limit=limit)


@router.get("/abc")
def get_abc(
    chart_limit: int = Query(40, ge=5, le=80),
    item_limit: int = Query(180, ge=20, le=300),
    db: Session = Depends(get_db),
):
    return analysis.get_abc_analysis(db, chart_limit=chart_limit, item_limit=item_limit)


@router.get("/forecast")
def get_forecast(horizon: int | None = Query(None, ge=1, le=30), db: Session = Depends(get_db)):
    return analysis.get_sales_forecast(db, horizon=horizon)
