# -*- coding: utf-8 -*-
from __future__ import annotations

"""
Safe legacy intake backfill utilities for JB Future Deal Screening AI.

This module fills only missing values/files in the latest intake outputs from a
legacy project ZIP. It is deliberately conservative:
- never overwrites non-empty current values;
- never treats Agent packets as intake backfill sources;
- writes a JSON/CSV audit report for every change;
- skips missing legacy ZIPs unless strict mode is requested;
- defaults to avoiding large Tech raw CSV creation unless explicitly requested.
"""

import argparse
import csv
import io
import json
import os
import shutil
import sys
import tempfile
import zipfile
from dataclasses import dataclass, field as dataclass_field
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

DEFAULT_FIELD = "반도체"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
EMBEDDED_CACHE_FILENAME = "team-a-JB-main-intake-cache.zip"

INTAKE_ORDER: tuple[str, ...] = (
    "finance",
    "valuation",
    "liquidity",
    "market",
    "macro",
    "risk",
    "credit_collateral",
    "customer_contract",
    "facility_leasing",
    "tech",
    "jb_business",
)

INTAKE_DISPLAY = {
    "finance": "Finance Intake",
    "valuation": "Valuation Intake",
    "liquidity": "Liquidity Intake",
    "market": "Market Intake",
    "macro": "Macro Intake",
    "risk": "Risk Intake",
    "credit_collateral": "Credit & Collateral Intake",
    "customer_contract": "Customer Contract Intake",
    "facility_leasing": "Facility & Leasing Intake",
    "tech": "Tech Intake",
    "jb_business": "JB Business Intake",
}

ALIASES = {
    "finance_intake": "finance",
    "valuation_intake": "valuation",
    "liquidity_intake": "liquidity",
    "market_intake": "market",
    "macro_intake": "macro",
    "risk_intake": "risk",
    "credit_collateral_intake": "credit_collateral",
    "customer_contract_intake": "customer_contract",
    "facility_leasing_intake": "facility_leasing",
    "tech_intake": "tech",
    "jb_business_intake": "jb_business",
    "credit": "credit_collateral",
    "customer": "customer_contract",
    "facility": "facility_leasing",
    "jb": "jb_business",
    "all": "all",
}

MISSING_MARKERS = {"", "nan", "none", "null", "na", "n/a", "<na>", "nat"}
LEGACY_MARKER = "legacy_intake_backfill_v1"

# Files or folders that are not intake evidence and should not be copied into the latest tree.
EXCLUDED_PARTS = {
    "__pycache__",
    ".git",
    "_archive",
    "final_phrase_cleanup_backup",
    "dashboard",
    "reports",
}

EXCLUDED_NAME_FRAGMENTS = (
    "agent_packet",
    "agent_summary",
    "agent_manifest",
    "_agent_",
    "chair",
    "auditor",
    "report.md",
    "validation.json",
    "workbook.xlsx",
    "dashboard_payload",
)

DEFAULT_EXTENSIONS = {".csv", ".json"}
LARGE_TECH_RAW_FRAGMENTS = (
    "_kipris_claims_normalized.csv",
    "_kipris_citations_normalized.csv",
    "_kipris_patents_normalized.csv",
    "_kipris_family_normalized.csv",
    "_kipris_bibliographic_normalized.csv",
)


def _is_large_tech_raw_path(path_after_company: str) -> bool:
    lower = path_after_company.replace("\\", "/").lower()
    return lower.startswith("tech/") and any(fragment in lower for fragment in LARGE_TECH_RAW_FRAGMENTS)

CSV_KEY_CANDIDATES: tuple[tuple[str, ...], ...] = (
    ("company", "year"),
    ("corp_code", "year"),
    ("ticker", "year"),
    ("stock_code", "year"),
    ("year",),
    ("date", "ticker"),
    ("company", "date"),
    ("date",),
    ("rcept_no", "corp_code"),
    ("rcept_no",),
    ("report_year", "item"),
    ("metric_name", "year"),
    ("metric", "year"),
    ("item", "year"),
    ("account_nm", "year"),
    ("source_file", "row_id"),
    ("source_file", "category", "keyword"),
    ("category", "keyword"),
    ("feature",),
    ("metric",),
)


