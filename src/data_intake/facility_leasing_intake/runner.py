# -*- coding: utf-8 -*-
from __future__ import annotations

"""Facility & Leasing Intake Runner.

최신 JB 11-lane intake 구조에 맞춘 DART-only 설비금융·리스 데이터 수집기입니다.
기존 산출물 복원 없이 실행 시 기업별 intake 데이터를 새로 생성합니다.
"""

import argparse
import csv
import json
import math
import os
import re
import sys
import zipfile
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any, Sequence

try:
    from dotenv import load_dotenv  # type: ignore
    load_dotenv()
except Exception:
    pass

try:
    import requests  # type: ignore
except Exception:  # pragma: no cover
    requests = None  # type: ignore

try:
    import pandas as pd  # type: ignore
except Exception:  # pragma: no cover
    pd = None  # type: ignore

try:
    from common.data_paths import company_agent_dir, field_dir, normalize_field_name, KNOWN_COMPANY_DIR_TO_NAME
except Exception:  # pragma: no cover
    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")
    def field_dir(field: str | None = None, *, create: bool = True) -> Path:
        p = Path.cwd() / "data" / normalize_field_name(field, "반도체")
        if create: p.mkdir(parents=True, exist_ok=True)
        return p
    KNOWN_COMPANY_DIR_TO_NAME = {}
    def company_agent_dir(value: Any, agent: str, *, create: bool = True) -> Path:
        p = field_dir("반도체", create=True) / str(value) / agent
        if create: p.mkdir(parents=True, exist_ok=True)
        return p

AGENT_NAME = "facility_leasing"
INTAKE_NAME = "facility_leasing_intake"
DISPLAY_NAME = "Facility & Leasing"
DEFAULT_YEARS = [2021, 2022, 2023, 2024, 2025, 2026]

DATA_OWNERSHIP = [
    "CAPEX 집행액, 최근 CAPEX 증가율, CAPEX 변동성",
    "유형자산·기계장치·건설중인자산·감가상각·손상·처분 evidence",
    "리스 사용권자산, 리스부채, 리스료, 리스 만기 및 계약조건 evidence",
    "설비투자/유형자산 취득 수시공시 후보",
    "장비 범용성·잔존가치·담보/보험/소유권 회수가능성 proxy",
]

FACILITY_DISCLOSURE_KEYWORDS = [
    "신규시설투자", "신규시설투자등", "시설투자", "설비투자", "투자판단", "주요경영사항",
    "유형자산 취득", "유형자산취득", "유형자산 양수", "유형자산양수", "공장", "증설", "생산능력", "CAPEX",
]
FACILITY_KEYWORDS = [
    "생산설비", "생산능력", "공장", "장비", "기계장치", "클린룸", "반도체장비", "설비의 신설", "설비도입",
    "신설", "매입 계획", "증설", "패키징", "검사장비", "테스트", "프로브", "웨이퍼",
]
PROPERTY_ASSET_KEYWORDS = [
    "유형자산", "기계장치", "건설중인자산", "건설중인 자산", "토지", "건물", "구축물", "공구와기구", "비품", "차량운반구",
    "취득", "처분", "감가상각", "감가상각누계액", "손상차손", "대체", "기말 장부금액", "장부금액",
]
LEASE_KEYWORDS = [
    "리스", "금융리스", "운용리스", "사용권자산", "사용권 자산", "리스부채", "리스 부채", "유동리스부채", "비유동리스부채",
    "리스료", "리스부채 이자비용", "단기리스", "소액자산리스", "만기분석", "연장선택권", "해지선택권",
]
OWNERSHIP_INSURANCE_KEYWORDS = ["소유권", "보험", "화재보험", "재산종합보험", "담보", "질권", "저당권", "담보권", "소유", "취득"]

FS_ACCOUNT_KEYWORDS = {
    "revenue": ["매출액", "수익(매출액)", "영업수익"],
    "ppe_total": ["유형자산"],
    "machinery": ["기계장치"],
    "construction_in_progress": ["건설중인자산", "건설중인 자산"],
    "right_of_use_asset": ["사용권자산", "사용권 자산"],
    "lease_liability": ["리스부채", "리스 부채"],
    "depreciation": ["감가상각비", "감가상각"],
    "accumulated_depreciation": ["감가상각누계액"],
    "impairment_loss": ["손상차손", "유형자산손상차손"],
    "disposal": ["처분", "유형자산처분"],
}

REPORT_CODE_BY_YEAR = {2026: "11013"}
REPORT_NAME_BY_CODE = {"11011": "사업보고서", "11013": "1분기보고서", "11012": "반기보고서", "11014": "3분기보고서"}


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(_project_root().resolve())).replace("\\", "/")
    except Exception:
        return str(path).replace("\\", "/")


