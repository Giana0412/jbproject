# -*- coding: utf-8 -*-
from __future__ import annotations

"""Batch runner for Liquidity Agent packets.

This module converts already-collected Liquidity Intake outputs into
Liquidity Agent packets for every company folder in a field universe.  It does
not call KRX/pykrx and does not recollect data.  Inputs are the per-company
``liquidity/intake/liquidity_intake_manifest.json`` files and the optional
sector-common ``liquidity_universe_rank.csv/json``.
"""

import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

try:
    from common.data_paths import DATA_DIR, company_slug, normalize_field_name, safe_name
    from common.output_paths import rel_project_path
except Exception:  # pragma: no cover
    DATA_DIR = Path.cwd() / "data"

    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")

    def safe_name(value: Any, default: str = "output") -> str:
        return str(value or default or "output").replace("/", "_").replace("\\", "_")

    def company_slug(value: Any, default: str | None = None) -> str:
        return safe_name(value or default or "company")

    def rel_project_path(path: Path) -> str:
        try:
            return str(path.resolve().relative_to(Path.cwd().resolve()))
        except Exception:
            return str(path)

from .runner import run_liquidity_agent

try:
    from common.universe_targets import (
        canonical_output_field_root,
        load_universe_targets,
        universe_target_tokens,
    )
except Exception:  # pragma: no cover
    canonical_output_field_root = None  # type: ignore
    load_universe_targets = None  # type: ignore
    universe_target_tokens = None  # type: ignore

DEFAULT_FIELD = "반도체"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _read_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        return json.loads(path.read_text(encoding="utf-8-sig"))


def _field_root(field: str) -> Path:
    return DATA_DIR / safe_name(normalize_field_name(field or DEFAULT_FIELD, DEFAULT_FIELD), DEFAULT_FIELD)


def _has_korean(value: str) -> bool:
    return any("\uac00" <= ch <= "\ud7a3" for ch in value)


def _rank_path(field: str, input_rank: str | None = None) -> str | None:
    if input_rank:
        p = Path(input_rank)
        if p.exists():
            return str(p)
        p2 = Path.cwd() / p
        if p2.exists():
            return str(p2)
    root = _field_root(field)
    for name in ["liquidity_universe_rank.csv", "liquidity_universe_rank.json"]:
        p = root / "_sector_common" / "liquidity" / name
        if p.exists():
            return str(p)
    return None


def _manifest_candidates_for_target(root: Path, target: Any) -> list[Path]:
    names = [
        getattr(target, "company", ""),
        getattr(target, "company_dir", ""),
        getattr(target, "ticker", ""),
    ]
    try:
        names.extend(list(universe_target_tokens(target)))  # type: ignore[misc]
    except Exception:
        pass
    candidates: list[Path] = []
    seen: set[Path] = set()
    for raw in names:
        text = str(raw or "").strip()
        if not text:
            continue
        for folder in {text, safe_name(text, text), text.replace("/", "_").replace("\\", "_")}:
            if not folder:
                continue
            path = root / folder / "liquidity" / "intake" / "liquidity_intake_manifest.json"
            if path not in seen:
                seen.add(path)
                candidates.append(path)
    return candidates


def _manifest_matches_target(payload: dict[str, Any], path: Path, target: Any) -> bool:
    keys = {
        str(payload.get("company_dir") or "").strip(),
        str(payload.get("company") or "").strip(),
        str(payload.get("ticker") or payload.get("stock_code") or "").strip(),
        path.parts[-4] if len(path.parts) >= 4 else "",
    }
    try:
        wanted = set(universe_target_tokens(target))  # type: ignore[misc]
    except Exception:
        wanted = {str(getattr(target, "company", "")), str(getattr(target, "company_dir", "")), str(getattr(target, "ticker", ""))}
    return bool({k for k in keys if k} & {w for w in wanted if w})


def _find_manifest_for_target(root: Path, target: Any) -> Path | None:
    for candidate in _manifest_candidates_for_target(root, target):
        if candidate.exists():
            return candidate
    # Last resort: scan existing manifests and match metadata. This is slower
    # but protects against old company_dir paths or manually moved folders.
    for manifest_path in sorted(root.rglob("liquidity/intake/liquidity_intake_manifest.json")):
        if "_sector_common" in manifest_path.parts or "_global_common" in manifest_path.parts:
            continue
        try:
            payload = _read_json(manifest_path)
        except Exception:
            continue
        if _manifest_matches_target(payload, manifest_path, target):
            return manifest_path
    return None


