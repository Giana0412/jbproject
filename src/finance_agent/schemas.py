from typing import List, Literal, Optional
from pydantic import BaseModel, Field

class EvidenceItem(BaseModel):
    category: Literal["financial", "stock"]
    metric: str
    value: float | int | None
    rationale: str

class Report(BaseModel):
    agent: Literal["finance"] = "finance"
    company_name: str
    industry_type: str
    summary: str
    key_thesis: List[str]
    key_risks: List[str]
    evidence: List[EvidenceItem]
    warning_note: Optional[str] = None