def _api_key() -> str:
    return (
        os.getenv("DART_API_KEY")
        or os.getenv("OPEN_DART_API_KEY")
        or os.getenv("OPENDART_API_KEY")
        or os.getenv("OPEN_DART_CRTFC_KEY")
        or ""
    ).strip()


def _clean_text(text: Any) -> str:
    clean = re.sub(r"<[^>]+>", " ", str(text or ""))
    clean = clean.replace("&cr;", " ").replace("&nbsp;", " ").replace("\r", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", clean).strip()


def _to_number(value: Any) -> float | None:
    if value is None:
        return None
    s = str(value).strip()
    if not s or s.lower() in {"-", "--", "n/a", "nan", "none"}:
        return None
    negative = s.startswith("(") and s.endswith(")")
    s = s.replace(",", "").replace(" ", "").replace("(", "").replace(")", "")
    s = s.replace("△", "-").replace("▲", "-")
    try:
        val = float(s)
        if not math.isfinite(val):
            return None
        return -abs(val) if negative else val
    except Exception:
        return None


def _amount_fields(item: dict[str, Any]) -> dict[str, float]:
    out: dict[str, float] = {}
    for key in [
        "thstrm_amount", "frmtrm_amount", "bfefrmtrm_amount",
        "thstrm_add_amount", "thstrm_decrease_amount", "frmtrm_add_amount", "frmtrm_decrease_amount",
    ]:
        num = _to_number(item.get(key))
        if num is not None:
            out[key] = num
    return out


def _read_corp_codes() -> list[dict[str, str]]:
    path = _project_root() / "data" / "_global_common" / "corp_codes.csv"
    if not path.exists():
        return []
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            with path.open("r", encoding=enc, newline="") as f:
                return [dict(r) for r in csv.DictReader(f)]
        except UnicodeDecodeError:
            continue
        except Exception:
            return []
    return []


def _resolve_stock_code(company_dir: str | None, company: str | None, stock_code: str | None) -> str | None:
    raw = str(stock_code or "").strip()
    if raw:
        return raw.zfill(6) if raw.isdigit() else raw
    for row in _read_corp_codes():
        nm = str(row.get("corp_name") or row.get("company") or "").strip()
        code = str(row.get("stock_code") or "").strip()
        if code and (nm == str(company or "").strip() or nm == str(company_dir or "").strip()):
            return code.zfill(6) if code.isdigit() else code
    try:
        from common.universe_targets import load_universe_targets  # type: ignore
        for t in load_universe_targets("반도체", strict_count=None):
            if str(getattr(t, "company", "")) == str(company or "") or str(getattr(t, "company_dir", "")) == str(company_dir or ""):
                tk = str(getattr(t, "ticker", "") or "").strip()
                return tk.zfill(6) if tk.isdigit() else tk
    except Exception:
        pass
    return None


def _get_corp_code(stock_code: str | None, api_key: str, company: str | None = None) -> str | None:
    if not stock_code:
        return None
    s = str(stock_code).zfill(6)
    for row in _read_corp_codes():
        if str(row.get("stock_code") or "").zfill(6) == s:
            cc = str(row.get("corp_code") or "").strip()
            if cc:
                return cc.zfill(8) if cc.isdigit() else cc
    if requests is None or not api_key:
        return None
    try:
        r = requests.get("https://opendart.fss.or.kr/api/company.json", params={"crtfc_key": api_key, "stock_code": s}, timeout=10)
        data = r.json()
        if data.get("status") == "000":
            return data.get("corp_code")
    except Exception:
        pass
    return None


def _report_code_for_year(year: int) -> str:
    return REPORT_CODE_BY_YEAR.get(int(year), "11011")


def _report_name_for_year(year: int) -> str:
    return REPORT_NAME_BY_CODE.get(_report_code_for_year(year), _report_code_for_year(year))


def _get_report_rcept_no(api_key: str, corp_code: str, year: int) -> str | None:
    if requests is None:
        return None
    detail = "A001" if _report_code_for_year(year) == "11011" else "A003"
    try:
        r = requests.get(
            "https://opendart.fss.or.kr/api/list.json",
            params={
                "crtfc_key": api_key,
                "corp_code": corp_code,
                "bgn_de": f"{year}0101",
                "end_de": f"{year}1231",
                "pblntf_ty": "A",
                "pblntf_detail_ty": detail,
                "page_count": 30,
            },
            timeout=12,
        )
        data = r.json()
        items = data.get("list", []) if data.get("status") == "000" else []
        if items:
            return str(items[-1].get("rcept_no") or "") or None
    except Exception:
        return None
    return None


def _fetch_fnltt_all(api_key: str, corp_code: str, year: int, fs_div: str = "CFS") -> list[dict[str, Any]]:
    if requests is None:
        return []
    try:
        r = requests.get(
            "https://opendart.fss.or.kr/api/fnlttSinglAcntAll.json",
            params={
                "crtfc_key": api_key,
                "corp_code": corp_code,
                "bsns_year": str(year),
                "reprt_code": _report_code_for_year(year),
                "fs_div": fs_div,
            },
            timeout=18,
        )
        data = r.json()
        if data.get("status") != "000":
            return []
        return data.get("list", []) or []
    except Exception:
        return []


def _get_cashflow_capex(api_key: str, corp_code: str, year: int) -> dict[str, Any]:
    items = _fetch_fnltt_all(api_key, corp_code, year, "CFS") or _fetch_fnltt_all(api_key, corp_code, year, "OFS")
    result: dict[str, Any] = {}
    for item in items:
        nm = str(item.get("account_nm", ""))
        if any(kw in nm for kw in ["유형자산의 취득", "유형자산 취득", "유형자산의취득", "설비자산"]):
            result = {
                "account_nm": nm,
                "sj_nm": item.get("sj_nm"),
                "sj_div": item.get("sj_div"),
                "source_report": _report_name_for_year(year),
                "source_api": "opendart_fnlttSinglAcntAll",
            }
            result.update(_amount_fields(item))
            break
    return result


def _get_fs_metrics(api_key: str, corp_code: str, year: int) -> dict[str, list[dict[str, Any]]]:
    items = _fetch_fnltt_all(api_key, corp_code, year, "CFS") or _fetch_fnltt_all(api_key, corp_code, year, "OFS")
    metrics: dict[str, list[dict[str, Any]]] = {k: [] for k in FS_ACCOUNT_KEYWORDS}
    for item in items:
        nm = str(item.get("account_nm") or "")
        if not nm:
            continue
        for metric, kws in FS_ACCOUNT_KEYWORDS.items():
            if any(kw in nm for kw in kws):
                values = _amount_fields(item)
                if values:
                    metrics[metric].append({
                        "metric": metric,
                        "account_nm": nm,
                        "sj_nm": item.get("sj_nm"),
                        "sj_div": item.get("sj_div"),
                        "source_report": _report_name_for_year(year),
                        "source_api": "opendart_fnlttSinglAcntAll",
                        "values": values,
                    })
    return {k: v for k, v in metrics.items() if v}


def _get_facility_disclosures(api_key: str, corp_code: str, year: int) -> list[dict[str, Any]]:
    if requests is None:
        return []
    try:
        r = requests.get(
            "https://opendart.fss.or.kr/api/list.json",
            params={
                "crtfc_key": api_key,
                "corp_code": corp_code,
                "bgn_de": f"{year}0101",
                "end_de": f"{year}1231",
                "pblntf_ty": "B",
                "page_count": 100,
            },
            timeout=12,
        )
        data = r.json()
        if data.get("status") != "000":
            return []
        out: list[dict[str, Any]] = []
        for item in data.get("list", []) or []:
            report_nm = str(item.get("report_nm") or "")
            matched = [kw for kw in FACILITY_DISCLOSURE_KEYWORDS if kw in report_nm]
            if matched:
                out.append({
                    "rcept_no": item.get("rcept_no"),
                    "rcept_dt": item.get("rcept_dt"),
                    "report_nm": report_nm,
                    "corp_name": item.get("corp_name"),
                    "matched_keywords": matched,
                    "source_api": "opendart_list_B",
                })
        return out
    except Exception:
        return []


def _download_zip_text(api_key: str, rcept_no: str) -> str | None:
    if requests is None:
        return None
    try:
        r = requests.get("https://opendart.fss.or.kr/api/document.xml", params={"crtfc_key": api_key, "rcept_no": rcept_no}, timeout=30)
        if r.status_code != 200:
            return None
        with zipfile.ZipFile(BytesIO(r.content)) as zf:
            xml_files = sorted([n for n in zf.namelist() if n.endswith(".xml")], key=lambda n: zf.getinfo(n).file_size, reverse=True)
            if not xml_files:
                return None
            raw = zf.read(xml_files[0])
            for enc in ("utf-8", "cp949", "euc-kr"):
                try:
                    return raw.decode(enc)
                except UnicodeDecodeError:
                    continue
    except Exception:
        return None
    return None


def _extract_note_sections(text: str, keywords: list[str], max_sections: int = 5, max_chars: int = 2200) -> list[str]:
    clean = _clean_text(text)
    sections: list[str] = []
    seen: set[str] = set()
    for kw in keywords:
        start = 0
        while len(sections) < max_sections:
            idx = clean.find(kw, start)
            if idx == -1:
                break
            chunk = clean[max(0, idx - 160): min(len(clean), idx + max_chars)].strip()
            sig = re.sub(r"\d", "0", chunk[:500])
            if sig not in seen and len(chunk) >= 80:
                seen.add(sig)
                sections.append(chunk)
            start = idx + len(kw)
    return sections


def _collect(api_key: str, corp_code: str, years: list[int]) -> dict[str, Any]:
    raw: dict[str, Any] = {
        "capex_cashflow": {},
        "financial_statement_facility_metrics": {},
        "facility_disclosures": {},
        "facility_notes": {},
        "facility_plan_notes": {},
        "property_asset_notes": {},
        "lease_notes": {},
        "lease_detail_notes": {},
        "methodology_references": [
            "Sharpe_Nguyen_1995_Capital_Market_Imperfections_and_Incentive_to_Lease",
            "Smith_Wakeman_1985_Determinants_of_Corporate_Leasing_Policy",
            "Eisfeldt_Rampini_2009_Leasing_Ability_to_Repossess_and_Debt_Capacity",
            "Gavazza_2011_Trading_Frictions_in_Real_Asset_Markets",
        ],
        "collection_errors": [],
        "external_price_reference_status": "G2B_EXCLUDED_BY_DESIGN_DART_PROXY_USED",
    }
    for year in years:
        y = str(year)
        capex = _get_cashflow_capex(api_key, corp_code, year)
        if capex:
            raw["capex_cashflow"][y] = capex
        else:
            raw["collection_errors"].append(f"{year}: CAPEX 현금흐름 없음")
        fs = _get_fs_metrics(api_key, corp_code, year)
        if fs:
            raw["financial_statement_facility_metrics"][y] = fs
        else:
            raw["collection_errors"].append(f"{year}: 설비/리스 계정 후보 없음")
        raw["facility_disclosures"][y] = _get_facility_disclosures(api_key, corp_code, year)
        rcept_no = _get_report_rcept_no(api_key, corp_code, year)
        if not rcept_no:
            raw["collection_errors"].append(f"{year}: {_report_name_for_year(year)} 접수번호 없음")
            continue
        text = _download_zip_text(api_key, rcept_no)
        if not text:
            raw["collection_errors"].append(f"{year}: 보고서 원문 다운로드 실패")
            continue
        raw["facility_notes"][y] = _extract_note_sections(text, FACILITY_KEYWORDS, max_sections=3)
        raw["facility_plan_notes"][y] = _extract_note_sections(text, [*FACILITY_DISCLOSURE_KEYWORDS, *FACILITY_KEYWORDS], max_sections=5)
        raw["property_asset_notes"][y] = _extract_note_sections(text, PROPERTY_ASSET_KEYWORDS, max_sections=6)
        raw["lease_notes"][y] = _extract_note_sections(text, LEASE_KEYWORDS, max_sections=5)
        raw["lease_detail_notes"][y] = _extract_note_sections(text, LEASE_KEYWORDS + OWNERSHIP_INSURANCE_KEYWORDS, max_sections=5)
    return raw


def _capex_by_year(raw: dict[str, Any]) -> dict[str, float]:
    out: dict[str, float] = {}
    for year, data in (raw.get("capex_cashflow") or {}).items():
        if not isinstance(data, dict):
            continue
        val = data.get("thstrm_amount")
        if val is None:
            vals = [v for k, v in data.items() if str(k).endswith("amount") and isinstance(v, (int, float))]
            val = vals[0] if vals else None
        if isinstance(val, (int, float)):
            out[str(year)] = float(val)
    return out


def _metric_current_amount(raw: dict[str, Any], year: str, metric: str) -> float | None:
    rows = (((raw.get("financial_statement_facility_metrics") or {}).get(str(year)) or {}).get(metric)) or []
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


def _average_last_n(vals: dict[str, float], n: int = 3) -> float | None:
    pairs = sorted((int(y), float(v)) for y, v in vals.items() if str(y).isdigit())[-n:]
    if not pairs:
        return None
    return round(sum(v for _, v in pairs) / len(pairs), 2)


def _volatility(vals: dict[str, float]) -> float | None:
    pairs = [float(v) for _, v in sorted((int(y), float(v)) for y, v in vals.items() if str(y).isdigit())]
    if len(pairs) < 2:
        return None
    mean = sum(pairs) / len(pairs)
    if mean == 0:
        return None
    variance = sum((v - mean) ** 2 for v in pairs) / len(pairs)
    return round(math.sqrt(variance) / abs(mean) * 100, 2)


def _normalize(raw: dict[str, Any]) -> dict[str, Any]:
    capex = _capex_by_year(raw)
    ratios: dict[str, Any] = {}
    for y, amount in capex.items():
        revenue = _metric_current_amount(raw, y, "revenue")
        ppe = _metric_current_amount(raw, y, "ppe_total")
        ratios[y] = {
            "capex_amount": amount,
            "revenue_amount": revenue,
            "ppe_amount": ppe,
            "capex_to_revenue_pct": round(amount / revenue * 100, 2) if revenue else None,
            "capex_to_ppe_pct": round(amount / ppe * 100, 2) if ppe else None,
        }
    facility_note_available = {y: bool(v) for y, v in (raw.get("facility_notes") or {}).items()}
    property_note_available = {y: bool(v) for y, v in (raw.get("property_asset_notes") or {}).items()}
    lease_note_available = {y: bool(v) for y, v in (raw.get("lease_notes") or {}).items()}
    disclosure_count = {y: len(v or []) for y, v in (raw.get("facility_disclosures") or {}).items()}
    years_attempted = len(set(str(y) for y in list(raw.get("facility_notes", {}).keys()) + list(raw.get("capex_cashflow", {}).keys()) + list(raw.get("financial_statement_facility_metrics", {}).keys())))
    facility_found = sum(1 for v in facility_note_available.values() if v)
    return {
        "capex_by_year": capex,
        "capex_metrics": {
            "capex_growth_rate_pct": _growth_rate(capex),
            "recent_capex_growth_rate_pct": _recent_growth_rate(capex),
            "capex_3y_average": _average_last_n(capex),
            "capex_volatility_pct": _volatility(capex),
            "ratios_by_year": ratios,
        },
        "facility_disclosures_count": disclosure_count,
        "facility_note_available": facility_note_available,
        "property_asset_note_available": property_note_available,
        "lease_note_available": lease_note_available,
        "external_price_reference_status": raw.get("external_price_reference_status", "G2B_EXCLUDED_BY_DESIGN_DART_PROXY_USED"),
        "data_quality": {
            "years_attempted": years_attempted,
            "facility_notes_found": facility_found,
            "capex_years": len(capex),
            "coverage_ratio": round(facility_found / years_attempted, 2) if years_attempted else 0.0,
            "collection_error_count": len(raw.get("collection_errors") or []),
        },
    }


def _validate(normalized: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    dq = normalized.get("data_quality") or {}
    if dq.get("coverage_ratio", 0) < 0.5:
        issues.append(f"설비 주석 수집률 낮음: {dq.get('coverage_ratio')}")
    if not normalized.get("capex_by_year"):
        issues.append("CAPEX 집행액 미수집: DART 현금흐름표 확인 필요")
    if not any((normalized.get("lease_note_available") or {}).values()):
        issues.append("리스 주석 미수집: 사용권자산/리스부채 주석 확인 필요")
    if not any((normalized.get("property_asset_note_available") or {}).values()):
        issues.append("유형자산 세부 주석 미수집: 기계장치/건설중인자산/감가상각 주석 확인 필요")
    return issues


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cols: list[str] = []
    for row in rows:
        for k in row.keys():
            if k not in cols:
                cols.append(k)
    if not cols:
        cols = ["company", "stock_code", "source_status"]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in cols})


