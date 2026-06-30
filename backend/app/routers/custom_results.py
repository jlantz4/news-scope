"""Custom analysis results CRUD endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from ..auth import require_api_token
from ..database import get_db
from ..models import CustomAnalysisResult
from ..schemas import CustomAnalysisResultResponse

router = APIRouter(dependencies=[Depends(require_api_token)])


@router.get("/", response_model=list[CustomAnalysisResultResponse])
def list_custom_results(
    limit: int = 50,
    article_id: int | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(CustomAnalysisResult)
    if article_id:
        query = query.filter(CustomAnalysisResult.article_id == article_id)
    results = query.order_by(desc(CustomAnalysisResult.analyzed_at)).limit(limit).all()
    return [CustomAnalysisResultResponse.model_validate(r) for r in results]


@router.get("/count")
def custom_results_count(db: Session = Depends(get_db)):
    return {"total": db.query(CustomAnalysisResult).count()}


@router.get("/{result_id}", response_model=CustomAnalysisResultResponse)
def get_custom_result(result_id: int, db: Session = Depends(get_db)):
    result = db.query(CustomAnalysisResult).filter(CustomAnalysisResult.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="Custom result not found")
    return CustomAnalysisResultResponse.model_validate(result)


@router.delete("/{result_id}")
def delete_custom_result(result_id: int, db: Session = Depends(get_db)):
    result = db.query(CustomAnalysisResult).filter(CustomAnalysisResult.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="Custom result not found")
    db.delete(result)
    db.commit()
    return {"success": True}
