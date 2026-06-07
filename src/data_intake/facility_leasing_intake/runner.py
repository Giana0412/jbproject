# src/data_intake/facility_leasing_intake/runner.py
"""
Facility & Leasing Intake Runner
CAPEX 계획, 설비목록, G2B 가격 참고자료를 수집합니다.

출처:
  - DART 현금흐름표 → 투자활동현금흐름 (유형자산 취득)
  - DART 수시공시 → '신규시설투자 등' 주요사항보고서
  - DART 사업보고서 → '생산설비의 신설·매입 계획'
  - G2B 나라장터 API → 장비 가격·입찰 참고 (공개 API)

사용 예시:
  python -m src.data_intake.facility_leasing_intake.runner \
    --company-dir DB하이텍 --company DB하이텍 --stock 000990
"""

from __future__ import annotations

import argparse
import json
import os
import re
import zipfile
from datetime import datetime
from io import BytesIO
from typing import Any, Sequence

from dotenv import load_dotenv
import requests
load_dotenv()

from common.data_paths import company_agent_dir

AGENT_NAME    = "facility_leasing"
INTAKE_NAME   = "facility_leasing_intake"
DISPLAY_NAME  = "Facility & Leasing"
DATA_OWNERSHIP = [
    "CAPEX 계획 및 유형자산 취득",
    "설비 목록, 장비 도입 일정, G2B 가격·입찰 참고자료",
    "리스 회수 가능성, 잔존가치, 담보성 proxy",
]

_CAPEX_KEYWORDS    = ["유형자산", "설비투자", "신규시설", "CAPEX", "capex", "투자활동"]
_FACILITY_KEYWORDS = ["생산설비", "장비", "클린룸", "반도체장비", "설비의 신설", "설비도입"]
_LEASE_KEYWORDS    = ["리스", "금융리스", "사용권자산", "리스부채"]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


# ─────────────────────────────────────────────────────────────
# 최신본 호환 보강: company_dir/company만 넘어와도 stock_code/ticker 자동 해결
# ─────────────────────────────────────────────────────────────
def _resolve_stock_code_from_context(company_dir: str | None = None, company: str | None = None) -> str | None:
    """Resolve a 6-digit KRX stock code from CLI args, company.yaml, or corp_codes.csv.

    최신 unified data_intake runner는 개별 intake에 company_dir/company만 넘기는 경우가 있어,
    구버전 수집 로직을 100% 살리면서도 최신본에서 바로 실행되도록 종목코드를 보완한다.
    """
    candidates = [str(company_dir or "").strip(), str(company or "").strip()]
    for raw in candidates:
        if raw.isdigit() and len(raw) <= 6:
            return raw.zfill(6)

    # 1) common.data_paths의 company.yaml/known alias 기반 해결
    try:
        from common.data_paths import company_config_path, company_slug  # type: ignore
        slug = company_slug(company_dir or company or "")
        cfg_path = company_config_path(slug, create_parent=False)
        if cfg_path.exists():
            try:
                import yaml  # type: ignore
                cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
            except UnicodeDecodeError:
                import yaml  # type: ignore
                cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8-sig")) or {}
            except Exception:
                cfg = {}
            stock_code = str(cfg.get("stock_code") or cfg.get("ticker") or "").strip()
            if stock_code:
                return stock_code.zfill(6) if stock_code.isdigit() else stock_code
    except Exception:
        pass

    # 2) data/_global_common/corp_codes.csv 정확 매칭 기반 해결
    try:
        import csv
        base = Path(__file__).resolve().parents[3]
        csv_path = base / "data" / "_global_common" / "corp_codes.csv"
        names = {x for x in candidates if x}
        if csv_path.exists() and names:
            with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    corp_name = str(row.get("corp_name") or "").strip()
                    stock_code = str(row.get("stock_code") or "").strip()
                    if corp_name in names and stock_code:
                        return stock_code.zfill(6) if stock_code.isdigit() else stock_code
    except Exception:
        pass

    return None


# ─────────────────────────────────────────────────────────────
# 1. DART API 헬퍼
# ─────────────────────────────────────────────────────────────

