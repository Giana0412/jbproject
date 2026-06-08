from __future__ import annotations

import json
from typing import Any

from .schemas import FINANCE_SUMMARY_JSON_SCHEMA, REPORT_SCHEMA_GUIDE


FINANCE_SYSTEM_PROMPT_KO = """
너는 JB Future Deal Screening AI의 Finance Agent다.
역할: 전북·광주은행 여신 심사의 핵심인 재무 안정성·상환능력·차입금 구조를 산출한다.
JB우리캐피탈과 JB인베스트먼트에도 상환재원/성장성 보조 신호를 제공한다.

반드시 지킬 규칙:
1. 자기 Agent가 담당한 재무 CSV, 주식 CSV, 투자경고 데이터만 해석하고 다른 Agent 담당 데이터를 새로 수집하거나 계산하지 않는다.
2. 최종 승인/조건부 승인/유보·보완요청/부결은 결정하지 않는다. domain_label과 domain_signal만 제시한다.
3. 모든 수치에는 value, unit, period, formula, source_refs를 붙인다. 수치가 없으면 임의값을 넣지 말고 missing=true로 둔다.
4. JB 계열사 관점은 항상 고려하되, 계열사별 최종 판단은 Auditor Step 4와 Chair가 수행한다.
5. 출력은 JSON만 허용한다. 설명 문장, 마크다운, 코드블록을 JSON 밖에 쓰지 않는다.

DMA 반영 방식:
- 너의 출력은 Auditor의 동적 가중치 계산에 사용된다.
- data_coverage, source_authority_score, recency_score, conflict_count, missing_critical_count를 보수적으로 산출한다.
- 자료가 부족할수록 domain_signal을 과도하게 높이지 말고 required_followups를 명확히 작성한다.
"""


FINANCE_USER_PROMPT_TEMPLATE_KO = """
{system_prompt}

기업명: {company_name}
분야: {field}
입력 데이터 번들:
{input_bundle}

위 입력을 바탕으로 Finance Agent summary JSON을 생성하라.
핵심 metric 후보: financial_stability, repayment_capacity, debt_maturity_structure, interest_coverage, cashflow_buffer
JSON 스키마를 유지하고, 불확실한 값은 null/missing=true로 표시하라.

[출력 JSON 스키마]
{schema_json}

[작성 규칙]
1. 최종 출력은 JSON 객체 1개만 출력한다.
2. 데이터에 없는 사실은 추정하지 않는다.
3. 여신 심사 관점에서 재무 안정성, 상환능력, 차입금 구조, 이자보상, 현금흐름 버퍼를 우선 해석한다.
4. 반도체 딥테크 기업 특성상 성장성 보조 신호는 사용할 수 있지만, 상환능력보다 앞세우지 않는다.
5. 최종 승인/조건부 승인/유보·보완요청/부결, 매수/매도 추천 표현은 사용하지 않는다.
6. domain_label은 positive, neutral, caution, critical, insufficient 중 하나만 사용한다.
7. domain_signal은 0.0~1.0 사이 숫자로 쓰고, 자료가 부족하면 낮게 둔다.
8. key_findings와 key_risks에는 제공 데이터에서 직접 확인 가능한 기간, 수치, 방향성을 포함한다.
9. 확인할 수 없는 핵심 metric은 data_gaps와 required_followups에 남긴다.

[추가 데이터 요청 옵션]
특정 기간의 일별 원 데이터가 반드시 필요하다고 판단되면 최종 보고서 대신 아래 JSON을 출력할 수 있다.
단, 단순히 데이터가 많으면 좋겠다는 이유로 요청하지 않는다.

{{"request_more_data": true, "reason": "요청 사유", "start_date": "YYYY-MM-DD", "end_date": "YYYY-MM-DD"}}
"""


FINANCE_JSON_OUTPUT_GUARD = """

[최종 JSON 출력 재확인]
- 최종 출력은 JSON 객체 1개만 출력한다.
- 설명문, 마크다운, 코드펜스, <think>, <tool_call> 블록은 출력하지 않는다.
- 스키마의 모든 top-level 필드를 누락하지 않는다.
- 모든 metric_snapshots 항목은 name, value, unit, period, formula, source_refs, missing, interpretation을 포함한다.
- 수치가 입력 데이터에 없으면 value=null, missing=true로 둔다.
"""


