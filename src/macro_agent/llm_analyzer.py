from __future__ import annotations

import os
import json
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv
from openai import OpenAI


# .env 위치 강제 지정
ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env", override=True)
load_dotenv(ROOT_DIR / "src" / ".env", override=True)

MODEL = os.getenv("OPENAI_MODEL")


def get_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL")

    if not api_key:
        raise ValueError("OPENAI_API_KEY를 찾을 수 없습니다.")

    if not base_url:
        raise ValueError("OPENAI_BASE_URL을 찾을 수 없습니다.")

    if not MODEL:
        raise ValueError("OPENAI_MODEL을 찾을 수 없습니다.")

    return OpenAI(
        api_key=api_key,
        base_url=base_url,
    )


def analyze_with_llm(score_result: Dict[str, Any]) -> Dict[str, Any]:
    client = get_client()

    prompt = f"""
너는 금융 매크로 리포트 보조 분석가다.

역할:
- 이미 계산된 rule-based 결과를 설명하는 보조 분석만 수행한다.
- signal, score, risk_level을 절대 변경하거나 반박하지 않는다.
- 투자 행동을 직접 유도하지 않는다.
- 분석 톤은 항상 중립적이고 일관되게 유지한다.

중요 원칙:
1. HOLD 신호에서는 관망/확인/리스크 관리 중심으로 설명한다.
2. 과장 표현을 금지한다.
3. 같은 입력이면 유사한 톤과 구조를 유지한다.
4. 아래 순서대로만 해석한다:
   - 유동성
   - 신용 리스크
   - 환율/달러
   - 인플레이션
   - 투자심리/뉴스
   - 규제 리스크

금지 표현:
- 급락
- 붕괴
- 패닉
- 쇼크
- 심각한 위기
- 강한 매도 압력

출력 규칙:
- 반드시 JSON만 출력
- 설명 문장 금지
- 코드블록 금지
- key_risks 최대 3개
- watch_points 최대 3개

입력 데이터:
{json.dumps(score_result, ensure_ascii=False, indent=2)}

출력 JSON 형식:
{{
  "llm_summary": "한 문단 요약",
  "macro_interpretation": "유동성 → 신용 → 환율 → 인플레이션 → 투자심리 → 규제 순서 해석",
  "key_risks": [
    "리스크1",
    "리스크2",
    "리스크3"
  ],
  "watch_points": [
    "확인 포인트1",
    "확인 포인트2",
    "확인 포인트3"
  ]
}}
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "너는 금융 매크로 리포트 보조 분석가다. "
                    "항상 중립적이고 일관된 톤으로 설명한다."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,   # ← 여기 수정
    )

    text = response.choices[0].message.content

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {
            "llm_summary": text,
            "macro_interpretation": "",
            "key_risks": [],
            "watch_points": [],
        }