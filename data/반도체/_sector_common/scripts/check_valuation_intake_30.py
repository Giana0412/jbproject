from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


def _project_root() -> Path:
    p = Path(__file__).resolve()
    for parent in [p.parent, *p.parents]:
        if (parent / "src").is_dir() and (parent / "data").is_dir():
            return parent
    return Path.cwd()

ROOT = _project_root()
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from common.data_paths import company_agent_dir  # noqa: E402
from common.universe_targets import load_universe_targets  # noqa: E402


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    for enc in ("utf-8", "utf-8-sig", "cp949"):
        try:
            return json.loads(path.read_text(encoding=enc))
        except UnicodeDecodeError:
            continue
        except Exception:
            return {}
    return {}


def main() -> int:
    parser = argparse.ArgumentParser(description="Check 30-company Valuation Intake manifests.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--strict-ok", action="store_true", help="Only status OK passes. By default PARTIAL/WARN_NO_LIVE_DATA also pass if manifest exists.")
    args = parser.parse_args()

    targets = load_universe_targets(args.field, strict_count=None)
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    pass_status = {"OK"} if args.strict_ok else {"OK", "PARTIAL", "WARN_NO_LIVE_DATA"}

    for t in targets:
        path = company_agent_dir(t.company_dir, "valuation", create=False) / "intake" / "valuation_intake_manifest.json"
        manifest = _read_json(path)
        status = str(manifest.get("status") or "MISSING") if manifest else "MISSING"
        bridge = manifest.get("valuation_router_bridge") if isinstance(manifest.get("valuation_router_bridge"), dict) else {}
        upstream = manifest.get("upstream_jb_affiliate_router") if isinstance(manifest.get("upstream_jb_affiliate_router"), dict) else {}
        counts = manifest.get("counts") if isinstance(manifest.get("counts"), dict) else {}
        ok = bool(manifest) and status in pass_status and bool(bridge) and str(upstream.get("status") or "") == "FOUND"
        row = {
            "company": t.company,
            "company_dir": t.company_dir,
            "stock_code": t.ticker,
            "status": status,
            "router_status": upstream.get("status") if isinstance(upstream, dict) else "MISSING",
            "primary_role": bridge.get("primary_role") if isinstance(bridge, dict) else "",
            "primary_affiliates": bridge.get("primary_affiliates") if isinstance(bridge, dict) else "",
            "normalized_financial_years": counts.get("normalized_financial_years") if isinstance(counts, dict) else 0,
            "price_rows": counts.get("price_rows") if isinstance(counts, dict) else 0,
            "fair_value_floor": counts.get("fair_value_floor") if isinstance(counts, dict) else "",
            "fair_value_ceiling": counts.get("fair_value_ceiling") if isinstance(counts, dict) else "",
            "path": str(path),
            "pass": ok,
        }
        rows.append(row)
        if not ok:
            failures.append(row)

    status_distribution: dict[str, int] = {}
    for r in rows:
        s = str(r.get("status") or "UNKNOWN")
        status_distribution[s] = status_distribution.get(s, 0) + 1
    summary = {
        "field": args.field,
        "checked_at": datetime.now().isoformat(timespec="seconds"),
        "expected_companies": len(targets),
        "pass_count": len(rows) - len(failures),
        "fail_count": len(failures),
        "status_distribution": status_distribution,
        "rows": rows,
        "failures": failures,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