def _get_corp_code(stock_code: str, api_key: str) -> str | None:
    from pathlib import Path
    base = Path(__file__).resolve().parents[3]
    csv_path = base / "data" / "_global_common" / "corp_codes.csv"
    if csv_path.exists():
        try:
            import pandas as pd
            df = pd.read_csv(csv_path, dtype=str)
            matched = df[df["stock_code"] == str(stock_code).zfill(6)]
            if not matched.empty:
                return matched.iloc[0]["corp_code"]
        except Exception:
            pass
    try:
        r = requests.get(
            "https://opendart.fss.or.kr/api/company.json",
            params={"crtfc_key": api_key, "stock_code": str(stock_code).zfill(6)},
            timeout=10,
        )
        data = r.json()
        if data.get("status") == "000":
            return data.get("corp_code")
    except Exception:
        pass
    return None


def _get_report_rcept_no(api_key: str, corp_code: str, year: int) -> str | None:
    try:
        r = requests.get(
            "https://opendart.fss.or.kr/api/list.json",
            params={
                "crtfc_key": api_key, "corp_code": corp_code,
                "bgn_de": f"{year}0101", "end_de": f"{year}1231",
                "pblntf_ty": "A", "pblntf_detail_ty": "A001", "page_count": 10,
            },
            timeout=10,
        )
        data = r.json()
        if data.get("status") != "000":
            return None
        items = data.get("list", [])
        return items[-1]["rcept_no"] if items else None
    except Exception:
        return None


def _get_facility_invest_disclosures(api_key: str, corp_code: str, year: int) -> list[dict]:
    """수시공시 중 '신규시설투자 등' 주요사항보고서 목록 조회"""
    try:
        r = requests.get(
            "https://opendart.fss.or.kr/api/list.json",
            params={
                "crtfc_key": api_key, "corp_code": corp_code,
                "bgn_de": f"{year}0101", "end_de": f"{year}1231",
                "pblntf_ty": "B",   # 주요사항보고서
                "page_count": 100,
            },
            timeout=10,
        )
        data = r.json()
        if data.get("status") != "000":
            return []
        # 신규시설투자 관련 공시만 필터
        items = data.get("list", [])
        return [
            item for item in items
            if any(kw in item.get("report_nm", "") for kw in ["시설투자", "설비투자", "공장"])
        ]
    except Exception:
        return []


def _get_cashflow_capex(api_key: str, corp_code: str, year: int) -> dict[str, Any]:
    """DART 재무제표 전체에서 투자활동현금흐름(유형자산 취득) 파싱"""
    try:
        r = requests.get(
            "https://opendart.fss.or.kr/api/fnlttSinglAcntAll.json",
            params={
                "crtfc_key": api_key, "corp_code": corp_code,
                "bsns_year": str(year), "reprt_code": "11011", "fs_div": "CFS",
            },
            timeout=10,
        )
        data = r.json()
        if data.get("status") != "000":
            return {}

        result: dict[str, Any] = {}
        for item in data.get("list", []):
            nm = str(item.get("account_nm", ""))
            if any(kw in nm for kw in ["유형자산의 취득", "유형자산 취득", "설비자산"]):
                for period_key in ["thstrm_amount", "frmtrm_amount"]:
                    val_str = str(item.get(period_key, "") or "").replace(",", "").replace("-", "")
                    if val_str.isdigit():
                        result[f"capex_{period_key}_{year}"] = int(val_str)
                        result["account_nm"] = nm
        return result
    except Exception:
        return {}


def _download_zip_text(api_key: str, rcept_no: str) -> str | None:
    try:
        r = requests.get(
            "https://opendart.fss.or.kr/api/document.xml",
            params={"crtfc_key": api_key, "rcept_no": rcept_no},
            timeout=30,
        )
        if r.status_code != 200:
            return None
        with zipfile.ZipFile(BytesIO(r.content)) as zf:
            xml_files = sorted(
                [n for n in zf.namelist() if n.endswith(".xml")],
                key=lambda n: zf.getinfo(n).file_size, reverse=True,
            )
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


def _extract_note_section(text: str, keywords: list[str], max_chars: int = 3000) -> str | None:
    clean = re.sub(r"<[^>]+>", " ", text)
    clean = re.sub(r"\s+", " ", clean)
    for kw in keywords:
        idx = clean.find(kw)
        if idx != -1:
            return clean[max(0, idx - 100):min(len(clean), idx + max_chars)].strip()
    return None


# ─────────────────────────────────────────────────────────────
# 2. G2B 나라장터 가격 조회 (공개 API)
# ─────────────────────────────────────────────────────────────