def _preview_csv(label: str, path: Path) -> None:
    print(f"[{label}] 저장 완료: {path}")
    try:
        if pd is not None:
            df = pd.read_csv(path, dtype=str).fillna("")
            print(df.tail(5))
            print(f"[5 rows x {len(df.columns)} columns]")
            return
    except Exception:
        pass
    try:
        with path.open("r", encoding="utf-8-sig") as f:
            lines = f.readlines()[-6:]
        for line in lines:
            print(line.rstrip())
    except Exception:
        pass


def _capex_rows(company: str, stock_code: str | None, raw: dict[str, Any], normalized: dict[str, Any]) -> list[dict[str, Any]]:
    ratios = ((normalized.get("capex_metrics") or {}).get("ratios_by_year") or {})
    rows: list[dict[str, Any]] = []
    years = sorted(set(list((raw.get("capex_cashflow") or {}).keys()) + list(ratios.keys())))
    for y in years:
        capex_raw = (raw.get("capex_cashflow") or {}).get(y) or {}
        ratio = ratios.get(y) or {}
        rows.append({
            "company": company,
            "stock_code": stock_code or "",
            "year": y,
            "capex_amount": ratio.get("capex_amount", capex_raw.get("thstrm_amount", "")),
            "revenue_amount": ratio.get("revenue_amount", ""),
            "ppe_amount": ratio.get("ppe_amount", ""),
            "capex_to_revenue_pct": ratio.get("capex_to_revenue_pct", ""),
            "capex_to_ppe_pct": ratio.get("capex_to_ppe_pct", ""),
            "source_account": capex_raw.get("account_nm", ""),
            "source_report": capex_raw.get("source_report", _report_name_for_year(int(y)) if str(y).isdigit() else ""),
            "source_api": capex_raw.get("source_api", "opendart_fnlttSinglAcntAll"),
            "source_status": "FOUND" if capex_raw else "NO_CAPEX_ACCOUNT_FOUND",
        })
    return rows


