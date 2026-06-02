from __future__ import annotations

_DEFAULT_CONTEXT = "JB Future Deal Screening AI"


def build_decision_label_prompt_block(context_name: str | None = None) -> str:
    """Build shared guidance for JB deal-screening decision labels."""
    context = str(context_name or _DEFAULT_CONTEXT).strip() or _DEFAULT_CONTEXT
    return f"""
[Decision label guidance: {context}]
- Use exactly one of these Korean labels when a decision label is required: 승인, 조건부 승인, 유보·보완요청, 부결.
- 승인: 계열사별 기준에서 취급 또는 검토가 가능하고 핵심 위험이 수용 가능한 경우.
- 조건부 승인: 취급 가능성은 있으나 한도 축소, 담보·보증 보강, 금리·만기 조정, 추가 실사 등 조건이 필요한 경우.
- 유보·보완요청: 자료가 부족하거나 쟁점이 불명확해 즉시 승인 또는 부결을 결정하기 어려운 경우.
- 부결: 법규·내부정책·신용위험·유동성·기술사업화·평판위험 측면에서 취급이 부적합한 경우.
- This project is not a stock recommendation system. Do not output approval/conditional approval/review request/rejection labels.
""".strip()


__all__ = ["build_decision_label_prompt_block"]
