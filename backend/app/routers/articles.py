"""Article CRUD + filtering + pagination + export."""
import csv
import io
import json
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import desc, asc, or_
from sqlalchemy.orm import Session

from ..auth import require_api_token
from ..database import get_db
from ..models import Article, AnalysisResult
from ..schemas import ArticleCreate, ArticleResponse

router = APIRouter(dependencies=[Depends(require_api_token)])


@router.get("/", response_model=list[ArticleResponse])
def list_articles(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    agency: Optional[str] = None,
    source_type: Optional[str] = None,
    sort_by: str = "scraped_at",
    sort_order: str = "desc",
    db: Session = Depends(get_db),
):
    query = db.query(Article)

    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                Article.title.ilike(search_term),
                Article.author.ilike(search_term),
                Article.agency.ilike(search_term),
                Article.full_text.ilike(search_term),
            )
        )

    if agency:
        query = query.filter(Article.agency == agency)
    if source_type:
        query = query.filter(Article.source_type == source_type)

    sort_col = getattr(Article, sort_by, Article.scraped_at)
    query = query.order_by(desc(sort_col) if sort_order == "desc" else asc(sort_col))

    total = query.count()
    articles = query.offset((page - 1) * per_page).limit(per_page).all()

    results = []
    for a in articles:
        resp = ArticleResponse.model_validate(a)
        resp.analysis_count = db.query(AnalysisResult).filter(AnalysisResult.article_id == a.id).count()
        results.append(resp)

    return results


@router.get("/count")
def article_count(db: Session = Depends(get_db)):
    total = db.query(Article).count()
    return {"total": total}


@router.get("/stats")
def article_stats(db: Session = Depends(get_db)):
    total = db.query(Article).count()
    by_source = {}
    for st in ["scraped", "newsapi", "mediastack", "wayback"]:
        by_source[st] = db.query(Article).filter(Article.source_type == st).count()

    agencies = db.query(Article.agency).distinct().all()
    by_agency = {}
    for (ag,) in agencies:
        if ag:
            by_agency[ag] = db.query(Article).filter(Article.agency == ag).count()

    return {"total": total, "by_source_type": by_source, "by_agency": by_agency}


@router.get("/today")
def todays_articles(db: Session = Depends(get_db)):
    today = datetime.utcnow().date().isoformat()
    articles = (
        db.query(Article)
        .filter(Article.scraped_at >= today)
        .order_by(desc(Article.scraped_at))
        .all()
    )
    return [ArticleResponse.model_validate(a) for a in articles]


@router.get("/export")
def export_articles(
    format: str = Query("json", pattern="^(json|csv)$"),
    db: Session = Depends(get_db),
):
    articles = db.query(Article).order_by(desc(Article.scraped_at)).all()

    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["id", "title", "agency", "author", "date", "link", "source_type", "scraped_at"])
        for a in articles:
            writer.writerow([a.id, a.title, a.agency, a.author, a.date, a.link, a.source_type, a.scraped_at])
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=articles.csv"},
        )

    data = [ArticleResponse.model_validate(a).model_dump() for a in articles]
    return StreamingResponse(
        iter([json.dumps(data, indent=2)]),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=articles.json"},
    )


@router.get("/{article_id}", response_model=ArticleResponse)
def get_article(article_id: int, db: Session = Depends(get_db)):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    resp = ArticleResponse.model_validate(article)
    resp.analysis_count = db.query(AnalysisResult).filter(AnalysisResult.article_id == article.id).count()
    return resp


@router.delete("/{article_id}")
def delete_article(article_id: int, db: Session = Depends(get_db)):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    db.delete(article)
    db.commit()
    return {"success": True, "message": "Article deleted"}
