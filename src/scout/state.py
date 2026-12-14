import operator
from typing import Annotated, Literal, TypedDict
from pydantic import BaseModel, Field, field_validator


class Intake(BaseModel):
    role: str
    location: str = Field(description="City or state only; empty if whole country")
    country: str = Field(description="Adzuna country code, e.g. in, us, gb")
    seniority: str = ""
    work_mode: str = ""
    currency: str = ""
    questions: list[str] = Field(default_factory=list, max_length=3,
                                 description="Empty if the request is clear")

    @field_validator("country", mode="before")
    @classmethod
    def _lower_country(cls, v):
        return str(v or "").strip().lower()

    @field_validator("currency", mode="before")
    @classmethod
    def _upper_currency(cls, v):
        return str(v or "").strip().upper()


class SearchPlan(BaseModel):
    titles: list[str] = Field(min_length=1, max_length=4)
    max_days_old: int = 30


class PostingFacts(BaseModel):
    id: str
    relevant: bool
    skills: list[str] = Field(default_factory=list)


class BatchFacts(BaseModel):
    postings: list[PostingFacts]


class Narrative(BaseModel):
    summary: str = Field(description="2-3 sentences")
    recommended_title: str
    outlook: Literal["Favourable", "Competitive", "Hard to fill"]
    outlook_reason: str


class Insight(BaseModel):
    finding: str
    confidence: Literal["High", "Medium", "Low"]
    postings: int
    evidence: list[dict[str, str]] = Field(default_factory=list)


class Brief(Narrative):
    insights: list[Insight]
    salary_band: str
    top_skills: list[str]
    run_notes: list[str]
    evidence_urls: list[str]


class ScoutState(TypedDict, total=False):
    request: str
    intake: Intake
    questions: list[str]
    answers: str
    plan: SearchPlan
    plan_feedback: str
    postings: list[dict]
    total_matches: int
    retries: int
    api_errors: list[str]
    extractions: Annotated[list[dict], operator.add]
    brief: Brief
