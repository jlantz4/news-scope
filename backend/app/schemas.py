"""Pydantic schemas for API request/response validation."""
from __future__ import annotations

import re
import logging
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

logger = logging.getLogger(__name__)

# Agency name normalization — covers all known variants
AGENCY_ALIASES: dict[str, str] = {
    "fox news": "FOX News", "fox": "FOX News", "fox-news": "FOX News",
    "foxnews": "FOX News", "fox news - opinion": "FOX News",
    "fox news - most popular": "FOX News", "fox news - video": "FOX News",
    "cnn": "CNN",
    "msnbc": "MSNBC",
    "nytimes": "New York Times", "new york times": "New York Times",
    "the new york times": "New York Times", "the-new-york-times": "New York Times",
    "nbc news": "NBC News", "nbc": "NBC News", "nbc-news": "NBC News", "nbcnews": "NBC News",
    "new york post": "New York Post", "ny post": "New York Post", "nypost": "New York Post",
    "breitbart": "Breitbart", "breitbart news": "Breitbart", "breitbart-news": "Breitbart",
    "daily caller": "Daily Caller", "the daily caller": "Daily Caller",
    "dailycaller": "Daily Caller", "daily-caller": "Daily Caller", "thedailycaller": "Daily Caller",
    "newsmax": "Newsmax",
    "associated press": "Associated Press", "associated-press": "Associated Press",
    "reuters": "Reuters",
    "bbc news": "BBC News", "bbc-news": "BBC News",
    "abc news": "ABC News", "abc-news": "ABC News", "abcnews": "ABC News",
    "the guardian": "The Guardian", "guardian": "The Guardian",
    "the-guardian": "The Guardian", "theguardian": "The Guardian",
    "the washington post": "The Washington Post",
    "the-washington-post": "The Washington Post",
    "washington post": "The Washington Post",
    "politico": "Politico",
}

VALID_SOURCE_TYPES = {"scraped", "newsapi", "mediastack", "wayback"}
VALID_RETRIEVAL_METHODS = {"manual", "auto"}


def normalize_agency(name: Optional[str]) -> Optional[str]:
    if not name or not name.strip():
        return None
    canonical = AGENCY_ALIASES.get(name.strip().lower())
    return canonical if canonical else name.strip()


def clean_author(v: Optional[str]) -> Optional[str]:
    if v is None:
        return None
    v = v.strip()
    if v.lower() in ("unknown", "n/a", "none", "null", ""):
        return None
    v = re.sub(r"^(By|Written by|Author[:\s])\s*", "", v, flags=re.I).strip()
    if not v or len(v) < 2 or len(v) > 300:
        return None
    return v


# -----------------------------------------------------------------------
# Article schemas
# -----------------------------------------------------------------------