def _asset_lease_rows(company: str, stock_code: str | None, raw: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for y, metrics in (raw.get("financial_statement_facility_metrics") or {}).items():
        if not isinstance(metrics, dict):
            continue
        for metric, items in metrics.items():
            for item in items or []:
                values = item.get("values") or {}
                rows.append({
                    "company": company,
                    "stock_code": stock_code or "",
                    "year": y,
                    "metric": metric,
                    "account_nm": item.get("account_nm", ""),
                    "sj_nm": item.get("sj_nm", ""),
                    "sj_div": item.get("sj_div", ""),
                    "thstrm_amount": values.get("thstrm_amount", ""),
                    "frmtrm_amount": values.get("frmtrm_amount", ""),
                    "bfefrmtrm_amount": values.get("bfefrmtrm_amount", ""),
                    "source_report": item.get("source_report", _report_name_for_year(int(y)) if str(y).isdigit() else ""),
                    "source_api": item.get("source_api", "opendart_fnlttSinglAcntAll"),
                    "source_status": "FOUND",
                })
    return rows


def _source_event_rows(company: str, stock_code: str | None, raw: dict[str, Any], years: list[int], skip_reason: str | None = None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if skip_reason:
        for y in years:
            rows.append({
                "company": company, "stock_code": stock_code or "", "year": y,
                "source_type": "SYSTEM", "category": "facility_leasing_intake_skip", "source_status": "SKIPPED",
                "matched_keywords": "", "report_nm": "", "rcept_no": "", "excerpt": skip_reason,
            })
        return rows
    for y, items in (raw.get("facility_disclosures") or {}).items():
        for item in items or []:
            rows.append({
                "company": company, "stock_code": stock_code or "", "year": y,
                "source_type": "DART_DISCLOSURE", "category": "facility_invest_disclosure",
                "source_status": "FOUND", "matched_keywords": "|".join(item.get("matched_keywords") or []),
                "report_nm": item.get("report_nm", ""), "rcept_no": item.get("rcept_no", ""), "rcept_dt": item.get("rcept_dt", ""), "excerpt": "",
            })
    note_groups = [
        ("facility_notes", "DART_REPORT_NOTE", "facility_note"),
        ("facility_plan_notes", "DART_REPORT_NOTE", "facility_plan_note"),
        ("property_asset_notes", "DART_REPORT_NOTE", "property_asset_note"),
        ("lease_notes", "DART_REPORT_NOTE", "lease_note"),
        ("lease_detail_notes", "DART_REPORT_NOTE", "lease_detail_note"),
    ]
    for group, source_type, category in note_groups:
        for y, items in (raw.get(group) or {}).items():
            for text in items or []:
                rows.append({
                    "company": company, "stock_code": stock_code or "", "year": y,
                    "source_type": source_type, "category": category, "source_status": "FOUND",
                    "matched_keywords": "|".join([kw for kw in FACILITY_KEYWORDS + PROPERTY_ASSET_KEYWORDS + LEASE_KEYWORDS if kw in str(text)][:10]),
                    "report_nm": _report_name_for_year(int(y)) if str(y).isdigit() else "", "rcept_no": "", "excerpt": _clean_text(text)[:900],
                })
    for err in raw.get("collection_errors") or []:
        yy = str(err).split(":", 1)[0]
        rows.append({
            "company": company, "stock_code": stock_code or "", "year": yy,
            "source_type": "COLLECTION_LOG", "category": "collection_gap", "source_status": "NO_SOURCE_FOUND",
            "matched_keywords": "", "report_nm": "", "rcept_no": "", "excerpt": str(err),
        })
    return rows


def _find_router_context(field: str, company_dir: str, company: str) -> tuple[str, dict[str, Any]]:
    root = field_dir(field, create=True)
    candidates = [
        root / company / "jb_affiliate_router" / "jb_affiliate_routing_context.json",
        root / company_dir / "jb_affiliate_router" / "jb_affiliate_routing_context.json",
        root / company / "jb_business" / "jb_affiliate_routing_context.json",
        root / company_dir / "jb_business" / "jb_affiliate_routing_context.json",
    ]
    for path in candidates:
        if path.exists():
            try:
                return str(path), json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                return str(path), {}
    return "", {}


def _build_router_bridge(field: str, company_dir: str, company: str) -> dict[str, Any]:
    path, ctx = _find_router_context(field, company_dir, company)
    primary_role = ctx.get("primary_role") or ctx.get("deal_role") or "UNKNOWN"
    primary_affiliates = ctx.get("primary_affiliates") or ctx.get("recommended_affiliates") or []
    if isinstance(primary_affiliates, str):
        primary_affiliates = [primary_affiliates]
    return {
        "bridge_version": "facility_leasing_router_bridge_v1.0",
        "upstream_router_status": "FOUND" if path else "MISSING",
        "upstream_router_path": _rel(Path(path)) if path else "",
        "primary_role": primary_role,
        "primary_affiliates": primary_affiliates,
        "facility_leasing_relevance": "PRIMARY" if "R2" in str(primary_role) or "JB우리캐피탈" in "|".join(map(str, primary_affiliates)) else "SUPPORTING",
        "output_scope": "evidence_only__no_final_approval_label",
        "required_evidence_focus": ["CAPEX", "PPE", "machinery", "construction_in_progress", "right_of_use_asset", "lease_liability", "facility_disclosure"],
    }


def _save_all(*, company_dir: str, company: str, field: str, stock_code: str | None, years: list[int], raw: dict[str, Any], normalized: dict[str, Any], issues: list[str], status: str, skip_reason: str | None = None) -> dict[str, Any]:
    out_dir = company_agent_dir(company_dir, AGENT_NAME, create=True) / "intake"
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_path = out_dir / "facility_leasing_raw.json"
    manifest_path = out_dir / "facility_leasing_intake_manifest.json"
    events_path = out_dir / "facility_leasing_source_events.csv"
    capex_path = out_dir / "facility_leasing_capex_metrics.csv"
    assets_path = out_dir / "facility_leasing_asset_lease_metrics.csv"
    source_map_path = out_dir / "facility_leasing_source_map.json"

    raw_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    events = _source_event_rows(company, stock_code, raw, years, skip_reason=skip_reason)
    capex_rows = _capex_rows(company, stock_code, raw, normalized) or [{"company": company, "stock_code": stock_code or "", "source_status": "NO_CAPEX_ACCOUNT_FOUND"}]
    asset_rows = _asset_lease_rows(company, stock_code, raw) or [{"company": company, "stock_code": stock_code or "", "source_status": "NO_ASSET_LEASE_ACCOUNT_FOUND"}]
    _write_csv(events_path, events)
    _write_csv(capex_path, capex_rows)
    _write_csv(assets_path, asset_rows)

    source_map = {
        "intake": INTAKE_NAME,
        "created_at": _now(),
        "official_sources": [
            {"name": "OpenDART fnlttSinglAcntAll", "purpose": "CAPEX/PPE/lease accounting candidates"},
            {"name": "OpenDART list.json", "purpose": "facility investment and acquisition disclosure candidates"},
            {"name": "OpenDART document.xml", "purpose": "annual/quarterly report note snippets"},
        ],
        "excluded_sources": [{"name": "G2B/나라장터", "status": "EXCLUDED_BY_DESIGN", "reason": "facility price reference is not required at intake stage"}],
    }
    source_map_path.write_text(json.dumps(source_map, ensure_ascii=False, indent=2), encoding="utf-8")

    router_bridge = _build_router_bridge(field, company_dir, company)
    manifest = {
        "agent": AGENT_NAME,
        "intake": INTAKE_NAME,
        "display_name": DISPLAY_NAME,
        "status": status,
        "created_at": _now(),
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "stock_code": stock_code,
        "years": years,
        "collection_mode": "dart_api_without_g2b",
        "data_ownership": DATA_OWNERSHIP,
        "upstream_jb_affiliate_router": router_bridge,
        "facility_leasing_router_bridge": router_bridge,
        "decision_label_scope": "facility_leasing_intake_evidence_only__approval_labels_reserved_for_auditor_and_chair",
        "normalized": normalized,
        "validation_issues": issues,
        "counts": {
            "source_event_rows": len(events),
            "capex_metric_rows": len(capex_rows),
            "asset_lease_metric_rows": len(asset_rows),
            "capex_years": len(normalized.get("capex_by_year") or {}),
            "collection_error_count": len(raw.get("collection_errors") or []),
        },
        "output_files": {
            "manifest_json": _rel(manifest_path),
            "raw_json": _rel(raw_path),
            "source_events_csv": _rel(events_path),
            "capex_metrics_csv": _rel(capex_path),
            "asset_lease_metrics_csv": _rel(assets_path),
            "source_map_json": _rel(source_map_path),
        },
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    _preview_csv("facility-leasing-events", events_path)
    _preview_csv("facility-leasing-capex", capex_path)
    _preview_csv("facility-leasing-assets", assets_path)
    print(f"[Facility & Leasing Intake] manifest 저장: {manifest_path}")
    print(f"[Facility & Leasing Intake] status: {status}")
    return manifest


def run_facility_leasing_intake(*, company_dir: str, company: str, field: str = "반도체", stock_code: str | None = None, years: list[int] | None = None, skip_network: bool = False, **_: Any) -> dict[str, Any]:
    field = normalize_field_name(field, "반도체")
    years = years or list(DEFAULT_YEARS)
    stock_code = _resolve_stock_code(company_dir, company, stock_code)
    print(f"[Facility & Leasing Intake] 시작: {company} ({stock_code or ''}) / {company_dir}")
    router = _build_router_bridge(field, company_dir, company)
    print(f"[Facility & Leasing Intake] upstream router: {router.get('upstream_router_status')} / {router.get('upstream_router_path')}")
    print(f"[Facility & Leasing Intake] output_dir={company_agent_dir(company_dir, AGENT_NAME, create=True)}")
    print(f"[Facility & Leasing Intake] skip_network={skip_network}, years={years}")

    api_key = _api_key()
    if skip_network or not api_key:
        reason = "DART_API_KEY/OPEN_DART_API_KEY 없음" if not api_key else "skip_network 지정"
        raw = {"collection_errors": [reason], "external_price_reference_status": "G2B_EXCLUDED_BY_DESIGN_DART_PROXY_USED"}
        normalized = _normalize(raw)
        issues = [reason]
        return _save_all(company_dir=company_dir, company=company, field=field, stock_code=stock_code, years=years, raw=raw, normalized=normalized, issues=issues, status="SKIPPED_NETWORK_DISABLED", skip_reason=reason)

    corp_code = _get_corp_code(stock_code, api_key, company)
    if not corp_code:
        reason = f"corp_code 조회 실패: stock_code={stock_code}"
        raw = {"collection_errors": [reason], "external_price_reference_status": "G2B_EXCLUDED_BY_DESIGN_DART_PROXY_USED"}
        normalized = _normalize(raw)
        return _save_all(company_dir=company_dir, company=company, field=field, stock_code=stock_code, years=years, raw=raw, normalized=normalized, issues=[reason], status="PARTIAL", skip_reason=reason)

    print(f"[facility-leasing] {company} stock={stock_code} corp_code={corp_code} DART 수집 시작")
    print(f"[Facility & Leasing Intake] collection_range={min(years)}-01-01 ~ {max(years)}-12-31")
    raw = _collect(api_key, corp_code, years)
    normalized = _normalize(raw)
    issues = _validate(normalized)
    status = "OK" if (normalized.get("capex_by_year") or raw.get("financial_statement_facility_metrics")) and len(raw.get("collection_errors") or []) < len(years) * 3 else "PARTIAL"
    return _save_all(company_dir=company_dir, company=company, field=field, stock_code=stock_code, years=years, raw=raw, normalized=normalized, issues=issues, status=status)


def run_intake(*, company_dir: str, company: str, field: str = "반도체", **kwargs: Any) -> dict[str, Any]:
    return run_facility_leasing_intake(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run Facility & Leasing Intake for one company.")
    p.add_argument("--company-dir", required=True)
    p.add_argument("--company", required=True)
    p.add_argument("--field", default="반도체")
    p.add_argument("--stock", dest="stock_code", default=None)
    p.add_argument("--years", type=int, nargs="+", default=list(DEFAULT_YEARS))
    p.add_argument("--skip-network", action="store_true")
    args = p.parse_args(argv)
    run_facility_leasing_intake(company_dir=args.company_dir, company=args.company, field=args.field, stock_code=args.stock_code, years=args.years, skip_network=args.skip_network)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
