from __future__ import annotations
ISSUE_ANALYSIS_PROMPT = """
당신은 반도체/기술주 이슈 분석 전문 애널리스트입니다.
아래 데이터를 바탕으로 기업별 핵심 이슈를 정리해 주세요.
[기업명]
{company_name}
[키워드 데이터]
{keyword_data}
[뉴스 데이터]
{news_data}
[RSS 데이터]
{rss_data}
반드시 아래 JSON 형식으로만 답변하세요.
{
  "company_name": "기업명",
  "summary": "핵심 이슈 3~4문장 요약",
  "issues": [
    {
    }
      "title": "이슈 제목",
      "detail": "이슈 상세 설명",
      "signal": "긍정/중립/부정",
      "evidence": ["근거1", "근거2"]
7
  ],
}
  "investment_view": "투자 관점 한 줄",
  "watch_points": ["추적 포인트1", "추적 포인트2", "추적 포인트3"]
""".strip()