@dataclass
class BackfillStats:
    company: str
    intake: str
    files_seen: int = 0
    copied_files: int = 0
    csv_files_changed: int = 0
    csv_cells_filled: int = 0
    csv_rows_appended: int = 0
    json_files_changed: int = 0
    json_values_filled: int = 0
    skipped_files: int = 0
    errors: list[str] = dataclass_field(default_factory=list)

    def to_row(self) -> dict[str, Any]:
        return {
            "company": self.company,
            "intake": self.intake,
            "files_seen": self.files_seen,
            "copied_files": self.copied_files,
            "csv_files_changed": self.csv_files_changed,
            "csv_cells_filled": self.csv_cells_filled,
            "csv_rows_appended": self.csv_rows_appended,
            "json_files_changed": self.json_files_changed,
            "json_values_filled": self.json_values_filled,
            "skipped_files": self.skipped_files,
            "error_count": len(self.errors),
            "errors": " | ".join(self.errors[:5]),
        }


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float):
        # NaN check without importing math for compatibility with string-heavy csv paths.
        return value != value
    if isinstance(value, str):
        return value.strip().lower() in MISSING_MARKERS
    return False


def _read_text_from_zip(zf: zipfile.ZipFile, name: str) -> str:
    raw = zf.read(name)
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _read_text_file(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _atomic_write_text(path: Path, text: str, encoding: str = "utf-8") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline="") as f:
            f.write(text)
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)


def _safe_backup(path: Path) -> Path | None:
    if not path.exists():
        return None
    backup_dir = path.parent / "_legacy_backfill_backup"
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"{path.name}.{stamp}.bak"
    shutil.copy2(path, backup_path)
    return backup_path


def _normalize_intakes(values: Sequence[str] | str | None) -> list[str]:
    if not values:
        return list(INTAKE_ORDER)
    if isinstance(values, str):
        raw_items = [x.strip() for x in values.replace(";", ",").split(",") if x.strip()]
    else:
        raw_items: list[str] = []
        for value in values:
            raw_items.extend([x.strip() for x in value.replace(";", ",").split(",") if x.strip()])
    normalized: list[str] = []
    for item in raw_items:
        key = ALIASES.get(item, item)
        if key == "all":
            return list(INTAKE_ORDER)
        if key not in INTAKE_ORDER:
            raise ValueError(f"unknown intake: {item}. Available: {', '.join(INTAKE_ORDER)}")
        if key not in normalized:
            normalized.append(key)
    return normalized or list(INTAKE_ORDER)


def _candidate_legacy_zip_paths(project_root: Path, field_name: str = DEFAULT_FIELD) -> list[Path]:
    candidates: list[Path] = []
    env_path = os.getenv("JB_LEGACY_INTAKE_ZIP", "").strip()
    if env_path:
        candidates.append(Path(env_path))

    # First choice for this patch: embedded, curated legacy-intake cache shipped inside the patch.
    # This avoids asking the user to manually copy a legacy ZIP to C:\Agent_6.9\legacy.
    candidates.append(project_root / "data" / field_name / "_sector_common" / "intake_backfill_cache" / EMBEDDED_CACHE_FILENAME)

    names = (
        "team-a-JB-main.zip",
        "JB-VER2-feature-path-restructure.zip",
        "DMA-JB-main.zip",
    )
    for name in names:
        candidates.append(project_root / name)
        candidates.append(project_root / "legacy" / name)
        candidates.append(Path.home() / "Downloads" / name)
    # de-duplicate while preserving order
    out: list[Path] = []
    seen: set[str] = set()
    for path in candidates:
        key = str(path)
        if key not in seen:
            out.append(path)
            seen.add(key)
    return out


def resolve_legacy_zip(path_value: str | None, project_root: Path, field_name: str = DEFAULT_FIELD) -> Path | None:
    if path_value:
        path = Path(path_value)
        if path.exists():
            return path
        return None
    for candidate in _candidate_legacy_zip_paths(project_root, field_name):
        if candidate.exists():
            return candidate
    return None


