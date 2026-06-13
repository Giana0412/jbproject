# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

try:
    from common.universe_targets import load_universe_targets, canonical_output_field_root
    from common.data_paths import rel_project_path, normalize_field_name
except Exception:  # pragma: no cover
    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")
    def load_universe_targets(field: str = "반도체", only: str | None = None, **_: Any) -> list[Any]:
        return []
    def canonical_output_field_root(field: str = "반도체", *, create: bool = True) -> Path:
        p = Path.cwd() / "data" / str(field or "반도체")
        if create:
            p.mkdir(parents=True, exist_ok=True)
        return p
    def rel_project_path(path: Path | str) -> str:
        return str(path)

from .runner import run_credit_collateral_agent

DEFAULT_FIELD = "반도체"
AGENT = "credit_collateral_agent"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _run_one(target: Any, field: str) -> dict[str, Any]:
    company_dir = getattr(target, "company_dir", "")
    company = getattr(target, "company", "")
    ticker = getattr(target, "ticker", "")
    print(f"[credit-collateral-agent] {company} ({ticker}) / manifest_output_files_bridge=True")
    packet = run_credit_collateral_agent(company_dir=company_dir, company=company, field=field)
    return {
        "company": company,
        "company_dir": company_dir,
        "ticker": ticker,
        "status": packet.get("status"),
        "domain_label": packet.get("domain_label"),
        "domain_signal": packet.get("domain_signal"),
        "packet_json": (packet.get("output_files") or {}).get("agent_packet_json", ""),
        "manifest_json": (packet.get("output_files") or {}).get("manifest_json", ""),
    }


def run_credit_collateral_agent_universe(*, field: str = DEFAULT_FIELD, only: str | None = None, max_workers: int = 3) -> dict[str, Any]:
    field = normalize_field_name(field, DEFAULT_FIELD)
    targets = load_universe_targets(field, only=only, strict_count=None if only else 30)
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    if max_workers and max_workers > 1 and len(targets) > 1:
        print(f"[Credit & Collateral Agent] 병렬 실행 활성화: max_workers={max_workers}")
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            futs = {ex.submit(_run_one, t, field): t for t in targets}
            for fut in as_completed(futs):
                t = futs[fut]
                try:
                    rows.append(fut.result())
                except Exception as exc:
                    row = {"company": getattr(t, "company", ""), "company_dir": getattr(t, "company_dir", ""), "status": "ERROR", "error": str(exc)}
                    rows.append(row); failures.append(row)
                    print(f"[Credit & Collateral Agent][ERROR] {row['company']}: {exc}")
    else:
        print("[Credit & Collateral Agent] 순차 실행")
        for t in targets:
            try:
                rows.append(_run_one(t, field))
            except Exception as exc:
                row = {"company": getattr(t, "company", ""), "company_dir": getattr(t, "company_dir", ""), "status": "ERROR", "error": str(exc)}
                rows.append(row); failures.append(row)
                print(f"[Credit & Collateral Agent][ERROR] {row['company']}: {exc}")
    out_dir = canonical_output_field_root(field, create=True) / "_sector_common" / "credit_collateral"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "agent": AGENT,
        "status": "CREDIT_COLLATERAL_AGENT_30_READY" if not failures else "CREDIT_COLLATERAL_AGENT_30_REVIEW_REQUIRED",
        "created_at": _now(),
        "field": field,
        "target_count": len(targets),
        "pass_count": len(rows) - len(failures),
        "fail_count": len(failures),
        "rows": rows,
        "failures": failures,
    }
    p = out_dir / "credit_collateral_agent_30_run_summary.json"
    p.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Credit & Collateral Agent] 완료: pass_count={summary['pass_count']} fail_count={summary['fail_count']}")
    print(f"[Credit & Collateral Agent] summary 저장: {rel_project_path(p)}")
    return summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Credit & Collateral Agent for canonical universe 30.")
    parser.add_argument("--field", default=DEFAULT_FIELD)
    parser.add_argument("--only", default=None)
    parser.add_argument("--max-workers", type=int, default=3)
    args = parser.parse_args(argv)
    payload = run_credit_collateral_agent_universe(field=args.field, only=args.only, max_workers=args.max_workers)
    return 0 if payload.get("fail_count", 0) == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
