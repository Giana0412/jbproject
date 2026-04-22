from __future__ import annotations
from typing import Any
def analysis_to_markdown(company_name: str, analysis: dict[str, Any]) -> str:
    if not analysis:
        return f"# {company_name}\n\n분석 결과가 비어 있습니다."
    summary = analysis.get("summary", "요약 없음")
    investment_view = analysis.get("investment_view", "투자 관점 없음")
    issues = analysis.get("issues", [])
    watch_points = analysis.get("watch_points", [])
    lines = [f"# {company_name} 이슈 리포트", "", "## 1. 요약", summary, ""]
    lines.extend(["## 2. 핵심 이슈", ""])
    if issues:
        for idx, issue in enumerate(issues, start=1):
            lines.append(f"### {idx}. {issue.get('title', '제목 없음')}")
            lines.append(f"- 상세: {issue.get('detail', '내용 없음')}")
            lines.append(f"- 시그널: {issue.get('signal', '미정')}")
            evidence = issue.get("evidence", [])
            if evidence:
                lines.append("- 근거:")
                for item in evidence:
                    lines.append(f"  - {item}")
            lines.append("")
    else:
        lines.append("- 핵심 이슈가 추출되지 않았습니다.")
        lines.append("")
    lines.extend(["## 3. 투자 관점", investment_view, "", "## 4. 체크 포인트"])
    if watch_points:
        for item in watch_points:
            lines.append(f"- {item}")
    else:
        lines.append("- 추가 체크 포인트 없음")
    return "\n".join(lines)