def _fetch_g2b_price_reference(keyword: str, g2b_api_key: str | None = None) -> list[dict]:
    """
    나라장터 물품가격정보 API (serviceKey 필요)
    TODO: 팀원이 G2B API 키 확보 후 활성화
    현재는 키워드 기반 stub 반환
    """
    if not g2b_api_key:
        # API 키 없으면 기록만 남김 (팀원이 연결 예정)
        return [{"status": "G2B_API_KEY_REQUIRED", "keyword": keyword}]

    try:
        r = requests.get(
            "https://apis.data.go.kr/1230000/BidPublicInfoService/getBidPblancListInfoServcPPSSrch",
            params={
                "serviceKey": g2b_api_key,
                "numOfRows": 10,
                "pageNo": 1,
                "bidNm": keyword,
                "type": "json",
            },
            timeout=10,
        )
        data = r.json()
        items = data.get("response", {}).get("body", {}).get("items", [])
        return [
            {
                "bid_nm": item.get("bidNm"),
                "base_price": item.get("assmntUpldAmt"),
                "date": item.get("bidClseDt"),
            }
            for item in (items if isinstance(items, list) else [items])
        ]
    except Exception:
        return []


# ─────────────────────────────────────────────────────────────
# 3. 수집 파이프라인
# ─────────────────────────────────────────────────────────────

def _collect_facility_data(
    api_key: str,
    corp_code: str,
    years: list[int],
    g2b_api_key: str | None = None,
) -> dict[str, Any]:
    results: dict[str, Any] = {
        "capex_cashflow":     {},   # 연도별 CAPEX 금액
        "facility_disclosures": {}, # 연도별 수시공시 목록
        "facility_notes":     {},   # 연도별 생산설비 주석
        "lease_notes":        {},   # 연도별 리스 주석
        "g2b_references":     [],   # G2B 가격 참고
        "collection_errors":  [],
    }

    for year in years:
        # CAPEX 현금흐름
        capex = _get_cashflow_capex(api_key, corp_code, year)
        if capex:
            results["capex_cashflow"][str(year)] = capex
        else:
            results["collection_errors"].append(f"{year}: CAPEX 현금흐름 없음")

        # 수시공시 (신규시설투자)
        disclosures = _get_facility_invest_disclosures(api_key, corp_code, year)
        results["facility_disclosures"][str(year)] = disclosures

        # 사업보고서 주석 (설비 + 리스)
        rcept_no = _get_report_rcept_no(api_key, corp_code, year)
        if rcept_no:
            text = _download_zip_text(api_key, rcept_no)
            if text:
                facility_note = _extract_note_section(text, _FACILITY_KEYWORDS)
                lease_note    = _extract_note_section(text, _LEASE_KEYWORDS)
                results["facility_notes"][str(year)] = facility_note or "주석 미발견"
                results["lease_notes"][str(year)]    = lease_note    or "주석 미발견"
            else:
                results["collection_errors"].append(f"{year}: 보고서 ZIP 다운로드 실패")
        else:
            results["collection_errors"].append(f"{year}: 사업보고서 접수번호 없음")

    # G2B 참고 (반도체 장비 공통)
    for keyword in ["반도체 장비", "클린룸", "검사장비"]:
        refs = _fetch_g2b_price_reference(keyword, g2b_api_key)
        results["g2b_references"].extend(refs)

    return results


def _normalize_facility(raw: dict[str, Any]) -> dict[str, Any]:
    capex_summary: dict[str, Any] = {}
    for year_str, capex_data in raw.get("capex_cashflow", {}).items():
        # 현금흐름표 CAPEX 금액 (백만원)
        for k, v in capex_data.items():
            if k.startswith("capex_") and isinstance(v, (int, float)):
                capex_summary[f"{year_str}_{k}"] = v

    disclosure_count = {
        year_str: len(items)
        for year_str, items in raw.get("facility_disclosures", {}).items()
    }

    lease_available = {
        year_str: note != "주석 미발견"
        for year_str, note in raw.get("lease_notes", {}).items()
    }

    total_years = len(raw.get("capex_cashflow", {})) or len(raw.get("facility_notes", {}))
    facility_found = sum(
        1 for v in raw.get("facility_notes", {}).values() if v != "주석 미발견"
    )

    return {
        "capex_summary":      capex_summary,
        "facility_disclosures_count": disclosure_count,
        "lease_note_available": lease_available,
        "g2b_api_connected":  any(
            r.get("status") != "G2B_API_KEY_REQUIRED"
            for r in raw.get("g2b_references", [])
        ),
        "data_quality": {
            "years_attempted":      total_years,
            "facility_notes_found": facility_found,
            "coverage_ratio":       round(facility_found / total_years, 2) if total_years else 0.0,
            "collection_errors":    raw.get("collection_errors", []),
        },
    }


