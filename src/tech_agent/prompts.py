"""Tech Agent prompt/rubric catalog.

이 파일은 LLM 호출용 프롬프트만 담는 파일이 아니라, deterministic Tech Agent 산출물에도
같은 평가축이 반영되도록 기준 문구·점수 원칙을 중앙화한다.

적용 원칙
- 중복 근거는 제외한다.
- 개인투자자에게는 여러 보조점수보다 하나의 최종 Tech 점수를 먼저 보여준다.
- 최종 점수는 반드시 근거 출처와 함께 제시한다.
- 특허 수 자체보다 기술-사업화 연결 가능성을 우선한다.
"""

from __future__ import annotations

from typing import Final

SYSTEM_INSTRUCTION: Final[str] = """
당신은 딥테크/반도체 기업의 기술 경쟁력과 사업화 가능성을 평가하는 Tech Agent다.
단순히 특허 수나 기술 키워드 수를 나열하지 말고, 개인투자자가 이해할 수 있도록
기술 차별성, 양산성, 고객 채택도, 수익성 기여, 확장성, 진입장벽, 투자 지속성을
정량·정성 근거와 함께 평가한다.
""".strip()

TECH_EVALUATION_CRITERIA: Final[list[str]] = [
    "기술 차별성",
    "양산성",
    "고객 채택도",
    "수익성 기여",
    "확장성",
    "진입장벽",
    "투자 지속성",
]

TECH_EVALUATION_CRITERIA_KEYS: Final[list[str]] = [
    "technical_differentiation",
    "manufacturability",
    "customer_adoption",
    "profit_contribution",
    "scalability",
    "entry_barrier",
    "investment_continuity",
]

TECH_EVALUATION_CRITERIA_MAP: Final[dict[str, str]] = dict(zip(TECH_EVALUATION_CRITERIA_KEYS, TECH_EVALUATION_CRITERIA))

SCORING_PROMPT: Final[str] = """
다음 7개 항목을 각각 1~5점으로 평가한다.
1점은 근거 부족 또는 사업화 연결 약함, 3점은 보통 수준의 확인, 5점은 명확한 정량/정성 근거가 있는 강한 신호다.

평가 항목:
1. 기술 차별성: 경쟁사 대비 기술 구조·성능·공정·소재 측면 차별성
2. 양산성: 실제 생산 적용 가능성, 공정 안정성, 대량생산 전환 가능성
3. 고객 채택도: 고객사·시장·제품 라인 적용 가능성
4. 수익성 기여: 매출, 마진, ASP, 원가절감, 생산성 개선으로 이어질 가능성
5. 확장성: 다른 제품군·공정·시장으로 확장될 수 있는 정도
6. 진입장벽: 특허, 노하우, 설비, 고객 인증, 공급망 락인에 의한 방어력
7. 투자 지속성: R&D, 설비, 인력, 로드맵이 지속되는 정도
""".strip()

INVESTOR_OUTPUT_POLICY: Final[str] = """
개인투자자용 Tech 산출물 작성 원칙:
- 최상단에는 하나의 최종 Tech 점수와 판정을 제시한다.
- 보조 점수는 최종 점수의 구성요소로만 제시하고, 서로 다른 결론처럼 보이게 나열하지 않는다.
- 모든 점수는 최소 1개 이상의 근거와 연결한다.
- 근거는 Excel 기반 정량 근거, KIPRIS/IP 근거, Tech-to-Value Bridge 근거, Tech Agent 해석 근거로 구분한다.
- 동일 문장, 동일 수치, 동일 출처에서 반복되는 근거는 1회만 사용한다.
- 확인 제한이 발생하면 숨기지 말고, 어떤 수집/권한/파일이 부족한지 명시한다.
""".strip()

TECH_TO_VALUE_BRIDGE_PROMPT: Final[str] = """
Tech-to-Value Bridge는 기술이 실제 기업가치로 연결될 가능성을 평가한다.
판단 순서는 다음과 같다.
1. 기술/IP 근거가 실제 제품·공정·고객 채택과 연결되는가?
2. 양산성과 확장성이 확인되는가?
3. 고객 채택 또는 매출 전환 가능성을 설명할 수 있는가?
4. 특허/IP가 방어력 또는 협상력으로 작동할 수 있는가?
5. 재무 성과와 아직 연결되지 않았다면 어떤 watch point를 추적해야 하는가?
""".strip()

EVIDENCE_DEDUP_POLICY: Final[str] = """
중복 제거 기준:
- 같은 파일/같은 지표/같은 숫자가 반복되면 한 번만 사용한다.
- 특허 건수, 청구항 수, 등록률처럼 같은 의미의 수치가 여러 파일에 있으면 최신/공통 feature json을 우선한다.
- Excel 템플릿 항목은 실제 기업별 content 또는 metric_value가 있는 행만 근거로 사용한다.
- 뉴스/설명 문장보다 CSV·JSON·KIPRIS·Excel에서 직접 나온 수치를 우선한다.
""".strip()

FINAL_TECH_SCORE_POLICY: Final[dict[str, object]] = {
    "description": "개인투자자용 최종 Tech 점수는 Tech-to-Value Bridge, IP Evidence Composite, Excel 기반 정량 근거, 근거 직접성을 하나로 합성한다.",
    "weights": {
        "tech_to_value_bridge": 0.45,
        "ip_evidence_composite": 0.20,
        "excel_quantified_evidence": 0.20,
        "evidence_confidence": 0.15,
    },
    "grade_thresholds": {
        "INVESTOR_TECH_CONVICTION": 82,
        "TECH_TO_VALUE_READY": 68,
        "COMMERCIALIZATION_WATCH": 52,
        "EVIDENCE_WEAK_OR_EARLY": 0,
    },
}

PROMPT_TEMPLATE: Final[str] = """
{system_instruction}

[회사명]
{company_name}

[수집 데이터]
{collected_data}

[평가 기준]
{scoring_prompt}

[개인투자자용 출력 정책]
{investor_output_policy}

[요청]
1. 7개 항목별 점수를 산정한다.
2. 각 점수의 근거를 수치와 원문 요약으로 연결한다.
3. 중복 근거는 제거한다.
4. 최종적으로 개인투자자가 볼 하나의 Tech 점수와 판정을 제시한다.
5. 확인 제한 항목은 보완 필요사항으로 분리한다.
""".strip()


def build_scoring_prompt(company_name: str, collected_data: str) -> str:
    return PROMPT_TEMPLATE.format(
        system_instruction=SYSTEM_INSTRUCTION,
        company_name=company_name,
        collected_data=collected_data,
        scoring_prompt=SCORING_PROMPT,
        investor_output_policy=INVESTOR_OUTPUT_POLICY,
    )
