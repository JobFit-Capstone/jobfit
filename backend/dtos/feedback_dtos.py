from typing import Literal

from pydantic import BaseModel, Field


class ResumeFinding(BaseModel):
    title: str
    message: str
    evidence: str | None = None


class ResumeFeedback(BaseModel):
    strengths: list[ResumeFinding] = Field(default_factory=list)
    improvements: list[ResumeFinding] = Field(default_factory=list)


class RequirementFinding(BaseModel):
    kind: Literal["skill", "education", "experience"]
    label: str
    priority: Literal["required", "preferred", "unspecified"]
    status: Literal["supported", "limited", "unverified"]
    posting_excerpt: str
    resume_excerpts: list[str] = Field(default_factory=list)
    guidance: str
