# -*- coding: utf-8 -*-
# src/data_intake/customer_contract_intake/runner.py
"""
Customer Contract Intake Runner

목적
- JB Future Deal Screening AI의 Customer Contract 데이터 수집 전용 intake.
- 최종 판단/승인 라벨은 만들지 않고, 고객사·수주·공급계약·매출채권·대손충당금·회수가능성에 필요한
  DART 원천자료와 계산 가능한 기초 지표만 수집·정규화한다.

수집 범위
1) DART 정기보고서 원문
   - 사업보고서: 사업의 내용, 주요 매출처, 수주상황, 영업부문/부문정보, 주요 고객 정보
   - 반기/분기보고서: 매출채권·기타채권, 대손충당금, 부문정보 보조 확인
2) DART 전체 재무제표 API
   - 매출액/영업수익
   - 매출채권/매출채권 및 기타채권
   - 대손충당금/손실충당금 후보 계정
3) DART 공시검색 API
   - 주요사항보고(B001) 및 거래소 수시공시(I001)에서 단일판매·공급계약, 공급계약, 수주, 납품 공시 목록 수집

공식/운영 산식
- 고객사 집중도 = 상위 고객 매출 / 총매출
  단, DART 원문에서 상위 고객 매출액이 직접 구조화되지 않으면 단순 추정값을 확정하지 않고 후보와 원문 스니펫만 저장한다.
- DSO/매출채권 회수일수 = 평균 매출채권 / 매출액 * 기간일수
  기초 매출채권이 없으면 기말 매출채권 / 매출액 * 기간일수를 proxy로 별도 저장한다.
- 대손충당금 비율 = 대손충당금 / 매출채권
  연결재무제표 API만으로 총액/순액 구분이 어려울 수 있으므로 reported AR 기준과 추정 gross AR 기준을 함께 남긴다.

사용 예시
  python main.py customer-contract-intake --company-dir nepes --company "네패스" --stock 033640 --years 2021 2022 2023 2024 2025 2026
  python -m src.data_intake.customer_contract_intake.runner --company-dir nepes --company "네패스" --stock 033640
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import os
import re
import time
import zipfile
from dataclasses import dataclass
from datetime import datetime, date
from io import BytesIO
from pathlib import Path
from typing import Any, Iterable, Sequence

from dotenv import load_dotenv
import requests

load_dotenv()

try:
    from common.data_paths import (
        company_agent_dir,
        rel_project_path,
        field_dir,
        normalize_field_name,
        company_name as _common_company_name,
    )
except Exception:  # pragma: no cover - direct module execution fallback
    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")

    def field_dir(field: str | None = None, *, create: bool = True) -> Path:
        p = Path.cwd() / "data" / normalize_field_name(field, "반도체")
        if create:
            p.mkdir(parents=True, exist_ok=True)
        return p

    def _common_company_name(value: Any) -> str:
        return str(value or "")

    def company_agent_dir(value: Any, agent: str, *, create: bool = True) -> Path:
        p = Path.cwd() / "data" / "반도체" / str(value) / str(agent)
        if create:
            p.mkdir(parents=True, exist_ok=True)
        return p

    def rel_project_path(value: Any) -> str:
        try:
            return str(Path(value).resolve().relative_to(Path.cwd().resolve())).replace("\\", "/")
        except Exception:
            return str(value).replace("\\", "/")


AGENT_NAME = "customer_contract"
INTAKE_NAME = "customer_contract_intake"
DISPLAY_NAME = "Customer Contract"
DEFAULT_FIELD = "반도체"
DEFAULT_YEARS = [2021, 2022, 2023, 2024, 2025, 2026]

DATA_OWNERSHIP = [
    "주요 매출처, 주요 거래처, 주요 고객 정보",
    "고객사 계약, 단일판매·공급계약, 수주잔고, 납품/수주 공시",
    "매출채권, 매출채권 및 기타채권, 대손충당금, 손실충당금",
    "고객사 집중도, 대손위험, 매출채권 회수가능성 proxy",
]

# OpenDART 정기보고서 상세유형과 재무제표 report_code 매핑
PERIODIC_REPORTS = {
    "annual": {"detail_ty": "A001", "reprt_code": "11011", "label": "사업보고서", "period_days": 365},
    "half": {"detail_ty": "A002", "reprt_code": "11012", "label": "반기보고서", "period_days": 181},
    "q1": {"detail_ty": "A003", "reprt_code": "11013", "label": "1분기보고서", "period_days": 90},
    "q3": {"detail_ty": "A003", "reprt_code": "11014", "label": "3분기보고서", "period_days": 273},
}
REPORT_CODE_TO_PERIOD = {v["reprt_code"]: k for k, v in PERIODIC_REPORTS.items()}
PERIOD_ORDER = ["annual", "half", "q1", "q3"]

# 정기보고서 원문은 공시 접수일 기준으로 검색해야 한다.
# 사업보고서(연간)는 보통 다음 해 3월에 제출되므로 fiscal_year+1 범위를 본다.
PERIOD_QUERY_WINDOWS = {
    "annual": lambda y: (f"{y + 1}0101", f"{y + 1}1231"),
    "half": lambda y: (f"{y}0701", f"{y}0930"),
    "q1": lambda y: (f"{y}0401", f"{y}0630"),
    "q3": lambda y: (f"{y}1001", f"{y}1231"),
}

ORDER_KEYWORDS = [
    "수주잔고", "수주 현황", "수주현황", "수주상황", "주요 수주", "수주 내역", "납품실적", "납품 실적",
    "계약잔액", "수주잔액", "backlog", "order backlog",
]
CUSTOMER_KEYWORDS = [
    "주요 매출처", "주요매출처", "매출처", "주요 거래처", "주요거래처", "거래처",
    "고객사", "고객 정보", "주요 고객", "주요고객", "외부고객", "단일 고객", "customer",
]
RECEIVABLE_KEYWORDS = [
    "매출채권", "매출채권 및 기타채권", "매출채권및기타채권", "기타채권",
    "대손충당금", "손실충당금", "기대신용손실", "채권의 연령", "연체", "회수가능성",
]
SEGMENT_KEYWORDS = [
    "영업부문", "영업 부문", "사업부문", "사업 부문", "부문 정보", "부문정보", "segment",
    "주요 고객에 대한 정보", "주요고객에 대한 정보", "major customer",
]
CONTRACT_REPORT_KEYWORDS = [
    "단일판매", "판매ㆍ공급계약", "판매·공급계약", "공급계약", "판매공급계약", "수주", "납품", "장기공급",
]
CUSTOMER_CONTEXT_KEYWORDS = ["고객", "거래처", "매출처", "외부고객", "customer", "주요 고객", "주요고객"]
NON_CUSTOMER_PCT_KEYWORDS = ["내수", "수출", "지역", "제품", "부문", "국내", "해외", "가동률", "원가", "마진"]

# 연구/공식 기준 기반 보강 필드: intake는 판단하지 않고 검출/계산 가능한 proxy만 남긴다.
RESEARCH_ENHANCEMENT_BASIS = {
    "major_customer_10pct_disclosure": {
        "standard": "IFRS 8 Operating Segments",
        "intake_rule": "단일 외부고객 매출이 총수익의 10% 이상이라는 공시/문맥이 확인될 때만 disclosure flag를 세운다.",
        "caution": "고객명은 IFRS 8상 필수 공시사항이 아닐 수 있으므로, 고객명 미공시를 데이터 오류로 보지 않는다.",
    },
    "order_backlog_visibility": {
        "research_basis": "order backlog는 미래 수요/매출 가시성의 비GAAP 선행지표로 쓰일 수 있으나, 비감사·비정형 공시이므로 금액이 없으면 반복발주/미작성 사유만 proxy로 저장한다.",
    },
    "contract_balance_metrics": {
        "standard": "IFRS 15 Revenue from Contracts with Customers",
        "intake_rule": "계약자산, 계약부채, 계약잔액, 미이행 수행의무 관련 주석을 탐지하고, 표 파싱이 명확한 경우에만 금액을 확정한다.",
    },
    "receivable_collection_quality": {
        "basis": "DSO 및 매출채권 증가율은 현금전환/운전자본 부담 proxy로 사용한다.",
    },
    "bad_debt_risk_indicators": {
        "basis": "대손충당금·손실충당금·기대신용손실·연령분석·연체 문맥은 매출채권 회수가능성 proxy로 저장한다.",
    },
}

MAJOR_CUSTOMER_DISCLOSURE_KEYWORDS = [
    "10%", "10 %", "십퍼센트", "주요 고객", "주요고객", "외부고객", "단일 고객", "단일고객",
    "주요 고객에 대한 정보", "major customer", "single external customer",
]
CONTRACT_BALANCE_KEYWORDS = [
    "계약잔액", "계약 자산", "계약자산", "계약 부채", "계약부채", "수행의무", "미이행 수행의무",
    "잔여 수행의무", "remaining performance obligation", "contract asset", "contract liability",
]
CREDIT_LOSS_KEYWORDS = [
    "대손충당금", "손실충당금", "기대신용손실", "대손", "손상", "연체", "채권의 연령",
    "개별적으로 중요한", "집합적인 충당금", "collective", "individual", "aging", "impairment",
]
AGING_KEYWORDS = ["연령", "연령분석", "채권의 연령", "경과", "연체", "aging", "past due", "overdue"]
INDIVIDUAL_IMPAIRMENT_KEYWORDS = ["개별적으로 중요한", "개별평가", "개별 손상", "individual"]
COLLECTIVE_IMPAIRMENT_KEYWORDS = ["집합적인 충당금", "집합평가", "집합 손상", "collective"]
RECURRING_ORDER_KEYWORDS = ["통상 한달", "통상 한 달", "한달정도", "한 달정도", "월별", "매월", "수시로 추가", "필요물량의 발주"]
BACKLOG_NOT_DISCLOSED_KEYWORDS = ["수주현황은 작성하지 아니", "수주현황을 작성하지 아니", "수주상황은 작성하지 아니", "수주잔고를 작성하지 아니"]
KNOWN_COUNTERPARTY_TERMS = [
    "삼성전자", "삼성", "DB하이텍", "에스케이하이닉스", "SK하이닉스", "하이닉스", "Sony", "SONY", "소니",
    "LG디스플레이", "엘지디스플레이", "JSR", "TSMC", "ASE", "Amkor", "앰코", "ASE Technology",
]


@dataclass
class ApiResult:
    ok: bool
    payload: Any = None
    error: str | None = None
    status_code: int | None = None


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _get_api_key() -> str:
    # 팀 내 파일에서 DART_API_KEY와 OPEN_DART_API_KEY가 혼재될 수 있어 모두 허용한다.
    return (
        os.getenv("DART_API_KEY")
        or os.getenv("OPEN_DART_API_KEY")
        or os.getenv("OPENDART_API_KEY")
        or ""
    ).strip().strip('"').strip("'")


def _safe_str(value: Any) -> str:
    return str(value or "").strip()


def _parse_amount(value: Any) -> int | None:
    text = _safe_str(value)
    if not text or text in {"-", "—", "nan", "None", "null"}:
        return None
    neg = False
    if text.startswith("(") and text.endswith(")"):
        neg = True
        text = text[1:-1]
    text = text.replace(",", "").replace(" ", "")
    # 회계 API 값은 보통 원 단위 정수이나, 문자 섞임에 대비한다.
    m = re.search(r"-?\d+(?:\.\d+)?", text)
    if not m:
        return None
    try:
        num = float(m.group(0))
    except Exception:
        return None
    if neg:
        num = -abs(num)
    return int(round(num))


def _safe_div(num: int | float | None, den: int | float | None) -> float | None:
    if num is None or den in (None, 0):
        return None
    try:
        return float(num) / float(den)
    except Exception:
        return None


def _round(value: float | None, ndigits: int = 4) -> float | None:
    if value is None:
        return None
    try:
        return round(float(value), ndigits)
    except Exception:
        return None


def _clean_text(raw: str | None) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&[a-zA-Z]+;", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _keyword_windows(text: str, keywords: Iterable[str], *, before: int = 250, after: int = 4500, limit: int = 5) -> list[dict[str, Any]]:
    clean = _clean_text(text)
    if not clean:
        return []
    hits: list[dict[str, Any]] = []
    seen_spans: list[tuple[int, int]] = []
    for kw in keywords:
        if not kw:
            continue
        for match in re.finditer(re.escape(kw), clean, flags=re.IGNORECASE):
            start = max(0, match.start() - before)
            end = min(len(clean), match.end() + after)
            if any(abs(start - s) < 500 for s, _ in seen_spans):
                continue
            seen_spans.append((start, end))
            snippet = clean[start:end].strip()
            hits.append({
                "keyword": kw,
                "start_index": match.start(),
                "snippet": snippet,
                "snippet_chars": len(snippet),
            })
            if len(hits) >= limit:
                return hits
    return hits


def _all_keyword_flags(text: str, keyword_groups: dict[str, list[str]]) -> dict[str, bool]:
    clean = _clean_text(text).lower()
    return {name: any(kw.lower() in clean for kw in kws) for name, kws in keyword_groups.items()}


def _resolve_stock_code_from_context(company_dir: str | None = None, company: str | None = None) -> str | None:
    candidates = [_safe_str(company_dir), _safe_str(company)]
    for raw in candidates:
        if raw.isdigit() and len(raw) <= 6:
            return raw.zfill(6)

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
            stock_code = _safe_str(cfg.get("stock_code") or cfg.get("ticker"))
            if stock_code:
                return stock_code.zfill(6) if stock_code.isdigit() else stock_code
    except Exception:
        pass

    try:
        base = Path(__file__).resolve().parents[3]
        csv_path = base / "data" / "_global_common" / "corp_codes.csv"
        names = {x for x in candidates if x}
        if csv_path.exists() and names:
            with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    corp_name = _safe_str(row.get("corp_name"))
                    stock_code = _safe_str(row.get("stock_code"))
                    if stock_code and (corp_name in names or stock_code in names):
                        return stock_code.zfill(6) if stock_code.isdigit() else stock_code
    except Exception:
        pass

    return None


def _request_json(url: str, params: dict[str, Any], *, timeout: int = 15, sleep_sec: float = 0.05) -> ApiResult:
    try:
        time.sleep(sleep_sec)
        r = requests.get(url, params=params, timeout=timeout)
        status_code = r.status_code
        try:
            data = r.json()
        except Exception as exc:
            return ApiResult(False, None, f"JSON decode failed: {exc}", status_code)
        if status_code != 200:
            return ApiResult(False, data, f"HTTP {status_code}: {data}", status_code)
        status = str(data.get("status", ""))
        if status and status not in {"000", "013"}:  # 013은 조회 결과 없음
            return ApiResult(False, data, f"OpenDART status={status} message={data.get('message')}", status_code)
        return ApiResult(True, data, None, status_code)
    except Exception as exc:
        return ApiResult(False, None, str(exc), None)


def _get_corp_code(stock_code: str, api_key: str) -> str | None:
    stock_code = _safe_str(stock_code).zfill(6)
    try:
        base = Path(__file__).resolve().parents[3]
        csv_path = base / "data" / "_global_common" / "corp_codes.csv"
        if csv_path.exists():
            with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    if _safe_str(row.get("stock_code")).zfill(6) == stock_code:
                        corp_code = _safe_str(row.get("corp_code"))
                        if corp_code:
                            return corp_code.zfill(8) if corp_code.isdigit() else corp_code
    except Exception:
        pass

    result = _request_json(
        "https://opendart.fss.or.kr/api/company.json",
        {"crtfc_key": api_key, "stock_code": stock_code},
        timeout=10,
    )
    if result.ok and isinstance(result.payload, dict) and result.payload.get("status") == "000":
        return _safe_str(result.payload.get("corp_code")) or None
    return None


def _list_disclosures(
    api_key: str,
    corp_code: str,
    *,
    year: int | None = None,
    bgn_de: str | None = None,
    end_de: str | None = None,
    pblntf_ty: str | None = None,
    pblntf_detail_ty: str | None = None,
    last_reprt_at: str | None = None,
    max_pages: int = 5,
) -> tuple[list[dict[str, Any]], list[str]]:
    """OpenDART 공시목록 조회.

    기존 구현은 target fiscal year의 1/1~12/31만 보아 사업보고서(다음 해 제출)를 놓치고,
    pblntf_detail_ty가 무시되는 경우 분기보고서를 annual/half로 잘못 매칭할 수 있었다.
    그래서 기간을 명시적으로 받을 수 있게 하고, 호출부에서 report_nm까지 재검증한다.
    """
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    if not bgn_de or not end_de:
        if year is None:
            raise ValueError("year 또는 bgn_de/end_de 중 하나는 필요합니다.")
        bgn_de = f"{year}0101"
        end_de = f"{year}1231"
    for page_no in range(1, max_pages + 1):
        params: dict[str, Any] = {
            "crtfc_key": api_key,
            "corp_code": corp_code,
            "bgn_de": bgn_de,
            "end_de": end_de,
            "page_no": page_no,
            "page_count": 100,
            "sort": "date",
            "sort_mth": "desc",
        }
        if last_reprt_at:
            params["last_reprt_at"] = last_reprt_at
        if pblntf_ty:
            params["pblntf_ty"] = pblntf_ty
        if pblntf_detail_ty:
            params["pblntf_detail_ty"] = pblntf_detail_ty
        result = _request_json("https://opendart.fss.or.kr/api/list.json", params, timeout=15)
        if not result.ok:
            errors.append(f"list {bgn_de}-{end_de} {pblntf_ty}/{pblntf_detail_ty}: {result.error}")
            break
        data = result.payload or {}
        if data.get("status") == "013":
            break
        page_rows = data.get("list") or []
        if not isinstance(page_rows, list):
            break
        rows.extend(page_rows)
        total_page = int(data.get("total_page") or 1)
        if page_no >= total_page:
            break
    return rows, errors


def _period_query_window(year: int, period: str) -> tuple[str, str]:
    fn = PERIOD_QUERY_WINDOWS.get(period)
    if fn:
        return fn(year)
    return f"{year}0101", f"{year}1231"


def _is_expected_report_name(report_nm: str, *, period: str, fiscal_year: int) -> bool:
    name = _safe_str(report_nm)
    compact = name.replace(" ", "")
    if not name:
        return False
    if period == "annual":
        return "사업보고서" in compact and "분기보고서" not in compact and "반기보고서" not in compact
    if period == "half":
        return "반기보고서" in compact
    if period in {"q1", "q3"}:
        if "분기보고서" not in compact:
            return False
        # 보고서명에 (YYYY.03)/(YYYY.09)가 있으면 그것을 우선 확인하고,
        # 없으면 접수월 기반 분류로 보완한다.
        if period == "q1" and (f"{fiscal_year}.03" in name or f"{fiscal_year}.3" in name):
            return True
        if period == "q3" and (f"{fiscal_year}.09" in name or f"{fiscal_year}.9" in name):
            return True
        return True
    return False


def _period_from_report_item(item: dict[str, Any], *, fiscal_year: int, expected_period: str) -> str | None:
    report_nm = _safe_str(item.get("report_nm"))
    if not _is_expected_report_name(report_nm, period=expected_period, fiscal_year=fiscal_year):
        return None
    if expected_period in {"annual", "half"}:
        return expected_period
    return _classify_quarter_report(item)


def _classify_quarter_report(item: dict[str, Any]) -> str:
    # A003은 1분기와 3분기가 같은 상세유형이므로 접수월로 구분한다.
    rcept_dt = _safe_str(item.get("rcept_dt"))
    month = int(rcept_dt[4:6]) if len(rcept_dt) >= 6 and rcept_dt[4:6].isdigit() else 0
    if 1 <= month <= 7:
        return "q1"
    return "q3"


def _get_periodic_report_items(api_key: str, corp_code: str, year: int) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Fiscal year 기준 정기보고서 원문 접수번호를 정확히 매칭한다.

    핵심 보정:
    - annual(사업보고서)은 fiscal year 다음 해 접수분에서 찾는다.
    - half/q1/q3는 해당 fiscal year 접수분에서 찾되, 보고서명과 접수월을 동시에 검증한다.
    - OpenDART 상세유형 필터가 의도대로 동작하지 않거나 정정공시가 섞여도 report_nm으로 최종 방어한다.
    """
    reports: dict[str, dict[str, Any]] = {}
    errors: list[str] = []
    seen_queries: set[tuple[str, str, str, str]] = set()

    for period in PERIOD_ORDER:
        meta = PERIODIC_REPORTS[period]
        bgn_de, end_de = _period_query_window(year, period)
        detail = meta["detail_ty"]
        query_key = (period, bgn_de, end_de, detail)
        if query_key in seen_queries:
            continue
        seen_queries.add(query_key)
        items, errs = _list_disclosures(
            api_key,
            corp_code,
            bgn_de=bgn_de,
            end_de=end_de,
            pblntf_ty="A",
            pblntf_detail_ty=detail,
            last_reprt_at="Y",
            max_pages=3,
        )
        errors.extend(errs)
        candidates: list[dict[str, Any]] = []
        for item in items:
            actual_period = _period_from_report_item(item, fiscal_year=year, expected_period=period)
            if actual_period != period:
                continue
            if period in {"q1", "q3"} and actual_period != _classify_quarter_report(item):
                continue
            candidates.append(item)

        # detail 필터가 너무 좁게 동작해 후보가 없으면 A 전체에서 한 번 더 찾는다.
        if not candidates:
            items2, errs2 = _list_disclosures(
                api_key,
                corp_code,
                bgn_de=bgn_de,
                end_de=end_de,
                pblntf_ty="A",
                pblntf_detail_ty=None,
                last_reprt_at="Y",
                max_pages=5,
            )
            errors.extend(errs2)
            for item in items2:
                actual_period = _period_from_report_item(item, fiscal_year=year, expected_period=period)
                if actual_period != period:
                    continue
                if period in {"q1", "q3"} and actual_period != _classify_quarter_report(item):
                    continue
                candidates.append(item)

        if not candidates:
            # 2026처럼 아직 미제출 기간은 정상적인 missing일 수 있으므로 warning은 호출부에서 다룬다.
            continue

        # 정정공시/최종보고서 중 가장 최신 접수일자 우선.
        best = sorted(candidates, key=lambda x: (_safe_str(x.get("rcept_dt")), _safe_str(x.get("rcept_no"))), reverse=True)[0]
        reports[period] = {
            "period": period,
            "fiscal_year": year,
            "report_label": meta["label"],
            "reprt_code": meta["reprt_code"],
            "pblntf_detail_ty": detail,
            "query_bgn_de": bgn_de,
            "query_end_de": end_de,
            "report_nm": _safe_str(best.get("report_nm")),
            "rcept_no": _safe_str(best.get("rcept_no")),
            "rcept_dt": _safe_str(best.get("rcept_dt")),
            "corp_cls": _safe_str(best.get("corp_cls")),
            "report_match_status": "exact_report_name_matched",
        }
    return reports, errors