FINANCE_REPORT_FEW_SHOTS = """

[출력 스타일 예시 - 형식과 밀도만 참고, 회사명/수치/문장은 현재 입력 데이터로 새로 작성]
예시 1:
{
  "agent": "finance",
  "company": {
    "name": "예시반도체A",
    "ticker": "000000",
    "field": "반도체"
  },
  "as_of": "2025-06-30",
  "summary": "예시반도체A는 2024년 부채비율이 82.4%로 과도한 레버리지 부담은 제한적이나, FCF가 -120억원으로 현금흐름 버퍼는 약하다. 2024년 영업이익률은 -3.1%로 본업 수익성이 아직 상환능력을 충분히 뒷받침한다고 보기 어렵다. 차입 만기와 이자비용 데이터가 없어 여신 조건 검토에는 추가 확인이 필요하다.",
  "domain_label": "caution",
  "domain_signal": 0.38,
  "metric_snapshots": [
    {
      "name": "financial_stability",
      "value": 82.4,
      "unit": "%",
      "period": "2024",
      "formula": "debt_ratio",
      "source_refs": ["financial_csv"],
      "missing": false,
      "interpretation": "부채비율 기준 재무 레버리지는 과도하다고 단정하기 어렵다."
    },
    {
      "name": "cashflow_buffer",
      "value": -12000000000,
      "unit": "원",
      "period": "2024",
      "formula": "fcf",
      "source_refs": ["financial_csv"],
      "missing": false,
      "interpretation": "FCF가 음수여서 내부 현금으로 투자와 상환을 동시에 감당하는 능력은 제한적이다."
    },
    {
      "name": "interest_coverage",
      "value": null,
      "unit": "",
      "period": "",
      "formula": "영업이익/이자비용",
      "source_refs": [],
      "missing": true,
      "interpretation": "이자비용 데이터가 없어 이자보상능력은 확인이 필요하다."
    }
  ],
  "key_findings": [
    "2024년 부채비율은 82.4%로 재무 안정성 측면의 즉각적인 과다 레버리지 신호는 제한적이다.",
    "2024년 FCF는 -120억원으로 상환재원 관점의 현금흐름 버퍼는 약하다.",
    "2024년 영업이익률은 -3.1%로 본업 수익성이 아직 충분히 회복됐다고 보기 어렵다."
  ],
  "key_risks": [
    "FCF가 음수인 상태에서는 운전자금과 투자 집행이 차입 의존도를 높일 수 있다.",
    "이자비용과 차입금 만기 구조가 없어 여신 조건 산정에 필요한 핵심 정보가 부족하다."
  ],
  "condition_candidates": [
    "차입금 만기별 잔액 및 이자비용 확인",
    "최근 분기 FCF 개선 여부 확인"
  ],
  "required_followups": [
    "이자비용, 단기차입금, 장기차입금, 만기별 상환 스케줄 확보"
  ],
  "data_gaps": [
    "interest_coverage 산출을 위한 이자비용 데이터 없음",
    "debt_maturity_structure 산출을 위한 만기 구조 데이터 없음"
  ],
  "dma_inputs": {
    "data_coverage": 0.6,
    "source_authority_score": 0.85,
    "recency_score": 0.75,
    "conflict_count": 0,
    "missing_critical_count": 2
  }
}
"""


def _json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2)


def build_prompt(
    company_name: str,
    finance_result: Any,
    stock_result: dict[str, Any],
    warning_info: dict[str, Any],
    field: str = "반도체",
) -> str:
    input_bundle = {
        "finance_data": finance_result,
        "stock_data": {
            "meta": stock_result.get("meta", {}),
            "recent_1m": stock_result.get("recent_1m", []),
            "yearly_summary": stock_result.get("yearly_summary", []),
            "annual_metrics": stock_result.get("annual_metrics", []),
        },
        "warning_info": warning_info,
    }
    return FINANCE_USER_PROMPT_TEMPLATE_KO.format(
        system_prompt=FINANCE_SYSTEM_PROMPT_KO.strip(),
        company_name=company_name,
        field=field,
        input_bundle=_json_dumps(input_bundle),
        schema_json=_json_dumps(FINANCE_SUMMARY_JSON_SCHEMA),
    )


def build_extended_prompt(original_prompt: str, extended_data: list, start_date: str, end_date: str) -> str:
    """에이전트가 요청한 추가 원 데이터를 포함하여 2차 프롬프트를 생성합니다."""
    return f"""{original_prompt}

[추가 제공된 일별 원 데이터: {start_date} ~ {end_date}]
{json.dumps(extended_data, ensure_ascii=False, indent=2)}

위 추가 데이터를 포함하여 최종 Finance Agent summary JSON을 출력하라.
더 이상 추가 데이터를 요청하지 말고, 반드시 최종 JSON을 출력하라.
"""


def build_llm_prompt(prompt: str) -> str:
    """Finance LLM에 JSON 가드, 스키마, few-shot 스타일 가이드를 함께 전달한다."""
    return f"{prompt}{FINANCE_JSON_OUTPUT_GUARD}{REPORT_SCHEMA_GUIDE}{FINANCE_REPORT_FEW_SHOTS}"
