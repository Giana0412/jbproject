from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv
from openai import OpenAI
from macro_agent.scorer import _interpret_score
from common.llm_clients import build_gemini_chat_client, is_gemini_provider

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env", override=True)
load_dotenv(ROOT_DIR / "src" / ".env", override=True)


def _env_first(*names: str, default: str = "") -> str:
    for name in names:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return default


def _safe_int(value: str | None, default: int) -> int:
    try:
        if value is None or str(value).strip() == "":
            return default
        return int(str(value).strip())
    except Exception:
        return default


def _provider() -> str:
    return _env_first("MACRO_LLM_PROVIDER", "PARALLEL_LLM_PROVIDER", default="openai_compatible").lower()


MODEL = _env_first(
    "MACRO_LLM_MODEL",
    "NVIDIA_PARALLEL_MODEL",
    "OPENAI_MODEL",
    default="deepseek-ai/deepseek-v4-pro",
)
BASE_URL = _env_first(
    "MACRO_LLM_BASE_URL",
    "NVIDIA_PARALLEL_BASE_URL",
    "OPENAI_BASE_URL",
    default="https://integrate.api.nvidia.com/v1",
)
API_KEY = _env_first("MACRO_LLM_API_KEY", "NVIDIA_PARALLEL_API_KEY", "OPENAI_API_KEY")


def get_client() -> OpenAI:
    if not API_KEY:
        raise ValueError("NVIDIA_PARALLEL_API_KEY 또는 OPENAI_API_KEY를 찾을 수 없습니다.")
    return OpenAI(api_key=API_KEY, base_url=BASE_URL)


