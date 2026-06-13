from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

# Auto-resolve project root and src path even when PYTHONPATH is missing.
ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

try:
    from common.data_paths import DATA_DIR, normalize_field_name, safe_name
except Exception:  # pragma: no cover
    DATA_DIR = ROOT / "data"
    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")
    def safe_name(value: Any, default: str = "output") -> str:
        return str(value or default or "output").replace("/", "_").replace("\\", "_")

try:
    from common.universe_targets import load_universe_targets
except Exception:  # pragma: no cover
    load_universe_targets = None

DEFAULT_FIELD = "반도체"

FALLBACK_UNIVERSE_30 = [
    {"company": "네패스", "company_dir": "nepes", "ticker": "033640", "market": "KOSDAQ"},
    {"company": "한미반도체", "company_dir": "hanmi", "ticker": "042700", "market": "KOSPI"},
    {"company": "한솔케미칼", "company_dir": "hansol", "ticker": "014680", "market": "KOSPI"},
    {"company": "덕산테코피아", "company_dir": "duksan", "ticker": "317330", "market": "KOSDAQ"},
    {"company": "엘티씨", "company_dir": "ltc", "ticker": "170920", "market": "KOSDAQ"},
    {"company": "DB하이텍", "company_dir": "dbhitek", "ticker": "000990", "market": "KOSPI"},
    {"company": "미코", "company_dir": "mico", "ticker": "059090", "market": "KOSDAQ"},
    {"company": "LX세미콘", "company_dir": "lxsemicon", "ticker": "108320", "market": "KOSPI"},
    {"company": "제주반도체", "company_dir": "jeju_semicon", "ticker": "080220", "market": "KOSDAQ"},
    {"company": "어보브반도체", "company_dir": "abov", "ticker": "102120", "market": "KOSDAQ"},
    {"company": "텔레칩스", "company_dir": "telechips", "ticker": "054450", "market": "KOSDAQ"},
    {"company": "코아시아", "company_dir": "coasia", "ticker": "045970", "market": "KOSDAQ"},
    {"company": "가온칩스", "company_dir": "gaochips", "ticker": "399720", "market": "KOSDAQ"},
    {"company": "원익IPS", "company_dir": "wonik_ips", "ticker": "240810", "market": "KOSDAQ"},
    {"company": "유진테크", "company_dir": "eugene_tech", "ticker": "084370", "market": "KOSDAQ"},
    {"company": "피에스케이", "company_dir": "psk", "ticker": "319660", "market": "KOSDAQ"},
    {"company": "테스", "company_dir": "tes", "ticker": "095610", "market": "KOSDAQ"},
    {"company": "GST", "company_dir": "gst", "ticker": "083450", "market": "KOSDAQ"},
    {"company": "에스티아이", "company_dir": "sti", "ticker": "039440", "market": "KOSDAQ"},
    {"company": "넥스틴", "company_dir": "nextin", "ticker": "348210", "market": "KOSDAQ"},
    {"company": "솔브레인", "company_dir": "soulbrain", "ticker": "357780", "market": "KOSDAQ"},
    {"company": "동진쎄미켐", "company_dir": "dongjin_semichem", "ticker": "005290", "market": "KOSDAQ"},
    {"company": "원익머트리얼즈", "company_dir": "wonik_materials", "ticker": "104830", "market": "KOSDAQ"},
    {"company": "이엔에프테크놀로지", "company_dir": "enf_tech", "ticker": "102710", "market": "KOSDAQ"},
    {"company": "티씨케이", "company_dir": "tck", "ticker": "064760", "market": "KOSDAQ"},
    {"company": "월덱스", "company_dir": "woldex", "ticker": "101160", "market": "KOSDAQ"},
    {"company": "ISC", "company_dir": "isc", "ticker": "095340", "market": "KOSDAQ"},
    {"company": "SFA반도체", "company_dir": "sfa_semicon", "ticker": "036540", "market": "KOSDAQ"},
    {"company": "두산테스나", "company_dir": "doosan_tesna", "ticker": "131970", "market": "KOSDAQ"},
    {"company": "리노공업", "company_dir": "leeno", "ticker": "058470", "market": "KOSDAQ"},
]

