from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from ..database import get_db
from ..services import analysis_service as analysis

router = APIRouter()


@router.get("/metrics")
def get_metrics(db: Session = Depends(get_db)):
    return analysis.get_metrics(db)


@router.get("/trend")
def get_trend(period: str = Query("week", pattern="^(week|month)$"), db: Session = Depends(get_db)):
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
