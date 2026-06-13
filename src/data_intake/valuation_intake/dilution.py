"""dilution.py
=============
Fetch convertible security data from DART and compute:
  - 잠재신주수       : CB + BW + 유상증자 + 스톡옵션 전환/행사 가능 주식수
  - 희석률            : 기존 주식수 대비 / 희석 후 지분 기준
  - 밸류에이션 영향  : 주당가치 희석 & EPS 희석 / 희석 PER

Data sources
------------
- DART 주요사항보고서 – 전환사채권 발행결정  (rpt_nm contains "전환사채")
- DART 주요사항보고서 – 신주인수권부사채권 발행결정 (rpt_nm contains "신주인수권")
- DART 주요사항보고서 – 신주발행 (유상증자)  (rpt_nm contains "신주")
- DART 사업보고서    – 주식의 총수 현황, 스톡옵션 잔여수량
- KRX / 상장주식수   (현재 상장주식수 cross-check)

Usage (standalone)
------------------
    from data_intake.valuation_intake.dilution import collect_dilution_data

    result = collect_dilution_data(
        stock_code="042700",
        company_name="한미반도체",
        dart_api_key=os.getenv("DART_API_KEY"),
        equity_value=1_500_000_000_000,   # 현재 Equity Value (원)
        current_stock_price=85_000,       # 현재 주가 (원)
        net_income_controlling=50_000_000_000,  # 지배주주순이익 (원)
        diagnostics=[],
    )

Integration with runner.py
--------------------------
Call inside ``run_valuation_intake()`` and write result to
  ``intake_dir / "valuation_dilution.json"``
  ``intake_dir / "valuation_dilution_securities.csv"``
"""

from __future__ import annotations

import io
import re
import time
import zipfile
from datetime import datetime
from typing import Any
from xml.etree import ElementTree as ET

try:
    import requests  # type: ignore
except ImportError:
    requests = None  # type: ignore


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _to_float(value: Any) -> float | None:
    if value is None:
        return None
    text = str(value).strip().replace(",", "").replace("원", "").replace("주", "").replace("%", "")
    if text in {"", "-", "nan", "None", "null", "N/A"}:
        return None
    neg = text.startswith("(") and text.endswith(")")
    text = text.strip("()")
    try:
        num = float(text)
        return -num if neg else num
    except Exception:
        return None


def _zfill6(code: Any) -> str:
    return str(code or "").strip().zfill(6)


# ---------------------------------------------------------------------------
# DART corp_code lookup
# ---------------------------------------------------------------------------

_DART_BASE = "https://opendart.fss.or.kr/api"
_CORP_CODE_CACHE: dict[str, str] = {}


def _dart_corp_code(stock_code: str, dart_api_key: str, diagnostics: list[str]) -> str | None:
    code = _zfill6(stock_code)
    if code in _CORP_CODE_CACHE:
        return _CORP_CODE_CACHE[code]
    if requests is None:
        return None
    try:
        resp = requests.get(
            f"{_DART_BASE}/corpCode.xml",
            params={"crtfc_key": dart_api_key},
            timeout=60,
        )
        resp.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            xml_bytes = zf.read("CORPCODE.xml")
        root = ET.fromstring(xml_bytes)
        for item in root.findall("list"):
            sc = (item.findtext("stock_code") or "").strip()
            cc = (item.findtext("corp_code") or "").strip()
            if sc and cc:
                _CORP_CODE_CACHE[sc.zfill(6)] = cc
        result = _CORP_CODE_CACHE.get(code)
        if not result:
            diagnostics.append(f"DART corp_code not found for {code}")
        return result
    except Exception as exc:
        diagnostics.append(f"DART corp_code zip error: {exc}")
        return None


# ---------------------------------------------------------------------------
# DART 주요사항보고서 목록 조회
# ---------------------------------------------------------------------------

