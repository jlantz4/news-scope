"""Analysis endpoints — standard and custom analysis triggers."""
import logging
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from ..auth import require_api_token
from ..database import get_db, SessionLocal
from ..models import Article, AnalysisResult, CustomAnalysisResult
from ..schemas import AnalyzeRequest, CustomAnalyzeRequest

logger = logging.getLogger(__name__)
router = APIRouter(dependencies=[Depends(require_api_token)])


def _get_articles_for_analysis(db: Session, selection: str, article_ids: list[int]) -> list[Article]:
    if selection == "single":
        if not article_ids:
            return []
        return db.query(Article).filter(Article.id.in_(article_ids)).all()
    elif selection == "today":
        today = datetime.utcnow().date().isoformat()
        return db.query(Article).filter(Article.scraped_at >= today).all()
    else:  # all
        return db.query(Article).all()


def _run_standard_analysis(provider: str, model: str, selection: str, article_ids: list[int]):
    from ..analysis.article_analyzer import ArticleAnalyzer

    db = SessionLocal()
    try:
        articles = _get_articles_for_analysis(db, selection, article_ids)
        if not articles:
            logger.warning("No articles found for analysis")
            return

        analyzer = ArticleAnalyzer(provider=provider, model=model)
        for article in articles:
            article_dict = {
                "title": article.title,
                "author": article.author,
                "agency": article.agency,
                "date": article.date,
                "full_text": article.full_text,
            }

            result = analyzer.analyze_article(article_dict)
            if result:
                db_result = AnalysisResult(
                    article_id=article.id,
                    article_title=article.title,
                    article_agency=article.agency,
                    provider=provider,
                    model=model,
                    analysis=result.get("analysis"),
                    scores=result.get("scores"),
                    metrics=result.get("metrics"),
                    flags=result.get("flags"),
                    fallacy_types=result.get("fallacy_types"),
                    bias_types=result.get("bias_types"),
                    analyzed_at=datetime.utcnow().isoformat(),
                )
                db.add(db_result)

        db.commit()
        logger.info(f"Standard analysis complete for {len(articles)} articles")
    except Exception as e:
        logger.error(f"Analysis error: {e}")
        db.rollback()
    finally:
        db.close()


def _run_custom_analysis(
    provider: str, model: str, selection: str, article_ids: list[int],
    system_prompt: str | None, analysis_prompt: str | None,
):
    from ..analysis.custom_analyzer import CustomArticleAnalyzer

    db = SessionLocal()
    try:
        articles = _get_articles_for_analysis(db, selection, article_ids)
        if not articles:
            logger.warning("No articles found for custom analysis")
            return

        analyzer = CustomArticleAnalyzer(provider=provider, model=model)
        for article in articles:
            article_dict = {
                "title": article.title,
                "author": article.author,
                "agency": article.agency,
                "date": article.date,
                "full_text": article.full_text,
            }

            response = analyzer.analyze_article(
                article_dict,
                system_prompt=system_prompt,
                analysis_prompt=analysis_prompt,
            )
            if response:
                db_result = CustomAnalysisResult(
                    article_id=article.id,
                    article_title=article.title,
                    article_agency=article.agency,
                    provider=provider,
                    model=model,
                    system_prompt=system_prompt,
                    analysis_prompt=analysis_prompt,
                    response=response,
                    analyzed_at=datetime.utcnow().isoformat(),
                )
                db.add(db_result)

        db.commit()
        logger.info(f"Custom analysis complete for {len(articles)} articles")
    except Exception as e:
        logger.error(f"Custom analysis error: {e}")
        db.rollback()
    finally:
        db.close()


@router.post("/standard")
def trigger_standard_analysis(req: AnalyzeRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(
        _run_standard_analysis, req.provider, req.model, req.selection, req.article_ids
    )
    return {"status": "started", "provider": req.provider, "model": req.model}


@router.post("/custom")
def trigger_custom_analysis(req: CustomAnalyzeRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(
        _run_custom_analysis, req.provider, req.model, req.selection,
        req.article_ids, req.system_prompt, req.analysis_prompt,
    )
    return {"status": "started", "provider": req.provider, "model": req.model}


@router.post("/custom-prompts/preview")
def preview_custom_prompt(
    system_prompt: str = "",
    analysis_prompt: str = "",
    article_id: int = 0,
    db: Session = Depends(get_db),
):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        return {"system_prompt": system_prompt, "analysis_prompt": analysis_prompt}

    replacements = {
        "{title}": article.title or "",
        "{author}": article.author or "",
        "{agency}": article.agency or "",
        "{date}": article.date or "",
        "{text}": (article.full_text or "")[:500] + "...",
    }
    rendered_prompt = analysis_prompt
    for key, val in replacements.items():
        rendered_prompt = rendered_prompt.replace(key, val)

    return {"system_prompt": system_prompt, "analysis_prompt": rendered_prompt}


@router.get("/custom-prompts/defaults")
def get_default_prompts():
    from ..analysis.custom_analyzer import CustomArticleAnalyzer
    return {
        "system_prompt": CustomArticleAnalyzer.DEFAULT_SYSTEM_PROMPT,
        "analysis_prompt": CustomArticleAnalyzer.DEFAULT_ANALYSIS_PROMPT,
    }
