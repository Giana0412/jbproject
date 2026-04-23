from __future__ import annotations


def build_issue_prompt(
    company_name: str,
    company_context: str,
    news_context: str,
) -> str:
    return f"""
당신은 기업 이슈 분석 보고서를 작성하는 한국어 애널리스트입니다.

[분석 대상 기업]
{company_name}

[기업 관련 내부 키워드/문맥]
{company_context}

[최근 뉴스 및 RSS 문맥]
{news_context}

아래 형식으로 간결하고 실무적으로 정리하세요.

1. 핵심 이슈 요약
2. 기업에 미치는 영향
3. 긍정/부정 시그널
4. 향후 체크포인트

가능하면 불필요한 장황한 표현 없이 핵심만 정리하세요.
""".strip()


def build_issue_markdown(
    company_name: str,
    analysis_text: str,
    related_rows: list[dict] | None = None,
) -> str:
    lines = [f"# {company_name} 이슈 리포트", ""]

    if related_rows:
        lines.append("## 내부 연관 키워드")
        for row in related_rows[:10]:
            keyword = row.get("키워드") or row.get("keyword") or ""
            category = row.get("카테고리") or row.get("category") or ""
            if keyword or category:
                lines.append(f"- {keyword} ({category})" if category else f"- {keyword}")
        lines.append("")

    lines.append("## 분석 결과")
    lines.append(analysis_text.strip())
    lines.append("")

    return "\n".join(lines)