def _iter_manifest_targets(field: str, only: str | None = None) -> list[dict[str, Any]]:
    root = _field_root(field)
    targets: list[dict[str, Any]] = []

    if load_universe_targets is not None:
        canonical_targets = load_universe_targets(field, only=only, strict_count=30)  # type: ignore[misc]
        for target in canonical_targets:
            manifest_path = _find_manifest_for_target(root, target)
            if manifest_path is None:
                targets.append({
                    "company_dir": target.company_dir,
                    "company": target.company,
                    "ticker": target.ticker,
                    "manifest_path": root / target.company / "liquidity" / "intake" / "liquidity_intake_manifest.json",
                    "intake_status": "MISSING_INTAKE_MANIFEST",
                    "read_error": "MISSING_INTAKE_MANIFEST: run `python main.py liquidity-intake-all --field <field> --start-date 20210101` first.",
                })
                continue
            try:
                payload = _read_json(manifest_path)
                intake_status = payload.get("status")
            except Exception as exc:
                intake_status = "READ_ERROR"
                targets.append({
                    "company_dir": target.company_dir,
                    "company": target.company,
                    "ticker": target.ticker,
                    "manifest_path": manifest_path,
                    "intake_status": intake_status,
                    "read_error": str(exc),
                })
                continue
            targets.append({
                "company_dir": target.company_dir,
                "company": target.company,
                "ticker": target.ticker or str(payload.get("ticker") or ""),
                "manifest_path": manifest_path,
                "intake_status": intake_status,
            })
        return targets

    # Fallback for isolated execution: old manifest scan, but exclude obvious non-universe folders.
    manifests = sorted(root.rglob("liquidity/intake/liquidity_intake_manifest.json"))
    seen: set[tuple[str, str, str]] = set()
    for manifest_path in manifests:
        if "_sector_common" in manifest_path.parts or "_global_common" in manifest_path.parts:
            continue
        try:
            payload = _read_json(manifest_path)
        except Exception as exc:
            targets.append({"company_dir": manifest_path.parts[-4] if len(manifest_path.parts) >= 4 else "", "company": manifest_path.parts[-4] if len(manifest_path.parts) >= 4 else "", "manifest_path": manifest_path, "read_error": str(exc)})
            continue
        company = str(payload.get("company") or (manifest_path.parts[-4] if len(manifest_path.parts) >= 4 else "")).strip()
        company_dir = str(payload.get("company_dir") or company_slug(company) or company).strip()
        ticker = str(payload.get("ticker") or "").strip()
        if only and only not in {company, company_dir, ticker, manifest_path.parts[-4] if len(manifest_path.parts) >= 4 else ""}:
            continue
        key = (company_dir, company, ticker)
        if key in seen:
            continue
        seen.add(key)
        targets.append({"company_dir": company_dir, "company": company, "ticker": ticker, "manifest_path": manifest_path, "intake_status": payload.get("status")})
    return targets

