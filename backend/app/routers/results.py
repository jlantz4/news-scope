"""Analysis results CRUD endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from ..auth import require_api_token
from ..database import get_db
from ..models import AnalysisResult
from ..schemas import AnalysisResultResponse

router = APIRouter(dependencies=[Depends(require_api_token)])


@router.get("/", response_model=list[AnalysisResultResponse])
def list_results(
    limit: int = 50,
    article_id: int | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(AnalysisResult)
    if article_id:
        query = query.filter(AnalysisResult.article_id == article_id)
    results = query.order_by(desc(AnalysisResult.analyzed_at)).limit(limit).all()
    return [AnalysisResultResponse.model_validate(r) for r in results]


@router.get("/count")
def results_count(db: Session = Depends(get_db)):
    return {"total": db.query(AnalysisResult).count()}


@router.get("/{result_id}", response_model=AnalysisResultResponse)
def get_result(result_id: int, db: Session = Depends(get_db)):
    result = db.query(AnalysisResult).filter(AnalysisResult.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    return AnalysisResultResponse.model_validate(result)


@router.delete("/{result_id}")
def delete_result(result_id: int, db: Session = Depends(get_db)):
    result = db.query(AnalysisResult).filter(AnalysisResult.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    db.delete(result)
    db.commit()
    return {"success": True}
