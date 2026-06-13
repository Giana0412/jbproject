
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from .runner import run_tech_agent

try:
    from common.universe_targets import load_universe_targets
except Exception:  # pragma: no cover
    load_universe_targets = None


def run_universe(field: str = "반도체", *, only: str | None = None, max_workers: int = 1) -> dict[str, Any]:
    if load_universe_targets is None:
        raise RuntimeError("common.universe_targets.load_universe_targets is required")
    targets = [t.to_dict() if hasattr(t, "to_dict") else dict(t) for t in load_universe_targets(field, strict_count=None)]
    if only:
        s = str(only).strip().lower()
        targets = [t for t in targets if s in str(t.get("company", "")).lower() or s in str(t.get("company_dir", "")).lower() or s in str(t.get("ticker", "")).lower()]
    rows = []
    failures = []
    def one(t: dict[str, Any]) -> dict[str, Any]:
        packet = run_tech_agent(str(t.get("company_dir")), str(t.get("company")), field=field)
        return {"company": t.get("company"), "company_dir": t.get("company_dir"), "status": packet.get("status"), "domain_label": packet.get("domain_label"), "domain_signal": packet.get("domain_signal")}
    if max_workers and max_workers > 1 and len(targets) > 1:
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            futs = {ex.submit(one, t): t for t in targets}
            for fut in as_completed(futs):
                t = futs[fut]
                try:
                    rows.append(fut.result())
                except Exception as exc:
                    failures.append({"company": t.get("company"), "reason": str(exc)})
    else:
        for t in targets:
            try:
                rows.append(one(t))
            except Exception as exc:
                failures.append({"company": t.get("company"), "reason": str(exc)})
    return {"agent": "tech_agent", "pass_count": len(rows), "fail_count": len(failures), "failures": failures, "rows": rows}