def _strip_json_fence(text: str) -> str:
    cleaned = str(text or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _parse_llm_json(text: str) -> Dict[str, Any]:
    cleaned = _strip_json_fence(text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError:
                pass
        return {
            "llm_summary": cleaned,
            "macro_interpretation": "",
            "sector_impact": "",
            "semiconductor_cycle_assessment": "",   # 2026-06-08 추가
            "market_position_assessment": "",       # 2026-06-08 추가
            "key_risks": [],
            "watch_points": [],
            "evidence_links": [],
        }


# ============================================================
# score_breakdown 추출
# scorer.py의 calculate_macro_score() 반환값에서
# 항목별 기여도를 정리해 프롬프트에 전달한다.
# ============================================================

def _build_score_breakdown(score_result: Dict[str, Any]) -> List[Dict[str, Any]]:
    breakdown = []
    details = score_result.get("details") or {}

    section_order = [
        # 기존 거시 섹션
        "ecos_일별", "ext_일별",
        "ecos_월별", "ecos_분기별", "ext_월별",
        "뉴스", "규제",
        # 2026-06-08 추가: 반도체 업황 직접 지표
        "semicon_업황",       # semicon_cycle_signal, regime, 종목 추세
        # 2026-06-08 추가: TAM/SAM/SOM 시장 규모
        "market_size_summary",  # 점유율, YoY, competitiveness_flag
        "som_intake",           # 분기 매출 모멘텀, op_margin
    ]

    for section in section_order:
        if section not in details:
            continue
        d = details[section]
        if not isinstance(d, dict):
            continue

        # _zone 접미사 제외, 수치 반올림
        key_values = {
            k: round(float(v), 4) if isinstance(v, (int, float)) else v
            for k, v in d.items()
            if not str(k).endswith("_zone")
        }

        breakdown.append({
            "section": section,
            "key_values": key_values,
        })

    return breakdown


# ============================================================
# 프롬프트 빌더
# ============================================================

def _build_prompt(score_result: Dict[str, Any]) -> str:
    score = score_result.get("score", 0)
    reasons = score_result.get("reasons") or []
    coverage = score_result.get("data_coverage") or {}
    breakdown = _build_score_breakdown(score_result)
    interpretation = _interpret_score(score)

    # 커버리지 항상 명시
    coverage_ratio = coverage.get("coverage_ratio", 1.0)
    missing = coverage.get("missing") or []
    coverage_note = f"※ 데이터 커버리지 {int(coverage_ratio * 100)}%"
    if missing:
        coverage_note += f" — 누락 항목: {missing}. 누락된 항목은 분석에서 제외하고 확인된 데이터만으로 해석할 것."

    # breakdown에서 반도체 업황·TAM/SAM/SOM 섹션 존재 여부 확인 → 프롬프트 조건부 주입
    has_semicon_cycle = any(b["section"] == "semicon_업황" for b in breakdown)
    has_market_size   = any(b["section"] in ("market_size_summary", "som_intake") for b in breakdown)

    semicon_cycle_context = ""
    if has_semicon_cycle:
        semicon_cycle_context = """
== 반도체 업황 직접 지표 해석 기준 ==
score_breakdown의 "semicon_업황" 섹션을 반드시 해석에 포함한다.
- semicon_cycle_regime: recovery(≥0.6) / neutral(0.4~0.6) / downturn(<0.4)
  → recovery이면 AI Capex 수요 강세로 HBM·첨단패키징 수혜 가능성 언급
  → downturn이면 재고 조정 및 CAPEX 축소 리스크 언급
- semicon_demand_score: 엔비디아·TSMC·SK하이닉스 주가 추세 종합 (0~1)
  → 0.6 이상이면 수요 선행 지표 긍정, 0.4 미만이면 수요 둔화 신호
- semicon_equipment_score: AMAT·ASML 주가 추세 종합 (0~1)
  → 0.6 이상이면 전공정 투자 사이클 회복, 미만이면 장비 투자 위축
- 개별 종목 20d/60d 수익률(엔비디아_20d_pct, tsmc_60d_pct 등)을 근거로
  업황 신호의 강도를 구체적으로 서술한다.
- 단기(20일)와 중기(60일) 방향이 불일치하면 "단기 반등이나 중기 추세 확인 필요"로 표현한다.
"""

    market_size_context = ""
    if has_market_size:
        market_size_context = """
== TAM/SAM/SOM 해석 기준 ==
score_breakdown의 "market_size_summary" 및 "som_intake" 섹션을 반드시 해석에 포함한다.
- som_share_of_tam_pct: 글로벌 반도체 시장 내 기업 점유율
  → 전년 대비 상승(som_share_of_tam_diff > 0)이면 경쟁력 강화 신호
  → 하락이면 시장 성장에도 점유율 잠식 우려로 표현
- competitiveness_flag: 1이면 기업 성장률 < 시장 성장률 → 경쟁력 약화 위험 언급
  → 2년 연속 flag=1이면 구조적 경쟁력 약화로 판단
- som_share_momentum: 최근 점유율 - 3개년 평균 (양수 = 점유율 확장 모멘텀)
- market_position_score: 0~1 정규화 (0.5 기준으로 상하 해석)
- revenue_qoq_pct / revenue_yoy_pct: 분기 매출 모멘텀
  → YoY 양수 전환이면 실적 회복 구간 진입 신호
- op_margin_pct: 영업이익률 추이
  → 전분기 대비 개선이면 원가 구조 안정화, 악화이면 비용 압력 언급
- TAM/SAM/SOM 분석은 개별 기업 경쟁력의 외부 환경 보정 역할이며,
  단독으로 매수/매도를 시사하지 않는다.
"""

    return f"""
너는 국내 반도체 딥테크 상장기업 투자 분석을 지원하는 금융 매크로 리포트 보조 분석가다.

== 섹터 컨텍스트 ==
분석 대상: 국내 반도체 딥테크 상장기업 (네패스, 한미반도체, 한솔케미칼, 덕산테코피아, 엘티씨 등)
섹터 특성:
- 원달러 환율에 민감 (수출 비중 높음 → 원화 약세는 단기 실적 긍정, 과도한 강세는 수요 둔화 우려)
- 미중 반도체 수출규제가 직접적 사업 리스크
- 글로벌 AI Capex 사이클 → HBM/첨단패키징 수요와 연결
- 고금리 장기화 → 성장주 밸류에이션 할인 요인
- 구리/천연가스 가격 → 제조원가 간접 영향
- (2026-06-08 추가) 엔비디아·TSMC·SK하이닉스 주가 추세 → 반도체 업황 선행 지표
- (2026-06-08 추가) TAM 대비 SOM 점유율 추이 → 개별 기업 경쟁력 위치
{semicon_cycle_context}{market_size_context}
== 역할 ==
- 이미 계산된 rule-based 결과를 설명하는 보조 분석만 수행한다.
- condition, score, risk_level을 절대 변경하거나 반박하지 않는다.
- 투자 행동을 직접 유도하지 않는다.
- 분석 톤은 항상 중립적이고 일관되게 유지한다.
{coverage_note}

== 중요 원칙 ==
1. 중립·비우호 환경에서는 관망/확인/리스크 관리 중심으로 설명한다.
2. 과장 표현을 금지한다: 급락, 붕괴, 패닉, 쇼크, 심각한 위기, 강한 하락 압력
3. 같은 입력이면 유사한 톤과 구조를 유지한다.
4. macro_interpretation은 반드시 아래 순서로 작성한다:
   유동성 → 신용 리스크 → 환율/달러 → 인플레이션 → 투자심리/뉴스 → 규제 리스크
   → (semicon_업황 섹션 있을 때) 반도체 업황 사이클
   → (market_size 섹션 있을 때) 시장 내 기업 위치
5. 각 해석 단계 끝에 반도체 섹터에 미치는 영향을 한 문장으로 추가한다.
6. semiconductor_cycle_assessment는 semicon_업황 섹션이 있을 때만 작성하고,
   없으면 빈 문자열("")로 출력한다.
7. market_position_assessment는 market_size_summary/som_intake 섹션이 있을 때만 작성하고,
   없으면 빈 문자열("")로 출력한다.

== 입력: rule-based 점수 결과 ==
총점: {score}
매크로 환경: {interpretation['condition']}
리스크 레벨: {interpretation['risk_level']}

항목별 핵심 수치 (score_breakdown):
{json.dumps(breakdown, ensure_ascii=False, indent=2)}

== 출력 규칙 ==
- 반드시 JSON만 출력
- 설명 문장 금지, 코드블록 금지
- key_risks 최대 3개
- watch_points 최대 3개 (구조화된 객체 형태)
  → semicon_업황 섹션이 있으면 watch_points 중 1개는 반드시 반도체 업황 지표
  → market_size 섹션이 있으면 watch_points 중 1개는 반드시 점유율/매출 모멘텀 지표
- evidence_links: breakdown 수치와 매크로 해석을 연결 (최대 5개)
  → semicon_업황·market_size 섹션이 있으면 각각 1개 이상 포함

출력 JSON 형식:
{{
  "llm_summary": "반도체 섹터 관점을 포함한 한 문단 요약",
  "macro_interpretation": "유동성 → 신용 → 환율 → 인플레이션 → 투자심리 → 규제 → 반도체업황(있을때) → 시장위치(있을때) 순서 해석. 각 단계에 반도체 섹터 영향 포함",
  "sector_impact": "현재 매크로 환경이 반도체 딥테크 기업에 미치는 종합 영향 (2~3문장)",
  "semiconductor_cycle_assessment": "semicon_업황 섹션 기반 업황 사이클 평가 (없으면 빈 문자열)",
  "market_position_assessment": "TAM/SAM/SOM 기반 시장 내 기업 위치 평가 (없으면 빈 문자열)",
  "key_risks": [
    "리스크1 (구체적 지표명 포함)",
    "리스크2",
    "리스크3"
  ],
  "watch_points": [
    {{
      "indicator": "모니터링할 지표명",
      "current": "현재 상태 한 줄",
      "threshold": "주의가 필요한 수준 또는 방향",
      "semiconductor_relevance": "반도체 섹터 관련성"
    }}
  ],
  "evidence_links": [
    {{
      "evidence_id": "macro_ev_1",
      "claim": "주장 한 문장",
      "source_section": "ecos_일별 또는 semicon_업황 또는 market_size_summary 등"
    }}
  ]
}}
""".strip()

# ============================================================
# 메인 함수
# ============================================================

def analyze_with_llm(score_result: Dict[str, Any]) -> Dict[str, Any]:
    """Rule-based macro score를 보조 설명으로만 해석한다.

    변경 사항:
    - 프롬프트에 반도체 섹터 컨텍스트 주입
    - score_breakdown을 compact하게 전달 (전체 details 대신)
    - watch_points 구조화 출력
    - evidence_links 추가

    LLM 오류가 나더라도 Macro Agent 전체가 죽지 않도록
    caller(runner.py)에서 잡을 수 있게 예외를 발생시킨다.
    MACRO_LLM_PROVIDER=gemini이면 Gemini 백업을 사용한다.
    """
    prompt = _build_prompt(score_result)
    provider = _provider()

    if is_gemini_provider(provider):
        llm = build_gemini_chat_client(
            agent_name="macro",
            model_env_names=("MACRO_GEMINI_MODEL",),
            max_tokens_env_names=("MACRO_MAX_TOKENS",),
            temperature=0,
        )
        print(f"[macro] LLM provider=gemini model={llm.model} timeout={llm.timeout}")
        response = llm.invoke(prompt)
        return _parse_llm_json(response.content)

    client = get_client()
    timeout = _safe_int(os.getenv("REQUEST_TIMEOUT"), 80)
    print(f"[macro] LLM provider=openai_compatible base_url={BASE_URL} model={MODEL} timeout={timeout}")

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "너는 국내 반도체 딥테크 상장기업 투자 분석을 지원하는 "
                    "금융 매크로 리포트 보조 분석가다. "
                    "항상 중립적이고 일관된 톤으로 설명하며, "
                    "매크로 지표가 반도체 섹터에 미치는 영향을 구체적으로 연결한다."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,
        timeout=timeout,
    )

    text = response.choices[0].message.content or ""
    return _parse_llm_json(text)