def _download_document_text(api_key: str, rcept_no: str) -> tuple[str | None, str | None, dict[str, Any]]:
    meta = {"rcept_no": rcept_no, "xml_file_count": 0, "selected_xml": None, "content_bytes": None}
    try:
        r = requests.get(
            "https://opendart.fss.or.kr/api/document.xml",
            params={"crtfc_key": api_key, "rcept_no": rcept_no},
            timeout=35,
        )
        meta["http_status"] = r.status_code
        meta["content_bytes"] = len(r.content or b"")
        if r.status_code != 200:
            return None, f"HTTP {r.status_code}", meta
        if not r.content.startswith(b"PK"):
            # 오류 응답은 XML/JSON-like text일 수 있다.
            preview = r.text[:300] if hasattr(r, "text") else str(r.content[:300])
            return None, f"not zip response: {preview}", meta
        with zipfile.ZipFile(BytesIO(r.content)) as zf:
            xml_files = sorted(
                [n for n in zf.namelist() if n.lower().endswith((".xml", ".html", ".htm"))],
                key=lambda n: zf.getinfo(n).file_size,
                reverse=True,
            )
            meta["xml_file_count"] = len(xml_files)
            if not xml_files:
                return None, "no xml/html files in zip", meta
            selected = xml_files[0]
            meta["selected_xml"] = selected
            raw = zf.read(selected)
            for enc in ("utf-8", "utf-8-sig", "cp949", "euc-kr"):
                try:
                    return raw.decode(enc), None, meta
                except UnicodeDecodeError:
                    continue
            return raw.decode("utf-8", errors="ignore"), None, meta
    except Exception as exc:
        return None, str(exc), meta


