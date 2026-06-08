import json
from typing import Any, Literal

from pydantic import BaseModel, Field


DOMAIN_LABELS = ("positive", "neutral", "caution", "critical", "insufficient")
DomainLabel = Literal["positive", "neutral", "caution", "critical", "insufficient"]


FINANCE_SUMMARY_JSON_SCHEMA: dict[str, Any] = {
    "agent": "finance",
    "company": {
        "name": "",
        "ticker": "",
        "field": "반도체",
    },
    "as_of": "YYYY-MM-DD",
    "summary": "",
    "domain_label": "positive|neutral|caution|critical|insufficient",
    "domain_signal": 0.0,
    "metric_snapshots": [
        {
            "name": "financial_stability",
            "value": None,
            "unit": "",
            "period": "",
            "formula": "",
            "source_refs": [],
            "missing": True,
            "interpretation": "",
        }
    ],
    "key_findings": [],
    "key_risks": [],
    "condition_candidates": [],
    "required_followups": [],
    "data_gaps": [],
    "dma_inputs": {
        "data_coverage": 0.0,
        "source_authority_score": 0.0,
        "recency_score": 0.0,
        "conflict_count": 0,
        "missing_critical_count": 0,
    },
}


REPORT_SCHEMA_GUIDE = f"""

[최종 출력 스키마 - 반드시 준수]
반드시 아래 스키마 형태의 JSON 객체 1개만 출력하세요.
JSON 바깥의 설명문은 출력하지 마세요.
필드명은 영문 snake_case 그대로 사용하고, 누락하지 마세요.

{json.dumps(FINANCE_SUMMARY_JSON_SCHEMA, ensure_ascii=False, indent=2)}

[metric_snapshots 작성 규칙]
- 핵심 metric 후보는 financial_stability, repayment_capacity, debt_maturity_structure, interest_coverage, cashflow_buffer다.
- 모든 수치 metric에는 value, unit, period, formula, source_refs, missing, interpretation을 채운다.
- 입력 데이터로 확인할 수 없는 metric은 value=null, missing=true로 두고 required_followups 또는 data_gaps에 사유를 쓴다.
- domain_label은 positive, neutral, caution, critical, insufficient 중 하나만 사용한다.
- domain_signal은 0.0~1.0 사이 숫자로 보수적으로 산출한다.
- data_coverage, source_authority_score, recency_score는 0.0~1.0 사이 숫자로 작성한다.
"""


class CompanyInfo(BaseModel):
    name: str = ""
    ticker: str = ""
    field: str = "반도체"


class MetricSnapshot(BaseModel):
    name: str
    value: Any | None = None
    unit: str = ""
    period: str = ""
    formula: str = ""
    source_refs: list[str] = Field(default_factory=list)
    missing: bool = True
    interpretation: str = ""


class DMAInputs(BaseModel):
    data_coverage: float = 0.0
    source_authority_score: float = 0.0
    recency_score: float = 0.0
    conflict_count: int = 0
    missing_critical_count: int = 0


class Report(BaseModel):
    agent: Literal["finance"] = "finance"
    company: CompanyInfo = Field(default_factory=CompanyInfo)
    as_of: str = "YYYY-MM-DD"
    summary: str = ""
    domain_label: DomainLabel = "insufficient"
    domain_signal: float = 0.0
    metric_snapshots: list[MetricSnapshot] = Field(default_factory=list)
    key_findings: list[str] = Field(default_factory=list)
    key_risks: list[str] = Field(default_factory=list)
    condition_candidates: list[str] = Field(default_factory=list)
    required_followups: list[str] = Field(default_factory=list)
    data_gaps: list[str] = Field(default_factory=list)
    dma_inputs: DMAInputs = Field(default_factory=DMAInputs)
