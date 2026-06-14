from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from common.data_paths import KNOWN_COMPANY_DIRS, company_name, normalize_field_name
from common.jb_agent_outcome_targets import AGENTS
from common.jb_date_cutoff import month_end_dates, norm_date_text


def _escaped_unicode_folder(text: str) -> str:
    return "".join(f"#U{ord(ch):04x}" for ch in str(text))


def _evaluation_dir(field: str) -> Path:
    direct = ROOT / "data" / field / "_sector_common" / "evaluation"
    if direct.exists():
        return direct
    escaped = ROOT / "data" / _escaped_unicode_folder(field) / "_sector_common" / "evaluation"
    return escaped if escaped.exists() else direct


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            with path.open("r", newline="", encoding=enc) as f:
                return list(csv.DictReader(f))
        except Exception:
            pass
    return []


def main(argv: Sequence[str] | None = None) -> int:
    pa = argparse.ArgumentParser(description="Verify monthly JB DMA backtest coverage, signal rows, company/ticker matching, and target_value fill status.")
    pa.add_argument("--field", default="반도체")
    pa.add_argument("--start", default="2025-01-31")
    pa.add_argument("--end", default="2025-10-31")
    pa.add_argument("--only", default="")
    pa.add_argument("--min-filled", type=int, default=1)
    args = pa.parse_args(argv)

    field = normalize_field_name(args.field, "반도체")
    base = _evaluation_dir(field)
    hist = _read_csv(base / "agent_outcome_history.csv")
    weights = _read_csv(base / "dma_posterior_weights.csv")
    months = set(month_end_dates(args.start, args.end))
    companies = [company_name(args.only)] if args.only else [company_name(x) for x in KNOWN_COMPANY_DIRS]
    expected_company_count = len(companies)

    report: dict[str, Any] = {
        "field": field,
        "evaluation_dir": str(base),
        "months": sorted(months),
        "expected_companies": expected_company_count,
        "agent_outcome_history_rows": len(hist),
        "weights_rows": len(weights),
        "snapshots": {},
        "weights_scope_counts": dict(Counter(r.get("scope", "") for r in weights)),
    }
    ok = True
    for dt in sorted(months):
        rows = [r for r in hist if norm_date_text(r.get("as_of") or r.get("signal_date")) == dt and norm_date_text(r.get("data_cut_off") or r.get("date_cut_off") or r.get("signal_date")) == dt]
        company_set = {r.get("company", "") for r in rows if r.get("company")}
        ticker_blank = sum(1 for r in rows if not str(r.get("ticker") or "").strip())
        filled = [r for r in rows if str(r.get("target_value") or "").strip()]
        missing_pairs = []
        for c in companies:
            for a in AGENTS:
                if not any(r.get("company") == c and r.get("agent") == a for r in rows):
                    missing_pairs.append(f"{c}:{a}")
        by_agent = Counter(r.get("agent", "") for r in rows)
        filled_by_agent = Counter(r.get("agent", "") for r in filled)
        snap = {
            "rows": len(rows),
            "companies": len(company_set),
            "ticker_blank_rows": ticker_blank,
            "filled_target_value": len(filled),
            "rows_by_agent": dict(by_agent),
            "filled_by_agent": dict(filled_by_agent),
            "missing_company_agent_pairs_count": len(missing_pairs),
            "missing_company_agent_pairs_sample": missing_pairs[:20],
        }
        report["snapshots"][dt] = snap
        if len(company_set) < expected_company_count or missing_pairs:
            ok = False
        # Some very recent snapshots can have no realized target yet, but 2025-01~10 should usually have at least a few.
        if len(filled) < args.min_filled:
            ok = False

    out = base / "dma_backtest_monthly_verification.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[verify] report={out}")
    print(f"[verify] history_rows={len(hist)} weights_rows={len(weights)}")
    for dt, snap in report["snapshots"].items():
        print(f"[verify] {dt} rows={snap['rows']} companies={snap['companies']} filled={snap['filled_target_value']} missing_pairs={snap['missing_company_agent_pairs_count']} ticker_blank={snap['ticker_blank_rows']}")
    print(f"[verify] weights_scopes={report['weights_scope_counts']}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