def _field_rel_from_zip_name(name: str, field_name: str) -> str | None:
    normalized = name.replace("\\", "/")
    if normalized.endswith("/"):
        return None
    marker = f"/data/{field_name}/"
    if marker in normalized:
        return normalized.split(marker, 1)[1]
    marker2 = f"data/{field_name}/"
    if normalized.startswith(marker2):
        return normalized[len(marker2) :]
    return None


def _split_company_domain(rel: str) -> tuple[str, str, str] | None:
    parts = rel.split("/")
    if len(parts) < 3:
        return None
    company, domain = parts[0], parts[1]
    if company.startswith("_") or domain.startswith("_"):
        return None
    return company, domain, "/".join(parts[1:])


def _is_default_allowed_intake_source(domain: str, path_after_company: str, include_large_tech_raw: bool) -> bool:
    p = path_after_company.replace("\\", "/")
    lower = p.lower()
    parts = set(p.split("/"))
    suffix = Path(p).suffix.lower()
    name = Path(p).name
    if suffix not in DEFAULT_EXTENSIONS:
        return False
    if parts & EXCLUDED_PARTS:
        return False
    if any(fragment in lower for fragment in EXCLUDED_NAME_FRAGMENTS):
        return False

    # Domain-specific intake/evidence source policy.
    if domain == "finance":
        # Finance intake historically stores core outputs at finance/*.csv and finance/intake/*.json.
        return lower.startswith("finance/intake/") or (
            lower.startswith("finance/") and (name.endswith("_재무.csv") or name.endswith("_주식.csv") or name.endswith("_finance.json"))
        )
    if domain == "valuation":
        return lower.startswith("valuation/intake/")
    if domain == "liquidity":
        return lower.startswith("liquidity/intake/")
    if domain == "market":
        return lower.startswith("market/intake/")
    if domain == "macro":
        return lower.startswith("macro/intake/") or name.startswith("macro_signal_")
    if domain == "risk":
        return lower.startswith("risk/intake/")
    if domain == "credit_collateral":
        return lower.startswith("credit_collateral/intake/")
    if domain == "customer_contract":
        return lower.startswith("customer_contract/intake/")
    if domain == "facility_leasing":
        return lower.startswith("facility_leasing/intake/")
    if domain == "tech":
        if lower.startswith("tech/intake/"):
            return True
        tech_allowed_fragments = (
            "tech_intake_",
            "tech_csv_",
            "tech_source_map",
            "tech_jb_bridge_input",
            "tech_to_value_bridge",
            "ip_evidence",
            "tech_ml_features",
            "quantified",
            "template_inventory",
        )
        if any(fragment in lower for fragment in tech_allowed_fragments):
            return True
        if any(fragment in lower for fragment in LARGE_TECH_RAW_FRAGMENTS):
            # Include in the index so existing latest raw CSVs can be missing-cell merged.
            # Creation of missing large raw files is blocked later unless --include-large-tech-raw is supplied.
            return True
        return False
    if domain == "jb_business":
        return lower.startswith("jb_business/intake/") or (
            lower.startswith("jb_business/")
            and name
            in {
                "financial_statistics_results.json",
                "group_strategy_results.json",
                "law_api_results.json",
                "jb_business_policy_reference.json",
            }
        )
    return False


def _build_legacy_index(
    zf: zipfile.ZipFile,
    *,
    field_name: str,
    intakes: Sequence[str],
    include_large_tech_raw: bool,
) -> dict[str, dict[str, list[tuple[str, str]]]]:
    wanted = set(intakes)
    index: dict[str, dict[str, list[tuple[str, str]]]] = {}
    for name in zf.namelist():
        rel = _field_rel_from_zip_name(name, field_name)
        if not rel:
            continue
        split = _split_company_domain(rel)
        if not split:
            continue
        company, domain, path_after_company = split
        if domain not in wanted:
            continue
        if not _is_default_allowed_intake_source(domain, path_after_company, include_large_tech_raw):
            continue
        index.setdefault(company, {}).setdefault(domain, []).append((path_after_company, name))
    for by_domain in index.values():
        for files in by_domain.values():
            files.sort(key=lambda x: x[0])
    return index


