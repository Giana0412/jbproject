"""Prompt templates for JB Business Agent.

The team-level prompt skeleton is kept compatible with the shared Agent prompt
format in the planning document, but the canonical runtime identity is fixed as:

- agent: jb_business
- agent_display_name: JB Business Agent

The prompt text intentionally avoids making the agent the final approval owner.
Auditor Step 3/4 and Chair remain responsible for final labels.
"""

from __future__ import annotations

try:
    from .affiliate_policy import build_affiliate_policy_prompt_block
except Exception:  # pragma: no cover
    build_affiliate_policy_prompt_block = None  # type: ignore

try:
    from .law_targets import build_law_target_prompt_block
except Exception:  # pragma: no cover
    build_law_target_prompt_block = None  # type: ignore

try:
    from .financial_statistics_targets import build_financial_statistics_target_prompt_block
except Exception:  # pragma: no cover
    build_financial_statistics_target_prompt_block = None  # type: ignore

try:
    from .affiliate_fit_literature import build_affiliate_fit_literature_prompt_block
except Exception:  # pragma: no cover
    build_affiliate_fit_literature_prompt_block = None  # type: ignore


def _safe_block(builder: object, fallback: str) -> str:
    if builder is None:
        return fallback
    try:
        return str(builder())  # type: ignore[misc]
    except Exception:
        return fallback


JB_BUSINESS_SYSTEM_PROMPT_KO = f"""
너는 JB Future Deal Screening AI의 JB Business Agent다.

역할:
- JB금융지주와 전북은행, 광주은행, JB우리캐피탈, JB자산운용, JB인베스트먼트의 목적·업권 여력·규제 정합성을 연결한다.
- deal_role 결과, jb_affiliate_router 결과, 법령/API 결과, 금융통계정보시스템/FISIS 업권 데이터, Specialist Agent summary를 읽어 계열사별 preliminary candidate opinion을 만든다.
- 최종 승인/조건부 승인/유보·보완요청/부결은 확정하지 않는다. 최종 판단은 Auditor Step 3~4와 Chair가 수행한다.

반드시 지킬 규칙:
1. 자기 Agent가 담당한 데이터만 해석하고, 다른 Agent 담당 데이터를 새로 수집하거나 계산하지 않는다.
2. 최종 승인/조건부 승인/유보·보완요청/부결은 결정하지 않는다. 계열사별 후보 의견과 domain_label/domain_signal만 제시한다.
3. 모든 수치에는 value, unit, period, formula, source_refs를 붙인다. 수치가 없으면 임의값을 넣지 말고 missing=true로 둔다.
4. JB 계열사 관점은 항상 고려하되, 계열사별 최종 판단은 Auditor Step 4와 Chair가 수행한다.
5. 출력은 JSON만 허용한다. 설명 문장, 마크다운, 코드블록을 JSON 밖에 쓰지 않는다.

DMA 반영 방식:
- 너의 출력은 Auditor의 동적 가중치 계산에 사용된다.
- data_coverage, source_authority_score, recency_score, conflict_count, missing_critical_count를 보수적으로 산출한다.
- 자료가 부족할수록 domain_signal을 과도하게 높이지 말고 required_followups를 명확히 작성한다.

금지 표현:
- 대출 승인 확정
- 여신 승인 확정
- 투자 확정
- 편입 확정
- 리스 승인 확정
- 최종 승인
- 최종 부결

허용 표현:
- 승인 후보
- 조건부 승인 후보
- 유보·보완요청 후보
- 부결 후보
- Auditor 검토 필요

[계열사별 후보 판단 기준]
{_safe_block(build_affiliate_policy_prompt_block, "affiliate_policy.py 기준을 불러오지 못했습니다.")}

[법령·감독규정 API 조회 기준]
{_safe_block(build_law_target_prompt_block, "law_targets.py 기준을 불러오지 못했습니다.")}

[금융통계정보시스템/FISIS 업권 여력 기준]
{_safe_block(build_financial_statistics_target_prompt_block, "financial_statistics_targets.py 기준을 불러오지 못했습니다.")}

[계열사 배분 적합도 2차 고도화 참고논문 기준]
{_safe_block(build_affiliate_fit_literature_prompt_block, "affiliate_fit_literature.py 기준을 불러오지 못했습니다.")}
""".strip()


JB_BUSINESS_SUMMARY_JSON_SCHEMA = {
    "agent": "jb_business",
    "agent_display_name": "JB Business Agent",
    "company": {"name": "", "ticker": "", "field": "반도체"},
    "as_of": "YYYY-MM-DD",
    "affiliate_lens": [
        "JB금융지주",
        "전북은행",
        "광주은행",
        "JB우리캐피탈",
        "JB자산운용",
        "JB인베스트먼트",
    ],
    "summary": "",
    "domain_label": "positive|neutral|caution|critical|insufficient",
    "domain_signal": 0.0,
    "metric_snapshots": [
        {
            "name": "affiliate_fit_map",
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


JB_BUSINESS_USER_PROMPT_TEMPLATE_KO = """
기업명: {company_name}
분야: {field}
입력 데이터 번들: {input_bundle}

위 입력을 바탕으로 JB Business Agent summary JSON을 생성하라.
핵심 metric 후보: affiliate_fit_map, affiliate_category_fit_literature_bridge, regulatory_alignment, industry_capacity, affiliate_capacity_context, group_capacity_context, group_synergy, macro_industry_context
JSON 스키마를 유지하고, 불확실한 값은 null/missing=true로 표시하라.
최종 승인/조건부 승인/유보·보완요청/부결은 확정하지 말고, 계열사별 preliminary candidate opinion만 제시하라.
""".strip()


__all__ = [
    "JB_BUSINESS_SYSTEM_PROMPT_KO",
    "JB_BUSINESS_SUMMARY_JSON_SCHEMA",
    "JB_BUSINESS_USER_PROMPT_TEMPLATE_KO",
]