def _get_financial_rows(
    api_key: str,
    corp_code: str,
    year: int,
    reprt_code: str,
) -> tuple[list[dict[str, Any]], str | None, list[str]]:
    errors: list[str] = []
    for fs_div in ("CFS", "OFS"):
        result = _request_json(
            "https://opendart.fss.or.kr/api/fnlttSinglAcntAll.json",
            {
                "crtfc_key": api_key,
                "corp_code": corp_code,
                "bsns_year": str(year),
                "reprt_code": reprt_code,
                "fs_div": fs_div,
            },
            timeout=20,
        )
        if not result.ok:
            errors.append(f"{year}/{reprt_code}/{fs_div}: {result.error}")
            continue
        data = result.payload or {}
        if data.get("status") == "013":
            continue
        rows = data.get("list") or []
        if rows:
            return rows, fs_div, errors
    return [], None, errors


def _is_sales_account(name: str) -> bool:
    n = name.replace(" ", "")
    if any(bad in n for bad in ["매출원가", "매출채권", "매출총이익", "매출총손익", "영업비용"]):
        return False
    return n in {"매출액", "수익", "영업수익", "매출"} or "수익(매출액)" in n or n.endswith("매출액")


def _is_trade_receivable_account(name: str) -> bool:
    n = name.replace(" ", "")
    if any(bad in n for bad in ["대손", "손실충당금", "충당금", "매출채권처분", "매출채권손상"]):
        return False
    return "매출채권" in n or "매출채권및기타채권" in n


def _is_allowance_account(name: str) -> bool:
    n = name.replace(" ", "")
    return ("대손충당금" in n or "손실충당금" in n or "기대신용손실" in n) and ("매출" in n or "채권" in n or len(n) <= 20)


def _pick_financial_values(rows: list[dict[str, Any]], *, year: int, reprt_code: str, fs_div: str | None) -> dict[str, Any]:
    matches: dict[str, list[dict[str, Any]]] = {"revenue": [], "trade_receivables": [], "allowance": []}
    for row in rows:
        account_nm = _safe_str(row.get("account_nm"))
        if not account_nm:
            continue
        record = {
            "account_nm": account_nm,
            "account_id": _safe_str(row.get("account_id")),
            "sj_nm": _safe_str(row.get("sj_nm")),
            "thstrm_nm": _safe_str(row.get("thstrm_nm")),
            "frmtrm_nm": _safe_str(row.get("frmtrm_nm")),
            "thstrm_amount": _parse_amount(row.get("thstrm_amount")),
            "frmtrm_amount": _parse_amount(row.get("frmtrm_amount")),
            "ord": _safe_str(row.get("ord")),
        }
        if _is_sales_account(account_nm):
            matches["revenue"].append(record)
        if _is_trade_receivable_account(account_nm):
            matches["trade_receivables"].append(record)
        if _is_allowance_account(account_nm):
            matches["allowance"].append(record)

    def choose(kind: str) -> dict[str, Any] | None:
        candidates = matches[kind]
        if not candidates:
            return None
        # 손익계산서/재무상태표의 대표 계정을 우선. 값이 큰 계정 우선은 subtotal 포착 목적.
        return sorted(candidates, key=lambda x: abs(x.get("thstrm_amount") or 0), reverse=True)[0]

    revenue_row = choose("revenue")
    ar_row = choose("trade_receivables")
    allowance_row = choose("allowance")

    revenue = revenue_row.get("thstrm_amount") if revenue_row else None
    ar_current = ar_row.get("thstrm_amount") if ar_row else None
    ar_prior = ar_row.get("frmtrm_amount") if ar_row else None
    allowance = allowance_row.get("thstrm_amount") if allowance_row else None

    avg_ar = None
    if ar_current is not None and ar_prior is not None:
        avg_ar = (abs(ar_current) + abs(ar_prior)) / 2.0

    period = REPORT_CODE_TO_PERIOD.get(reprt_code, "annual")
    period_days = PERIODIC_REPORTS.get(period, {}).get("period_days", 365)
    dso_avg = _safe_div(avg_ar, abs(revenue) if revenue else None)
    dso_end = _safe_div(abs(ar_current) if ar_current is not None else None, abs(revenue) if revenue else None)

    allowance_abs = abs(allowance) if allowance is not None else None
    ar_abs = abs(ar_current) if ar_current is not None else None
    ratio_reported = _safe_div(allowance_abs, ar_abs)
    gross_ar_est = (ar_abs + allowance_abs) if ar_abs is not None and allowance_abs is not None else None
    ratio_gross = _safe_div(allowance_abs, gross_ar_est)

    return {
        "year": year,
        "period": period,
        "reprt_code": reprt_code,
        "fs_div_used": fs_div,
        "period_days": period_days,
        "revenue": revenue,
        "trade_receivables_end": ar_current,
        "trade_receivables_prior": ar_prior,
        "trade_receivables_average": _round(avg_ar, 0),
        "allowance_for_doubtful_accounts": allowance,
        "estimated_gross_trade_receivables": _round(gross_ar_est, 0),
        "dso_average_ar_days": _round(dso_avg * period_days if dso_avg is not None else None, 2),
        "dso_ending_ar_days_proxy": _round(dso_end * period_days if dso_end is not None else None, 2),
        "ar_allowance_ratio_to_reported_ar": _round(ratio_reported, 4),
        "ar_allowance_ratio_to_estimated_gross_ar": _round(ratio_gross, 4),
        "formula_notes": {
            "dso_average_ar_days": "평균 매출채권 / 매출액 * 기간일수. 신용매출이 공시되지 않으면 매출액을 proxy로 사용.",
            "dso_ending_ar_days_proxy": "기말 매출채권 / 매출액 * 기간일수. 기초 매출채권을 못 잡을 때 보조 proxy.",
            "ar_allowance_ratio_to_reported_ar": "대손충당금 절댓값 / 보고된 매출채권 절댓값. 보고 매출채권이 순액인지 총액인지 확인 필요.",
            "ar_allowance_ratio_to_estimated_gross_ar": "대손충당금 절댓값 / (보고 매출채권 절댓값 + 대손충당금 절댓값). 보고 매출채권이 순액일 때의 보수적 proxy.",
        },
        "matched_accounts": {
            "revenue": revenue_row,
            "trade_receivables": ar_row,
            "allowance": allowance_row,
            "all_revenue_candidates": matches["revenue"][:5],
            "all_trade_receivable_candidates": matches["trade_receivables"][:8],
            "all_allowance_candidates": matches["allowance"][:8],
        },
    }


def _get_supply_contract_disclosures(api_key: str, corp_code: str, year: int) -> tuple[list[dict[str, Any]], list[str], dict[str, Any]]:
    """단일판매·공급계약 후보 공시 검색 + 0건 검증 audit 저장."""
    search_targets = [
        ("B", "B001", "주요사항보고서"),
        ("I", "I001", "거래소 수시공시"),
        # 일부 DART 응답에서 detail 필터가 누락/불일치할 수 있어 broad search도 보조로 남긴다.
        (None, None, "전체공시명보조검색"),
    ]
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    seen: set[str] = set()
    audit_targets: list[dict[str, Any]] = []
    all_report_name_candidates: list[dict[str, Any]] = []

    for pblntf_ty, detail_ty, source_label in search_targets:
        items, errs = _list_disclosures(
            api_key,
            corp_code,
            year=year,
            pblntf_ty=pblntf_ty,
            pblntf_detail_ty=detail_ty,
            last_reprt_at=None,
            max_pages=10 if pblntf_ty is None else 5,
        )
        errors.extend(errs)
        checked_count = 0
        matched_count = 0
        for item in items:
            checked_count += 1
            report_nm = _safe_str(item.get("report_nm"))
            if not report_nm:
                continue
            keyword_hits = [kw for kw in CONTRACT_REPORT_KEYWORDS if kw in report_nm]
            if keyword_hits:
                matched_count += 1
                key = _safe_str(item.get("rcept_no")) or f"{source_label}:{report_nm}:{item.get('rcept_dt')}"
                candidate = {
                    "year": year,
                    "source_label": source_label,
                    "pblntf_ty": pblntf_ty,
                    "pblntf_detail_ty": detail_ty,
                    "report_nm": report_nm,
                    "keyword_hits": keyword_hits,
                    "rcept_no": _safe_str(item.get("rcept_no")),
                    "rcept_dt": _safe_str(item.get("rcept_dt")),
                    "corp_cls": _safe_str(item.get("corp_cls")),
                    "rm": _safe_str(item.get("rm")),
                }
                if key not in seen:
                    seen.add(key)
                    rows.append(candidate)
            elif len(all_report_name_candidates) < 50:
                all_report_name_candidates.append({
                    "source_label": source_label,
                    "report_nm": report_nm,
                    "rcept_no": _safe_str(item.get("rcept_no")),
                    "rcept_dt": _safe_str(item.get("rcept_dt")),
                })
        audit_targets.append({
            "source_label": source_label,
            "pblntf_ty": pblntf_ty,
            "pblntf_detail_ty": detail_ty,
            "checked_report_count": checked_count,
            "matched_keyword_count": matched_count,
            "keywords": CONTRACT_REPORT_KEYWORDS,
        })

    audit = {
        "year": year,
        "search_done": True,
        "search_targets": audit_targets,
        "total_checked_report_count": sum(x.get("checked_report_count", 0) for x in audit_targets),
        "matched_disclosure_count": len(rows),
        "zero_result_interpretation": "matched keyword disclosure not found" if not rows else "matched disclosure found",
        "unmatched_report_name_samples": all_report_name_candidates[:30],
    }
    return sorted(rows, key=lambda x: x.get("rcept_dt", ""), reverse=True), errors, audit


def _looks_like_non_customer_context(context: str) -> bool:
    lower = _clean_text(context).lower()
    hard_exclude = [
        "지분율", "장부가액", "관계회사", "종속회사", "타법인", "소유", "주식", "보통주", "우선주",
        "공장", "토지", "건물", "기계장치", "감가상각", "차입금", "이자율", "환율", "민감도",
        "내수", "수출", "지역", "사업부문", "부문", "제품", "품목", "가동률", "원가", "마진",
        "합계", "소계", "자산", "부채", "자본", "임직원", "임원", "급여", "연혁",
    ]
    return any(x.lower() in lower for x in hard_exclude)


