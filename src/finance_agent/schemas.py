from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    evidence_id: Optional[str] = None
    category: Literal["financial", "price", "industry", "valuation"]
    metric: str
    value: str | float | int | None
    rationale: str


class Report(BaseModel):
    agent: Literal["finance"] = "finance"
    company_name: str
    industry_type: str
    opinion: Literal["매수", "보유", "매도"]
    confidence: float = Field(ge=0, le=1)
    summary: str
    key_thesis: List[str]
    key_risks: List[str]
    evidence: List[EvidenceItem]
    warning_note: Optional[str] = None