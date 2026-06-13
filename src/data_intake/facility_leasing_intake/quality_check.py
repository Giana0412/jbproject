# -*- coding: utf-8 -*-
from __future__ import annotations

"""Facility & Leasing DART-only quality checker.

G2B/나라장터 reference는 파이프라인에서 제외한다. 이 모듈은 DART raw/manifest만 읽어
CAPEX 집행, 유형자산 세부 주석, 리스 주석, 장비 범용성 tag, 담보·보험·소유권 evidence를 점검한다.
"""

import argparse
import csv
import json
import math
import re
import statistics
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

try:
    from common.universe_targets import canonical_output_field_root
    from common.output_paths import rel_project_path
except Exception:  # pragma: no cover
    def canonical_output_field_root(field: str = "반도체", *, create: bool = True) -> Path:
        p = Path.cwd() / "data" / (field or "반도체")
        if create:
            p.mkdir(parents=True, exist_ok=True)
        return p

    def rel_project_path(path: Path) -> str:
        return str(path)

DEFAULT_FIELD = "반도체"
AGENT_NAME = "facility_leasing"

EQUIPMENT_TAG_KEYWORDS: dict[str, list[str]] = {
    "semiconductor_equipment": ["반도체 장비", "반도체장비", "반도체", "웨이퍼", "wafer", "후공정"],
    "inspection_test_equipment": ["검사장비", "검사", "테스트", "시험", "test", "tester", "probe", "프로브", "소켓", "계측"],
    "cleanroom_facility": ["클린룸", "clean room", "cleanroom", "청정실"],
    "packaging_equipment": ["패키징", "패키지", "package", "bump", "범프", "조립"],
    "utility_facility": ["공조", "유틸리티", "utility", "전력", "가스", "냉각", "폐수", "공급설비"],
    "generic_manufacturing_facility": ["생산설비", "기계장치", "제조설비", "공장", "라인", "설비"],
    "high_specificity_process_equipment": ["전용", "custom", "맞춤", "특정", "전용설비", "특정공정"],
}