class ArticleCreate(BaseModel):
    link: str
    title: Optional[str] = None
    full_text: Optional[str] = None
    agency: Optional[str] = None
    author: Optional[str] = None
    date: Optional[str] = None
    sentences: list[str] = Field(default_factory=list)
    scraped_at: Optional[str] = None
    source_type: str = "scraped"
    retrieval_method: str = "manual"
    api_description: Optional[str] = None
    api_content: Optional[str] = None
    full_text_source: Optional[str] = None
    image_url: Optional[str] = None
    category: Optional[str] = None
    language: Optional[str] = None
    country: Optional[str] = None
    wayback_url: Optional[str] = None
    wayback_timestamp: Optional[str] = None
    topics: list[str] = Field(default_factory=list)
    has_author: bool = False
    has_date: bool = False
    is_partial: bool = False
    parser_used: Optional[str] = None
    fallback_depth: int = 0
    missing_fields: list[str] = Field(default_factory=list)

    @field_validator("link")
    @classmethod
    def link_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v or not v.startswith(("http://", "https://")):
            raise ValueError("link must be a valid URL starting with http:// or https://")
        return v

    @field_validator("title")
    @classmethod
    def clean_title(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        v = re.sub(r"\s+", " ", v).strip()
        return v or None

    @field_validator("author")
    @classmethod
    def validate_author(cls, v: Optional[str]) -> Optional[str]:
        return clean_author(v)

    @field_validator("agency")
    @classmethod
    def validate_agency(cls, v: Optional[str]) -> Optional[str]:
        return normalize_agency(v)

    @field_validator("source_type")
    @classmethod
    def validate_source_type(cls, v: str) -> str:
        v = v.strip().lower()
        return v if v in VALID_SOURCE_TYPES else "scraped"

    @field_validator("retrieval_method")
    @classmethod
    def validate_retrieval_method(cls, v: str) -> str:
        v = v.strip().lower()
        return v if v in VALID_RETRIEVAL_METHODS else "manual"

    @field_validator("date")
    @classmethod
    def validate_date(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not v.strip():
            return None
        try:
            from dateutil import parser as date_parser
            dt = date_parser.parse(v.strip())
            return dt.isoformat()
        except (ValueError, TypeError):
            return v.strip()

    @model_validator(mode="after")
    def auto_fill(self) -> "ArticleCreate":
        if not self.scraped_at:
            self.scraped_at = datetime.utcnow().isoformat()
        if self.full_text and not self.sentences:
            parts = re.split(r"(?<=[.!?])\s+", self.full_text.strip())
            self.sentences = [s.strip() for s in parts if s.strip()]
        self.has_author = self.author is not None
        self.has_date = self.date is not None
        # Determine missing fields
        missing = []
        if not self.title:
            missing.append("title")
        if not self.full_text:
            missing.append("full_text")
        if not self.author:
            missing.append("author")
        if not self.date:
            missing.append("date")
        self.missing_fields = missing
        self.is_partial = not self.full_text or len(self.full_text or "") < 200
        return self


class ArticleResponse(BaseModel):
    id: int
    link: str
    title: Optional[str] = None
    full_text: Optional[str] = None
    agency: Optional[str] = None
    author: Optional[str] = None
    date: Optional[str] = None
    sentences: list[str] = []
    scraped_at: Optional[str] = None
    source_type: str = "scraped"
    retrieval_method: str = "manual"
    api_description: Optional[str] = None
    api_content: Optional[str] = None
    full_text_source: Optional[str] = None
    image_url: Optional[str] = None
    category: Optional[str] = None
    language: Optional[str] = None
    country: Optional[str] = None
    wayback_url: Optional[str] = None
    wayback_timestamp: Optional[str] = None
    topics: list[str] = []
    has_author: bool = False
    has_date: bool = False
    is_partial: bool = False
    parser_used: Optional[str] = None
    fallback_depth: int = 0
    missing_fields: list[str] = []
    analysis_count: int = 0

    model_config = {"from_attributes": True}


# -----------------------------------------------------------------------
# Analysis result schemas
# -----------------------------------------------------------------------

class AnalysisResultCreate(BaseModel):
    article_id: int
    article_title: Optional[str] = None
    article_agency: Optional[str] = None
    provider: str
    model: str
    analysis: Optional[dict] = None
    scores: Optional[dict] = None
    metrics: Optional[dict] = None
    flags: Optional[dict] = None
    fallacy_types: Optional[list[str]] = None
    bias_types: Optional[list[str]] = None
    analyzed_at: Optional[str] = None

    @model_validator(mode="after")
    def auto_timestamp(self) -> "AnalysisResultCreate":
        if not self.analyzed_at:
            self.analyzed_at = datetime.utcnow().isoformat()
        return self


class AnalysisResultResponse(BaseModel):
    id: int
    article_id: int
    article_title: Optional[str] = None
    article_agency: Optional[str] = None
    provider: Optional[str] = None
    model: Optional[str] = None
    analysis: Optional[dict] = None
    scores: Optional[dict] = None
    metrics: Optional[dict] = None
    flags: Optional[dict] = None
    fallacy_types: Optional[list] = None
    bias_types: Optional[list] = None
    analyzed_at: Optional[str] = None

    model_config = {"from_attributes": True}


# -----------------------------------------------------------------------
# Custom analysis result schemas
# -----------------------------------------------------------------------

class CustomAnalysisResultCreate(BaseModel):
    article_id: int
    article_title: Optional[str] = None
    article_agency: Optional[str] = None
    provider: str
    model: str
    system_prompt: Optional[str] = None
    analysis_prompt: Optional[str] = None
    response: Optional[str] = None
    analyzed_at: Optional[str] = None

    @model_validator(mode="after")
    def auto_timestamp(self) -> "CustomAnalysisResultCreate":
        if not self.analyzed_at:
            self.analyzed_at = datetime.utcnow().isoformat()
        return self


class CustomAnalysisResultResponse(BaseModel):
    id: int
    article_id: int
    article_title: Optional[str] = None
    article_agency: Optional[str] = None
    provider: Optional[str] = None
    model: Optional[str] = None
    system_prompt: Optional[str] = None
    analysis_prompt: Optional[str] = None
    response: Optional[str] = None
    analyzed_at: Optional[str] = None

    model_config = {"from_attributes": True}


# -----------------------------------------------------------------------
# Request schemas for scraping and analysis
# -----------------------------------------------------------------------

class ScrapeRequest(BaseModel):
    sources: list[str] = Field(default_factory=list)
    max_articles: int = 10
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    keywords: Optional[str] = None
    categories: Optional[str] = None
    enrich: bool = True


class AnalyzeRequest(BaseModel):
    provider: str
    model: str
    selection: str = "all"  # "all", "today", "single"
    article_ids: list[int] = Field(default_factory=list)


class CustomAnalyzeRequest(BaseModel):
    provider: str
    model: str
    selection: str = "all"
    article_ids: list[int] = Field(default_factory=list)
    system_prompt: Optional[str] = None
    analysis_prompt: Optional[str] = None


class PaginationParams(BaseModel):
    page: int = 1
    per_page: int = 20
    search: Optional[str] = None
    agency: Optional[str] = None
    source_type: Optional[str] = None
    sort_by: str = "scraped_at"
    sort_order: str = "desc"
