"""SQLAlchemy ORM models for NewsScope."""
from sqlalchemy import (
    Column, Integer, String, Text, Boolean, Float, ForeignKey, DateTime, JSON
)
from sqlalchemy.orm import relationship

from .database import Base


class Article(Base):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, index=True)
    link = Column(String, unique=True, nullable=False, index=True)
    title = Column(String, nullable=True)
    full_text = Column(Text, nullable=True)
    agency = Column(String, nullable=True, index=True)
    author = Column(String, nullable=True)
    date = Column(String, nullable=True, index=True)
    sentences = Column(JSON, default=list)
    scraped_at = Column(String, nullable=True, index=True)
    source_type = Column(String, default="scraped")
    retrieval_method = Column(String, default="manual")

    # API-specific fields
    api_description = Column(Text, nullable=True)
    api_content = Column(Text, nullable=True)
    full_text_source = Column(String, nullable=True)
    image_url = Column(String, nullable=True)
    category = Column(String, nullable=True)
    language = Column(String, nullable=True)
    country = Column(String, nullable=True)

    # Wayback-specific
    wayback_url = Column(String, nullable=True)
    wayback_timestamp = Column(String, nullable=True)

    # NLP fields
    topics = Column(JSON, default=list)

    # Metadata completeness
    has_author = Column(Boolean, default=False)
    has_date = Column(Boolean, default=False)
    is_partial = Column(Boolean, default=False)
    parser_used = Column(String, nullable=True)
    fallback_depth = Column(Integer, default=0)
    missing_fields = Column(JSON, default=list)

    # Relationships
    analyses = relationship("AnalysisResult", back_populates="article", cascade="all, delete-orphan")
    custom_analyses = relationship("CustomAnalysisResult", back_populates="article", cascade="all, delete-orphan")


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    article_id = Column(Integer, ForeignKey("articles.id"), nullable=False, index=True)
    article_title = Column(String, nullable=True)
    article_agency = Column(String, nullable=True)
    provider = Column(String, nullable=True)
    model = Column(String, nullable=True)
    analysis = Column(JSON, nullable=True)
    scores = Column(JSON, nullable=True)
    metrics = Column(JSON, nullable=True)
    flags = Column(JSON, nullable=True)
    fallacy_types = Column(JSON, nullable=True)
    bias_types = Column(JSON, nullable=True)
    analyzed_at = Column(String, nullable=True, index=True)

    article = relationship("Article", back_populates="analyses")


class CustomAnalysisResult(Base):
    __tablename__ = "custom_analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    article_id = Column(Integer, ForeignKey("articles.id"), nullable=False, index=True)
    article_title = Column(String, nullable=True)
    article_agency = Column(String, nullable=True)
    provider = Column(String, nullable=True)
    model = Column(String, nullable=True)
    system_prompt = Column(Text, nullable=True)
    analysis_prompt = Column(Text, nullable=True)
    response = Column(Text, nullable=True)
    analyzed_at = Column(String, nullable=True, index=True)

    article = relationship("Article", back_populates="custom_analyses")