def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "company_dir", "company", "ticker", "intake_status", "agent_status", "domain_label", "domain_signal",
        "quality_has_universe_rank", "quality_has_adv", "quality_has_position_capacity", "quality_has_liquidity_absorption",
        "packet_json", "summary_json", "error",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def _write_md(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Liquidity Agent Universe Summary",
        "",
        f"- status: {payload.get('status')}",
        f"- field: {payload.get('field')}",
        f"- created_at: {payload.get('created_at')}",
        f"- target_count: {payload.get('target_count')}",
        f"- success_count: {payload.get('success_count')}",
        f"- error_count: {payload.get('error_count')}",
        f"- universe_rank_source: {payload.get('universe_rank_source')}",
        "",
        "## Rows",
    ]
    for row in payload.get("rows") or []:
        lines.append(
            f"- {row.get('company')} ({row.get('company_dir')}): "
            f"{row.get('agent_status')} / {row.get('domain_label')} / {row.get('domain_signal')}"
        )
        if row.get("error"):
            lines.append(f"  - error: {row.get('error')}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_liquidity_universe(
    *,
    field: str = DEFAULT_FIELD,
    input_rank: str | None = None,
    only: str | None = None,
    allow_failures: bool = False,
) -> dict[str, Any]:
    normalized_field = normalize_field_name(field or DEFAULT_FIELD, DEFAULT_FIELD)
    rank = _rank_path(normalized_field, input_rank)
    targets = _iter_manifest_targets(normalized_field, only=only)

    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []

    print(f"[Liquidity Agent Universe] field={normalized_field}")
    print(f"[Liquidity Agent Universe] target_count={len(targets)}")
    print(f"[Liquidity Agent Universe] universe_rank={rank or 'NOT_FOUND'}")

    for i, target in enumerate(targets, 1):
        company_dir = str(target.get("company_dir") or "")
        company = str(target.get("company") or company_dir)
        manifest = Path(str(target.get("manifest_path")))
        print("=" * 100)
        print(f"[{i}/{len(targets)}] {company} / company_dir={company_dir}")
        row = {
            "company_dir": company_dir,
            "company": company,
            "ticker": target.get("ticker"),
            "intake_status": target.get("intake_status"),
            "error": target.get("read_error", ""),
        }
        if row["error"]:
            failures.append(row)
            rows.append(row)
            print(f"[FAILED] manifest read error: {row['error']}")
            continue
        try:
            packet = run_liquidity_agent(
                company_dir=company_dir,
                company=company,
                field=normalized_field,
                input_manifest=str(manifest),
                input_rank=rank,
            )
            q = packet.get("quality_checks") if isinstance(packet.get("quality_checks"), dict) else {}
            of = packet.get("output_files") if isinstance(packet.get("output_files"), dict) else {}
            row.update({
                "agent_status": packet.get("status"),
                "domain_label": packet.get("domain_label"),
                "domain_signal": packet.get("domain_signal"),
                "quality_has_universe_rank": q.get("has_universe_rank"),
                "quality_has_adv": q.get("has_adv"),
                "quality_has_position_capacity": q.get("has_position_capacity"),
                "quality_has_liquidity_absorption": q.get("has_liquidity_absorption"),
                "packet_json": of.get("packet_json"),
                "summary_json": of.get("summary_json"),
            })
            print(f"[OK] {company}: {row['domain_label']} {row['domain_signal']}")
        except Exception as exc:
            row.update({"agent_status": "ERROR", "error": str(exc)})
            failures.append(row)
            print(f"[FAILED] {company}: {exc}")
        rows.append(row)

    out_dir = (canonical_output_field_root(normalized_field, create=True) if canonical_output_field_root is not None else _field_root(normalized_field)) / "_sector_common" / "liquidity"
    out_dir.mkdir(parents=True, exist_ok=True)
    status = "LIQUIDITY_AGENT_UNIVERSE_READY" if not failures else "LIQUIDITY_AGENT_UNIVERSE_PARTIAL"
    payload = {
        "agent": "liquidity",
        "status": status,
        "created_at": _now(),
        "field": normalized_field,
        "target_count": len(targets),
        "success_count": len(rows) - len(failures),
        "error_count": len(failures),
        "universe_rank_source": rank,
        "rows": rows,
    }
    json_path = out_dir / "liquidity_agent_universe_summary.json"
    csv_path = out_dir / "liquidity_agent_universe_summary.csv"
    md_path = out_dir / "liquidity_agent_universe_summary.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_csv(csv_path, rows)
    _write_md(md_path, payload)
    payload["output_files"] = {
        "summary_json": rel_project_path(json_path),
        "summary_csv": rel_project_path(csv_path),
        "summary_md": rel_project_path(md_path),
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=" * 100)
    print(f"[Liquidity Agent Universe] status={status}")
    print(f"[Liquidity Agent Universe] success_count={payload['success_count']} error_count={payload['error_count']}")
    print(f"[Liquidity Agent Universe] summary={rel_project_path(json_path)}")

    if failures and not allow_failures:
        raise SystemExit(1)
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Liquidity Agent for all companies with Liquidity Intake manifests.")
    parser.add_argument("--field", default=DEFAULT_FIELD)
    parser.add_argument("--input-rank", default=None, help="Optional explicit liquidity_universe_rank.csv/json path")
    parser.add_argument("--only", default=None, help="Run only one company name/slug/ticker")
    parser.add_argument("--allow-failures", action="store_true", help="Write summary and return 0 even if some companies fail")
    parser.add_argument("--json", action="store_true", help="Print final summary JSON")
    args = parser.parse_args(argv)
    payload = run_liquidity_universe(
        field=args.field,
        input_rank=args.input_rank,
        only=args.only,
        allow_failures=args.allow_failures,
    )
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