def _parse_customer_concentration_candidates(snippets: list[dict[str, Any]], *, revenue: int | None = None) -> dict[str, Any]:
    """고객사 집중도 후보를 보수적으로 수집한다.

    원문 XML 표가 평문으로 깨져 내려오면 관계회사 지분율/제품별 매출비중/수출비중이 고객사 비중처럼 잡히는 문제가 있다.
    따라서 confirmed_value_pct는 '상위 고객 매출액과 총매출액'이 직접 매칭될 때만 채우고,
    일반 % 숫자는 high-noise 후보로만 보관한다.
    """
    candidates: list[dict[str, Any]] = []
    filtered_out_count = 0
    for snip in snippets:
        text = _clean_text(snip.get("snippet"))
        if not text:
            continue
        for match in re.finditer(r"(\d{1,3}(?:\.\d+)?)\s*%", text):
            pct = float(match.group(1))
            if pct <= 0 or pct > 100:
                continue
            start = max(0, match.start() - 120)
            end = min(len(text), match.end() + 120)
            context = text[start:end]
            lower = context.lower()
            has_customer_context = any(kw.lower() in lower for kw in CUSTOMER_CONTEXT_KEYWORDS)
            if not has_customer_context or _looks_like_non_customer_context(context):
                filtered_out_count += 1
                continue
            candidates.append({
                "pct": pct,
                "context": context,
                "source_keyword": snip.get("keyword"),
                "confidence": "low",
                "candidate_type": "percentage_context_only",
                "note": "고객/거래처 문맥의 % 후보이나 제품/지역/지분율 오탐 가능성이 있어 확정값으로 쓰지 않음.",
            })

        # 금액 기반 후보는 고객/거래처/매출처 문맥 + 금액 단위가 명확하고, 비고객 문맥이 아니어야 한다.
        for match in re.finditer(r"([가-힣A-Za-z0-9_\- ]{0,40}(?:고객|거래처|매출처)[가-힣A-Za-z0-9_\- ]{0,40}).{0,60}?([\(\)-]?\d[\d,]{3,})(?:\s*)(백만원|천원|원)", text):
            if revenue is None or revenue == 0:
                continue
            context = text[max(0, match.start() - 120): min(len(text), match.end() + 120)]
            if _looks_like_non_customer_context(context):
                filtered_out_count += 1
                continue
            label = _clean_text(match.group(1))[:100]
            amount = _parse_amount(match.group(2))
            unit = match.group(3) or "원"
            if amount is None:
                continue
            amount_krw = amount
            if unit == "백만원":
                amount_krw = amount * 1_000_000
            elif unit == "천원":
                amount_krw = amount * 1_000
            ratio = _safe_div(abs(amount_krw), abs(revenue))
            if ratio is None or ratio <= 0 or ratio > 1.0:
                continue
            candidates.append({
                "amount_label": label,
                "amount": amount,
                "amount_unit": unit,
                "amount_krw_estimated": amount_krw,
                "pct": round(ratio * 100, 2),
                "context": context,
                "source_keyword": snip.get("keyword"),
                "confidence": "medium",
                "candidate_type": "amount_to_revenue_candidate",
                "note": "고객 금액/총매출 기반 후보. 표 구조와 계정 맥락 확인 전까지 확정값으로 쓰지 않음.",
            })

    # 중복 후보 제거
    deduped: list[dict[str, Any]] = []
    seen: set[tuple[Any, str]] = set()
    for c in candidates:
        key = (c.get("pct"), _clean_text(c.get("context"))[:120])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(c)

    deduped = sorted(deduped, key=lambda x: (x.get("confidence") == "medium", x.get("pct") or 0), reverse=True)[:10]
    best = deduped[0] if deduped else None
    return {
        "formula": "top_customer_sales / total_revenue",
        "confirmed_value_pct": None,
        "best_candidate_pct": best.get("pct") if best else None,
        "candidate_count": len(deduped),
        "filtered_out_count": filtered_out_count,
        "candidates": deduped,
        "calculation_status": "candidate_only" if deduped else "not_found_or_not_disclosed",
        "caution": "상위 고객 매출액과 총매출액이 명확히 매칭되는 경우에만 confirmed_value_pct를 채운다. 관계회사 지분율/제품별 매출비중/수출비중은 제외한다.",
    }



def _combined_snippets(snippets: list[dict[str, Any]], *, max_chars: int = 30000) -> str:
    parts: list[str] = []
    for snip in snippets or []:
        text = _clean_text(snip.get("snippet"))
        if text:
            parts.append(text)
        if sum(len(x) for x in parts) >= max_chars:
            break
    return " ".join(parts)[:max_chars]


def _keyword_hits_in_text(text: str, keywords: list[str]) -> list[str]:
    clean = _clean_text(text).lower()
    hits: list[str] = []
    for kw in keywords:
        if kw.lower() in clean and kw not in hits:
            hits.append(kw)
    return hits


def _source_snippet_hits(snippets: list[dict[str, Any]], keywords: list[str], *, limit: int = 5) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    seen: set[str] = set()
    for snip in snippets or []:
        text = _clean_text(snip.get("snippet"))
        if not text:
            continue
        for kw in keywords:
            idx = text.lower().find(kw.lower())
            if idx < 0:
                continue
            start = max(0, idx - 180)
            end = min(len(text), idx + len(kw) + 420)
            excerpt = text[start:end]
            key = f"{kw}:{excerpt[:120]}"
            if key in seen:
                continue
            seen.add(key)
            hits.append({
                "keyword": kw,
                "source_keyword": snip.get("keyword"),
                "snippet": excerpt,
            })
            if len(hits) >= limit:
                return hits
    return hits


def _extract_named_counterparty_mentions(snippets: list[dict[str, Any]], *, limit: int = 20) -> list[dict[str, Any]]:
    mentions: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for snip in snippets or []:
        text = _clean_text(snip.get("snippet"))
        if not text:
            continue
        for name in KNOWN_COUNTERPARTY_TERMS:
            for m in re.finditer(re.escape(name), text, flags=re.IGNORECASE):
                ctx = text[max(0, m.start() - 150): min(len(text), m.end() + 180)]
                if _looks_like_non_customer_context(ctx):
                    continue
                key = (name.lower(), ctx[:120])
                if key in seen:
                    continue
                seen.add(key)
                mentions.append({
                    "name": name,
                    "context": ctx,
                    "source_keyword": snip.get("keyword"),
                    "confidence": "candidate_context_only",
                    "note": "공시 텍스트의 고객/판매경로/거래처 후보명. 상위 고객 확정값으로 직접 사용하지 않음.",
                })
                if len(mentions) >= limit:
                    return mentions
    return mentions


def _extract_amount_candidates_near_keywords(snippets: list[dict[str, Any]], keywords: list[str], *, limit: int = 12) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    seen: set[str] = set()
    amount_pattern = re.compile(r"([\(\)-]?\d[\d,]{2,})(?:\s*)(백만원|천원|원)")
    for snip in snippets or []:
        text = _clean_text(snip.get("snippet"))
        if not text:
            continue
        for kw in keywords:
            for km in re.finditer(re.escape(kw), text, flags=re.IGNORECASE):
                window = text[max(0, km.start() - 250): min(len(text), km.end() + 700)]
                for am in amount_pattern.finditer(window):
                    raw_amount = am.group(1)
                    unit = am.group(2)
                    amount = _parse_amount(raw_amount)
                    if amount is None:
                        continue
                    krw = amount * 1_000_000 if unit == "백만원" else amount * 1_000 if unit == "천원" else amount
                    key = f"{kw}:{raw_amount}:{unit}:{window[:80]}"
                    if key in seen:
                        continue
                    seen.add(key)
                    candidates.append({
                        "keyword": kw,
                        "amount": amount,
                        "unit": unit,
                        "amount_krw_estimated": krw,
                        "context": window,
                        "source_keyword": snip.get("keyword"),
                        "confidence": "candidate_only",
                    })
                    if len(candidates) >= limit:
                        return candidates
    return candidates


def _build_major_customer_10pct_disclosure(
    customer_snips: list[dict[str, Any]],
    segment_snips: list[dict[str, Any]],
    concentration: dict[str, Any],
) -> dict[str, Any]:
    snippets = customer_snips + segment_snips
    text = _combined_snippets(snippets)
    # 10% 숫자는 환율/지분율/민감도 등에서도 자주 나오므로, '주요 고객/외부고객' 문맥과 함께 있을 때만 flag를 세운다.
    section_hits = _source_snippet_hits(snippets, ["주요 고객에 대한 정보", "주요 고객", "주요고객", "외부고객", "단일 고객", "major customer"], limit=8)
    source_hits = _source_snippet_hits(snippets, MAJOR_CUSTOMER_DISCLOSURE_KEYWORDS, limit=8)
    confirmed_pct = concentration.get("confirmed_value_pct")
    candidate_pct = concentration.get("best_candidate_pct")
    confirmed = confirmed_pct is not None and float(confirmed_pct) >= 10.0
    explicit_10pct_hits: list[dict[str, Any]] = []
    for snip in snippets:
        body = _clean_text(snip.get("snippet"))
        if not body:
            continue
        for m in re.finditer(r"(10\s*%|10퍼센트|10프로)", body, flags=re.IGNORECASE):
            ctx = body[max(0, m.start() - 120): min(len(body), m.end() + 180)]
            if _looks_like_non_customer_context(ctx):
                continue
            if any(k in ctx for k in ["주요 고객", "주요고객", "외부고객", "단일 고객", "단일고객", "한 고객", "고객으로부터"]):
                explicit_10pct_hits.append({
                    "keyword": m.group(0),
                    "source_keyword": snip.get("keyword"),
                    "snippet": ctx,
                })
                if len(explicit_10pct_hits) >= 5:
                    break
        if len(explicit_10pct_hits) >= 5:
            break
    disclosure_detected = bool(confirmed or explicit_10pct_hits)
    section_detected = bool(section_hits)
    if confirmed:
        status = "confirmed"
    elif disclosure_detected:
        status = "explicit_10pct_disclosure_text_detected"
    elif section_detected:
        status = "major_customer_section_detected_no_10pct_value"
    else:
        status = "not_disclosed_or_not_found"
    return {
        "disclosure_detected": disclosure_detected,
        "major_customer_section_detected": section_detected,
        "threshold_basis": "IFRS 8 / major external customer >= 10% of revenue",
        "disclosed_customer_name_required": False,
        "confirmed_value_pct": confirmed_pct,
        "best_candidate_pct": candidate_pct,
        "disclosed_revenue_amount": None,
        "disclosed_segment": None,
        "source_snippets": explicit_10pct_hits or section_hits or source_hits[:3],
        "calculation_status": status,
        "basis_note": RESEARCH_ENHANCEMENT_BASIS["major_customer_10pct_disclosure"],
    }

def _build_order_backlog_visibility(order_snips: list[dict[str, Any]]) -> dict[str, Any]:
    text = _combined_snippets(order_snips)
    backlog_candidates = _extract_amount_candidates_near_keywords(order_snips, ["수주잔고", "수주잔액", "수주상황", "계약잔액", "backlog"], limit=8)
    not_disclosed_hits = _source_snippet_hits(order_snips, BACKLOG_NOT_DISCLOSED_KEYWORDS, limit=5)
    recurring_hits = _source_snippet_hits(order_snips, RECURRING_ORDER_KEYWORDS, limit=5)
    recurring = bool(recurring_hits) or ("발주" in text and ("한달" in text or "한 달" in text or "수시" in text))
    backlog_disclosed = bool(backlog_candidates) and not bool(not_disclosed_hits)
    if backlog_disclosed:
        status = "backlog_amount_candidate_found"
    elif recurring:
        status = "recurring_orders_but_no_backlog_amount"
    elif not_disclosed_hits:
        status = "backlog_not_disclosed_reason_found"
    elif order_snips:
        status = "order_note_found_without_amount"
    else:
        status = "insufficient"
    return {
        "backlog_amount": None,
        "backlog_to_sales_ratio": None,
        "backlog_growth_rate": None,
        "backlog_disclosed": backlog_disclosed,
        "backlog_amount_candidates": backlog_candidates,
        "backlog_not_disclosed_reason": not_disclosed_hits[0]["snippet"] if not_disclosed_hits else None,
        "backlog_not_disclosed_reason_snippets": not_disclosed_hits,
        "recurring_order_cycle_detected": recurring,
        "order_cycle_text": recurring_hits[0]["snippet"] if recurring_hits else None,
        "recurring_order_snippets": recurring_hits,
        "future_revenue_visibility_status": status,
        "basis_note": RESEARCH_ENHANCEMENT_BASIS["order_backlog_visibility"],
    }


