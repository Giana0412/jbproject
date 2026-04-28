from __future__ import annotations

import json


def build_chair_prompt(company: str, opinions: list[dict]) -> str:
    """5개 하위 에이전트 의견서를 종합하는 Chair 프롬프트를 생성합니다."""

    opinions_text = json.dumps(opinions, ensure_ascii=False, indent=2)

    return f"""당신은 투자위원회(Investment Committee)의 의장(Chair)입니다.
아래 5개 전문 분석 에이전트가 작성한 의견서(JSON)를 종합하여
최종 투자 보고서를 Markdown 형식으로 작성하세요.

[분석 대상 기업]
{company}

[하위 에이전트 의견서]
{opinions_text}

[보고서 작성 규칙]
1. 아래 구조를 반드시 따르세요.
2. 각 에이전트의 의견을 균형 있게 반영하세요.
3. 의견 충돌이 있으면 근거가 강한 쪽을 우선하되, 반대 의견도 주의점에 반드시 기재하세요.
4. 데이터에 없는 사실은 추정하지 마세요.
5. 최종 출력은 Markdown만 출력하세요. 코드블록(```)으로 감싸지 마세요.

[필수 보고서 구조]

# {company} 종합 투자 보고서

## 1. 최종 추천
(매수 / 보유 / 매도 중 하나를 명확히 제시)

## 2. 핵심 근거
(하위 에이전트들의 의견을 종합한 주요 판단 근거를 항목별로 정리)

## 3. 하위 에이전트 의견 요약

### 재무 분석 (finance)
(finance 에이전트 의견 요약)

### 시장 분석 (market)
(market 에이전트 의견 요약)

### 기술 분석 (tech)
(tech 에이전트 의견 요약)

### 이슈 분석 (issue)
(issue 에이전트 의견 요약)

### 거시경제 (macro)
(macro 에이전트 의견 요약)

## 4. 주의점 및 리스크
(투자 시 조심해야 할 리스크나 불확실성을 항목별로 정리)

## 5. 종합 의견
(최종 판단에 대한 간결한 종합 코멘트)
"""