NOISE_PATTERNS = ["목차", "대표이사 등의 확인", "회사개요", "회사의 개요", "주식의 총수", "이사회", "감사의견", "공시서류"]
CAPEX_PLAN_KEYWORDS = ["신규시설투자", "시설투자", "설비투자", "CAPEX", "증설", "신설", "매입 계획", "도입", "투자목적", "투자기간", "생산능력"]
LEASE_DETAIL_KEYWORDS = ["사용권자산", "리스부채", "유동리스부채", "비유동리스부채", "리스료", "단기리스", "소액자산리스", "만기분석", "연장선택권", "해지선택권"]
PROPERTY_DETAIL_KEYWORDS = ["기계장치", "건설중인자산", "감가상각", "감가상각누계액", "손상차손", "처분", "장부금액", "취득", "대체"]
OWNERSHIP_INSURANCE_KEYWORDS = ["소유권", "보험", "화재보험", "재산종합보험", "담보", "질권", "저당권", "담보권", "소유", "취득"]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _read_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def _norm_text(value: Any) -> str:
    if isinstance(value, list):
        text = " ".join(str(x or "") for x in value)
    elif isinstance(value, dict):
        text = json.dumps(value, ensure_ascii=False)
    else:
        text = str(value or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("&cr;", " ").replace("\r", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", text).strip()


def _contains_any(text: str, keywords: list[str]) -> bool:
    low = text.lower()
    return any(str(k).lower() in low for k in keywords)


def _detect_tags(*texts: Any) -> list[str]:
    merged = " ".join(_norm_text(t) for t in texts)
    tags = []
    for tag, kws in EQUIPMENT_TAG_KEYWORDS.items():
        if _contains_any(merged, kws):
            tags.append(tag)
    return tags


def _valid_note(note: Any, keywords: list[str]) -> bool:
    text = _norm_text(note)
    return bool(text and text != "주석 미발견" and len(text) >= 80 and _contains_any(text, keywords))


def _noise_score(*notes: Any) -> int:
    text = " ".join(_norm_text(n) for n in notes)
    return sum(1 for p in NOISE_PATTERNS if p in text)


def _capex_by_year(raw: dict[str, Any]) -> dict[str, float]:
    out: dict[str, float] = {}
    for year, data in (raw.get("capex_cashflow") or {}).items():
        if not isinstance(data, dict):
            continue
        candidates: list[float] = []
        for k, v in data.items():
            if not str(k).startswith("capex_"):
                continue
            try:
                if "thstrm" in str(k):
                    candidates.insert(0, float(v))
                else:
                    candidates.append(float(v))
            except Exception:
                pass
        if candidates:
            out[str(year)] = candidates[0]
    return out


def _metric_amount(raw: dict[str, Any], year: str, metric: str) -> float | None:
    rows = (((raw.get("financial_statement_facility_metrics") or {}).get(str(year)) or {}).get(metric)) or []
    if not isinstance(rows, list):
        return None
    for row in rows:
        values = row.get("values") or {}
        for k in ["thstrm_amount", "frmtrm_amount"]:
            if k in values:
                try:
                    return float(values[k])
                except Exception:
                    pass
    return None


def _growth_rate(vals: dict[str, float]) -> float | None:
    pairs = sorted((int(y), float(v)) for y, v in vals.items() if str(y).isdigit())
    if len(pairs) < 2 or pairs[0][1] == 0:
        return None
    return round((pairs[-1][1] - pairs[0][1]) / abs(pairs[0][1]) * 100, 2)


def _recent_growth_rate(vals: dict[str, float]) -> float | None:
    pairs = sorted((int(y), float(v)) for y, v in vals.items() if str(y).isdigit())
    if len(pairs) < 2 or pairs[-2][1] == 0:
        return None
    return round((pairs[-1][1] - pairs[-2][1]) / abs(pairs[-2][1]) * 100, 2)


def _avg_last_n(vals: dict[str, float], n: int = 3) -> float | None:
    pairs = sorted((int(y), float(v)) for y, v in vals.items() if str(y).isdigit())[-n:]
    if not pairs:
        return None
    return round(sum(v for _, v in pairs) / len(pairs), 2)


def _volatility(vals: dict[str, float]) -> float | None:
    data = [float(v) for _, v in sorted((int(y), float(v)) for y, v in vals.items() if str(y).isdigit())]
    if len(data) < 2:
        return None
    mean = sum(data) / len(data)
    if mean == 0:
        return None
    return round(statistics.pstdev(data) / abs(mean) * 100, 2)


def _capex_ratio_rows(raw: dict[str, Any], capex: dict[str, float]) -> dict[str, Any]:
    rows: dict[str, Any] = {}
    for y, amt in capex.items():
        revenue = _metric_amount(raw, y, "revenue")
        ppe = _metric_amount(raw, y, "ppe_total")
        rows[y] = {
            "capex_amount": amt,
            "revenue_amount": revenue,
            "ppe_amount": ppe,
            "capex_to_revenue_pct": round(amt / revenue * 100, 2) if revenue else None,
            "capex_to_ppe_pct": round(amt / ppe * 100, 2) if ppe else None,
        }
    return rows


def _find_raw_files(field: str, only: str | None = None) -> list[Path]:
    roots = [Path("data") / field]
    roots.extend([p for p in Path("data").glob("*") if p.is_dir() and p not in roots])
    files: list[Path] = []
    seen: set[str] = set()
    for root in roots:
        for p in root.glob("**/facility_leasing/intake/facility_leasing_raw.json"):
            key = str(p.resolve())
            if key in seen:
                continue
            seen.add(key)
            files.append(p)
    if only:
        filtered = []
        for p in files:
            manifest = _read_json(p.parent / "facility_leasing_intake_manifest.json")
            tokens = {str(manifest.get("company_dir") or ""), str(manifest.get("company") or ""), str(manifest.get("stock_code") or "")}
            if only in str(p) or only in tokens:
                filtered.append(p)
        return sorted(filtered)
    return sorted(files)


def _year_texts(year: str, raw: dict[str, Any]) -> dict[str, Any]:
    return {
        "facility": (raw.get("facility_notes") or {}).get(str(year), ""),
        "plan": (raw.get("facility_plan_notes") or {}).get(str(year), []),
        "property": (raw.get("property_asset_notes") or {}).get(str(year), []),
        "lease": (raw.get("lease_notes") or {}).get(str(year), ""),
        "lease_detail": (raw.get("lease_detail_notes") or {}).get(str(year), []),
    }


def _year_quality(year: str, raw: dict[str, Any]) -> dict[str, Any]:
    capex = _capex_by_year(raw)
    texts = _year_texts(year, raw)
    disclosures = (raw.get("facility_disclosures") or {}).get(str(year), [])
    disclosure_count = len(disclosures) if isinstance(disclosures, list) else 0

    facility_ok = _valid_note(texts["facility"], CAPEX_PLAN_KEYWORDS + sum(EQUIPMENT_TAG_KEYWORDS.values(), []))
    property_ok = _valid_note(texts["property"], PROPERTY_DETAIL_KEYWORDS)
    lease_ok = _valid_note(texts["lease"], LEASE_DETAIL_KEYWORDS) or _valid_note(texts["lease_detail"], LEASE_DETAIL_KEYWORDS)
    capex_ok = str(year) in capex
    tags = _detect_tags(texts["facility"], texts["plan"], texts["property"], texts["lease"], texts["lease_detail"])
    plan_signal = disclosure_count > 0 or _contains_any(_norm_text(texts["plan"]) + " " + _norm_text(texts["facility"]), CAPEX_PLAN_KEYWORDS)
    ownership_signal = _contains_any(_norm_text(texts), OWNERSHIP_INSURANCE_KEYWORDS)
    property_detail_signal = _contains_any(_norm_text(texts["property"]), PROPERTY_DETAIL_KEYWORDS)
    lease_detail_signal = _contains_any(_norm_text(texts["lease"]) + " " + _norm_text(texts["lease_detail"]), LEASE_DETAIL_KEYWORDS)
    noise = _noise_score(*texts.values())

    score = 0
    if capex_ok:
        score += 20
    if facility_ok:
        score += 15
    if property_ok:
        score += 20
    if lease_ok:
        score += 15
    if tags:
        score += 10
    if plan_signal:
        score += 10
    if ownership_signal:
        score += 5
    if property_detail_signal and lease_detail_signal:
        score += 5
    score -= min(noise * 3, 12)
    score = max(0, min(100, score))
    label = "PASS" if score >= 65 else "REVIEW" if score >= 40 else "FAIL"

    return {
        "year": str(year),
        "label": label,
        "score": round(score, 2),
        "capex_available": capex_ok,
        "capex_amount": capex.get(str(year)),
        "facility_note_available": facility_ok,
        "property_asset_note_available": property_ok,
        "lease_note_available": lease_ok,
        "facility_disclosure_count": disclosure_count,
        "equipment_tags": "|".join(tags),
        "capex_plan_signal": plan_signal,
        "property_detail_signal": property_detail_signal,
        "lease_detail_signal": lease_detail_signal,
        "ownership_or_insurance_signal": ownership_signal,
        "noise_score": noise,
    }


def _build_row(raw_path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    raw = _read_json(raw_path)
    manifest = _read_json(raw_path.parent / "facility_leasing_intake_manifest.json")
    years = [str(y) for y in manifest.get("years") or sorted(set((raw.get("facility_notes") or {}).keys()) | set((raw.get("lease_notes") or {}).keys()) | set((raw.get("capex_cashflow") or {}).keys()))]
    year_rows = [_year_quality(y, raw) for y in years]
    pass_years = [r["year"] for r in year_rows if r["label"] == "PASS"]
    review_years = [r["year"] for r in year_rows if r["label"] == "REVIEW"]
    fail_years = [r["year"] for r in year_rows if r["label"] == "FAIL"]
    capex = _capex_by_year(raw)
    ratios = _capex_ratio_rows(raw, capex)
    tags = sorted({tag for r in year_rows for tag in str(r.get("equipment_tags") or "").split("|") if tag})
    growth = _growth_rate(capex)
    recent_growth = _recent_growth_rate(capex)
    avg3 = _avg_last_n(capex, 3)
    vol = _volatility(capex)
    avg_score = round(sum(r["score"] for r in year_rows) / len(year_rows), 2) if year_rows else 0.0

    issue_flags = []
    if fail_years:
        issue_flags.append("YEAR_QUALITY_FAIL_EXISTS")
    if not tags:
        issue_flags.append("NO_EQUIPMENT_TAGS")
    if growth is None:
        issue_flags.append("CAPEX_GROWTH_UNAVAILABLE")
    if not any(r["facility_disclosure_count"] for r in year_rows):
        issue_flags.append("NO_FACILITY_DISCLOSURE_FOUND")
    if not any(r["property_detail_signal"] for r in year_rows):
        issue_flags.append("PROPERTY_ASSET_DETAIL_WEAK")
    if not any(r["lease_detail_signal"] for r in year_rows):
        issue_flags.append("LEASE_DETAIL_WEAK")

    status = "PASS" if avg_score >= 70 and not fail_years else "REVIEW_REQUIRED" if avg_score >= 40 else "FAIL"
    row = {
        "company_dir": manifest.get("company_dir", raw_path.parts[-5] if len(raw_path.parts) >= 5 else ""),
        "company": manifest.get("company", ""),
        "stock_code": manifest.get("stock_code", ""),
        "field": manifest.get("field", DEFAULT_FIELD),
        "status": status,
        "quality_score": avg_score,
        "years_total": len(year_rows),
        "pass_years": "|".join(pass_years),
        "review_years": "|".join(review_years),
        "fail_years": "|".join(fail_years),
        "capex_years": "|".join(sorted(capex.keys())),
        "capex_growth_rate_pct": growth,
        "recent_capex_growth_rate_pct": recent_growth,
        "capex_3y_average": avg3,
        "capex_volatility_pct": vol,
        "capex_ratio_years": "|".join(sorted(ratios.keys())),
        "facility_disclosure_years": "|".join([r["year"] for r in year_rows if r["facility_disclosure_count"]]),
        "facility_note_years": "|".join([r["year"] for r in year_rows if r["facility_note_available"]]),
        "property_asset_note_years": "|".join([r["year"] for r in year_rows if r["property_asset_note_available"]]),
        "lease_note_years": "|".join([r["year"] for r in year_rows if r["lease_note_available"]]),
        "equipment_tags": "|".join(tags),
        "external_price_reference_status": raw.get("external_price_reference_status", "G2B_EXCLUDED_BY_DESIGN_DART_PROXY_USED"),
        "issue_flags": "|".join(issue_flags),
        "raw_json": rel_project_path(raw_path),
        "manifest_json": rel_project_path(raw_path.parent / "facility_leasing_intake_manifest.json"),
    }
    detail = {"row": row, "year_quality": year_rows, "capex_ratios_by_year": ratios, "raw_json": rel_project_path(raw_path)}
    return row, detail


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    cols = [
        "company_dir", "company", "stock_code", "field", "status", "quality_score", "years_total",
        "pass_years", "review_years", "fail_years", "capex_years", "capex_growth_rate_pct",
        "recent_capex_growth_rate_pct", "capex_3y_average", "capex_volatility_pct", "capex_ratio_years",
        "facility_disclosure_years", "facility_note_years", "property_asset_note_years", "lease_note_years",
        "equipment_tags", "external_price_reference_status", "issue_flags", "raw_json", "manifest_json",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in cols})


def run_quality_check(field: str = DEFAULT_FIELD, only: str | None = None) -> dict[str, Any]:
    raw_files = _find_raw_files(field, only=only)
    print(f"[Facility & Leasing Quality] field={field}")
    print(f"[Facility & Leasing Quality] raw_files_found={len(raw_files)}")
    rows: list[dict[str, Any]] = []
    details: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for p in raw_files:
        try:
            row, detail = _build_row(p)
            rows.append(row)
            details.append(detail)
            print(f"[QC] {row.get('company')}: {row.get('status')} score={row.get('quality_score')}")
        except Exception as exc:
            errors.append({"raw_json": rel_project_path(p), "error": str(exc)})
            print(f"[QC-ERROR] {p}: {exc}")

    out_root = canonical_output_field_root(field, create=True)
    out_dir = out_root / "_sector_common" / "facility_leasing"
    suffix = f"__only_{only}" if only else ""
    json_path = out_dir / f"facility_leasing_quality_summary{suffix}.json"
    csv_path = out_dir / f"facility_leasing_quality_summary{suffix}.csv"
    details_path = out_dir / f"facility_leasing_quality_details{suffix}.json"
    payload = {
        "intake": "facility_leasing_intake",
        "status": "FACILITY_LEASING_QUALITY_READY" if not errors else "FACILITY_LEASING_QUALITY_PARTIAL",
        "created_at": _now(),
        "field": field,
        "filter_only": only or "",
        "raw_files_found": len(raw_files),
        "row_count": len(rows),
        "error_count": len(errors),
        "methodology_mode": "DART_ONLY_G2B_EXCLUDED",
        "label_counts": {label: sum(1 for r in rows if r.get("status") == label) for label in ["PASS", "REVIEW_REQUIRED", "FAIL"]},
        "rows": rows,
        "errors": errors,
        "output_files": {
            "summary_json": rel_project_path(json_path),
            "summary_csv": rel_project_path(csv_path),
            "details_json": rel_project_path(details_path),
        },
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    details_path.write_text(json.dumps({"details": details}, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_csv(csv_path, rows)
    print("=" * 100)
    print(f"[Facility & Leasing Quality] status={payload['status']}")
    print(f"[Facility & Leasing Quality] rows={len(rows)} errors={len(errors)}")
    print(f"[Facility & Leasing Quality] summary={rel_project_path(json_path)}")
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check Facility & Leasing intake quality.")
    parser.add_argument("--field", default=DEFAULT_FIELD)
    parser.add_argument("--only", default=None)
    args = parser.parse_args(argv)
    run_quality_check(field=args.field, only=args.only)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
