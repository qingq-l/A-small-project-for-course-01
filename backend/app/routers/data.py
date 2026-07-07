from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.orm import Session
import uuid
from ..database import get_db
from ..services import data_service
from ..services.import_adapter import DataImportAdapter, get_mapping_meta

router = APIRouter()


@router.get("/status")
def get_status(db: Session = Depends(get_db)):
    return data_service.get_data_status(db)


@router.get("/data-info")
def get_data_info(db: Session = Depends(get_db)):
    status = data_service.get_data_status(db)
    return status


@router.get("/mapping-meta")
def get_mapping_fields():
    return get_mapping_meta()


@router.post("/mapping-check")
def check_mapping(request: dict):
    return get_mapping_meta(mapping=request.get("mapping", {}))


@router.post("/sample")
def generate_sample(db: Session = Depends(get_db)):
    count = data_service.generate_sample_records(db)
    return {"message": f"已生成 {count} 条样本数据", "count": count}


@router.get("/preview")
def get_preview(limit: int = Query(data_service.DEFAULT_PREVIEW_LIMIT, ge=1, le=500), db: Session = Depends(get_db)):
    return data_service.get_preview_data(db, limit=limit)


@router.get("/quality")
def get_quality(db: Session = Depends(get_db)):
    return data_service.get_data_quality(db)


@router.delete("/clear")
def clear_data(db: Session = Depends(get_db)):
    data_service.clear_data(db)
    return {"message": "数据已清空"}


@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    content = await file.read()
    temp_id = str(uuid.uuid4())
    try:
        result = DataImportAdapter().parse(content, file.filename, temp_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"temp_id": temp_id, **result}


@router.post("/apply-mapping")
def apply_mapping(request: dict, db: Session = Depends(get_db)):
    temp_id = request.get("temp_id")
    mapping = request.get("mapping", {})
    if not temp_id:
        raise HTTPException(status_code=400, detail="缺少 temp_id")
    try:
        result = DataImportAdapter().import_records(temp_id, mapping, db)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if isinstance(result, dict):
        return result
    return {"message": f"成功导入 {result} 条数据", "count": result, "skipped_count": 0}
