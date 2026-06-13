from __future__ import annotations

"""Compatibility shim for the legacy LangGraph Chair entrypoint.

The latest pipeline runs Chair through `chair_agent.runner`, but legacy callers that
import `build_chair_graph()` can still call `.invoke(state)`.
"""

from typing import Any

from .runner import _find_company_root, run_chair_for_company


class ChairGraph:
    def invoke(self, state: dict[str, Any]) -> dict[str, Any]:
        field = str(state.get("field") or state.get("category") or "반도체")
        company = str(state.get("company") or state.get("company_dir") or "")
        if not company:
            raise ValueError("ChairGraph.invoke requires company or company_dir")
        name, company_dir, root = _find_company_root(field, company)
        row = run_chair_for_company(field, name, company_dir, root, dry_run=bool(state.get("dry_run", False)))
        return {**state, "chair_result": row, "chair_report_path": row.get("md"), "chair_packet_path": row.get("json")}


def build_chair_graph() -> ChairGraph:
    return ChairGraph()