SLUG_ALIASES = {
    "네패스": "nepes", "한미반도체": "hanmi", "한솔케미칼": "hansol", "덕산테코피아": "duksan",
    "엘티씨": "ltc", "DB하이텍": "dbhitek", "미코": "mico", "LX세미콘": "lxsemicon",
    "제주반도체": "jeju_semicon", "어보브반도체": "abov", "텔레칩스": "telechips", "코아시아": "coasia",
    "가온칩스": "gaochips", "원익IPS": "wonik_ips", "유진테크": "eugene_tech", "피에스케이": "psk",
    "테스": "tes", "GST": "gst", "에스티아이": "sti", "넥스틴": "nextin", "솔브레인": "soulbrain",
    "동진쎄미켐": "dongjin_semichem", "원익머트리얼즈": "wonik_materials", "이엔에프테크놀로지": "enf_tech",
    "티씨케이": "tck", "월덱스": "woldex", "ISC": "isc", "SFA반도체": "sfa_semicon", "두산테스나": "doosan_tesna", "리노공업": "leeno",
}


def _decode_escaped(text: str) -> str:
    return re.sub(r"#U([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), str(text or ""))


def _encode_escaped(text: str) -> str:
    out = []
    for ch in str(text or ""):
        if "가" <= ch <= "힣" or ord(ch) > 127:
            out.append(f"#U{ord(ch):04x}")
        else:
            out.append(ch)
    return "".join(out)


def _field_roots(field: str) -> list[Path]:
    norm = normalize_field_name(field or DEFAULT_FIELD, DEFAULT_FIELD)
    names = []
    for x in [norm, safe_name(norm, DEFAULT_FIELD), _encode_escaped(norm), _decode_escaped(norm)]:
        if x and x not in names:
            names.append(x)
    roots = []
    for name in names:
        p = DATA_DIR / name
        if p not in roots:
            roots.append(p)
    try:
        for child in DATA_DIR.iterdir():
            if child.is_dir() and _decode_escaped(child.name) == norm and child not in roots:
                roots.append(child)
    except Exception:
        pass
    return roots


def _canonical_field_root(field: str, create: bool = True) -> Path:
    root = DATA_DIR / safe_name(normalize_field_name(field or DEFAULT_FIELD, DEFAULT_FIELD), DEFAULT_FIELD)
    if create:
        root.mkdir(parents=True, exist_ok=True)
    return root


def _load_targets(field: str):
    if load_universe_targets is not None:
        try:
            return [t.to_dict() if hasattr(t, "to_dict") else dict(t) for t in load_universe_targets(field, strict_count=None)]
        except Exception:
            pass
    return [dict(x) for x in FALLBACK_UNIVERSE_30]


def _find_company_dir(field: str, company: str, company_dir: str) -> Path:
    roots = _field_roots(field)
    names = [company, company_dir, safe_name(company, company), _encode_escaped(company), _encode_escaped(company_dir), SLUG_ALIASES.get(company, "")]
    seen: set[Path] = set()
    for root in roots:
        for name in names:
            if not name:
                continue
            p = root / name
            if p in seen:
                continue
            seen.add(p)
            if p.exists():
                return p
    # Prefer latest canonical Korean directory.
    return _canonical_field_root(field) / safe_name(company, company)


def _read_csv(path: Path) -> tuple[pd.DataFrame | None, str | None, str | None]:
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            return pd.read_csv(path, encoding=enc, low_memory=False), enc, None
        except UnicodeDecodeError:
            continue
        except Exception as e:
            return None, enc, str(e)
    return None, None, "encoding_failed"


def _dedupe_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Make duplicate/blank CSV columns safe before adding intake metadata."""
    seen: dict[str, int] = {}
    cols: list[str] = []
    for raw in df.columns:
        col = str(raw).strip() or "unnamed"
        if col in seen:
            seen[col] += 1
            cols.append(f"{col}__dup{seen[col]}")
        else:
            seen[col] = 0
            cols.append(col)
    out = df.copy()
    out.columns = cols
    return out


def _metadata_value_missing(series: pd.Series) -> pd.Series:
    text = series.astype(str).str.strip().str.lower()
    return series.isna() | text.isin({"", "nan", "none", "null", "na", "n/a"})


def _ensure_metadata_column(df: pd.DataFrame, column: str, value: Any, position: int) -> pd.DataFrame:
    """Add/fill metadata column without failing if legacy CSV already has it."""
    out = _dedupe_columns(df)
    if column in out.columns:
        mask = _metadata_value_missing(out[column])
        out.loc[mask, column] = value
        cols = [c for c in out.columns if c != column]
        cols.insert(min(position, len(cols)), column)
        return out.loc[:, cols]
    out.insert(min(position, len(out.columns)), column, value)
    return out


def _classify_csv(path: Path) -> str:
    s = str(path).lower()
    name = path.name.lower()
    if "claim" in s or "청구" in s:
        return "claims"
    if "citation" in s or "cited" in s or "인용" in s:
        return "citations"
    if "family" in s or "패밀" in s:
        return "family"
    if "biblio" in s or "patents_normalized" in s or "patent_normalized" in s or "kipris_patents" in s:
        return "bibliographic_patents"
    if "ml" in s or "feature" in s or "cluster" in s or "semantic" in s:
        return "ml_features"
    if "quant" in s or "metric" in s or "metrix" in s:
        return "quantified_metrics"
    if "request_targets" in s or "target" in name:
        return "request_targets"
    if "/source/" in s.replace("\\", "/") or "raw" in s:
        return "raw_source"
    return "other_csv"


def _find_router_context(company_path: Path) -> tuple[str, dict[str, Any] | None]:
    candidates = [
        company_path / "jb_affiliate_router" / "jb_affiliate_routing_context.json",
        company_path / "jb_business" / "jb_affiliate_routing_context.json",
    ]
    for p in candidates:
        if p.exists():
            try:
                return str(p), json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                return str(p), None
    return "", None


def _router_summary(ctx: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(ctx, dict):
        return {"status": "MISSING"}
    def pick(*keys):
        cur: Any = ctx
        for key in keys:
            if not isinstance(cur, dict):
                return None
            cur = cur.get(key)
        return cur
    return {
        "status": "FOUND",
        "primary_role": pick("upstream_deal_role_dma", "primary_role") or pick("primary_role"),
        "primary_affiliates": pick("routing", "primary_affiliates") or pick("primary_affiliates") or [],
        "secondary_affiliates": pick("routing", "secondary_affiliates") or pick("secondary_affiliates") or [],
        "group_coordinators": pick("routing", "group_coordinators") or pick("group_coordinators") or [],
    }


def run_intake(company: str, company_dir: str | None = None, ticker: str = "", market: str = "", field: str = DEFAULT_FIELD, *, max_preview_files: int = 3) -> dict[str, Any]:
    field = normalize_field_name(field or DEFAULT_FIELD, DEFAULT_FIELD)
    company_dir = company_dir or SLUG_ALIASES.get(company, safe_name(company, company))
    company_path = _find_company_dir(field, company, company_dir)
    tech_dir = company_path / "tech"
    intake_dir = tech_dir / "intake"
    intake_dir.mkdir(parents=True, exist_ok=True)

    print(f"[Tech Intake] 시작: {company} ({ticker}) / {company_dir}")
    print(f"[Tech Intake] output_dir={tech_dir}")
    print("[tech-csv] 기존 CSV 기반 intake 시작")

    router_path, router_ctx = _find_router_context(company_path)
    print(f"[Tech Intake] upstream router: {'FOUND' if router_path else 'MISSING'} / {router_path or 'N/A'}")

    csv_paths = []
    if tech_dir.exists():
        csv_paths = sorted(p for p in tech_dir.rglob("*.csv") if "intake" not in [x.lower() for x in p.parts])

    inventory_rows: list[dict[str, Any]] = []
    category_counts: dict[str, int] = {}
    category_rows: dict[str, int] = {}
    preview_records: list[dict[str, Any]] = []
    read_errors: list[str] = []

    for idx, path in enumerate(csv_paths, start=1):
        rel = path.relative_to(company_path).as_posix() if company_path in path.parents else path.as_posix()
        category = _classify_csv(path)
        df, enc, err = _read_csv(path)
        row_count = 0
        col_count = 0
        columns = []
        if df is not None:
            row_count = int(len(df))
            col_count = int(len(df.columns))
            columns = [str(c) for c in df.columns]
            if idx <= max_preview_files and row_count > 0:
                sample = df.tail(min(5, row_count)).copy()
                sample = _ensure_metadata_column(sample, "source_file", rel, 0)
                sample = _ensure_metadata_column(sample, "category", category, 1)
                preview_records.extend(sample.astype(str).to_dict(orient="records"))
        else:
            read_errors.append(f"{rel}: {err}")
        category_counts[category] = category_counts.get(category, 0) + 1
        category_rows[category] = category_rows.get(category, 0) + row_count
        inventory_rows.append({
            "company": company,
            "company_dir": company_dir,
            "stock_code": ticker,
            "market": market,
            "relative_path": rel,
            "category": category,
            "rows": row_count,
            "columns": col_count,
            "encoding": enc or "UNKNOWN",
            "file_size_bytes": path.stat().st_size if path.exists() else 0,
            "read_status": "OK" if df is not None else "READ_ERROR",
            "read_error": err or "",
            "column_names": "|".join(columns[:80]),
        })

    inv_df = pd.DataFrame(inventory_rows)
    inv_path = intake_dir / "tech_csv_inventory.csv"
    inv_df.to_csv(inv_path, index=False, encoding="utf-8-sig")
    print(f"[tech-csv-inventory] 저장 완료: {inv_path}")
    print(inv_df.tail(5))
    print(f"[{min(5, len(inv_df))} rows x {len(inv_df.columns)} columns]")

    metric_rows = []
    total_rows = sum(category_rows.values())
    total_files = len(csv_paths)
    for category in sorted(category_counts):
        metric_rows.append({
            "company": company,
            "company_dir": company_dir,
            "stock_code": ticker,
            "metric_category": category,
            "csv_files": category_counts.get(category, 0),
            "source_rows": category_rows.get(category, 0),
            "source": "legacy_tech_csv_restored_from_JB_VER2",
        })
    metric_rows.append({
        "company": company,
        "company_dir": company_dir,
        "stock_code": ticker,
        "metric_category": "TOTAL",
        "csv_files": total_files,
        "source_rows": total_rows,
        "source": "legacy_tech_csv_restored_from_JB_VER2",
    })
    metrics_df = pd.DataFrame(metric_rows)
    metrics_path = intake_dir / "tech_intake_metrics.csv"
    metrics_df.to_csv(metrics_path, index=False, encoding="utf-8-sig")
    print(f"[tech-metrics] 저장 완료: {metrics_path}")
    print(metrics_df.tail(5))
    print(f"[{min(5, len(metrics_df))} rows x {len(metrics_df.columns)} columns]")

    preview_df = pd.DataFrame(preview_records)
    preview_path = intake_dir / "tech_csv_preview.csv"
    preview_df.to_csv(preview_path, index=False, encoding="utf-8-sig")
    if len(preview_df) > 0:
        print(f"[tech-csv-preview] 저장 완료: {preview_path}")
        print(preview_df.tail(5))
        print(f"[{min(5, len(preview_df))} rows x {len(preview_df.columns)} columns]")

    source_map = {
        "company": company,
        "company_dir": company_dir,
        "stock_code": ticker,
        "market": market,
        "source_policy": {
            "mode": "CSV_BACKED_LEGACY_TECH_INTAKE",
            "description": "구버전 JB-VER2 tech CSV 데이터를 그대로 읽어 최신 intake manifest/bundle로 변환합니다.",
            "no_network_collection": True,
            "raw_csv_values_preserved": True,
        },
        "csv_inventory": inventory_rows,
        "read_errors": read_errors,
    }
    source_map_path = intake_dir / "tech_source_map.json"
    source_map_path.write_text(json.dumps(source_map, ensure_ascii=False, indent=2), encoding="utf-8")

    status = "OK" if total_files > 0 and not read_errors else ("PARTIAL" if total_files > 0 else "NO_CSV_SOURCE")
    router = _router_summary(router_ctx)
    bridge = {
        "bridge_version": "tech_intake_csv_router_bridge_v1.0",
        "upstream_router_status": router.get("status"),
        "upstream_router_path": router_path,
        "primary_role": router.get("primary_role"),
        "primary_affiliates": router.get("primary_affiliates", []),
        "secondary_affiliates": router.get("secondary_affiliates", []),
        "group_coordinators": router.get("group_coordinators", []),
        "tech_output_scope": "intake_evidence_only__approval_labels_reserved_for_auditor_and_chair",
        "input_mode": "legacy_csv_read_only",
    }
    bundle = {
        "company": company,
        "company_dir": company_dir,
        "stock_code": ticker,
        "market": market,
        "status": status,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "counts": {
            "csv_files": total_files,
            "csv_source_rows": total_rows,
            "read_errors": len(read_errors),
            "categories": category_counts,
        },
        "category_rows": category_rows,
        "key_outputs": {
            "tech_csv_inventory": str(inv_path),
            "tech_intake_metrics": str(metrics_path),
            "tech_csv_preview": str(preview_path),
            "tech_source_map": str(source_map_path),
        },
        "upstream_jb_affiliate_router": router,
        "tech_router_bridge": bridge,
        "decision_label_scope": "tech_intake_evidence_only__approval_labels_reserved_for_auditor_and_chair",
        "read_errors": read_errors[:20],
    }
    bundle_path = intake_dir / "tech_intake_bundle.json"
    bundle_path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")

    md_path = intake_dir / "tech_intake_summary.md"
    md_lines = [
        f"# Tech Intake Summary - {company}", "",
        f"- status: {status}",
        f"- csv_files: {total_files}",
        f"- csv_source_rows: {total_rows}",
        f"- router: {router.get('status')}",
        "", "## Category rows",
    ]
    for k in sorted(category_rows):
        md_lines.append(f"- {k}: files={category_counts.get(k,0)}, rows={category_rows.get(k,0)}")
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    manifest = {
        "intake": "tech_intake",
        "version": "tech_intake_csv_legacy_latest_v1.0",
        "company": company,
        "company_dir": company_dir,
        "stock_code": ticker,
        "market": market,
        "field": field,
        "created_at": bundle["created_at"],
        "status": status,
        "counts": bundle["counts"],
        "outputs": {
            "tech_csv_inventory.csv": str(inv_path),
            "tech_intake_metrics.csv": str(metrics_path),
            "tech_csv_preview.csv": str(preview_path),
            "tech_source_map.json": str(source_map_path),
            "tech_intake_bundle.json": str(bundle_path),
            "tech_intake_summary.md": str(md_path),
        },
        "upstream_jb_affiliate_router": router,
        "tech_router_bridge": bridge,
        "decision_label_scope": "tech_intake_evidence_only__approval_labels_reserved_for_auditor_and_chair",
        "raw_csv_values_preserved": True,
        "network_collection": "disabled_by_design_csv_backed_intake",
    }
    manifest_path = intake_dir / "tech_intake_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Tech Intake] manifest 저장: {manifest_path}")
    print(f"[Tech Intake] status: {status}")
    return manifest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="CSV-backed legacy Tech Intake runner")
    ap.add_argument("--company", required=True)
    ap.add_argument("--company-dir", default=None)
    ap.add_argument("--ticker", default="")
    ap.add_argument("--market", default="")
    ap.add_argument("--field", default=DEFAULT_FIELD)
    ap.add_argument("--skip-network", action="store_true", help="Kept for interface compatibility; tech CSV mode never uses network.")
    ns = ap.parse_args(argv)
    run_intake(ns.company, ns.company_dir, ns.ticker, ns.market, ns.field)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
