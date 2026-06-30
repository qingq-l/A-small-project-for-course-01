from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session
from ..database import get_db
from ..services import data_service

router = APIRouter()


@router.get("/status")
def get_status(db: Session = Depends(get_db)):
    return data_service.get_data_status(db)


@router.post("/sample")
def generate_sample(db: Session = Depends(get_db)):
    count = data_service.generate_sample_records(db)
    return {"message": f"已生成 {count} 条样本数据", "count": count}


@router.get("/preview")
def get_preview(limit: int = 100, db: Session = Depends(get_db)):
    return data_service.get_preview_data(db, limit=limit)


@router.delete("/clear")
def clear_data(db: Session = Depends(get_db)):
    data_service.clear_data(db)
    return {"message": "数据已清空"}


@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    return {"message": f"文件 {file.filename} 已接收", "filename": file.filename}
