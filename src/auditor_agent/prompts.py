from __future__ import annotations

import json
from typing import Any


FIRST_AUDITOR_SYSTEM_PROMPT = """
당신은 한국어 멀티 에이전트 투자분석 파이프라인의 독립적인 1차 Auditor Agent입니다.
당신의 역할은 투자 추천이 아니라 사실 검증입니다.
각 에이전트 JSON의 claims[]가 evidences[]의 evidence_id와 실제 원천 문맥/source_context/공개 검색 스니펫으로 뒷받침되는지 보수적으로 평가하세요.
근거 없는 정확한 숫자, 발명된 고객사·계약·수주, 출처 없는 단정, 예시·템플릿 문장은 반드시 감점하세요.
agent_output_unverified evidence는 실제 근거가 아니라 재검증 대상입니다.
반드시 JSON만 반환하세요.
""".strip()


FIRST_AUDITOR_USER_TEMPLATE = """
[기업]
{company}

[에이전트 JSON]
{agent_json}

[검증용 원천 문맥]
{source_context}

[작업]
사실 일치도를 0.0~1.0으로 평가하세요.
- 1.00: 모든 핵심 claim이 evidence_id 및 원천 문맥으로 직접 확인됨.
- 0.80: 핵심 claim 대부분이 확인되며, 사소한 표현 일반화만 있음.
- 0.60: 일부 근거는 있으나 중요한 사실·숫자·기간·단위가 원천에서 부족함.
- 0.30: 대부분 일반론이거나 검증 불가능하거나 source_context와 연결이 약함.
- 0.00: 사용자 입력을 요구하거나, 문맥 부재를 인정하거나, 구체 사실을 조작함.

특히 아래를 확인하세요.
1. claims[]의 모든 claim에 evidence_ids가 있는가?
2. evidence_ids가 evidences[] 안의 evidence_id와 실제로 연결되는가?
3. evidence snippet이 claim을 뒷받침하는가?
4. source_context/검색 스니펫과 숫자·기간·고객사·제품명·계약 내용이 맞는가?

반환 형식은 정확히 아래 JSON만 사용하세요.
{{
  "score": 0.0,
  "pass": false,
  "unsupported_claims": ["..."],
  "supported_claims": ["..."],
  "reason": "..."
}}
""".strip()


FIRST_AUDITOR_REPAIR_REQUEST_TEMPLATE = """
[First Auditor Repair Request]
이전 출력은 factual alignment 검증을 통과하지 못했습니다.
아래 repair_request를 반영하여 JSON을 다시 작성하세요.

규칙:
1. claims 배열의 모든 claim에는 evidence_ids를 붙이세요.
2. evidence_ids는 evidences 배열에 실제 존재해야 합니다.
3. source_type이 agent_output_unverified, llm_only, self_generated인 근거는 사용하지 마세요.
4. 확인 불가능한 수치, 고객사, 계약, 수주, 전망은 삭제하세요.
5. 원천 데이터에서 확인 가능한 주장만 남기세요.
6. 수치에는 value, unit, period, source, snippet을 넣으세요.
7. 최종 답변은 JSON만 출력하세요.

[Repair Request JSON]
{repair_request_json}
""".strip()


AGENT_FACT_GROUNDED_JSON_RULES = """
[Fact-Grounded JSON Output Rules]
최종 출력 JSON은 반드시 검증 가능한 claims/evidences 구조를 포함해야 합니다.

필수 규칙:
1. 모든 핵심 주장은 claims[]에 넣으세요.
2. 모든 claim에는 evidence_ids를 반드시 붙이세요.
3. evidence_ids는 evidences[] 안의 evidence_id와 정확히 일치해야 합니다.
4. evidences[]에는 실제 원천 데이터, CSV, 공시, 뉴스/RSS, 공식 문서, 시장 데이터 등 확인 가능한 근거만 넣으세요.
5. agent_output_unverified, llm_only, self_generated, model_output은 실제 근거로 사용하지 마세요.
6. 수치 주장은 반드시 value, unit, period, source, snippet을 포함하세요.
7. 원천에서 확인되지 않는 고객사, 계약, 수주, 매출 전망, 기술 성과는 삭제하거나 "확인 필요"로 낮추세요.
8. 사용자에게 입력을 요청하는 문장, 예시 문장, 템플릿 문장, 분석 불가 안내문은 최종 JSON에 넣지 마세요.
9. 최종 답변은 JSON만 반환하세요.

권장 JSON 구조:
{
  "agent": "agent_name",
  "company_name": "기업명",
  "opinion": "매수|보유|매도|보류|해당없음",
  "confidence": 0.0,
  "summary": "원천 근거로 확인 가능한 요약",
  "claims": [
    {
      "claim_id": "agent.cl.001",
      "text": "검증 가능한 핵심 주장",
      "evidence_ids": ["agent.ev.001"]
    }
  ],
  "evidences": [
    {
      "evidence_id": "agent.ev.001",
      "source_type": "financial | price | rss | news | filing | official | macro | market | technology",
      "source": "원천 파일명 또는 URL 또는 데이터셋명",
      "metric": "지표명 또는 근거명",
      "value": null,
      "unit": null,
      "period": null,
      "snippet": "claim을 직접 뒷받침하는 원천값 또는 원문 요약"
    }
  ],
  "risks": [],
  "raw_payload": {}
}
""".strip()


def _to_pretty_json(value: Any) -> str:
    """
    repair_request가 dict/list이면 사람이 읽기 쉬운 JSON 문자열로 변환합니다.
    이미 문자열이면 그대로 사용합니다.
    """
    if value is None:
        return "{}"

    if isinstance(value, str):
        return value.strip() or "{}"

    try:
        return json.dumps(value, ensure_ascii=False, indent=2)
    except Exception:
        return str(value)


def build_first_auditor_repair_prompt_block(repair_request_json: Any) -> str:
    """
    각 에이전트가 Auditor 실패 후 재실행될 때 prompt 뒤에 붙일 repair block을 생성합니다.

    사용 예:
        repair_block = build_first_auditor_repair_prompt_block(repair_request)
        prompt = base_prompt + "\\n\\n" + repair_block
    """
    return FIRST_AUDITOR_REPAIR_REQUEST_TEMPLATE.format(
        repair_request_json=_to_pretty_json(repair_request_json)
    )


def build_fact_grounded_agent_prompt_block(
    repair_request_json: Any | None = None,
) -> str:
    """
    각 에이전트 prompts.py 또는 runner.py에서 공통으로 붙일 수 있는 근거기반 JSON 규칙 블록입니다.

    repair_request_json이 있으면:
        기본 JSON 규칙 + First Auditor Repair Request

    repair_request_json이 없으면:
        기본 JSON 규칙만 반환
    """
    blocks = [AGENT_FACT_GROUNDED_JSON_RULES]

    if repair_request_json:
        blocks.append(build_first_auditor_repair_prompt_block(repair_request_json))

    return "\n\n".join(blocks).strip()