def _build_contract_balance_metrics(recv_snips: list[dict[str, Any]], order_snips: list[dict[str, Any]], fallback_fin: dict[str, Any]) -> dict[str, Any]:
    snippets = recv_snips + order_snips
    source_hits = _source_snippet_hits(snippets, CONTRACT_BALANCE_KEYWORDS, limit=8)
    candidates = _extract_amount_candidates_near_keywords(snippets, CONTRACT_BALANCE_KEYWORDS, limit=12)
    note_available = bool(source_hits)
    status = "note_detected_value_candidates_only" if candidates else "note_detected_value_not_parsed" if note_available else "not_found"
    return {
        "contract_asset_end": None,
        "contract_liability_end": None,
        "receivables_end": fallback_fin.get("trade_receivables_end"),
        "contract_balance_note_available": note_available,
        "remaining_performance_obligation_amount": None,
        "remaining_performance_obligation_timing": None,
        "source_keywords": CONTRACT_BALANCE_KEYWORDS,
        "source_snippets": source_hits,
        "amount_candidates": candidates,
        "calculation_status": status,
        "basis_note": RESEARCH_ENHANCEMENT_BASIS["contract_balance_metrics"],
    }


def _pct_change(current: int | float | None, previous: int | float | None) -> float | None:
    if current is None or previous in (None, 0):
        return None
    try:
        return round((float(current) - float(previous)) / abs(float(previous)), 4)
    except Exception:
        return None


def _avg(values: list[float]) -> float | None:
    vals = [float(v) for v in values if v is not None]
    if not vals:
        return None
    return round(sum(vals) / len(vals), 2)


def _pstdev(values: list[float]) -> float | None:
    vals = [float(v) for v in values if v is not None]
    if len(vals) < 2:
        return None
    mean = sum(vals) / len(vals)
    return round((sum((x - mean) ** 2 for x in vals) / len(vals)) ** 0.5, 2)


def _build_receivable_collection_quality(year: int, fin_by_year: dict[int, dict[str, Any]]) -> dict[str, Any]:
    fin = fin_by_year.get(year, {})
    prev = fin_by_year.get(year - 1, {})
    dso = fin.get("dso_average_ar_days")
    dso_proxy = fin.get("dso_ending_ar_days_proxy")
    prev_dso = prev.get("dso_average_ar_days")
    dso_yoy = None if dso is None or prev_dso is None else round(float(dso) - float(prev_dso), 2)
    recent_dsos: list[float] = []
    for y in range(year - 2, year + 1):
        val = (fin_by_year.get(y) or {}).get("dso_average_ar_days")
        if val is not None:
            recent_dsos.append(float(val))
    ar_growth = _pct_change(fin.get("trade_receivables_end"), prev.get("trade_receivables_end"))
    sales_growth = _pct_change(fin.get("revenue"), prev.get("revenue"))
    ar_minus_sales = None if ar_growth is None or sales_growth is None else round(ar_growth - sales_growth, 4)
    if dso is None and dso_proxy is None:
        flag = "insufficient"
    elif (dso_yoy is not None and dso_yoy >= 5.0) or (ar_minus_sales is not None and ar_minus_sales >= 0.10):
        flag = "deteriorating"
    elif dso_yoy is not None and dso_yoy <= -3.0 and (ar_minus_sales is None or ar_minus_sales <= 0.05):
        flag = "improving"
    else:
        flag = "stable"
    return {
        "dso_average_ar_days": dso,
        "dso_ending_ar_days_proxy": dso_proxy,
        "dso_yoy_change_days": dso_yoy,
        "dso_3y_average": _avg(recent_dsos),
        "dso_3y_volatility": _pstdev(recent_dsos),
        "ar_growth_rate": ar_growth,
        "sales_growth_rate": sales_growth,
        "ar_growth_minus_sales_growth": ar_minus_sales,
        "collection_quality_flag": flag,
        "basis_note": RESEARCH_ENHANCEMENT_BASIS["receivable_collection_quality"],
    }


def _build_bad_debt_risk_indicators(year: int, fin_by_year: dict[int, dict[str, Any]], recv_snips: list[dict[str, Any]]) -> dict[str, Any]:
    fin = fin_by_year.get(year, {})
    prev = fin_by_year.get(year - 1, {})
    text = _combined_snippets(recv_snips)
    hits = _keyword_hits_in_text(text, CREDIT_LOSS_KEYWORDS)
    source_hits = _source_snippet_hits(recv_snips, CREDIT_LOSS_KEYWORDS, limit=8)
    allowance = fin.get("allowance_for_doubtful_accounts")
    allowance_yoy = _pct_change(abs(allowance) if allowance is not None else None, abs(prev.get("allowance_for_doubtful_accounts")) if prev.get("allowance_for_doubtful_accounts") is not None else None)
    ratio = fin.get("ar_allowance_ratio_to_reported_ar")
    dso = fin.get("dso_average_ar_days") or fin.get("dso_ending_ar_days_proxy")
    if ratio is None and dso is None:
        status = "insufficient"
    elif (ratio is not None and ratio >= 0.05) or (dso is not None and dso >= 90):
        status = "elevated"
    elif (ratio is not None and ratio >= 0.02) or (dso is not None and dso >= 60):
        status = "moderate"
    else:
        status = "low"
    return {
        "allowance_for_doubtful_accounts": allowance,
        "allowance_ratio_reported_ar": ratio,
        "allowance_ratio_estimated_gross_ar": fin.get("ar_allowance_ratio_to_estimated_gross_ar"),
        "allowance_yoy_change": allowance_yoy,
        "credit_loss_keywords_detected": hits,
        "credit_loss_source_snippets": source_hits,
        "aging_note_available": bool(_keyword_hits_in_text(text, AGING_KEYWORDS)),
        "individual_impairment_note_available": bool(_keyword_hits_in_text(text, INDIVIDUAL_IMPAIRMENT_KEYWORDS)),
        "collective_impairment_note_available": bool(_keyword_hits_in_text(text, COLLECTIVE_IMPAIRMENT_KEYWORDS)),
        "bad_debt_risk_status": status,
        "basis_note": RESEARCH_ENHANCEMENT_BASIS["bad_debt_risk_indicators"],
    }


def _build_customer_contract_research_enhancements(
    *,
    year: int,
    major_snips: list[dict[str, Any]],
    order_snips: list[dict[str, Any]],
    recv_snips: list[dict[str, Any]],
    segment_snips: list[dict[str, Any]],
    concentration: dict[str, Any],
    fallback_fin: dict[str, Any],
    fin_by_year: dict[int, dict[str, Any]],
) -> dict[str, Any]:
    named_mentions = _extract_named_counterparty_mentions(major_snips + segment_snips + order_snips, limit=20)
    major_customer = _build_major_customer_10pct_disclosure(major_snips, segment_snips, concentration)
    major_customer["named_customer_mentions"] = named_mentions
    return {
        "major_customer_10pct_disclosure": major_customer,
        "order_backlog_visibility": _build_order_backlog_visibility(order_snips),
        "contract_balance_metrics": _build_contract_balance_metrics(recv_snips, order_snips, fallback_fin),
        "receivable_collection_quality": _build_receivable_collection_quality(year, fin_by_year),
        "bad_debt_risk_indicators": _build_bad_debt_risk_indicators(year, fin_by_year, recv_snips),
    }

def _collect_year_data(api_key: str, corp_code: str, year: int) -> dict[str, Any]:
    year_record: dict[str, Any] = {
        "year": year,
        "periodic_reports": {},
        "financial_metrics": {},
        "supply_contract_disclosures": [],
        "source_map": [],
        "warnings": [],
        "errors": [],
    }

    reports, report_errors = _get_periodic_report_items(api_key, corp_code, year)
    year_record["errors"].extend(report_errors)
    year_record["periodic_report_index"] = reports
    missing_periods = [p for p in PERIOD_ORDER if p not in reports]
    if missing_periods:
        year_record["warnings"].append(f"{year}: 정기보고서 원문 미확인 기간={missing_periods} (미제출/검색결과 없음일 수 있음)")

    for period, item in sorted(reports.items(), key=lambda kv: PERIOD_ORDER.index(kv[0])):
        rcept_no = item.get("rcept_no")
        if not rcept_no:
            year_record["warnings"].append(f"{year}/{period}: rcept_no 없음")
            continue
        text, err, doc_meta = _download_document_text(api_key, rcept_no)
        source_id = f"dart_document:{year}:{period}:{rcept_no}"
        src = {
            "source_id": source_id,
            "source_type": "dart_document_xml_zip",
            "year": year,
            "period": period,
            "report_label": item.get("report_label"),
            "report_nm": item.get("report_nm"),
            "rcept_no": rcept_no,
            "rcept_dt": item.get("rcept_dt"),
            "query_bgn_de": item.get("query_bgn_de"),
            "query_end_de": item.get("query_end_de"),
            "report_match_status": item.get("report_match_status"),
            "document_meta": doc_meta,
        }
        year_record["source_map"].append(src)
        if err or not text:
            year_record["warnings"].append(f"{year}/{period}: document download failed: {err}")
            continue

        order_snippets = _keyword_windows(text, ORDER_KEYWORDS, limit=5)
        customer_snippets = _keyword_windows(text, CUSTOMER_KEYWORDS, limit=6)
        receivable_snippets = _keyword_windows(text, RECEIVABLE_KEYWORDS, limit=6)
        segment_snippets = _keyword_windows(text, SEGMENT_KEYWORDS, limit=6)

        year_record["periodic_reports"][period] = {
            **item,
            "source_id": source_id,
            "note_snippets": {
                "order_backlog": order_snippets,
                "major_customer": customer_snippets,
                "receivables_and_allowance": receivable_snippets,
                "segment_major_customer": segment_snippets,
            },
            "note_flags": _all_keyword_flags(
                " ".join(s.get("snippet", "") for s in order_snippets + customer_snippets + receivable_snippets + segment_snippets),
                {
                    "order_backlog": ORDER_KEYWORDS,
                    "major_customer": CUSTOMER_KEYWORDS,
                    "receivables": RECEIVABLE_KEYWORDS,
                    "segment": SEGMENT_KEYWORDS,
                },
            ),
        }

    # 재무제표 API: 정기보고서 원문 존재 여부와 별도로 시도한다.
    for period, meta in PERIODIC_REPORTS.items():
        reprt_code = meta["reprt_code"]
        rows, fs_div, fin_errors = _get_financial_rows(api_key, corp_code, year, reprt_code)
        year_record["errors"].extend(fin_errors)
        source_id = f"dart_financial:{year}:{period}:{reprt_code}:{fs_div or 'NA'}"
        year_record["source_map"].append({
            "source_id": source_id,
            "source_type": "opendart_fnlttSinglAcntAll",
            "year": year,
            "period": period,
            "reprt_code": reprt_code,
            "fs_div_used": fs_div,
            "row_count": len(rows),
        })
        if rows:
            metric = _pick_financial_values(rows, year=year, reprt_code=reprt_code, fs_div=fs_div)
            metric["source_id"] = source_id
            year_record["financial_metrics"][period] = metric

    supply_rows, supply_errors, supply_audit = _get_supply_contract_disclosures(api_key, corp_code, year)
    year_record["errors"].extend(supply_errors)
    year_record["supply_contract_disclosures"] = supply_rows
    year_record["supply_contract_search_audit"] = supply_audit
    year_record["source_map"].append({
        "source_id": f"dart_supply_contract_search_audit:{year}",
        "source_type": "opendart_list_supply_contract_search_audit",
        **supply_audit,
    })
    for row in supply_rows:
        year_record["source_map"].append({
            "source_id": f"dart_supply_contract:{year}:{row.get('rcept_no')}",
            "source_type": "opendart_list_supply_contract_candidate",
            **row,
        })

    return year_record


