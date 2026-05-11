from __future__ import annotations

import argparse
import json
from pathlib import Path


def find_company_dir(root: Path, company_dir: str) -> Path:
    # Match current AlphaProve layout: data/반도체/<company_name_or_slug>/valuation
    candidates = list(root.glob(f"data/**/{company_dir}/valuation")) + list(root.glob(f"data/**/*/valuation"))
    for c in candidates:
        if (c / f"{company_dir}_valuation_metrics.json").exists():
            return c
    raise FileNotFoundError(f"valuation output dir not found for {company_dir}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    out = find_company_dir(root, args.company_dir)
    metrics = out / f"{args.company_dir}_valuation_metrics.json"
    workbook = out / f"{args.company_dir}_valuation_workbook.xlsx"
    dashboard = out / f"{args.company_dir}_dashboard_payload.json"
    validation = out / f"{args.company_dir}_valuation_validation.json"
    print(f"[CHECK] output_dir={out}")
    for p in [metrics, workbook, dashboard, validation]:
        print(f"[CHECK] {p.name}: exists={p.exists()} size={p.stat().st_size if p.exists() else 0}")
    if metrics.exists():
        data = json.loads(metrics.read_text(encoding="utf-8"))
        print("[CHECK] validation_status=", data.get("validation_status"))
        print("[CHECK] wacc=", (data.get("wacc") or {}).get("wacc"))
        print("[CHECK] implied_price=", (data.get("dcf") or {}).get("implied_price"))
        price = data.get("price_summary") or {}
        print("[CHECK] price_rows=", price.get("price_rows"))
        print("[CHECK] market_cap=", price.get("market_cap"))
        print("[CHECK] shares_outstanding=", price.get("shares_outstanding"))
        print("[CHECK] avg_trading_value_20d=", price.get("avg_trading_value_20d"))
        missing = [k for k in ["latest_close", "shares_outstanding", "market_cap", "avg_trading_value_20d"] if price.get(k) in (None, "")]
        print("[CHECK] key_price_missing=", missing or "없음")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