def _list_current_companies(project_root: Path, field_name: str, only: str | None) -> list[str]:
    base = project_root / "data" / field_name
    if not base.exists():
        return []
    all_companies = sorted(
        p.name for p in base.iterdir() if p.is_dir() and not p.name.startswith("_") and p.name not in {"scripts"}
    )
    if not only:
        return all_companies
    tokens = {x.strip() for x in only.replace(";", ",").split(",") if x.strip()}
    if not tokens:
        return all_companies
    # Prefer exact folder names. For company_dir/ticker filters, keep all and let upstream runners handle it.
    exact = [c for c in all_companies if c in tokens]
    return exact or all_companies


def _read_csv_text(text: str) -> tuple[list[str], list[dict[str, str]]]:
    if not text.strip():
        return [], []
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample)
    except Exception:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    fieldnames = list(reader.fieldnames or [])
    rows = [dict(row) for row in reader]
    return fieldnames, rows


def _row_key(row: Mapping[str, Any], keys: Sequence[str]) -> tuple[str, ...]:
    return tuple(str(row.get(k, "")).strip() for k in keys)


def _choose_key(current_fields: Sequence[str], legacy_fields: Sequence[str], current_rows: Sequence[Mapping[str, str]], legacy_rows: Sequence[Mapping[str, str]]) -> tuple[str, ...] | None:
    current_set = set(current_fields)
    legacy_set = set(legacy_fields)
    for keys in CSV_KEY_CANDIDATES:
        if set(keys) <= current_set and set(keys) <= legacy_set:
            # Avoid keys that are entirely empty.
            current_non_empty = any(not all(_is_missing(row.get(k)) for k in keys) for row in current_rows)
            legacy_non_empty = any(not all(_is_missing(row.get(k)) for k in keys) for row in legacy_rows)
            if current_non_empty and legacy_non_empty:
                return keys
    return None


def _write_csv(path: Path, fieldnames: Sequence[str], rows: Sequence[Mapping[str, Any]]) -> None:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(fieldnames), extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: row.get(key, "") for key in fieldnames})
    _atomic_write_text(path, buf.getvalue(), encoding="utf-8-sig")


def _merge_csv_file(
    *,
    target_path: Path,
    legacy_text: str,
    add_missing_columns: bool,
    append_legacy_rows: bool,
    dry_run: bool,
    backup: bool,
) -> tuple[int, int, bool, str]:
    current_text = _read_text_file(target_path) if target_path.exists() else ""
    current_fields, current_rows = _read_csv_text(current_text)
    legacy_fields, legacy_rows = _read_csv_text(legacy_text)
    if not legacy_fields and not legacy_rows:
        return 0, 0, False, "legacy_csv_empty"

    if not current_fields and not current_rows:
        if dry_run:
            return sum(1 for row in legacy_rows for value in row.values() if not _is_missing(value)), len(legacy_rows), True, "would_copy_legacy_csv_to_empty_current"
        if backup and target_path.exists():
            _safe_backup(target_path)
        _atomic_write_text(target_path, legacy_text, encoding="utf-8-sig")
        return sum(1 for row in legacy_rows for value in row.values() if not _is_missing(value)), len(legacy_rows), True, "copied_legacy_csv_to_empty_current"

    fieldnames = list(current_fields)
    if add_missing_columns:
        for field in legacy_fields:
            if field not in fieldnames:
                fieldnames.append(field)

    # Ensure every row has all fields so DictWriter remains stable.
    for row in current_rows:
        for field in fieldnames:
            row.setdefault(field, "")

    key = _choose_key(current_fields, legacy_fields, current_rows, legacy_rows)
    cells_filled = 0
    rows_appended = 0

    if key:
        current_index = {_row_key(row, key): row for row in current_rows}
        for legacy_row in legacy_rows:
            legacy_key = _row_key(legacy_row, key)
            if legacy_key in current_index:
                current_row = current_index[legacy_key]
                for field in fieldnames:
                    if field in legacy_row and _is_missing(current_row.get(field)) and not _is_missing(legacy_row.get(field)):
                        current_row[field] = legacy_row.get(field, "")
                        cells_filled += 1
            elif append_legacy_rows:
                new_row = {field: legacy_row.get(field, "") for field in fieldnames}
                current_rows.append(new_row)
                current_index[legacy_key] = new_row
                rows_appended += 1
    elif len(current_rows) == len(legacy_rows):
        for idx, legacy_row in enumerate(legacy_rows):
            current_row = current_rows[idx]
            for field in fieldnames:
                if field in legacy_row and _is_missing(current_row.get(field)) and not _is_missing(legacy_row.get(field)):
                    current_row[field] = legacy_row.get(field, "")
                    cells_filled += 1
    else:
        return 0, 0, False, "no_safe_csv_key_and_row_count_differs"

    changed = cells_filled > 0 or rows_appended > 0
    if changed and not dry_run:
        if backup:
            _safe_backup(target_path)
        _write_csv(target_path, fieldnames, current_rows)
    reason = f"key={'+'.join(key) if key else 'row_index'}"
    return cells_filled, rows_appended, changed, reason