def _validate_facility(normalized: dict[str, Any]) -> list[str]:
    issues = []
    dq = normalized.get("data_quality", {})
    if dq.get("coverage_ratio", 0) < 0.5:
        issues.append(f"설비 주석 수집률 낮음: {dq.get('coverage_ratio')}")
    if not normalized.get("g2b_api_connected"):
        issues.append("G2B API 미연결: G2B_API_KEY 환경변수 설정 필요 (팀원 연결 예정)")
    for err in dq.get("collection_errors", []):
        issues.append(f"수집 오류: {err}")
    return issues


# ─────────────────────────────────────────────────────────────
# 4. 저장 & 진입점
# ─────────────────────────────────────────────────────────────

def _save_manifest(
    *, company_dir, company, field, raw, normalized, issues, stock_code, years, status,
) -> dict[str, Any]:
    out_dir = company_agent_dir(company_dir, AGENT_NAME, create=True) / "intake"
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = out_dir / f"{AGENT_NAME}_intake_manifest.json"
    raw_path      = out_dir / f"{AGENT_NAME}_raw.json"

    raw_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest: dict[str, Any] = {
        "agent": AGENT_NAME, "intake": INTAKE_NAME, "display_name": DISPLAY_NAME,
        "status": status, "created_at": _now(),
        "company_dir": company_dir, "company": company, "field": field,
        "stock_code": stock_code, "years": years,
        "data_ownership": DATA_OWNERSHIP,
        "collection_mode": "dart_api",
        "normalized": normalized,
        "validation_issues": issues,
        "output_files": {"manifest_json": str(manifest_path), "raw_json": str(raw_path)},
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{DISPLAY_NAME} Intake] 저장 완료: {manifest_path}")
    return manifest


def run_facility_leasing_intake(
    *, company_dir: str, company: str, field: str = "반도체",
    stock_code: str | None = None, years: list[int] | None = None,
    skip_network: bool = False, **_: Any,
) -> dict[str, Any]:
    years   = years or [2022, 2023, 2024, 2025]
    if not stock_code:
        stock_code = _resolve_stock_code_from_context(company_dir, company)
    api_key = os.getenv("DART_API_KEY", "")
    g2b_key = os.getenv("G2B_API_KEY", "")  # 팀원이 확보 후 설정

    if skip_network or not api_key:
        return _save_manifest(
            company_dir=company_dir, company=company, field=field,
            raw={}, normalized={},
            issues=["DART_API_KEY 없음" if not api_key else "skip_network 지정"],
            stock_code=stock_code, years=years, status="SKIPPED_NETWORK_DISABLED",
        )

    corp_code = _get_corp_code(stock_code, api_key) if stock_code else None
    if not corp_code:
        return _save_manifest(
            company_dir=company_dir, company=company, field=field,
            raw={}, normalized={},
            issues=[f"corp_code 조회 실패: stock_code={stock_code}"],
            stock_code=stock_code, years=years, status="FAILED_NO_CORP_CODE",
        )

    print(f"[{DISPLAY_NAME} Intake] {company} ({corp_code}) CAPEX·설비 수집 시작")
    raw        = _collect_facility_data(api_key, corp_code, years, g2b_key or None)
    normalized = _normalize_facility(raw)
    issues     = _validate_facility(normalized)
    status     = "OK" if not raw.get("collection_errors") else "PARTIAL"

    return _save_manifest(
        company_dir=company_dir, company=company, field=field,
        raw=raw, normalized=normalized, issues=issues,
        stock_code=stock_code, years=years, status=status,
    )


def run_intake(*, company_dir: str, company: str, field: str = "반도체", **kwargs: Any) -> dict[str, Any]:
    return run_facility_leasing_intake(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Run {DISPLAY_NAME} intake.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company",     required=True)
    parser.add_argument("--field",       default="반도체")
    parser.add_argument("--stock",       dest="stock_code", default=None)
    parser.add_argument("--years",       type=int, nargs="+", default=[2022, 2023, 2024, 2025])
    parser.add_argument("--skip-network", action="store_true")
    args = parser.parse_args(argv)
    run_facility_leasing_intake(
        company_dir=args.company_dir, company=args.company, field=args.field,
        stock_code=args.stock_code, years=args.years, skip_network=args.skip_network,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
