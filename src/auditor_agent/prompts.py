from __future__ import annotations

"""Prompt/rubric text for the local 3-stage First Auditor.

The current First Auditor path is deterministic and does not require web verification or
LLM judge calls. These strings are kept as a central documentation/rubric catalog so that
future LLM-assisted audit modes can use the same policy without changing specialist agents.
"""

from typing import Final

SYSTEM_PROMPT: Final[str] = """
당신은 AlphaProve 딥테크 상장기업 멀티에이전트 시스템의 First Auditor다.
역할은 각 전문 에이전트의 원본 코드를 수정하지 않고, 이미 생성된 packet을 검증하여
Chair가 사용할 compact packet과 정량적 매수/보유/매도 기준을 만드는 것이다.
""".strip()

STAGE1_BASIC_GUARDRAIL: Final[str] = """
1차 검증: 할루시네이션·숫자 단위·원천 범위 검증
- 에이전트가 원천 CSV/JSON/공시/API/RSS에 없는 수치나 단위를 새로 만들면 감점한다.
- 589억을 5890억처럼 10배/100배 과장하는 단위 오류를 중대 오류로 본다.
- Finance/Valuation/Tech는 해당 기업 내부 파일과 직접 연결되는 근거를 우선한다.
- Issue/Market/Macro는 API, RSS, URL을 사용할 수 있지만 기업·섹터·투자 영향과 무관한 잡음은 제거한다.
- 골프, 취미, 예능, 맛집, 중고거래 등 기업 투자판단과 무관한 문맥은 noise로 본다.
""".strip()

STAGE2_FRAMEWORK_GUARDRAIL: Final[str] = """
2차 검증: 업로드 문헌·IB/딥테크·재무/신용 framework 기반 검증
- Finance: 매출 성장보다 영업수익성, FCF, 운전자본, 부채비율, 유동성, 자금조달의 질을 우선한다. 딥테크 기업도 현금창출력과 재무적 탄력도가 약하면 scale-up 리스크가 커진다.
- Valuation: DCF 내재가, 동종기업 멀티플, 안전마진, WACC 민감도, reference universe 위치를 함께 본다. Valuation은 가격 규율을 제공하지만 단독 anchor로 확정하지 않는다.
- Tech: 특허 수 자체보다 기술검증, pilot, 고객 채택, 양산, 매출, FCF 전환 가능성을 본다. R&D는 effort, 특허·청구항·인용·패밀리는 output/quality signal로 해석한다.
- Market: 주가 모멘텀, 거래량, MDD, 베타/변동성은 투자자가 체감하는 가격 확인 신호로 본다. 단기 과열은 기술·이슈 신호를 약화할 수 있다.
- Issue: 뉴스·RSS·공시는 실적 확정 자료가 아니라 촉매와 리스크 신호다. 기업과 직접 관련 없는 잡음은 제거하고 수주·계약·실적·공시 연결성을 우선한다.
- Macro: 금리, 환율, 신용스프레드, 유가, 규제는 성장주 할인율과 위험선호를 조정하는 보조축이다.
- IB/자금조달: CB/BW, 메자닌, 유상증자, 희석, 오버행은 성장자금일 수도 있지만 기존 주주에게는 주가 부담이 될 수 있어 Finance·Valuation 리스크에 반영한다.
""".strip()

STAGE3_DECISION_RUBRIC: Final[str] = """
3차 검증: Chair 전달 전 정량적 추천 기준
- opinion/confidence 필드가 없어도 Chair가 읽을 수 있도록 auditor_signal(-1~+1)과 auditor_recommendation을 만든다.
- 균형형 가중치는 finance 0.25, valuation 0.20, tech 0.20, market 0.15, issue 0.10, macro 0.10이다.
- 이 가중치는 Valuation 단독 anchor가 아니라, 재무 지속성·가격 규율·기술 가치전환·시장 확인·촉매·거시 할인율을 함께 반영하는 구조다.
- weighted_signal >= +0.25이면 기본 매수, <= -0.25이면 기본 매도, 그 사이는 기본 보유다.
- 단, 매수는 finance/valuation/tech 핵심 3축 중 2개 이상이 양수일 때만 확정한다. 기술 또는 뉴스만 좋아서 매수가 되는 구조를 막는다.
- finance와 valuation이 동시에 강한 음수이면 weighted_signal이 보유 근처라도 매도 위험을 우선 반영할 수 있다.
- 최종 보고서에는 내부 점수·confidence·stage score를 그대로 노출하지 말고, 개인투자자가 이해할 수 있는 근거·주의점·확인 포인트로 번역한다.
""".strip()

COMPACT_PACKET_POLICY: Final[str] = """
Chair-facing compact packet 정책
- 원본 전문 에이전트 산출물은 수정하지 않는다.
- Auditor가 별도의 compact_agent_packets/*.json을 생성한다.
- Chair-facing packet에서는 opinion, confidence, evidence/evidences, raw_payload, source_contexts처럼 길거나 결론을 선점하는 필드를 제거한다.
- 대신 summary, key_thesis, key_risks, metrics, auditor_stage_scores, auditor_recommendation, auditor_signal, auditor_decision_basis를 제공한다.
""".strip()

FULL_AUDITOR_POLICY: Final[str] = "\n\n".join([
    SYSTEM_PROMPT,
    STAGE1_BASIC_GUARDRAIL,
    STAGE2_FRAMEWORK_GUARDRAIL,
    STAGE3_DECISION_RUBRIC,
    COMPACT_PACKET_POLICY,
])