def _merge_json_value(current: Any, legacy: Any) -> tuple[Any, int]:
    if _is_missing(current) and not _is_missing(legacy):
        return legacy, 1
    if isinstance(current, dict) and isinstance(legacy, dict):
        out = dict(current)
        filled = 0
        for key, legacy_value in legacy.items():
            if key not in out:
                if not _is_missing(legacy_value):
                    out[key] = legacy_value
                    filled += 1
            else:
                merged, count = _merge_json_value(out[key], legacy_value)
                out[key] = merged
                filled += count
        return out, filled
    if isinstance(current, list) and isinstance(legacy, list):
        if not current and legacy:
            return legacy, len(legacy)
        return current, 0
    return current, 0


def _merge_json_file(
    *,
    target_path: Path,
    legacy_text: str,
    dry_run: bool,
    backup: bool,
) -> tuple[int, bool, str]:
    try:
        legacy_obj = json.loads(legacy_text)
    except Exception as exc:
        return 0, False, f"legacy_json_parse_error:{exc}"
    if not target_path.exists():
        values = 1
        if isinstance(legacy_obj, dict):
            values = len(legacy_obj)
        elif isinstance(legacy_obj, list):
            values = len(legacy_obj)
        if not dry_run:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            _atomic_write_text(target_path, json.dumps(legacy_obj, ensure_ascii=False, indent=2), encoding="utf-8")
        return values, True, "copied_missing_json"
    try:
        current_obj = json.loads(_read_text_file(target_path))
    except Exception as exc:
        return 0, False, f"current_json_parse_error:{exc}"
    merged, filled = _merge_json_value(current_obj, legacy_obj)
    if filled > 0 and not dry_run:
        if backup:
            _safe_backup(target_path)
        _atomic_write_text(target_path, json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    return filled, filled > 0, "recursive_missing_value_fill"


def _write_backfill_metadata(
    *,
    target_dir: Path,
    company: str,
    intake: str,
    legacy_zip: Path,
    stats: BackfillStats,
    details: list[dict[str, Any]],
    dry_run: bool,
) -> None:
    if dry_run:
        return
    meta_dir = target_dir / "intake" if (target_dir / "intake").exists() else target_dir
    meta_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "status": "OK" if not stats.errors else "REVIEW_REQUIRED",
        "tool": LEGACY_MARKER,
        "company": company,
        "intake": intake,
        "legacy_source": str(legacy_zip),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "stats": stats.to_row(),
        "details": details,
        "policy": {
            "overwrite_non_empty_current_values": False,
            "copy_agent_packets": False,
            "large_tech_raw_creation_default": False,
        },
    }
    path = meta_dir / "legacy_intake_backfill_report.json"
    _atomic_write_text(path, json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # Add a manifest note without changing output_files. This keeps latest structure stable.
    manifest_candidates = sorted(meta_dir.glob("*_intake_manifest.json"))
    for manifest_path in manifest_candidates[:1]:
        try:
            manifest = json.loads(_read_text_file(manifest_path))
            manifest["legacy_backfill"] = {
                "tool": LEGACY_MARKER,
                "legacy_source": str(legacy_zip),
                "updated_at": datetime.now().isoformat(timespec="seconds"),
                "stats": stats.to_row(),
                "report_file": str(path),
            }
            _atomic_write_text(manifest_path, json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            # Manifest metadata is nice-to-have; never fail the backfill because of it.
            pass


def backfill_company_intake(
    *,
    project_root: Path,
    field_name: str,
    company: str,
    intake: str,
    legacy_files: Sequence[tuple[str, str]],
    zf: zipfile.ZipFile,
    legacy_zip: Path,
    add_missing_columns: bool,
    append_legacy_rows: bool,
    copy_missing_files: bool,
    merge_existing_files: bool,
    dry_run: bool,
    backup: bool,
    include_large_tech_raw: bool,
) -> tuple[BackfillStats, list[dict[str, Any]]]:
    stats = BackfillStats(company=company, intake=intake)
    details: list[dict[str, Any]] = []
    company_root = project_root / "data" / field_name / company
    target_domain_dir = company_root / intake

    for path_after_company, zip_name in legacy_files:
        stats.files_seen += 1
        target_path = company_root / Path(path_after_company)
        ext = target_path.suffix.lower()
        detail = {
            "company": company,
            "intake": intake,
            "relative_path": path_after_company,
            "target_path": str(target_path),
            "action": "skipped",
            "reason": "",
            "csv_cells_filled": 0,
            "csv_rows_appended": 0,
            "json_values_filled": 0,
        }
        try:
            if not target_path.exists():
                if _is_large_tech_raw_path(path_after_company) and not include_large_tech_raw:
                    stats.skipped_files += 1
                    detail["reason"] = "target_missing_large_tech_raw_skipped_default"
                    details.append(detail)
                    continue
                if not copy_missing_files:
                    stats.skipped_files += 1
                    detail["reason"] = "target_missing_copy_disabled"
                    details.append(detail)
                    continue
                if not dry_run:
                    target_path.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(zip_name, "r") as src, target_path.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
                stats.copied_files += 1
                detail["action"] = "copied_missing_file"
                detail["reason"] = "target_file_missing"
                details.append(detail)
                continue

            if not merge_existing_files:
                stats.skipped_files += 1
                detail["reason"] = "merge_existing_disabled"
                details.append(detail)
                continue

            legacy_text = _read_text_from_zip(zf, zip_name)
            if ext == ".csv":
                cells, appended, changed, reason = _merge_csv_file(
                    target_path=target_path,
                    legacy_text=legacy_text,
                    add_missing_columns=add_missing_columns,
                    append_legacy_rows=append_legacy_rows,
                    dry_run=dry_run,
                    backup=backup,
                )
                detail["csv_cells_filled"] = cells
                detail["csv_rows_appended"] = appended
                detail["reason"] = reason
                if changed:
                    stats.csv_files_changed += 1
                    stats.csv_cells_filled += cells
                    stats.csv_rows_appended += appended
                    detail["action"] = "merged_csv_missing_values"
                else:
                    stats.skipped_files += 1
                    detail["action"] = "unchanged"
            elif ext == ".json":
                filled, changed, reason = _merge_json_file(
                    target_path=target_path,
                    legacy_text=legacy_text,
                    dry_run=dry_run,
                    backup=backup,
                )
                detail["json_values_filled"] = filled
                detail["reason"] = reason
                if changed:
                    stats.json_files_changed += 1
                    stats.json_values_filled += filled
                    detail["action"] = "merged_json_missing_values"
                else:
                    stats.skipped_files += 1
                    detail["action"] = "unchanged"
            else:
                stats.skipped_files += 1
                detail["reason"] = f"unsupported_extension:{ext}"
            details.append(detail)
        except Exception as exc:
            message = f"{path_after_company}: {type(exc).__name__}: {exc}"
            stats.errors.append(message)
            detail["action"] = "error"
            detail["reason"] = message
            details.append(detail)

    if target_domain_dir.exists() or stats.files_seen:
        _write_backfill_metadata(
            target_dir=target_domain_dir,
            company=company,
            intake=intake,
            legacy_zip=legacy_zip,
            stats=stats,
            details=details,
            dry_run=dry_run,
        )
    return stats, details


def write_global_summary(project_root: Path, field_name: str, rows: list[dict[str, Any]], details: list[dict[str, Any]], dry_run: bool) -> Path:
    out_dir = project_root / "data" / field_name / "_sector_common" / "intake_backfill"
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "tool": LEGACY_MARKER,
        "status": "DRY_RUN" if dry_run else "OK",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "rows": rows,
        "details": details,
    }
    json_path = out_dir / "intake_legacy_backfill_summary.json"
    _atomic_write_text(json_path, json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    csv_path = out_dir / "intake_legacy_backfill_summary.csv"
    if rows:
        with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    else:
        _atomic_write_text(csv_path, "company,intake,files_seen,copied_files,csv_files_changed,csv_cells_filled,csv_rows_appended,json_files_changed,json_values_filled,skipped_files,error_count,errors\n", encoding="utf-8-sig")
    return json_path


def run_backfill(
    *,
    project_root: Path,
    field_name: str,
    legacy_zip_path: str | None,
    intakes: Sequence[str],
    only: str | None,
    strict: bool,
    add_missing_columns: bool,
    append_legacy_rows: bool,
    copy_missing_files: bool,
    merge_existing_files: bool,
    include_large_tech_raw: bool,
    dry_run: bool,
    backup: bool,
) -> int:
    legacy_zip = resolve_legacy_zip(legacy_zip_path, project_root, field_name)
    if not legacy_zip:
        message = "legacy intake cache/zip not found. Embedded cache is expected at data/<field>/_sector_common/intake_backfill_cache/team-a-JB-main-intake-cache.zip; otherwise provide --legacy-zip or set JB_LEGACY_INTAKE_ZIP."
        if strict:
            print(f"[Intake Legacy Backfill][ERROR] {message}", file=sys.stderr)
            return 2
        print(f"[Intake Legacy Backfill][WARN] {message} Backfill skipped.")
        write_global_summary(project_root, field_name, [], [], dry_run=dry_run)
        return 0

    if not zipfile.is_zipfile(legacy_zip):
        message = f"not a zip file: {legacy_zip}"
        if strict:
            print(f"[Intake Legacy Backfill][ERROR] {message}", file=sys.stderr)
            return 2
        print(f"[Intake Legacy Backfill][WARN] {message} Backfill skipped.")
        return 0

    companies = _list_current_companies(project_root, field_name, only)
    if not companies:
        print(f"[Intake Legacy Backfill][WARN] no current companies found under data/{field_name}")
        write_global_summary(project_root, field_name, [], [], dry_run=dry_run)
        return 0

    print("=" * 96)
    print(f"[Intake Legacy Backfill] field={field_name} companies={len(companies)} intakes={','.join(intakes)}")
    print(f"[Intake Legacy Backfill] legacy_source={legacy_zip}")
    print(
        f"[Intake Legacy Backfill] policy: overwrite_non_empty=False copy_missing={copy_missing_files} "
        f"merge_existing={merge_existing_files} append_rows={append_legacy_rows} add_columns={add_missing_columns}"
    )
    print("=" * 96)

    all_rows: list[dict[str, Any]] = []
    all_details: list[dict[str, Any]] = []
    error_count = 0
    with zipfile.ZipFile(legacy_zip) as zf:
        legacy_index = _build_legacy_index(
            zf,
            field_name=field_name,
            intakes=intakes,
            include_large_tech_raw=include_large_tech_raw,
        )
        for intake in intakes:
            display = INTAKE_DISPLAY.get(intake, intake)
            print(f"[{display} Backfill] 시작: companies={len(companies)}")
            phase_totals = BackfillStats(company="__TOTAL__", intake=intake)
            for company in companies:
                files = legacy_index.get(company, {}).get(intake, [])
                if not files:
                    stats = BackfillStats(company=company, intake=intake, skipped_files=0)
                    print(f"[{display} Backfill] {company}: legacy source 없음 → skip")
                    all_rows.append(stats.to_row())
                    continue
                stats, details = backfill_company_intake(
                    project_root=project_root,
                    field_name=field_name,
                    company=company,
                    intake=intake,
                    legacy_files=files,
                    zf=zf,
                    legacy_zip=legacy_zip,
                    add_missing_columns=add_missing_columns,
                    append_legacy_rows=append_legacy_rows,
                    copy_missing_files=copy_missing_files,
                    merge_existing_files=merge_existing_files,
                    dry_run=dry_run,
                    backup=backup,
                    include_large_tech_raw=include_large_tech_raw,
                )
                all_rows.append(stats.to_row())
                all_details.extend(details)
                error_count += len(stats.errors)
                phase_totals.files_seen += stats.files_seen
                phase_totals.copied_files += stats.copied_files
                phase_totals.csv_files_changed += stats.csv_files_changed
                phase_totals.csv_cells_filled += stats.csv_cells_filled
                phase_totals.csv_rows_appended += stats.csv_rows_appended
                phase_totals.json_files_changed += stats.json_files_changed
                phase_totals.json_values_filled += stats.json_values_filled
                phase_totals.skipped_files += stats.skipped_files
                print(
                    f"[{display} Backfill] {company}: files={stats.files_seen} copied={stats.copied_files} "
                    f"csv_files={stats.csv_files_changed} cells={stats.csv_cells_filled} rows+={stats.csv_rows_appended} "
                    f"json_files={stats.json_files_changed} json_values={stats.json_values_filled} errors={len(stats.errors)}"
                )
            print(
                f"[{display} Backfill] 완료: files={phase_totals.files_seen} copied={phase_totals.copied_files} "
                f"csv_cells={phase_totals.csv_cells_filled} csv_rows+={phase_totals.csv_rows_appended} "
                f"json_values={phase_totals.json_values_filled}"
            )

    summary_path = write_global_summary(project_root, field_name, all_rows, all_details, dry_run=dry_run)
    print("=" * 96)
    print(f"[Intake Legacy Backfill] summary: {summary_path}")
    print(f"[Intake Legacy Backfill] 완료: rows={len(all_rows)} details={len(all_details)} errors={error_count} dry_run={dry_run}")
    print("=" * 96)
    if error_count and strict:
        return 1
    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Fill missing latest intake values/files from a legacy JB project ZIP safely.")
    parser.add_argument("--field", default=DEFAULT_FIELD)
    parser.add_argument("--legacy-zip", default="", help="Optional legacy project ZIP. If omitted, uses the embedded intake cache shipped under data/<field>/_sector_common/intake_backfill_cache/ first, then project root/legacy/Downloads.")
    parser.add_argument("--intakes", nargs="*", default=["all"], help="Intakes to backfill. Example: --intakes finance valuation tech")
    parser.add_argument("--only", default="", help="Optional exact current company folder name filter, e.g. 한미반도체")
    parser.add_argument("--strict", action="store_true", help="Fail if legacy zip is missing or any file merge errors occur.")
    parser.add_argument("--dry-run", action="store_true", help="Print/report intended changes without writing files.")
    parser.add_argument("--backup", action="store_true", help="Create _legacy_backfill_backup copies before modifying existing files.")
    parser.add_argument("--no-add-missing-columns", action="store_true", help="Do not add legacy columns missing from current CSVs.")
    parser.add_argument("--no-append-legacy-rows", action="store_true", help="Do not append legacy CSV rows whose key is absent from the current CSV.")
    parser.add_argument("--no-copy-missing-files", action="store_true", help="Do not copy legacy files that do not exist in the current tree.")
    parser.add_argument("--no-merge-existing-files", action="store_true", help="Do not merge missing values into existing current CSV/JSON files.")
    parser.add_argument("--include-large-tech-raw", action="store_true", help="Allow creation of missing large top-level KIPRIS raw Tech CSVs from legacy ZIP.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    try:
        intakes = _normalize_intakes(args.intakes)
    except ValueError as exc:
        print(f"[Intake Legacy Backfill][ERROR] {exc}", file=sys.stderr)
        return 2
    return run_backfill(
        project_root=PROJECT_ROOT,
        field_name=args.field,
        legacy_zip_path=args.legacy_zip.strip() or None,
        intakes=intakes,
        only=args.only.strip() or None,
        strict=bool(args.strict),
        add_missing_columns=not args.no_add_missing_columns,
        append_legacy_rows=not args.no_append_legacy_rows,
        copy_missing_files=not args.no_copy_missing_files,
        merge_existing_files=not args.no_merge_existing_files,
        include_large_tech_raw=bool(args.include_large_tech_raw),
        dry_run=bool(args.dry_run),
        backup=bool(args.backup),
    )


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
