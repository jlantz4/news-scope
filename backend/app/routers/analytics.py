"""Analytics endpoints — report generation and agency detail."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AnalysisResult

router = APIRouter()


def _results_to_dicts(results: list[AnalysisResult]) -> list[dict]:
    """Convert ORM results to dicts for AnalyticsEngine."""
    out = []
    for r in results:
        out.append({
            "article_id": r.article_id,
            "article_title": r.article_title,
            "agency": r.article_agency,
            "provider": r.provider,
            "model": r.model,
            "analysis": r.analysis or {},
            "scores": r.scores or {},
            "metrics": r.metrics or {},
            "flags": r.flags or {},
            "fallacy_types": r.fallacy_types or [],
            "bias_types": r.bias_types or [],
            "analyzed_at": r.analyzed_at,
        })
    return out


@router.get("/report")
def full_analytics_report(db: Session = Depends(get_db)):
    from ..analysis.analytics import AnalyticsEngine

    results = db.query(AnalysisResult).all()
    if not results:
        return {"has_data": False, "report": None}

    engine = AnalyticsEngine(_results_to_dicts(results))
    report = engine.generate_full_report()
    return {"has_data": True, "report": report}


@router.get("/agency/{agency_name}")
def agency_analytics(agency_name: str, db: Session = Depends(get_db)):
    from ..analysis.analytics import AnalyticsEngine

    results = db.query(AnalysisResult).filter(AnalysisResult.article_agency == agency_name).all()
    if not results:
        return {"has_data": False, "agency": agency_name, "report": None}

    engine = AnalyticsEngine(_results_to_dicts(results))
    report = engine.generate_full_report()
    return {"has_data": True, "agency": agency_name, "report": report}