def _dart_report_list(
    corp_code: str,
    dart_api_key: str,
    bgn_de: str,
    end_de: str,
    pblntf_ty: str,
    diagnostics: list[str],
) -> list[dict[str, Any]]:
    if requests is None:
        return []
    try:
        resp = requests.get(
            f"{_DART_BASE}/list.json",
            params={
                "crtfc_key": dart_api_key,
                "corp_code": corp_code,
                "bgn_de": bgn_de,
                "end_de": end_de,
                "pblntf_ty": pblntf_ty,
                "sort": "date",
                "sort_mth": "desc",
                "page_count": "100",
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") == "013":  # no data
            return []
        if data.get("status") != "000":
            diagnostics.append(f"DART list status={data.get('status')}")
            return []
        return data.get("list") or []
    except Exception as exc:
        diagnostics.append(f"DART list error: {exc}")
        return []


# ---------------------------------------------------------------------------
# DART 보고서 원문 → 핵심 수치 파싱
# ---------------------------------------------------------------------------

def _dart_report_document(rcp_no: str, dart_api_key: str, diagnostics: list[str]) -> str:
    """Return raw text of the primary document for rcp_no."""
    if requests is None:
        return ""
    try:
        # 1. document list
        doc_list_resp = requests.get(
            f"{_DART_BASE}/document.json",
            params={"crtfc_key": dart_api_key, "rcept_no": rcp_no},
            timeout=20,
        )
        doc_list_resp.raise_for_status()
        doc_data = doc_list_resp.json()
        docs = doc_data.get("list") or []
        if not docs:
            return ""
        dcm_no = docs[0].get("dcm_no") or ""
        if not dcm_no:
            return ""
        # 2. download document
        viewer_resp = requests.get(
            "https://dart.fss.or.kr/report/viewer.do",
            params={"rcpNo": rcp_no, "dcmNo": dcm_no, "eleId": "0", "offset": "0", "length": "0", "dtd": "HTML"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=30,
        )
        viewer_resp.raise_for_status()
        return viewer_resp.text
    except Exception as exc:
        diagnostics.append(f"DART document fetch error rcp_no={rcp_no}: {exc}")
        return ""


def _extract_numbers_from_text(text: str, label_patterns: list[str]) -> float | None:
    """Search for the first number following any of label_patterns in raw HTML/text."""
    clean = re.sub(r"<[^>]+>", " ", text)
    clean = re.sub(r"\s+", " ", clean)
    for pattern in label_patterns:
        m = re.search(pattern + r"[^\d\-\(]{0,30}([\-\(]?[\d,]+\.?\d*\)?)", clean, flags=re.I)
        if m:
            return _to_float(m.group(1))
    return None


# ---------------------------------------------------------------------------
# CB: 전환사채 – 전환 가능 주식수
# ---------------------------------------------------------------------------

def _parse_cb_report(rcp_no: str, dart_api_key: str, diagnostics: list[str]) -> dict[str, Any]:
    """
    Parse a CB issuance report and extract:
      - face_value    : 발행총액 (원)
      - conversion_price : 전환가액 (원/주)
      - convertible_shares : face_value / conversion_price
    """
    text = _dart_report_document(rcp_no, dart_api_key, diagnostics)
    result: dict[str, Any] = {"rcp_no": rcp_no, "security_type": "CB"}
    if not text:
        return result

    face = _extract_numbers_from_text(text, [r"발행총액", r"사채총액", r"발행금액"])
    conv_price = _extract_numbers_from_text(text, [r"전환가액", r"전환가 \(원\)", r"행사가액"])
    if face and conv_price and conv_price > 0:
        result["face_value"] = face
        result["conversion_price"] = conv_price
        result["convertible_shares"] = face / conv_price
        diagnostics.append(f"CB rcp_no={rcp_no}: 전환가능주식={result['convertible_shares']:,.0f}주")
    return result


# ---------------------------------------------------------------------------
# BW: 신주인수권부사채 – 행사 가능 주식수
# ---------------------------------------------------------------------------

def _parse_bw_report(rcp_no: str, dart_api_key: str, diagnostics: list[str]) -> dict[str, Any]:
    text = _dart_report_document(rcp_no, dart_api_key, diagnostics)
    result: dict[str, Any] = {"rcp_no": rcp_no, "security_type": "BW"}
    if not text:
        return result

    face = _extract_numbers_from_text(text, [r"발행총액", r"사채총액", r"신주인수권부사채 발행총액"])
    exercise_price = _extract_numbers_from_text(text, [r"행사가액", r"신주인수권 행사가액", r"행사가 \(원\)"])
    if face and exercise_price and exercise_price > 0:
        result["face_value"] = face
        result["exercise_price"] = exercise_price
        result["convertible_shares"] = face / exercise_price
        diagnostics.append(f"BW rcp_no={rcp_no}: 행사가능주식={result['convertible_shares']:,.0f}주")
    return result


# ---------------------------------------------------------------------------
# 유상증자 – 신주발행 주식수
# ---------------------------------------------------------------------------

def _parse_rights_offering_report(rcp_no: str, dart_api_key: str, diagnostics: list[str]) -> dict[str, Any]:
    text = _dart_report_document(rcp_no, dart_api_key, diagnostics)
    result: dict[str, Any] = {"rcp_no": rcp_no, "security_type": "RIGHTS_OFFERING"}
    if not text:
        return result

    new_shares = _extract_numbers_from_text(text, [r"신주발행 주식수", r"신주 발행주식수", r"발행할 주식의 수"])
    if new_shares:
        result["convertible_shares"] = new_shares
        diagnostics.append(f"Rights offering rcp_no={rcp_no}: 신주={new_shares:,.0f}주")
    return result


# ---------------------------------------------------------------------------
# 스톡옵션 – DART 사업보고서 주석 파싱
# ---------------------------------------------------------------------------

def _fetch_stock_option_shares(
    corp_code: str,
    dart_api_key: str,
    diagnostics: list[str],
) -> float | None:
    """
    DART fnlttSinglAcntAll에는 스톡옵션 잔여수량이 직접 나오지 않는다.
    사업보고서(11011) XML에서 '주식매수선택권' 계정 또는
    주석 텍스트에서 '행사 가능한 주식수'를 추출한다.
    """
    if requests is None:
        return None
    year = str(datetime.now().year - 1)
    try:
        resp = requests.get(
            f"{_DART_BASE}/fnlttSinglAcntAll.json",
            params={
                "crtfc_key": dart_api_key,
                "corp_code": corp_code,
                "bsns_year": year,
                "reprt_code": "11011",
                "fs_div": "CFS",
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        items = data.get("list") or []
        for item in items:
            acnt = str(item.get("account_nm") or "").strip()
            if "주식매수선택권" in acnt or "스톡옵션" in acnt:
                val = _to_float(item.get("thstrm_amount"))
                if val and val > 0:
                    diagnostics.append(f"Stock option shares from DART accounts: {val:,.0f}")
                    return val
    except Exception as exc:
        diagnostics.append(f"DART stock option fetch error: {exc}")
    return None


# ---------------------------------------------------------------------------
# 현재 발행주식수 – DART 주식의 총수 현황
# ---------------------------------------------------------------------------

def _fetch_current_shares(
    corp_code: str,
    dart_api_key: str,
    diagnostics: list[str],
) -> float | None:
    """DART majorstock API or 사업보고서 주식총수 계정에서 현재 상장주식수 조회."""
    if requests is None:
        return None
    year = str(datetime.now().year - 1)
    # Try DART majorstock endpoint
    try:
        resp = requests.get(
            f"{_DART_BASE}/majorstock.json",
            params={
                "crtfc_key": dart_api_key,
                "corp_code": corp_code,
                "bsns_year": year,
                "reprt_code": "11011",
            },
            timeout=20,
        )
        resp.raise_for_status()
        data = resp.json()
        items = data.get("list") or []
        for item in items:
            nm = str(item.get("se") or "").strip()
            if "보통주" in nm and "상장" in nm:
                val = _to_float(item.get("istc_totqy"))
                if val and val > 0:
                    diagnostics.append(f"Shares outstanding from DART majorstock: {val:,.0f}")
                    return val
    except Exception as exc:
        diagnostics.append(f"DART majorstock error: {exc}")

    # Fallback: fnlttSinglAcntAll equity section
    try:
        resp = requests.get(
            f"{_DART_BASE}/fnlttSinglAcntAll.json",
            params={
                "crtfc_key": dart_api_key,
                "corp_code": corp_code,
                "bsns_year": year,
                "reprt_code": "11011",
                "fs_div": "CFS",
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        items = data.get("list") or []
        for item in items:
            acnt = str(item.get("account_nm") or "").strip()
            if "발행주식수" in acnt or "상장주식수" in acnt:
                val = _to_float(item.get("thstrm_amount"))
                if val and val > 0:
                    diagnostics.append(f"Shares outstanding from DART CFS: {val:,.0f}")
                    return val
    except Exception as exc:
        diagnostics.append(f"DART CFS shares error: {exc}")
    return None


# ---------------------------------------------------------------------------
# Dilution calculations
# ---------------------------------------------------------------------------

def compute_dilution(
    current_shares: float,
    cb_shares: float = 0.0,
    bw_shares: float = 0.0,
    rights_shares: float = 0.0,
    stock_option_shares: float = 0.0,
) -> dict[str, float]:
    """
    Returns:
        potential_new_shares          : 잠재신주수 합계
        dilution_ratio_vs_existing    : 희석률 (기존 주식수 대비)  %
        dilution_ratio_post_issue     : 희석 후 지분 희석률  %
    """
    potential = cb_shares + bw_shares + rights_shares + stock_option_shares
    diluted_total = current_shares + potential
    ratio_vs_existing = (potential / current_shares * 100) if current_shares > 0 else 0.0
    ratio_post_issue = (potential / diluted_total * 100) if diluted_total > 0 else 0.0
    return {
        "cb_convertible_shares": cb_shares,
        "bw_convertible_shares": bw_shares,
        "rights_offering_shares": rights_shares,
        "stock_option_shares": stock_option_shares,
        "potential_new_shares": potential,
        "current_shares": current_shares,
        "diluted_shares": diluted_total,
        "dilution_ratio_vs_existing_pct": ratio_vs_existing,
        "dilution_ratio_post_issue_pct": ratio_post_issue,
    }


def compute_valuation_impact(
    dilution: dict[str, float],
    equity_value: float | None = None,
    current_stock_price: float | None = None,
    net_income_controlling: float | None = None,
) -> dict[str, Any]:
    """
    Method 1 (주당가치 희석):
        기존 주당가치   = Equity Value / 현재 주식수
        희석 후 주당가치 = 조정 Equity Value / 희석 후 주식수
        (조정 EV = 기존 EV + CB/BW 액면가 → 부채 → 자본화 시 동일, 여기서는 EV 그대로 사용)

    Method 2 (EPS 희석):
        기존 EPS       = 순이익 / 현재 주식수
        희석 EPS       = 순이익 / 희석 후 주식수
        EPS 희석률     = (희석 EPS / 기존 EPS - 1) × 100
        희석 PER       = 현재 주가 / 희석 EPS
    """
    current_shares = dilution.get("current_shares") or 0.0
    diluted_shares = dilution.get("diluted_shares") or current_shares
    impact: dict[str, Any] = {}

    # Method 1
    if equity_value and current_shares > 0:
        basic_price_per_share = equity_value / current_shares
        diluted_price_per_share = equity_value / diluted_shares if diluted_shares > 0 else None
        impact["basic_price_per_share"] = basic_price_per_share
        impact["diluted_price_per_share"] = diluted_price_per_share
        if diluted_price_per_share is not None:
            impact["price_impact_pct"] = (diluted_price_per_share / basic_price_per_share - 1) * 100

    # Method 2
    if net_income_controlling and current_shares > 0:
        basic_eps = net_income_controlling / current_shares
        diluted_eps = net_income_controlling / diluted_shares if diluted_shares > 0 else None
        impact["basic_eps"] = basic_eps
        impact["diluted_eps"] = diluted_eps
        if diluted_eps is not None and basic_eps != 0:
            impact["eps_dilution_pct"] = (diluted_eps / basic_eps - 1) * 100
        if current_stock_price and diluted_eps and diluted_eps > 0:
            impact["diluted_per"] = current_stock_price / diluted_eps

    return impact


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def collect_dilution_data(
    stock_code: str,
    company_name: str,
    dart_api_key: str | None,
    equity_value: float | None = None,
    current_stock_price: float | None = None,
    net_income_controlling: float | None = None,
    current_shares_override: float | None = None,
    lookback_years: int = 3,
    diagnostics: list[str] | None = None,
) -> dict[str, Any]:
    """
    Fetch CB/BW/유상증자/스톡옵션 data from DART, compute dilution & valuation impact.

    Parameters
    ----------
    stock_code              : 6자리 종목코드
    company_name            : 회사명
    dart_api_key            : DART OpenAPI 키
    equity_value            : 현재 Equity Value (원) – 주당가치 희석 계산용
    current_stock_price     : 현재 주가 (원) – 희석 PER 계산용
    net_income_controlling  : 지배주주순이익 (원) – EPS 희석 계산용
    current_shares_override : 외부에서 확인된 발행주식수 (DART 조회 우선, 없으면 이 값 사용)
    lookback_years          : 주요사항보고서 조회 기간 (최근 N년)

    Returns
    -------
    dict with keys:
        securities      : list of individual CB/BW/etc. records
        dilution        : dilution_ratio_vs_existing_pct, dilution_ratio_post_issue_pct, ...
        valuation_impact: basic_eps, diluted_eps, eps_dilution_pct, diluted_per, ...
        summary         : human-readable Korean summary
    """
    diag: list[str] = diagnostics if diagnostics is not None else []
    code = _zfill6(stock_code)
    securities: list[dict[str, Any]] = []

    if not dart_api_key:
        diag.append("Dilution: DART API key missing – returning empty result")
        return {
            "stock_code": code,
            "company_name": company_name,
            "status": "SKIP_NO_DART_KEY",
            "securities": [],
            "dilution": {},
            "valuation_impact": {},
            "summary": "DART API 키 없음. 희석률 계산 불가.",
        }

    # 1) corp_code
    corp_code = _dart_corp_code(code, dart_api_key, diag)
    if not corp_code:
        return {
            "stock_code": code,
            "company_name": company_name,
            "status": "SKIP_NO_CORP_CODE",
            "securities": [],
            "dilution": {},
            "valuation_impact": {},
            "summary": "DART corp_code 조회 실패.",
        }

    # 2) current shares
    current_shares = _fetch_current_shares(corp_code, dart_api_key, diag) or current_shares_override
    if not current_shares:
        diag.append(f"Dilution: current shares unknown for {code}")
        current_shares = 0.0

    # 3) date range for major disclosures
    end_de = datetime.now().strftime("%Y%m%d")
    from datetime import timedelta
    bgn_dt = datetime.now() - timedelta(days=365 * lookback_years)
    bgn_de = bgn_dt.strftime("%Y%m%d")

    # 4) fetch 주요사항보고서 목록 (pblntf_ty = "B")
    major_reports = _dart_report_list(corp_code, dart_api_key, bgn_de, end_de, "B", diag)
    diag.append(f"Dilution: major reports found = {len(major_reports)}")

    cb_shares_total = 0.0
    bw_shares_total = 0.0
    rights_shares_total = 0.0

    for rpt in major_reports:
        rpt_nm = str(rpt.get("report_nm") or "").strip()
        rcp_no = str(rpt.get("rcept_no") or "").strip()
        if not rcp_no:
            continue

        if "전환사채" in rpt_nm:
            parsed = _parse_cb_report(rcp_no, dart_api_key, diag)
            if parsed.get("convertible_shares"):
                cb_shares_total += float(parsed["convertible_shares"])
                securities.append({**parsed, "report_nm": rpt_nm, "rcept_dt": rpt.get("rcept_dt", "")})
            time.sleep(0.4)

        elif "신주인수권부사채" in rpt_nm or "신주인수권" in rpt_nm:
            parsed = _parse_bw_report(rcp_no, dart_api_key, diag)
            if parsed.get("convertible_shares"):
                bw_shares_total += float(parsed["convertible_shares"])
                securities.append({**parsed, "report_nm": rpt_nm, "rcept_dt": rpt.get("rcept_dt", "")})
            time.sleep(0.4)

        elif "신주발행" in rpt_nm or "유상증자" in rpt_nm:
            parsed = _parse_rights_offering_report(rcp_no, dart_api_key, diag)
            if parsed.get("convertible_shares"):
                rights_shares_total += float(parsed["convertible_shares"])
                securities.append({**parsed, "report_nm": rpt_nm, "rcept_dt": rpt.get("rcept_dt", "")})
            time.sleep(0.4)

    # 5) stock options
    so_shares = _fetch_stock_option_shares(corp_code, dart_api_key, diag) or 0.0

    # 6) compute dilution
    dil = compute_dilution(
        current_shares=current_shares,
        cb_shares=cb_shares_total,
        bw_shares=bw_shares_total,
        rights_shares=rights_shares_total,
        stock_option_shares=so_shares,
    )

    # 7) valuation impact
    val_impact = compute_valuation_impact(
        dil,
        equity_value=equity_value,
        current_stock_price=current_stock_price,
        net_income_controlling=net_income_controlling,
    )

    # 8) summary
    summary_kr = (
        f"[{company_name}({code})] 희석 분석 결과 (기준: 최근 {lookback_years}년 DART 주요사항보고서)\n"
        f"  현재 발행주식수  : {current_shares:>15,.0f} 주\n"
        f"  잠재신주수       : {dil['potential_new_shares']:>15,.0f} 주"
        f"  (CB {cb_shares_total:,.0f} + BW {bw_shares_total:,.0f}"
        f" + 유상증자 {rights_shares_total:,.0f} + SO {so_shares:,.0f})\n"
        f"  기존 주식수 대비 희석률 : {dil['dilution_ratio_vs_existing_pct']:.2f}%\n"
        f"  희석 후 지분 희석률     : {dil['dilution_ratio_post_issue_pct']:.2f}%\n"
    )
    if val_impact.get("eps_dilution_pct") is not None:
        summary_kr += f"  EPS 희석률      : {val_impact['eps_dilution_pct']:.2f}%\n"
    if val_impact.get("diluted_per") is not None:
        summary_kr += f"  희석 PER        : {val_impact['diluted_per']:.1f}x\n"
    diag.append(f"Dilution summary for {code}: {dil['dilution_ratio_vs_existing_pct']:.2f}% vs existing")

    return {
        "stock_code": code,
        "company_name": company_name,
        "status": "OK" if current_shares > 0 else "WARN_NO_SHARE_COUNT",
        "collected_at": _now(),
        "securities": securities,
        "dilution": dil,
        "valuation_impact": val_impact,
        "summary_kr": summary_kr,
        "diagnostics": diag[-20:],
    }