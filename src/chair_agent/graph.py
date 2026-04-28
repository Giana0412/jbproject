from __future__ import annotations

import os

from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph

from .adapters import (
    run_finance_for_chair,
    run_issue_for_chair,
    run_macro_for_chair,
    run_market_for_chair,
    run_tech_for_chair,
)
from .prompts import build_chair_prompt
from .state import ChairState


# ──────────────────────────────────────────────
# Chair LLM 생성
# ──────────────────────────────────────────────
def _build_chair_llm() -> ChatOpenAI:
    api_key = (
        os.getenv("OPENAI_API_KEY")
        or os.getenv("NVIDIA_API_KEY")
        or ""
    )
    if not api_key:
        raise ValueError(
            "Chair LLM API 키가 없습니다. "
            "OPENAI_API_KEY 또는 NVIDIA_API_KEY를 확인하세요."
        )

    model = os.getenv("CHAIR_MODEL") or os.getenv("OPENAI_MODEL") or "qwen/qwen3.5-122b-a10b"
    base_url = os.getenv("OPENAI_BASE_URL", "").strip()

    kwargs = {
        "model": model,
        "temperature": 0,
        "api_key": api_key,
        "timeout": 180,
        "max_retries": 2,
    }
    if base_url:
        kwargs["base_url"] = base_url

    return ChatOpenAI(**kwargs)


# ──────────────────────────────────────────────
# 하위 에이전트 노드
# ──────────────────────────────────────────────
def finance_node(state: ChairState) -> dict:
    print("[Chair] finance 에이전트 실행 중...")
    opinion = run_finance_for_chair(state["company_dir"], state["company"])
    print(f"[Chair] finance 완료 → opinion: {opinion.get('opinion')}")
    return {"opinions": [opinion]}


def market_node(state: ChairState) -> dict:
    print("[Chair] market 에이전트 실행 중...")
    opinion = run_market_for_chair(state["company"])
    print(f"[Chair] market 완료 → opinion: {opinion.get('opinion')}")
    return {"opinions": [opinion]}


def tech_node(state: ChairState) -> dict:
    print("[Chair] tech 에이전트 실행 중...")
    opinion = run_tech_for_chair(state["company_dir"], state["company"])
    print(f"[Chair] tech 완료 → opinion: {opinion.get('opinion')}")
    return {"opinions": [opinion]}


def issue_node(state: ChairState) -> dict:
    print("[Chair] issue 에이전트 실행 중...")
    opinion = run_issue_for_chair(state["company"])
    print(f"[Chair] issue 완료 → opinion: {opinion.get('opinion')}")
    return {"opinions": [opinion]}


def macro_node(state: ChairState) -> dict:
    print("[Chair] macro 에이전트 실행 중...")
    opinion = run_macro_for_chair(state["company"])
    print(f"[Chair] macro 완료 → opinion: {opinion.get('opinion')}")
    return {"opinions": [opinion]}


# ──────────────────────────────────────────────
# Auditor Hook (현재 pass-through)
#
# 나중에 auditor_agent 패키지가 구현되면
# 이 노드에서 auditor_agent를 import하여 검증합니다.
# 현재는 검증 없이 통과합니다.
# ──────────────────────────────────────────────
def auditor_hook_node(state: ChairState) -> dict:
    # TODO: auditor_agent 구현 후 연동
    # from auditor_agent import validate_opinions
    # auditor_result = validate_opinions(state.get("opinions", []))
    # return {"auditor_result": auditor_result}

    opinions = state.get("opinions", [])
    agent_ids = [o.get("agent", "?") for o in opinions]
    print(f"[Chair] Auditor hook (skip) - 수집된 의견서: {agent_ids}")
    return {}


# ──────────────────────────────────────────────
# Chair 노드
# ──────────────────────────────────────────────
def chair_node(state: ChairState) -> dict:
    """5개 하위 에이전트 JSON 의견서를 종합하여 최종 Markdown 보고서를 생성합니다."""
    company = state.get("company", "")
    opinions = state.get("opinions", [])

    print(f"[Chair] 최종 보고서 생성 중... ({len(opinions)}개 의견서)")
    for op in opinions:
        print(f"  - [{op.get('agent')}] opinion={op.get('opinion')}, "
              f"summary={op.get('summary', '')[:60]}...")

    prompt = build_chair_prompt(company, opinions)
    llm = _build_chair_llm()
    result = llm.invoke(prompt)

    content = result.content if hasattr(result, "content") else str(result)
    if isinstance(content, list):
        content = "".join(getattr(item, "text", str(item)) for item in content)

    report = content.strip()
    if report.startswith("```"):
        lines = report.split("\n")
        if lines[-1].strip() == "```":
            lines = lines[1:-1]
        elif lines[0].startswith("```"):
            lines = lines[1:]
        report = "\n".join(lines).strip()

    print(f"[Chair] 보고서 생성 완료 ({len(report)} chars)")
    return {"chair_report": report}


# ──────────────────────────────────────────────
# 그래프 빌드
# ──────────────────────────────────────────────
def build_chair_graph():
    """병렬 fan-out → auditor hook → chair 구조의 StateGraph를 생성합니다."""
    builder = StateGraph(ChairState)

    builder.add_node("finance_node", finance_node)
    builder.add_node("market_node", market_node)
    builder.add_node("tech_node", tech_node)
    builder.add_node("issue_node", issue_node)
    builder.add_node("macro_node", macro_node)
    builder.add_node("auditor_hook", auditor_hook_node)
    builder.add_node("chair_node", chair_node)

    # Fan-out: START → 5개 노드 (병렬 실행)
    builder.add_edge(START, "finance_node")
    builder.add_edge(START, "market_node")
    builder.add_edge(START, "tech_node")
    builder.add_edge(START, "issue_node")
    builder.add_edge(START, "macro_node")

    # Fan-in: 5개 노드 → auditor_hook (전부 완료 후 실행)
    builder.add_edge("finance_node", "auditor_hook")
    builder.add_edge("market_node", "auditor_hook")
    builder.add_edge("tech_node", "auditor_hook")
    builder.add_edge("issue_node", "auditor_hook")
    builder.add_edge("macro_node", "auditor_hook")

    # auditor_hook → chair → END
    builder.add_edge("auditor_hook", "chair_node")
    builder.add_edge("chair_node", END)

    return builder.compile()
