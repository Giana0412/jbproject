# src/data_intake/customer_contract_intake/runner.py
"""
Customer Contract Intake Runner
고객사 계약, 수주잔고, 매출채권 집중도를 DART에서 수집합니다.

출처:
  - DART 사업보고서 → '사업의 내용 - 주요 매출처 및 수주상황'
  - DART 수시공시 → '단일판매·공급계약체결'
  - DART 재무제표 주석 → '매출채권 및 기타채권', '영업부문 정보'

사용 예시:
  python -m src.data_intake.customer_contract_intake.runner \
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

AGENT_NAME    = "customer_contract"
INTAKE_NAME   = "customer_contract_intake"
DISPLAY_NAME  = "Customer Contract"
DATA_OWNERSHIP = [
    "주요 매출처, 고객사 계약, 수주잔고",
    "매출채권 집중도, 대손충당금, 회수가능성",
    "고객사 채택 증거 및 상업화 근거",
]

_ORDER_KEYWORDS     = ["수주잔고", "수주현황", "주요 수주", "납품실적"]
_CUSTOMER_KEYWORDS  = ["주요 매출처", "매출처", "주요거래처", "고객사", "고객 정보"]
_RECEIVABLE_KEYWORDS= ["매출채권", "대손충당금", "채권 집중", "회수가능성"]
_SEGMENT_KEYWORDS   = ["영업부문", "사업부문", "부문 정보", "segment"]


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


def _get_supply_contract_disclosures(api_key: str, corp_code: str, year: int) -> list[dict]:
    """수시공시 중 단일판매·공급계약체결 목록 조회"""
    try:
        r = requests.get(
            "https://opendart.fss.or.kr/api/list.json",
            params={
                "crtfc_key": api_key, "corp_code": corp_code,
                "bgn_de": f"{year}0101", "end_de": f"{year}1231",
                "pblntf_ty": "B", "page_count": 100,
            },
            timeout=10,
        )
        data = r.json()
        if data.get("status") != "000":
            return []
        items = data.get("list", [])
        contract_items = [
            {
                "report_nm": item.get("report_nm"),
                "rcept_dt":  item.get("rcept_dt"),
                "rcept_no":  item.get("rcept_no"),
            }
            for item in items
            if any(kw in item.get("report_nm", "") for kw in ["판매", "공급계약", "수주", "납품"])
        ]
        return contract_items
    except Exception:
        return []


def _get_receivable_data(api_key: str, corp_code: str, year: int) -> dict[str, Any]:
    """DART 전체 재무제표에서 매출채권 관련 데이터 파싱"""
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
            val_str = str(item.get("thstrm_amount", "") or "").replace(",", "").strip()
            if not val_str or not val_str.lstrip("-").isdigit():
                continue
            val = int(val_str)

            if "매출채권" in nm and "대손" not in nm:
                result["trade_receivables"] = val
            elif "대손충당금" in nm:
                result["allowance_for_doubtful"] = val

        # AR allowance ratio 계산
        ar = result.get("trade_receivables")
        allow = result.get("allowance_for_doubtful")
        if ar and allow and ar != 0:
            result["ar_allowance_ratio"] = round(abs(allow) / abs(ar), 4)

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


def _parse_customer_concentration(text: str) -> dict[str, Any]:
    """매출처 집중도 추정 (텍스트에서 비중 % 파싱)"""
    pct_pattern = r"(\d{1,3}(?:\.\d+)?)\s*%"
    matches = re.findall(pct_pattern, text)
    pcts = [float(m) for m in matches if 0 < float(m) <= 100]

    if not pcts:
        return {"top_customer_pct_candidates": [], "max_pct_found": None}

    return {
        "top_customer_pct_candidates": sorted(pcts, reverse=True)[:5],
        "max_pct_found": max(pcts),
    }


# ─────────────────────────────────────────────────────────────
# 2. 수집 파이프라인
# ─────────────────────────────────────────────────────────────

def _collect_customer_data(api_key: str, corp_code: str, years: list[int]) -> dict[str, Any]:
    results: dict[str, Any] = {
        "order_backlog_notes":    {},   # 연도별 수주잔고 주석
        "customer_notes":         {},   # 연도별 주요 매출처 주석
        "receivable_data":        {},   # 연도별 매출채권 수치
        "supply_disclosures":     {},   # 연도별 공급계약 수시공시
        "segment_notes":          {},   # 연도별 영업부문 정보
        "collection_errors":      [],
    }

    for year in years:
        # 매출채권 수치 (재무제표 API)
        recv_data = _get_receivable_data(api_key, corp_code, year)
        if recv_data:
            results["receivable_data"][str(year)] = recv_data
        else:
            results["collection_errors"].append(f"{year}: 매출채권 데이터 없음")

        # 공급계약 수시공시
        disclosures = _get_supply_contract_disclosures(api_key, corp_code, year)
        results["supply_disclosures"][str(year)] = disclosures

        # 사업보고서 주석
        rcept_no = _get_report_rcept_no(api_key, corp_code, year)
        if not rcept_no:
            results["collection_errors"].append(f"{year}: 사업보고서 접수번호 없음")
            continue

        text = _download_zip_text(api_key, rcept_no)
        if not text:
            results["collection_errors"].append(f"{year}: 보고서 ZIP 실패")
            continue

        order_note    = _extract_note_section(text, _ORDER_KEYWORDS)
        customer_note = _extract_note_section(text, _CUSTOMER_KEYWORDS)
        segment_note  = _extract_note_section(text, _SEGMENT_KEYWORDS)

        results["order_backlog_notes"][str(year)]  = order_note    or "주석 미발견"
        results["customer_notes"][str(year)]       = customer_note or "주석 미발견"
        results["segment_notes"][str(year)]        = segment_note  or "주석 미발견"

    return results


def _normalize_customer(raw: dict[str, Any]) -> dict[str, Any]:
    ar_ratios: dict[str, float] = {}
    for year_str, recv in raw.get("receivable_data", {}).items():
        if "ar_allowance_ratio" in recv:
            ar_ratios[year_str] = recv["ar_allowance_ratio"]

    customer_concentration: dict[str, Any] = {}
    for year_str, note in raw.get("customer_notes", {}).items():
        if note != "주석 미발견":
            customer_concentration[year_str] = _parse_customer_concentration(note)

    supply_disclosure_count = {
        year_str: len(items)
        for year_str, items in raw.get("supply_disclosures", {}).items()
    }

    total_years   = len(raw.get("customer_notes", {})) or len(raw.get("receivable_data", {}))
    customer_found = sum(1 for v in raw.get("customer_notes", {}).values() if v != "주석 미발견")

    return {
        "ar_allowance_ratios":         ar_ratios,
        "customer_concentration":      customer_concentration,
        "supply_disclosure_count":     supply_disclosure_count,
        "order_backlog_available": {
            year_str: note != "주석 미발견"
            for year_str, note in raw.get("order_backlog_notes", {}).items()
        },
        "data_quality": {
            "years_attempted":      total_years,
            "customer_notes_found": customer_found,
            "coverage_ratio":       round(customer_found / total_years, 2) if total_years else 0.0,
            "collection_errors":    raw.get("collection_errors", []),
        },
    }


def _validate_customer(normalized: dict[str, Any]) -> list[str]:
    issues = []
    dq = normalized.get("data_quality", {})
    if dq.get("coverage_ratio", 0) < 0.5:
        issues.append(f"고객사 주석 수집률 낮음: {dq.get('coverage_ratio')}")
    for err in dq.get("collection_errors", []):
        issues.append(f"수집 오류: {err}")
    return issues


# ─────────────────────────────────────────────────────────────
# 3. 저장 & 진입점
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


def run_customer_contract_intake(
    *, company_dir: str, company: str, field: str = "반도체",
    stock_code: str | None = None, years: list[int] | None = None,
    skip_network: bool = False, **_: Any,
) -> dict[str, Any]:
    years   = years or [2022, 2023, 2024, 2025]
    if not stock_code:
        stock_code = _resolve_stock_code_from_context(company_dir, company)
    api_key = os.getenv("DART_API_KEY", "")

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

    print(f"[{DISPLAY_NAME} Intake] {company} ({corp_code}) 고객사·수주 수집 시작")
    raw        = _collect_customer_data(api_key, corp_code, years)
    normalized = _normalize_customer(raw)
    issues     = _validate_customer(normalized)
    status     = "OK" if not raw.get("collection_errors") else "PARTIAL"

    return _save_manifest(
        company_dir=company_dir, company=company, field=field,
        raw=raw, normalized=normalized, issues=issues,
        stock_code=stock_code, years=years, status=status,
    )


def run_intake(*, company_dir: str, company: str, field: str = "반도체", **kwargs: Any) -> dict[str, Any]:
    return run_customer_contract_intake(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Run {DISPLAY_NAME} intake.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company",     required=True)
    parser.add_argument("--field",       default="반도체")
    parser.add_argument("--stock",       dest="stock_code", default=None)
    parser.add_argument("--years",       type=int, nargs="+", default=[2022, 2023, 2024, 2025])
    parser.add_argument("--skip-network", action="store_true")
    args = parser.parse_args(argv)
    run_customer_contract_intake(
        company_dir=args.company_dir, company=args.company, field=args.field,
        stock_code=args.stock_code, years=args.years, skip_network=args.skip_network,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
