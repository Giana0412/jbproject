from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    import pandas as pd
except Exception:  # pragma: no cover
    pd = None


def _read_csv(path: Path):
    if pd is None or not path.exists():
        return None
    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            return pd.read_csv(path, encoding=enc)
        except Exception:
            pass
    return None


def _nonempty(df) -> bool:
    return df is not None and not df.empty and int(df.notna().sum().sum()) > 0


def _write_csv(path: Path, df):
    if pd is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8-sig")


def _placeholder(company: str, stock_code: str, filename: str, reason: str):
    if pd is None:
        return None
    return pd.DataFrame([{
        "company": company,
        "stock_code": stock_code,
        "file_name": filename,
        "source_status": "NO_SOURCE_DATA_OR_NOT_APPLICABLE",
        "official_source_required": "OpenDART/KRX/공식 peer universe",
        "fallback_used": "none_numeric_values_not_fabricated",
        "reason": reason,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "note": "공식 원천 미확보 숫자는 임의 생성하지 않고 상태 행으로 명시합니다.",
    }])


def _derive_shares(intake_dir: Path, company: str, stock_code: str):
    for name in ("valuation_price_history.csv", "price_history.csv"):
        df = _read_csv(intake_dir / name)
        if _nonempty(df) and "shares_outstanding" in df.columns:
            cols = [c for c in ("date", "shares_outstanding") if c in df.columns]
            out = df[cols].copy()
            out["shares_outstanding"] = pd.to_numeric(out["shares_outstanding"], errors="coerce")
            out = out.dropna(subset=["shares_outstanding"]).drop_duplicates().tail(20)
            if not out.empty:
                out.insert(0, "stock_code", stock_code)
                out.insert(0, "company", company)
                out["common_shares"] = out["shares_outstanding"]
                out["diluted_shares"] = out["shares_outstanding"]
                out["source"] = f"{name}.shares_outstanding"
                return out
    return _placeholder(company, stock_code, "valuation_share_count.csv", "shares_outstanding source not found")


def _ensure_csv(path: Path, intake_dir: Path, company: str, stock_code: str):
    df = _read_csv(path)
    if _nonempty(df):
        return {"file_name": path.name, "status": "OK", "rows": len(df), "cols": len(df.columns)}
    name = path.name
    if name in {"valuation_share_count.csv", "shares_outstanding.csv"}:
        df = _derive_shares(intake_dir, company, stock_code)
    elif name == "valuation_peer_multiples.csv":
        df = None
        for alt in ("peer_multiples.csv", "valuation_peer_input.csv"):
            adf = _read_csv(intake_dir / alt)
            if _nonempty(adf):
                df = adf.copy(); df["source_status"] = f"fallback_from_{alt}"; break
        if df is None:
            df = _placeholder(company, stock_code, name, "peer multiples source not found")
    else:
        df = _placeholder(company, stock_code, name, "empty csv repaired with status row")
    _write_csv(path, df)
    return {"file_name": path.name, "status": "REPAIRED", "rows": 0 if df is None else len(df), "cols": 0 if df is None else len(df.columns)}


def finalize_valuation_csv_outputs(*, intake_dir: Path, valuation_dir: Path, company: str, stock_code: str, manifest: dict[str, Any], diagnostics: list[str] | None = None) -> dict[str, Any]:
    if pd is None:
        if diagnostics is not None:
            diagnostics.append("valuation_csv_consolidator skipped: pandas not installed")
        return manifest
    repaired = []
    for path in sorted(intake_dir.glob("*.csv")):
        repaired.append(_ensure_csv(path, intake_dir, company, stock_code))
    bundle_paths = []
    for label, names in [
        ("재무", ("valuation_normalized_financials.csv", "financials_normalized.csv")),
        ("시장", ("valuation_price_history.csv", "price_history.csv")),
        ("평가", ("valuation_peer_multiples.csv", "peer_multiples.csv", "valuation_assumptions.csv")),
    ]:
        frames = []
        for n in names:
            df = _read_csv(intake_dir / n)
            if _nonempty(df):
                part = df.copy(); part["source_file"] = n; frames.append(part)
        out = pd.concat(frames, ignore_index=True, sort=False) if frames else _placeholder(company, stock_code, f"{company}_밸류에이션_{label}.csv", f"no source rows for {label}")
        if "company" not in out.columns:
            out.insert(0, "company", company)
        if "stock_code" not in out.columns:
            out.insert(1, "stock_code", stock_code)
        p = intake_dir / f"{company}_밸류에이션_{label}.csv"
        _write_csv(p, out)
        print(f"[valuation-csv] 통합 저장: {p}")
        try:
            print(out.tail(5)); print(f"[{min(5, len(out))} rows x {len(out.columns)} columns]")
        except Exception:
            pass
        bundle_paths.append(p)
    inv = []
    for p in sorted(intake_dir.glob("*.csv")):
        df = _read_csv(p)
        inv.append({
            "file_name": p.name,
            "row_count": 0 if df is None else len(df),
            "column_count": 0 if df is None else len(df.columns),
            "nonempty_cell_count": 0 if df is None else int(df.notna().sum().sum()),
            "file_size_bytes": p.stat().st_size if p.exists() else 0,
            "csv_status": "OK_NONEMPTY" if _nonempty(df) else "WARN_EMPTY",
        })
    inv_df = pd.DataFrame(inv)
    inv_path = intake_dir / "valuation_csv_inventory.csv"
    _write_csv(inv_path, inv_df)
    manifest.setdefault("outputs", {})
    manifest["outputs"]["all_csv_files"] = [str(p) for p in sorted(intake_dir.glob("*.csv"))]
    manifest["outputs"]["valuation_csv_inventory"] = str(inv_path)
    manifest["outputs"]["financial_bundle_csv"] = str(bundle_paths[0])
    manifest["outputs"]["market_bundle_csv"] = str(bundle_paths[1])
    manifest["outputs"]["valuation_bundle_csv"] = str(bundle_paths[2])
    manifest["csv_repair_patch"] = {
        "version": "valuation_csv_consolidator_v1.0",
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "policy": "공식 원천 없는 숫자는 임의 생성하지 않고 상태 행으로 명시",
        "csv_inventory": str(inv_path),
        "consolidated_outputs": [str(p) for p in bundle_paths],
        "repaired_details": repaired,
        "workbook_candidates": [str(p) for p in sorted(valuation_dir.glob("*_valuation_workbook.xlsx"))],
    }
    if diagnostics is not None:
        diagnostics.append("[valuation-csv] consolidated bundles and csv inventory generated")
    return manifest
