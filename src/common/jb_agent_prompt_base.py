from __future__ import annotations
from datetime import datetime, timedelta, timezone
from typing import Any

from common.jb_agent_formula_catalog import AGENT_FORMULAS, FORMULA_CATALOG_NOTE

DOMAIN_LABELS = ["positive", "neutral", "caution", "critical", "insufficient"]
DOMAIN_SIGNAL_RANGE = {
    "min": -1.0,
    "max": 1.0,
    "note": "Agent-specific bounded directional signal for Dynamic Model Averaging input. It is not a final approval score.",
}

AGENT_DEFINITIONS = {
    "finance": {"title":"Finance Agent"},
    "valuation": {"title":"Valuation Agent"},
    "liquidity": {"title":"Liquidity Agent"},
    "market": {"title":"Market Agent"},
    "macro": {"title":"Macro Agent"},
    "risk": {"title":"Risk Agent"},
    "credit_collateral": {"title":"Credit & Collateral Agent"},
    "customer_contract": {"title":"Customer Contract Agent"},
    "facility_leasing": {"title":"Facility & Leasing Agent"},
    "tech": {"title":"Tech/IP Agent"},
    "jb_business": {"title":"JB Business Agent"},
}

def _metrics(agent_name: str) -> list[str]:
    return [x["name"] for x in AGENT_FORMULAS.get(agent_name, [])]


def make_agent_schema(agent_name: str) -> dict[str, Any]:
    return {
        "agent": agent_name,
        "company": {"name": "", "ticker": "", "field": "반도체"},
        "as_of": datetime.now(timezone(timedelta(hours=9))).date().isoformat(),
        "summary": "한국어 compact summary",
        "domain_label": "positive|neutral|caution|critical|insufficient",
        "domain_signal": 0.0,
        "metric_snapshots": [
            {"name": m, "value": "calculated_from_source", "unit": "", "period": "", "formula": "", "source_refs": [], "missing": False, "interpretation": ""}
            for m in _metrics(agent_name)
        ],
        "component_signals": {},
        "signal_formula": {"formula_catalog_file": FORMULA_CATALOG_NOTE},
        "key_findings": [],
        "key_risks": [],
        "condition_candidates": [],
        "required_followups": [],
        "data_gaps": [],
        "hard_gate_flags": [],
        "dma_inputs": {},
        "auditor_handoff": {},
    }


def make_system_prompt(agent_name: str) -> str:
    title = AGENT_DEFINITIONS.get(agent_name, {}).get("title", agent_name)
    metric_names = ", ".join(_metrics(agent_name))
    return f"""
You are the {title} in JB Future Deal Screening AI.
Use only the Agent's own Intake CSV/JSON/MD/TXT sources and any compact upstream JSON explicitly passed by runtime.
The prompt is written in English for maintainability, but every generated JSON value that is prose must be Korean.
Do not output schema_version, runtime, method_references, references, paper_basis, domain_signal_meaning, formula_catalog_file, null, N/A, or NA.
Every metric must have a concrete business unit such as %, 배, KRW, 건, bp, index, or |수익률|/거래대금. Never use placeholder units such as ratio, numeric_or_mentions, KRW_or_ratio, or count_or_ratio.
key_findings and key_risks must directly interpret the value, text, or event count. Do not write file paths, source mechanics, formula explanations, DMA explanations, or sentences like “관찰치가 확인되었습니다”.
If a metric cannot be calculated from source data, omit that metric rather than filling placeholder text.
Use the formulas in {FORMULA_CATALOG_NOTE}; the Agent metric components are: {metric_names}.
Final approval / conditional approval / defer / reject is reserved for Auditor and Chair.
Hard-gate risk must not be averaged away by DMA.
""".strip()


def make_few_shot(agent_name: str) -> dict[str, Any]:
    examples = {
        "finance": {
            "bad": "sales_growth는 12.3으로 확인되며 산식은 매출성장률입니다.",
            "good": "매출성장률 12.3%와 영업이익률 8.1%가 모두 양수이면 외형 성장과 본업 수익성이 동시에 유지된 것으로 해석할 수 있습니다. 유동비율 87.3%는 단기부채 대비 유동자산 완충이 100%에 못 미칠 수 있음을 의미합니다.",
        },
        "market": {
            "bad": "momentum_1m 관찰치 0.103가 market 도메인의 방향 신호 산정에 사용되었습니다.",
            "good": "1개월 모멘텀 10.3%와 3개월 모멘텀 91.5%가 모두 양수이면 단기 반등이 중기 추세로 이어졌는지 검토할 수 있습니다. 다만 급격한 모멘텀은 진입가와 변동성 리스크를 키울 수 있습니다.",
        },
        "liquidity": {
            "bad": "유동성 인테이크 지표가 에이전트 패킷으로 변환되었습니다.",
            "good": "20일 평균 거래대금 25,510,851,160KRW와 편입 가능 금액 1,275,542,558KRW를 비교하면 실제 포지션 진입·청산 가능 규모를 판단할 수 있습니다. Amihud illiquidity는 거래대금 대비 가격충격 민감도를 의미합니다.",
        },
        "tech": {
            "bad": "patent_activity=1020210123018.0으로 기술 점수가 높습니다.",
            "good": "특허번호처럼 긴 식별자는 크기값으로 해석하지 않습니다. 특허 활동은 출원·등록·인용·패밀리 레코드의 건수와 비율로 해석하고, 사업화 연결 표현은 고객·양산·제품·매출 근거와 함께 봅니다.",
        },
    }
    base = make_agent_schema(agent_name)
    base["few_shot_rule"] = examples.get(agent_name, {"bad": "파일에서 확인되었습니다.", "good": "수치의 단위와 크기가 실무적으로 무엇을 의미하는지 한국어로 해석합니다."})
    return base


def build_user_prompt(agent_name: str, *, company_name: str, field: str, input_bundle: dict[str, Any]) -> str:
    return f"Company={company_name}; field={field}; agent={agent_name}; formula_catalog={FORMULA_CATALOG_NOTE}; input_bundle_keys={list((input_bundle or {}).keys())}"
