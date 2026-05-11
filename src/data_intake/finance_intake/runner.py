from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

from common.data_paths import company_agent_dir, company_config_path, company_name, rel_project_path

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None  # type: ignore


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists() or yaml is None:
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _candidate_files(company_dir: str, company: str) -> list[Path]:
    cfg = _read_yaml(company_config_path(company_dir))
    out: list[Path] = []
    finance_file = cfg.get("finance_file") or f"{company}_재무.csv"
    stock_file = cfg.get("stock_file") or f"{company}_주식.csv"
    base = company_agent_dir(company_dir, "finance", create=True)
    common = company_agent_dir(company_dir, "_company_common", create=True)
    for name in (finance_file, stock_file, f"{company}_재무.csv", f"{company}_주식.csv"):
        for parent in (base, common):
            p = parent / str(name)
            if p not in out:
                out.append(p)
    return out


def run_finance_intake(
    company_dir: str,
    company: str | None = None,
    *,
    field: str = "반도체",
    **_: Any,
) -> dict[str, Any]:
    """Finance intake connection shim.

    This file intentionally does not run finance_agent. It only prepares/checks the
    finance data area so the global data_intake step can connect to finance without
    importing older broken intake helpers.
    """
    company = company or company_name(company_dir)
    out_dir = company_agent_dir(company_dir, "finance", create=True) / "intake"
    out_dir.mkdir(parents=True, exist_ok=True)

    candidates = _candidate_files(company_dir, company)
    available = [
        {
            "path": rel_project_path(p),
            "size_bytes": p.stat().st_size,
        }
        for p in candidates
        if p.exists()
    ]

    manifest = {
        "agent": "finance",
        "status": "OK" if available else "OK_NO_LOCAL_FINANCE_CSV",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "principle": "finance_agent 자체 실행은 건드리지 않고 data_intake 연결성만 보장",
        "available_local_files": available,
        "checked_candidates": [rel_project_path(p) for p in candidates],
    }
    path = out_dir / "finance_intake_manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Finance Intake] manifest 저장: {path}")
    print(f"[Finance Intake] status={manifest['status']}, available_files={len(available)}")
    return manifest


def run_intake(company_dir: str, company: str | None = None, **kwargs: Any) -> dict[str, Any]:
    return run_finance_intake(company_dir=company_dir, company=company, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Finance Intake connection shim")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default="반도체")
    args = parser.parse_args(argv)
    run_finance_intake(company_dir=args.company_dir, company=args.company, field=args.field)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
