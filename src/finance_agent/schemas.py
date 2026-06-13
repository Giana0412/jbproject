from __future__ import annotations

from typing import Any, List, Literal, Optional
from pydantic import BaseModel, Field


FINANCE_SUMMARY_JSON_SCHEMA: dict[str, Any] = {
    "agent": "finance",
    "company": {
        "name": "",
        "ticker": "",
        "field": "반도체",
    },
    "as_of": "YYYY-MM-DD 또는 YYYY 사업보고서",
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

REPORT_SCHEMA_GUIDE = """

[Finance Agent Summary JSON Schema Guide]
Top-level fields:
- agent: always "finance"
- company: {name, ticker, field}
- as_of: latest annual screening period, e.g. "2025 사업보고서"
- summary: 3~4 concise sentences grounded in evidence
- domain_label: positive|neutral|caution|critical|insufficient
- domain_signal: 0.0~1.0 conservative finance-only signal, not final approval
- metric_snapshots: each item must include name, value, unit, period, formula, source_refs, missing, interpretation
- key_findings: annual evidence-based findings
- key_risks: finance-only risk observations
- condition_candidates: possible conditions for later Chair/Auditor, not final decision
- required_followups: missing documents or checks
- data_gaps: unavailable metrics and source limitations
- dma_inputs: data_coverage, source_authority_score, recency_score, conflict_count, missing_critical_count

Evidence rules:
- Use source_refs to connect every metric to an evidence_id or source name.
- If evidence_id is unavailable, use financial_csv, stock_csv, or warning_stock_csv.
- Annual core finance metrics must not be mixed with interim rows.
"""


class Report(BaseModel):
    """Finance LLM response container.

    The original team code expected a compact Chair-style report.  The newer JB
    prompt may return the full Finance Agent summary schema.  This model keeps
    the compact fields required by existing code while allowing and preserving
    full-schema fields through model_dump().
    """

    agent: Literal["finance"] = "finance"
    company_name: str
    industry_type: str = "deeptech_semiconductor"
    summary: str
    key_thesis: List[str] = Field(default_factory=list)
    key_risks: List[str] = Field(default_factory=list)
    warning_note: Optional[str] = None

    # Full prompt-schema fields, optional for backward compatibility.
    company: Optional[dict[str, Any]] = None
    as_of: Optional[str] = None
    domain_label: Optional[str] = None
    domain_signal: Optional[float] = None
    metric_snapshots: List[dict[str, Any]] = Field(default_factory=list)
    key_findings: List[str] = Field(default_factory=list)
    condition_candidates: List[str] = Field(default_factory=list)
    required_followups: List[str] = Field(default_factory=list)
    data_gaps: List[str] = Field(default_factory=list)
    dma_inputs: dict[str, Any] = Field(default_factory=dict)

    class Config:
        extra = "allow"