def _normalize_customer(raw: dict[str, Any]) -> dict[str, Any]:
    years = raw.get("years") or []
    by_year = raw.get("by_year") or {}
    yearly: dict[str, Any] = {}
    coverage_counts = {
        "annual_report_found": 0,
        "major_customer_note_found": 0,
        "order_backlog_note_found": 0,
        "receivable_note_found": 0,
        "segment_note_found": 0,
        "financial_revenue_found": 0,
        "financial_ar_found": 0,
        "allowance_found": 0,
        "dso_calculable": 0,
        "supply_contract_search_done": 0,
        "research_enhancement_generated": 0,
        "order_backlog_visibility_generated": 0,
        "contract_balance_checked": 0,
        "receivable_quality_generated": 0,
        "bad_debt_risk_checked": 0,
    }

    all_supply_count = 0
    all_warnings: list[str] = []
    all_errors: list[str] = []

    # 연도별 추세 계산을 위해 annual 재무값을 먼저 모은다. annual이 없으면 첫 번째 가용 period를 fallback으로 사용한다.
    fin_by_year: dict[int, dict[str, Any]] = {}
    for y in years:
        rec0 = by_year.get(str(y), {})
        fin0 = rec0.get("financial_metrics") or {}
        fin_by_year[int(y)] = fin0.get("annual") or next(iter(fin0.values()), {})

    for year in years:
        ykey = str(year)
        rec = by_year.get(ykey, {})
        reports = rec.get("periodic_reports") or {}
        report_index = rec.get("periodic_report_index") or {}
        supply_audit = rec.get("supply_contract_search_audit") or {}
        report_integrity = {
            "expected_periods": PERIOD_ORDER,
            "found_periods": sorted(list(reports.keys()), key=lambda p: PERIOD_ORDER.index(p) if p in PERIOD_ORDER else 99),
            "missing_periods": [p for p in PERIOD_ORDER if p not in reports],
            "period_to_report_name": {p: (reports.get(p) or {}).get("report_nm") for p in PERIOD_ORDER if p in reports},
            "period_to_rcept_no": {p: (reports.get(p) or {}).get("rcept_no") for p in PERIOD_ORDER if p in reports},
            "duplicate_rcept_no_periods": {},
        }
        rcept_to_periods: dict[str, list[str]] = {}
        for p, payload in reports.items():
            rn = _safe_str(payload.get("rcept_no"))
            if rn:
                rcept_to_periods.setdefault(rn, []).append(p)
        report_integrity["duplicate_rcept_no_periods"] = {k: v for k, v in rcept_to_periods.items() if len(v) > 1}
        annual = reports.get("annual") or {}
        annual_fin = (rec.get("financial_metrics") or {}).get("annual") or {}
        fallback_fin = annual_fin or next(iter((rec.get("financial_metrics") or {}).values()), {})

        major_snips = []
        order_snips = []
        recv_snips = []
        segment_snips = []
        for period_payload in reports.values():
            snippets = period_payload.get("note_snippets") or {}
            major_snips.extend(snippets.get("major_customer") or [])
            order_snips.extend(snippets.get("order_backlog") or [])
            recv_snips.extend(snippets.get("receivables_and_allowance") or [])
            segment_snips.extend(snippets.get("segment_major_customer") or [])

        if annual:
            coverage_counts["annual_report_found"] += 1
        if major_snips:
            coverage_counts["major_customer_note_found"] += 1
        if order_snips:
            coverage_counts["order_backlog_note_found"] += 1
        if recv_snips:
            coverage_counts["receivable_note_found"] += 1
        if segment_snips:
            coverage_counts["segment_note_found"] += 1
        if fallback_fin.get("revenue") is not None:
            coverage_counts["financial_revenue_found"] += 1
        if fallback_fin.get("trade_receivables_end") is not None:
            coverage_counts["financial_ar_found"] += 1
        if fallback_fin.get("allowance_for_doubtful_accounts") is not None:
            coverage_counts["allowance_found"] += 1
        if fallback_fin.get("dso_average_ar_days") is not None or fallback_fin.get("dso_ending_ar_days_proxy") is not None:
            coverage_counts["dso_calculable"] += 1
        coverage_counts["supply_contract_search_done"] += 1

        supply = rec.get("supply_contract_disclosures") or []
        all_supply_count += len(supply)
        all_warnings.extend([f"{year}: {x}" for x in (rec.get("warnings") or [])])
        all_errors.extend([f"{year}: {x}" for x in (rec.get("errors") or [])])

        concentration = _parse_customer_concentration_candidates(
            major_snips + segment_snips,
            revenue=fallback_fin.get("revenue"),
        )
        research_enhancements = _build_customer_contract_research_enhancements(
            year=int(year),
            major_snips=major_snips,
            order_snips=order_snips,
            recv_snips=recv_snips,
            segment_snips=segment_snips,
            concentration=concentration,
            fallback_fin=fallback_fin,
            fin_by_year=fin_by_year,
        )
        coverage_counts["research_enhancement_generated"] += 1
        coverage_counts["order_backlog_visibility_generated"] += 1
        coverage_counts["contract_balance_checked"] += 1
        coverage_counts["receivable_quality_generated"] += 1
        coverage_counts["bad_debt_risk_checked"] += 1

        yearly[ykey] = {
            "reports_found": sorted(list(reports.keys()), key=lambda p: PERIOD_ORDER.index(p) if p in PERIOD_ORDER else 99),
            "report_integrity": report_integrity,
            "supply_contract_search_audit": supply_audit,
            "major_customer_note_available": bool(major_snips),
            "order_backlog_note_available": bool(order_snips),
            "receivable_note_available": bool(recv_snips),
            "segment_major_customer_note_available": bool(segment_snips),
            "supply_contract_disclosure_count": len(supply),
            "supply_contract_disclosures": supply[:20],
            "customer_concentration": concentration,
            "customer_contract_research_enhancements": research_enhancements,
            "receivable_collection_metrics": {
                "source_period_used": fallback_fin.get("period"),
                "source_id": fallback_fin.get("source_id"),
                "revenue": fallback_fin.get("revenue"),
                "trade_receivables_end": fallback_fin.get("trade_receivables_end"),
                "trade_receivables_prior": fallback_fin.get("trade_receivables_prior"),
                "trade_receivables_average": fallback_fin.get("trade_receivables_average"),
                "allowance_for_doubtful_accounts": fallback_fin.get("allowance_for_doubtful_accounts"),
                "estimated_gross_trade_receivables": fallback_fin.get("estimated_gross_trade_receivables"),
                "dso_average_ar_days": fallback_fin.get("dso_average_ar_days"),
                "dso_ending_ar_days_proxy": fallback_fin.get("dso_ending_ar_days_proxy"),
                "ar_allowance_ratio_to_reported_ar": fallback_fin.get("ar_allowance_ratio_to_reported_ar"),
                "ar_allowance_ratio_to_estimated_gross_ar": fallback_fin.get("ar_allowance_ratio_to_estimated_gross_ar"),
                "formula_notes": fallback_fin.get("formula_notes"),
            },
            "raw_snippet_counts": {
                "major_customer": len(major_snips),
                "order_backlog": len(order_snips),
                "receivables_and_allowance": len(recv_snips),
                "segment_major_customer": len(segment_snips),
            },
        }

    attempted = len(years)
    required_keys = [
        "major_customer_note_found",
        "order_backlog_note_found",
        "receivable_note_found",
        "segment_note_found",
        "financial_revenue_found",
        "financial_ar_found",
        "dso_calculable",
        "supply_contract_search_done",
    ]
    max_score = max(1, attempted * len(required_keys))
    score = sum(coverage_counts[k] for k in required_keys) / max_score

    return {
        "metric_definitions": {
            "top_customer_concentration": "상위 고객 매출 / 총매출. 상위 고객 매출액이 명확할 때만 confirmed value로 사용.",
            "ar_allowance_ratio": "대손충당금 / 매출채권. 총액/순액 불확실성을 고려해 reported AR 기준과 estimated gross AR 기준을 함께 저장.",
            "dso_average_ar_days": "평균 매출채권 / 매출액 * 기간일수. 신용매출이 없으면 총매출액 proxy.",
            "dso_ending_ar_days_proxy": "기말 매출채권 / 매출액 * 기간일수. 평균 매출채권이 없을 때 보조 proxy.",
            "major_customer_10pct_disclosure": "IFRS 8 기준 단일 외부고객 매출 10% 이상 공시/문맥 탐지. 고객명은 필수 공개가 아닐 수 있음.",
            "order_backlog_visibility": "수주잔고 금액, 수주잔고 미작성 사유, 반복발주 문맥을 분리 저장해 미래 매출 가시성 proxy로 사용.",
            "contract_balance_metrics": "IFRS 15 기준 계약자산·계약부채·계약잔액·미이행 수행의무 문맥 및 후보 금액 저장.",
            "receivable_collection_quality": "DSO 전년 대비 변화, 3년 평균/변동성, 매출채권 증가율과 매출 증가율 차이로 회수 품질 proxy 생성.",
            "bad_debt_risk_indicators": "대손충당금/손실충당금/기대신용손실/연령분석/연체 문맥과 충당금 추세를 저장.",
        },
        "yearly_metrics": yearly,
        "supply_contract_total_count": all_supply_count,
        "data_quality": {
            "years_attempted": attempted,
            "coverage_counts": coverage_counts,
            "coverage_ratio": round(score, 4),
            "warning_count": len(all_warnings),
            "error_count": len(all_errors),
            "warnings": all_warnings[:100],
            "errors": all_errors[:100],
        },
    }


