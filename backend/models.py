from typing import List, Optional

from pydantic import BaseModel, Field


class Paper(BaseModel):
    title: str
    authors: List[str]
    abstract: str
    url: str
    year: Optional[int] = None
    arxiv_id: Optional[str] = None
    relevance_score: Optional[int] = None
    why_important: Optional[str] = None
    problem: Optional[str] = None
    method: Optional[str] = None
    results: Optional[str] = None
    contribution: Optional[str] = None
    tags: Optional[List[str]] = None


class Theme(BaseModel):
    name: str
    description: str
    papers: List[str]


class Landscape(BaseModel):
    topic: str
    overview: str
    key_themes: List[Theme]
    reading_order: List[str]
    open_problems: List[str]
    key_insights: List[str]


class SearchRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    max_results: int = Field(default=12, ge=1, le=50)


class RerankRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    papers: List[Paper]


class ExtractRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    papers: List[Paper]


class SynthesizeRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    papers: List[Paper]
