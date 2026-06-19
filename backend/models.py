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


class GapRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    papers: List[Paper]
    landscape: Landscape


class CollisionRequest(BaseModel):
    topic_a: str = Field(..., min_length=2)
    topic_b: str = Field(..., min_length=2)


class BuildRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    landscape: Landscape
    gaps: dict


class WorkspaceCreateRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    result_json: dict
    is_shared: bool = False


class AnnotationCreateRequest(BaseModel):
    paper_title: str = Field(..., min_length=1)
    note: str = Field(..., min_length=1)


class OrgCreateRequest(BaseModel):
    name: str = Field(..., min_length=1)


class OrgInviteRequest(BaseModel):
    email: str = Field(..., min_length=3)


class WorkspaceShareRequest(BaseModel):
    org_id: str = Field(..., min_length=1)


class DigestCreateRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    email: str = Field(..., min_length=3)
    frequency: str = "weekly"