def _validate_customer(normalized: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    dq = normalized.get("data_quality", {})
    counts = dq.get("coverage_counts", {})
    years_attempted = int(dq.get("years_attempted") or 0)
    if years_attempted == 0:
        return ["수집 대상 연도가 없습니다."]
    if counts.get("financial_ar_found", 0) == 0:
        issues.append("매출채권 계정을 하나도 찾지 못했습니다. DART 전체재무제표 계정명 매핑 보강 필요.")
    if counts.get("financial_revenue_found", 0) == 0:
        issues.append("매출액/영업수익 계정을 하나도 찾지 못했습니다. DSO 계산 불가.")
    if counts.get("major_customer_note_found", 0) == 0 and counts.get("segment_note_found", 0) == 0:
        issues.append("주요 고객/거래처/영업부문 관련 원문 스니펫을 찾지 못했습니다.")
    if counts.get("receivable_note_found", 0) == 0:
        issues.append("매출채권 및 대손충당금 주석 스니펫을 찾지 못했습니다. 재무제표 API 수치만 존재할 수 있습니다.")
    for year, row in (normalized.get("yearly_metrics") or {}).items():
        integrity = row.get("report_integrity") or {}
        dup = integrity.get("duplicate_rcept_no_periods") or {}
        if dup:
            issues.append(f"{year}: 정기보고서 기간별 접수번호 중복 감지 {dup}. report_nm/period 매칭 확인 필요.")
        concentration = row.get("customer_concentration") or {}
        if concentration.get("confirmed_value_pct") is None:
            # 확정값 부재는 상장사 공시 특성상 정상일 수 있어 fatal issue가 아니라 보완 이슈로만 기록.
            pass
        recv = row.get("receivable_collection_metrics") or {}
        if recv.get("revenue") is not None and recv.get("trade_receivables_end") is not None and recv.get("dso_average_ar_days") is None and recv.get("dso_ending_ar_days_proxy") is None:
            issues.append(f"{year}: 매출액/매출채권은 있으나 DSO 계산값이 비어 있습니다.")
    if dq.get("coverage_ratio", 0) < 0.45:
        issues.append(f"필수 Customer Contract 수집 커버리지가 낮습니다: {dq.get('coverage_ratio')}")
    return issues


def _write_markdown_summary(path: Path, manifest: dict[str, Any], normalized: dict[str, Any]) -> None:
    lines: list[str] = []
    lines.append(f"# Customer Contract Intake Summary - {manifest.get('company')}\n")
    lines.append("## 1. 수집 목적\n")
    lines.append("- 주요 매출처, 고객사 계약, 수주잔고, 주요 거래처, 매출채권, 대손충당금, 회수가능성 데이터를 DART 기반으로 수집한다.\n")
    lines.append("- Agent 판단이 아니라 원천 수집과 계산 가능한 proxy 생성까지만 수행한다.\n")
    lines.append("## 2. 상태\n")
    lines.append(f"- status: `{manifest.get('status')}`")
    lines.append(f"- years: `{manifest.get('years')}`")
    lines.append(f"- stock_code: `{manifest.get('stock_code')}`")
    lines.append(f"- corp_code: `{manifest.get('corp_code')}`")
    dq = normalized.get("data_quality", {})
    lines.append(f"- coverage_ratio: `{dq.get('coverage_ratio')}`")
    lines.append(f"- warnings/errors: `{dq.get('warning_count')}` / `{dq.get('error_count')}`\n")
    lines.append("## 3. 연도별 핵심 수집 결과\n")
    lines.append("| 연도 | 보고서 | 누락보고서 | 주요고객 | 수주 | 매출채권주석 | 부문정보 | 공급계약공시 | 공급계약검색검증 | IFRS8 10%고객 | 수주가시성 | 계약잔액 | 회수품질 | 대손위험 | DSO(avg) | DSO(proxy) | 대손/AR |")
    lines.append("|---|---|---|---:|---:|---:|---:|---:|---:|---|---|---|---|---|---:|---:|---:|")
    for year, row in (normalized.get("yearly_metrics") or {}).items():
        rec = row.get("receivable_collection_metrics") or {}
        reports = ",".join(row.get("reports_found") or [])
        integrity = row.get("report_integrity") or {}
        missing = ",".join(integrity.get("missing_periods") or [])
        supply_audit = row.get("supply_contract_search_audit") or {}
        supply_checked = supply_audit.get("total_checked_report_count")
        enh = row.get("customer_contract_research_enhancements") or {}
        major10 = (enh.get("major_customer_10pct_disclosure") or {}).get("calculation_status")
        backlog_status = (enh.get("order_backlog_visibility") or {}).get("future_revenue_visibility_status")
        contract_status = (enh.get("contract_balance_metrics") or {}).get("calculation_status")
        collection_flag = (enh.get("receivable_collection_quality") or {}).get("collection_quality_flag")
        bad_debt_status = (enh.get("bad_debt_risk_indicators") or {}).get("bad_debt_risk_status")
        lines.append(
            f"| {year} | {reports or '-'} | {missing or '-'} | {row.get('major_customer_note_available')} | {row.get('order_backlog_note_available')} | "
            f"{row.get('receivable_note_available')} | {row.get('segment_major_customer_note_available')} | {row.get('supply_contract_disclosure_count')} | "
            f"{supply_checked}건 검사 | {major10} | {backlog_status} | {contract_status} | {collection_flag} | {bad_debt_status} | "
            f"{rec.get('dso_average_ar_days')} | {rec.get('dso_ending_ar_days_proxy')} | {rec.get('ar_allowance_ratio_to_reported_ar')} |"
        )
    lines.append("\n## 4. 검증 이슈\n")
    issues = manifest.get("validation_issues") or []
    if issues:
        for issue in issues:
            lines.append(f"- {issue}")
    else:
        lines.append("- 주요 검증 이슈 없음")
    lines.append("\n## 5. 추가 품질 메모\n")
    lines.append("- `report_integrity`: annual/half/q1/q3가 실제 보고서명과 접수번호 기준으로 맞게 매칭되었는지 기록한다.")
    lines.append("- `supply_contract_search_audit`: 단일판매·공급계약 공시가 0건이어도 몇 건의 공시명을 검사했는지 저장한다.")
    lines.append("- `customer_concentration.confirmed_value_pct`: 상위 고객 매출액과 총매출액이 명확히 매칭될 때만 채운다. 후보값은 Agent가 확정 지표로 쓰면 안 된다.")
    lines.append("- `customer_contract_research_enhancements`: IFRS 8/IFRS 15, 수주잔고 선행지표, DSO 추세, 대손위험 키워드를 intake proxy로 저장한다. 최종 판단은 Agent/Auditor에서 수행한다.\n")
    lines.append("## 6. 연구·공식 기준 기반 추가 필드\n")
    lines.append("- `major_customer_10pct_disclosure`: 단일 외부고객 10% 이상 공시/문맥 탐지. 고객명은 필수 공시가 아닐 수 있으므로 미공시를 오류로 보지 않는다.")
    lines.append("- `order_backlog_visibility`: 수주잔고 금액, 수주잔고 미작성 사유, 반복발주 문맥을 분리해 미래 매출 가시성 proxy로 저장한다.")
    lines.append("- `contract_balance_metrics`: 계약자산·계약부채·계약잔액·미이행 수행의무 주석과 후보 금액을 저장한다.")
    lines.append("- `receivable_collection_quality`: DSO YoY, DSO 3년 평균/변동성, AR 증가율과 매출 증가율 차이를 저장한다.")
    lines.append("- `bad_debt_risk_indicators`: 대손충당금/손실충당금/기대신용손실/연령분석/연체 문맥과 대손위험 상태를 저장한다.\n")
    lines.append("## 7. 산식 메모\n")
    for k, v in (normalized.get("metric_definitions") or {}).items():
        lines.append(f"- `{k}`: {v}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")




def _project_root() -> Path:
    try:
        return Path(__file__).resolve().parents[3]
    except Exception:
        return Path.cwd()


def _read_json_file(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def _find_router_context(*, field: str, company_dir: str, company: str) -> tuple[Path | None, dict[str, Any]]:
    f = normalize_field_name(field, DEFAULT_FIELD)
    base = field_dir(f, create=True)
    names: list[str] = []
    for value in [company, company_dir, _common_company_name(company_dir)]:
        s = str(value or "").strip()
        if s and s not in names:
            names.append(s)
    candidates: list[Path] = []
    for name in names:
        candidates.extend([
            base / name / "jb_affiliate_router" / "jb_affiliate_routing_context.json",
            base / name / "jb_business" / "jb_affiliate_routing_context.json",
        ])
    # Also tolerate zip-extracted legacy #U paths in the current lightweight archive.
    root = _project_root()
    for p in list(candidates):
        if p.exists():
            data = _read_json_file(p)
            if data:
                return p, data
    return None, {}


def _router_summary(router: dict[str, Any]) -> dict[str, Any]:
    if not router:
        return {}
    routing = router.get("routing") if isinstance(router.get("routing"), dict) else {}
    affiliate = router.get("affiliate_routing") if isinstance(router.get("affiliate_routing"), dict) else {}
    deal_role = router.get("upstream_deal_role_dma") if isinstance(router.get("upstream_deal_role_dma"), dict) else {}
    primary_role = router.get("primary_role") or deal_role.get("primary_role") or routing.get("primary_role")
    primary_affiliates = router.get("primary_affiliates") or affiliate.get("primary_affiliates") or routing.get("primary_affiliates") or []
    secondary_affiliates = router.get("secondary_affiliates") or affiliate.get("secondary_affiliates") or routing.get("secondary_affiliates") or []
    group_coordinators = router.get("group_coordinators") or affiliate.get("group_coordinators") or ["JB금융지주"]
    return {
        "primary_role": primary_role,
        "primary_affiliates": primary_affiliates,
        "secondary_affiliates": secondary_affiliates,
        "group_coordinators": group_coordinators,
    }


def _build_customer_contract_router_bridge(*, field: str, company_dir: str, company: str) -> dict[str, Any]:
    path, router = _find_router_context(field=field, company_dir=company_dir, company=company)
    summary = _router_summary(router)
    return {
        "bridge_version": "customer_contract_intake_router_bridge_v1.0",
        "upstream_router_status": "FOUND" if router else "MISSING",
        "upstream_router_path": rel_project_path(path) if path else None,
        "primary_role": summary.get("primary_role"),
        "primary_affiliates": summary.get("primary_affiliates") or [],
        "secondary_affiliates": summary.get("secondary_affiliates") or [],
        "group_coordinators": summary.get("group_coordinators") or [],
        "customer_contract_output_scope": "evidence_only__customer_contract_supplier_receivable_backlog_scf_proxy",
        "required_customer_contract_evidence_focus": [
            "주요 고객/거래처/매출처 및 IFRS8 10% 고객 공시 여부",
            "단일판매·공급계약/수주잔고/납품/반복발주 공시",
            "매출채권/대손충당금/손실충당금/연령분석/DSO proxy",
            "IFRS15 계약자산·계약부채·미이행 수행의무 후보",
            "SCF/매출채권 회수가능성 판단을 위한 원천 snippet 및 source map",
        ],
        "auditor_handoff": {
            "approval_label_allowed": False,
            "final_approval_labels_reserved_for": ["Auditor", "Chair"],
            "specialist_label_scope": ["positive", "neutral", "caution", "critical", "insufficient"],
        },
    }


def _write_dict_rows_csv(path: Path, rows: list[dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    clean_rows: list[dict[str, Any]] = []
    columns: list[str] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        flat: dict[str, Any] = {}
        for k, v in row.items():
            key = str(k)
            if isinstance(v, (dict, list)):
                flat[key] = json.dumps(v, ensure_ascii=False)
            else:
                flat[key] = v
            if key not in columns:
                columns.append(key)
        clean_rows.append(flat)
    if not columns:
        columns = ["status", "note"]
        clean_rows = [{"status": "NO_ROWS", "note": "공식 수집 결과 행 없음"}]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in clean_rows:
            writer.writerow({c: row.get(c, "") for c in columns})
    return len(clean_rows)


def _print_csv_preview(label: str, path: Path) -> None:
    print(f"[{label}] 저장 완료: {path}")
    try:
        import pandas as pd  # type: ignore
        df = pd.read_csv(path, encoding="utf-8-sig")
        print(df.tail(5))
        print(f"[{min(5, len(df))} rows x {len(df.columns)} columns]")
        return
    except Exception:
        pass
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        for row in rows[-5:]:
            print(row)
        if rows:
            print(f"[{min(5, len(rows))} rows x {len(rows[0])} columns]")
    except Exception:
        pass


def _materialize_customer_contract_csv_outputs(out_dir: Path, *, raw: dict[str, Any], normalized: dict[str, Any], company: str, stock_code: str | None) -> dict[str, Any]:
    yearly_rows: list[dict[str, Any]] = []
    receivable_rows: list[dict[str, Any]] = []
    supply_rows: list[dict[str, Any]] = []
    snippet_rows: list[dict[str, Any]] = []
    for year, row in (normalized.get("yearly_metrics") or {}).items():
        if not isinstance(row, dict):
            continue
        rec = row.get("receivable_collection_metrics") if isinstance(row.get("receivable_collection_metrics"), dict) else {}
        enh = row.get("customer_contract_research_enhancements") if isinstance(row.get("customer_contract_research_enhancements"), dict) else {}
        yearly_rows.append({
            "company": company,
            "stock_code": stock_code or "",
            "year": year,
            "reports_found": ",".join(row.get("reports_found") or []),
            "major_customer_note_available": row.get("major_customer_note_available"),
            "order_backlog_note_available": row.get("order_backlog_note_available"),
            "receivable_note_available": row.get("receivable_note_available"),
            "segment_major_customer_note_available": row.get("segment_major_customer_note_available"),
            "supply_contract_disclosure_count": row.get("supply_contract_disclosure_count"),
            "revenue": rec.get("revenue"),
            "trade_receivables_end": rec.get("trade_receivables_end"),
            "allowance_for_doubtful_accounts": rec.get("allowance_for_doubtful_accounts"),
            "dso_average_ar_days": rec.get("dso_average_ar_days"),
            "dso_ending_ar_days_proxy": rec.get("dso_ending_ar_days_proxy"),
            "ar_allowance_ratio_to_reported_ar": rec.get("ar_allowance_ratio_to_reported_ar"),
            "major_customer_10pct_status": (enh.get("major_customer_10pct_disclosure") or {}).get("calculation_status"),
            "order_backlog_visibility_status": (enh.get("order_backlog_visibility") or {}).get("future_revenue_visibility_status"),
            "contract_balance_status": (enh.get("contract_balance_metrics") or {}).get("calculation_status"),
            "collection_quality_flag": (enh.get("receivable_collection_quality") or {}).get("collection_quality_flag"),
            "bad_debt_risk_status": (enh.get("bad_debt_risk_indicators") or {}).get("bad_debt_risk_status"),
        })
        receivable_rows.append({"company": company, "stock_code": stock_code or "", "year": year, **rec})
    for year, ydata in (raw.get("by_year") or {}).items():
        if not isinstance(ydata, dict):
            continue
        for item in ydata.get("supply_contract_disclosures") or []:
            if isinstance(item, dict):
                supply_rows.append({"company": company, "stock_code": stock_code or "", "year": year, **item})
        for key in ["customer_snippets", "order_snippets", "receivable_snippets", "segment_snippets"]:
            for item in ydata.get(key) or []:
                if isinstance(item, dict):
                    snippet_rows.append({"company": company, "stock_code": stock_code or "", "year": year, "snippet_group": key, **item})
    source_map_rows = []
    for rec in (raw.get("by_year") or {}).values():
        if isinstance(rec, dict):
            for item in rec.get("source_map") or []:
                if isinstance(item, dict):
                    source_map_rows.append(item)
    paths = {
        "yearly_metrics_csv": out_dir / "customer_contract_yearly_metrics.csv",
        "receivable_metrics_csv": out_dir / "customer_contract_receivable_metrics.csv",
        "supply_contracts_csv": out_dir / "customer_contract_supply_contracts.csv",
        "snippets_csv": out_dir / "customer_contract_snippets.csv",
        "source_events_csv": out_dir / "customer_contract_source_events.csv",
    }
    counts = {
        "yearly_metric_rows": _write_dict_rows_csv(paths["yearly_metrics_csv"], yearly_rows),
        "receivable_metric_rows": _write_dict_rows_csv(paths["receivable_metrics_csv"], receivable_rows),
        "supply_contract_rows": _write_dict_rows_csv(paths["supply_contracts_csv"], supply_rows),
        "snippet_rows": _write_dict_rows_csv(paths["snippets_csv"], snippet_rows),
        "source_event_rows": _write_dict_rows_csv(paths["source_events_csv"], source_map_rows),
    }
    _print_csv_preview("customer-contract-yearly", paths["yearly_metrics_csv"])
    _print_csv_preview("customer-contract-receivable", paths["receivable_metrics_csv"])
    _print_csv_preview("customer-contract-source-events", paths["source_events_csv"])
    return {"paths": paths, "counts": counts}

def _save_manifest(
    *,
    company_dir: str,
    company: str,
    field: str,
    raw: dict[str, Any],
    normalized: dict[str, Any],
    issues: list[str],
    stock_code: str | None,
    corp_code: str | None,
    years: list[int],
    status: str,
) -> dict[str, Any]:
    out_dir = company_agent_dir(company_dir, AGENT_NAME, create=True) / "intake"
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = out_dir / f"{AGENT_NAME}_intake_manifest.json"
    raw_path = out_dir / f"{AGENT_NAME}_raw.json"
    normalized_path = out_dir / f"{AGENT_NAME}_normalized.json"
    source_map_path = out_dir / f"{AGENT_NAME}_source_map.json"
    summary_md_path = out_dir / f"{AGENT_NAME}_intake_summary.md"

    source_map: list[dict[str, Any]] = []
    for rec in (raw.get("by_year") or {}).values():
        if isinstance(rec, dict):
            source_map.extend(rec.get("source_map") or [])

    raw_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    normalized_path.write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")
    source_map_path.write_text(json.dumps(source_map, ensure_ascii=False, indent=2), encoding="utf-8")
    csv_outputs = _materialize_customer_contract_csv_outputs(out_dir, raw=raw, normalized=normalized, company=company, stock_code=stock_code)
    router_bridge = _build_customer_contract_router_bridge(field=field, company_dir=company_dir, company=company)
    decision_label_scope = "customer_contract_intake_evidence_only__approval_labels_reserved_for_auditor_and_chair"

    manifest: dict[str, Any] = {
        "agent": AGENT_NAME,
        "intake": INTAKE_NAME,
        "display_name": DISPLAY_NAME,
        "status": status,
        "created_at": _now(),
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "stock_code": stock_code,
        "corp_code": corp_code,
        "years": years,
        "data_ownership": DATA_OWNERSHIP,
        "upstream_jb_affiliate_router": router_bridge,
        "customer_contract_router_bridge": router_bridge,
        "decision_label_scope": decision_label_scope,
        "counts": csv_outputs.get("counts", {}),
        "collection_mode": "opendart_periodic_reports_financials_supply_contracts",
        "collection_scope": {
            "periodic_reports": PERIODIC_REPORTS,
            "supply_disclosure_types": ["B001 주요사항보고서", "I001 거래소 수시공시", "전체공시명 보조검색"],
            "report_matching_policy": "사업보고서는 fiscal_year+1 접수분에서 report_nm=사업보고서로 확인하고, 반기/분기는 해당 fiscal_year 접수분에서 report_nm으로 재검증",
            "financial_statement_api": "fnlttSinglAcntAll",
            "research_enhancements": list(RESEARCH_ENHANCEMENT_BASIS.keys()),
        },
        "normalized": normalized,
        "validation_issues": issues,
        "output_files": {
            "manifest_json": rel_project_path(manifest_path),
            "raw_json": rel_project_path(raw_path),
            "normalized_json": rel_project_path(normalized_path),
            "source_map_json": rel_project_path(source_map_path),
            "summary_md": rel_project_path(summary_md_path),
            "yearly_metrics_csv": rel_project_path(csv_outputs["paths"]["yearly_metrics_csv"]),
            "receivable_metrics_csv": rel_project_path(csv_outputs["paths"]["receivable_metrics_csv"]),
            "supply_contracts_csv": rel_project_path(csv_outputs["paths"]["supply_contracts_csv"]),
            "snippets_csv": rel_project_path(csv_outputs["paths"]["snippets_csv"]),
            "source_events_csv": rel_project_path(csv_outputs["paths"]["source_events_csv"]),
        },
    }
    _write_markdown_summary(summary_md_path, manifest, normalized)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{DISPLAY_NAME} Intake] manifest 저장: {manifest_path}")
    print(f"[{DISPLAY_NAME} Intake] status: {status}")
    return manifest


def run_customer_contract_intake(
    *,
    company_dir: str,
    company: str,
    field: str = DEFAULT_FIELD,
    stock_code: str | None = None,
    years: list[int] | None = None,
    skip_network: bool = False,
    **_: Any,
) -> dict[str, Any]:
    years = years or DEFAULT_YEARS
    if not stock_code:
        stock_code = _resolve_stock_code_from_context(company_dir, company)
    api_key = _get_api_key()

    if skip_network or not api_key:
        reason = "DART_API_KEY/OPEN_DART_API_KEY 없음" if not api_key else "skip_network 지정"
        normalized = {
            "metric_definitions": {},
            "yearly_metrics": {},
            "data_quality": {"years_attempted": len(years), "coverage_ratio": 0.0, "warning_count": 1, "error_count": 0, "warnings": [reason], "errors": []},
        }
        return _save_manifest(
            company_dir=company_dir,
            company=company,
            field=field,
            raw={"years": years, "by_year": {}, "collection_warnings": [reason]},
            normalized=normalized,
            issues=[reason],
            stock_code=stock_code,
            corp_code=None,
            years=years,
            status="SKIPPED_NETWORK_DISABLED",
        )

    corp_code = _get_corp_code(stock_code, api_key) if stock_code else None
    if not corp_code:
        normalized = {
            "metric_definitions": {},
            "yearly_metrics": {},
            "data_quality": {"years_attempted": len(years), "coverage_ratio": 0.0, "warning_count": 0, "error_count": 1, "warnings": [], "errors": [f"corp_code 조회 실패: stock_code={stock_code}"]},
        }
        return _save_manifest(
            company_dir=company_dir,
            company=company,
            field=field,
            raw={"years": years, "by_year": {}, "collection_errors": [f"corp_code 조회 실패: stock_code={stock_code}"]},
            normalized=normalized,
            issues=[f"corp_code 조회 실패: stock_code={stock_code}"],
            stock_code=stock_code,
            corp_code=None,
            years=years,
            status="FAILED_NO_CORP_CODE",
        )

    print(f"[{DISPLAY_NAME} Intake] {company} stock={stock_code} corp_code={corp_code} 수집 시작")
    by_year: dict[str, Any] = {}
    for year in years:
        print(f"[{DISPLAY_NAME} Intake] year={year}")
        by_year[str(year)] = _collect_year_data(api_key, corp_code, int(year))

    raw = {
        "agent": AGENT_NAME,
        "intake": INTAKE_NAME,
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "stock_code": stock_code,
        "corp_code": corp_code,
        "years": years,
        "created_at": _now(),
        "by_year": by_year,
    }
    normalized = _normalize_customer(raw)
    issues = _validate_customer(normalized)
    dq = normalized.get("data_quality", {})
    # 2026처럼 아직 연간보고서가 없는 연도는 warning일 수 있으므로 coverage와 핵심 재무/원문 수집 여부로 상태 산정.
    status = "OK" if not issues and float(dq.get("coverage_ratio") or 0) >= 0.6 else "PARTIAL"

    return _save_manifest(
        company_dir=company_dir,
        company=company,
        field=field,
        raw=raw,
        normalized=normalized,
        issues=issues,
        stock_code=stock_code,
        corp_code=corp_code,
        years=years,
        status=status,
    )


def run_intake(*, company_dir: str, company: str, field: str = DEFAULT_FIELD, **kwargs: Any) -> dict[str, Any]:
    return run_customer_contract_intake(company_dir=company_dir, company=company, field=field, **kwargs)


def run(*, company_dir: str, company: str, field: str = DEFAULT_FIELD, **kwargs: Any) -> dict[str, Any]:
    return run_customer_contract_intake(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Run {DISPLAY_NAME} intake.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default=DEFAULT_FIELD)
    parser.add_argument("--stock", "--stock-code", dest="stock_code", default=None)
    parser.add_argument("--years", type=int, nargs="+", default=DEFAULT_YEARS)
    parser.add_argument("--skip-network", action="store_true")
    args = parser.parse_args(argv)
    run_customer_contract_intake(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        stock_code=args.stock_code,
        years=args.years,
        skip_network=args.skip_network,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
