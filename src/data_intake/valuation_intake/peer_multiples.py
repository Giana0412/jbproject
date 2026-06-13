"""peer_multiples.py
====================
Collect and compute PER, PBR, EV/EBITDA peer multiples for Korean listed companies.

Data sources
------------
- DART OpenAPI  : 재무제표 (매출, 영업이익, 순이익, 자본, EBITDA 유사치)
- KRX           : 시가총액, 주가, 상장주식수
- Naver Finance : PER/PBR 보조 확인

Usage (standalone)
------------------
    from data_intake.valuation_intake.peer_multiples import collect_peer_multiples

    rows, summary = collect_peer_multiples(
        target_ticker="042700",          # 한미반도체
        target_name="한미반도체",
        peer_tickers=["033640", "014680", "317330", "170920", "000990"],
        dart_api_key=os.getenv("DART_API_KEY"),
        diagnostics=[],
    )

Integration with runner.py
--------------------------
Call ``collect_peer_multiples(...)`` inside ``run_valuation_intake()`` and write
the returned rows to  ``intake_dir / "valuation_peer_multiples.csv"`` and the
summary to ``intake_dir / "valuation_peer_multiples_summary.json"``.
"""

from __future__ import annotations

import re
import time
from datetime import datetime
from typing import Any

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
    text = str(value).strip().replace(",", "").replace("%", "")
    if text in {"", "-", "nan", "None", "null", "N/A", "n/a"}:
        return None
    neg = text.startswith("(") and text.endswith(")")
    text = text.strip("()")
    try:
        num = float(text)
        return -num if neg else num
    except Exception:
        return None


def _safe_div(a: Any, b: Any) -> float | None:
    x, y = _to_float(a), _to_float(b)
    if x is None or y in (None, 0.0):
        return None
    return x / y


def _zfill6(code: Any) -> str:
    return str(code or "").strip().zfill(6)


def _krx_market_suffix(market: str) -> str:
    m = str(market or "").upper()
    if "KOSPI" in m:
        return ".KS"
    if "KOSDAQ" in m:
        return ".KQ"
    return ".KQ"   # safe default for Korean small caps


# ---------------------------------------------------------------------------
# KRX – 주가/시총/발행주식수
# (KRX REST API: http://data.krx.co.kr/contents/MDC/MDI/mdiLoader/index.cmd)
# ---------------------------------------------------------------------------

_KRX_OTP_URL = "http://data.krx.co.kr/contents/MDC/MDI/mdiLoader/index.cmd"
_KRX_DOWNLOAD_URL = "http://data.krx.co.kr/comm/fileDn/GenerateOTP/generate.cmd"
_KRX_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "http://data.krx.co.kr",
}


def _fetch_krx_market_cap(stock_code: str, diagnostics: list[str]) -> dict[str, Any]:
    """Return {close, market_cap_krw, shares_outstanding} from KRX MKD80037."""
    result: dict[str, Any] = {}
    if requests is None:
        diagnostics.append(f"KRX skip {stock_code}: requests not installed")
        return result
    code = _zfill6(stock_code)
    try:
        # Step 1: get OTP
        otp_params = {
            "bld": "dbms/MDC/STAT/standard/MDCSTAT01901",
            "locale": "ko_KR",
            "isuCd": code,
            "isuCd2": "",
            "mktId": "ALL",
            "strtDd": datetime.now().strftime("%Y%m%d"),
            "endDd": datetime.now().strftime("%Y%m%d"),
            "adjStkPrc_check": "Y",
            "adjStkPrc": "2",
            "share": "1",
            "money": "1",
            "csvxls_isNo": "false",
        }
        otp_resp = requests.post(_KRX_OTP_URL, data=otp_params, headers=_KRX_HEADERS, timeout=15)
        otp_resp.raise_for_status()
        otp = otp_resp.text.strip()
        if not otp:
            diagnostics.append(f"KRX OTP empty for {code}")
            return result

        # Step 2: download CSV
        dl_resp = requests.post(
            _KRX_DOWNLOAD_URL,
            data={"code": otp},
            headers=_KRX_HEADERS,
            timeout=20,
        )
        dl_resp.raise_for_status()
        content = dl_resp.content.decode("euc-kr", errors="ignore")
        lines = [l for l in content.splitlines() if code in l or stock_code in l]
        if not lines:
            # Try parsing header + first data row
            rows = content.splitlines()
            if len(rows) >= 2:
                header = [h.strip() for h in rows[0].split(",")]
                data = [d.strip().strip('"') for d in rows[1].split(",")]
                row_dict = dict(zip(header, data))
            else:
                diagnostics.append(f"KRX no data rows for {code}")
                return result
        else:
            row_dict_raw = lines[0].split(",")
            # header guess: 종목코드,종목명,시장구분,종가,대비,등락률,시가총액,상장주식수
            row_dict = {
                "종가": row_dict_raw[3] if len(row_dict_raw) > 3 else "",
                "시가총액": row_dict_raw[6] if len(row_dict_raw) > 6 else "",
                "상장주식수": row_dict_raw[7] if len(row_dict_raw) > 7 else "",
            }

        close = _to_float(row_dict.get("종가") or row_dict.get("TDD_CLSPRC"))
        mktcap = _to_float(row_dict.get("시가총액") or row_dict.get("MKTCAP"))
        shares = _to_float(row_dict.get("상장주식수") or row_dict.get("LIST_SHRS"))
        if close is not None:
            result["close"] = close
        if mktcap is not None:
            result["market_cap_krw"] = mktcap
        if shares is not None:
            result["shares_outstanding"] = shares
        if result:
            diagnostics.append(f"KRX market cap fetched for {code}: close={close}, mktcap={mktcap}")
    except Exception as exc:
        diagnostics.append(f"KRX fetch failed for {code}: {exc}")
    return result


# ---------------------------------------------------------------------------
# DART OpenAPI – 재무제표 핵심 계정
# ---------------------------------------------------------------------------

_DART_BASE = "https://opendart.fss.or.kr/api"


def _dart_get(endpoint: str, params: dict[str, Any], dart_api_key: str, diagnostics: list[str]) -> dict[str, Any]:
    if requests is None:
        return {}
    try:
        url = f"{_DART_BASE}/{endpoint}.json"
        params = {**params, "crtfc_key": dart_api_key}
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") not in ("000", "013"):   # 013 = no data
            diagnostics.append(f"DART {endpoint} status={data.get('status')} msg={data.get('message')}")
        return data
    except Exception as exc:
        diagnostics.append(f"DART {endpoint} error: {exc}")
        return {}


def _dart_corp_code(stock_code: str, dart_api_key: str, diagnostics: list[str]) -> str | None:
    """Lookup DART corp_code from stock_code via corpCode.xml zip."""
    if requests is None:
        return None
    try:
        import io
        import zipfile
        import xml.etree.ElementTree as ET

        resp = requests.get(
            f"{_DART_BASE}/corpCode.xml",
            params={"crtfc_key": dart_api_key},
            timeout=60,
        )
        resp.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            xml_bytes = zf.read("CORPCODE.xml")
        root = ET.fromstring(xml_bytes)
        code = _zfill6(stock_code)
        for item in root.findall("list"):
            if (item.findtext("stock_code") or "").strip() == code:
                return (item.findtext("corp_code") or "").strip() or None
    except Exception as exc:
        diagnostics.append(f"DART corp_code lookup failed for {stock_code}: {exc}")
    return None


def _fetch_dart_financials(
    stock_code: str,
    dart_api_key: str,
    diagnostics: list[str],
    year: int | None = None,
) -> dict[str, Any]:
    """
    Fetch recent annual FS from DART and return a normalised dict with:
        revenue, operating_profit, net_income_controlling, equity,
        total_debt, cash, ebitda_proxy, depreciation_proxy
    """
    result: dict[str, Any] = {}
    if not dart_api_key:
        diagnostics.append(f"DART skip {stock_code}: no API key")
        return result

    corp_code = _dart_corp_code(stock_code, dart_api_key, diagnostics)
    if not corp_code:
        diagnostics.append(f"DART corp_code not found for {stock_code}")
        return result

    current_year = year or datetime.now().year
    # Try the most recent 2 fiscal years
    for bsns_year in [str(current_year - 1), str(current_year - 2)]:
        data = _dart_get(
            "fnlttSinglAcntAll",
            {"corp_code": corp_code, "bsns_year": bsns_year, "reprt_code": "11011", "fs_div": "CFS"},
            dart_api_key,
            diagnostics,
        )
        items = data.get("list") or []
        if not items:
            continue

        # Account name → field mapping (IFRS CFS labels used by DART)
        account_map = {
            "매출액": "revenue",
            "수익(매출액)": "revenue",
            "영업이익": "operating_profit",
            "영업이익(손실)": "operating_profit",
            "당기순이익": "net_income",
            "당기순이익(손실)": "net_income",
            "지배기업 소유주지분 순이익": "net_income_controlling",
            "지배주주순이익": "net_income_controlling",
            "자본총계": "equity",
            "현금및현금성자산": "cash",
            "단기차입금": "short_term_debt",
            "장기차입금": "long_term_debt",
            "사채": "bonds",
            "감가상각비": "depreciation",
            "유형자산감가상각비": "depreciation",
            "무형자산상각비": "amortization",
        }
        for item in items:
            acnt = str(item.get("account_nm") or "").strip()
            for kr_name, field in account_map.items():
                if kr_name in acnt and field not in result:
                    val = _to_float(item.get("thstrm_amount") or item.get("frmtrm_amount"))
                    if val is not None:
                        result[field] = val
        result["fiscal_year"] = bsns_year
        result["dart_corp_code"] = corp_code
        break

    # Derive EBITDA proxy = operating_profit + depreciation + amortization
    op = _to_float(result.get("operating_profit"))
    dep = _to_float(result.get("depreciation")) or 0.0
    amort = _to_float(result.get("amortization")) or 0.0
    if op is not None:
        result["ebitda_proxy"] = op + dep + amort

    # Derive net_debt
    short = _to_float(result.get("short_term_debt")) or 0.0
    long_ = _to_float(result.get("long_term_debt")) or 0.0
    bonds = _to_float(result.get("bonds")) or 0.0
    cash = _to_float(result.get("cash")) or 0.0
    total_debt = short + long_ + bonds
    result["total_debt"] = total_debt
    result["net_debt"] = total_debt - cash

    return result


# ---------------------------------------------------------------------------
# Naver Finance – PER/PBR 빠른 참조
# ---------------------------------------------------------------------------

def _fetch_naver_multiples(stock_code: str, diagnostics: list[str]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    if requests is None:
        return result
    code = _zfill6(stock_code)
    try:
        url = f"https://finance.naver.com/item/main.naver?code={code}"
        resp = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        html = resp.content.decode("euc-kr", errors="ignore")

        def _extract(html_id: str) -> float | None:
            m = re.search(rf'id=["\']?{re.escape(html_id)}["\']?[^>]*>(.*?)<', html, flags=re.I | re.S)
            if m:
                return _to_float(re.sub(r"<.*?>", "", m.group(1)).strip())
            return None

        for field, html_id in [("per_naver", "_per"), ("pbr_naver", "_pbr"),
                                ("eps_naver", "_eps"), ("bps_naver", "_bps")]:
            val = _extract(html_id)
            if val is not None:
                result[field] = val

        diagnostics.append(f"Naver multiples for {code}: {list(result.keys())}")
    except Exception as exc:
        diagnostics.append(f"Naver multiples failed for {code}: {exc}")
    return result


# ---------------------------------------------------------------------------
# Core: build one peer row
# ---------------------------------------------------------------------------

def _build_peer_multiple_row(
    stock_code: str,
    company_name: str,
    dart_api_key: str | None,
    diagnostics: list[str],
    is_target: bool = False,
    sleep_sec: float = 0.5,
) -> dict[str, Any]:
    """Collect all multiples for a single company and return a flat dict."""
    code = _zfill6(stock_code)
    row: dict[str, Any] = {
        "stock_code": code,
        "company_name": company_name,
        "is_target": is_target,
        "collected_at": _now(),
    }

    # 1) KRX price / market cap
    krx = _fetch_krx_market_cap(code, diagnostics)
    row.update(krx)
    time.sleep(sleep_sec)

    # 2) DART financials
    fin: dict[str, Any] = {}
    if dart_api_key:
        fin = _fetch_dart_financials(code, dart_api_key, diagnostics)
        row.update({k: v for k, v in fin.items() if k not in row})
    time.sleep(sleep_sec)

    # 3) Naver PER/PBR cross-check
    naver = _fetch_naver_multiples(code, diagnostics)
    for k, v in naver.items():
        row.setdefault(k, v)
    time.sleep(sleep_sec)

    # 4) Derived multiples
    mktcap = _to_float(row.get("market_cap_krw"))
    net_income = _to_float(row.get("net_income_controlling") or row.get("net_income"))
    equity = _to_float(row.get("equity"))
    revenue = _to_float(row.get("revenue"))
    ebitda = _to_float(row.get("ebitda_proxy"))
    net_debt = _to_float(row.get("net_debt")) or 0.0
    shares = _to_float(row.get("shares_outstanding"))
    close = _to_float(row.get("close"))

    # Enterprise Value = Market Cap + Net Debt
    ev: float | None = None
    if mktcap is not None:
        ev = mktcap + net_debt
        row["enterprise_value"] = ev

    # PER
    per = row.get("per_naver")
    if per is None and mktcap and net_income and net_income > 0:
        per = mktcap / net_income
    row["per_calc"] = per

    # PBR
    pbr = row.get("pbr_naver")
    if pbr is None and mktcap and equity and equity > 0:
        pbr = mktcap / equity
    row["pbr_calc"] = pbr

    # PSR
    row["psr_calc"] = _safe_div(mktcap, revenue)

    # EV/EBITDA  (시총+순차입금/EBITDA)
    ev_ebitda: float | None = None
    if ev is not None and ebitda and ebitda > 0:
        ev_ebitda = ev / ebitda
    row["ev_ebitda_calc"] = ev_ebitda

    # EPS / BPS
    row["eps_calc"] = _safe_div(net_income, shares)
    row["bps_calc"] = _safe_div(equity, shares)

    # Data quality flags
    row["has_per"] = row.get("per_calc") is not None
    row["has_pbr"] = row.get("pbr_calc") is not None
    row["has_ev_ebitda"] = row.get("ev_ebitda_calc") is not None
    row["data_quality_note"] = (
        "OK" if all([mktcap, net_income, equity, ebitda]) else
        "PARTIAL – missing: " + ", ".join(
            f for f, v in [("mktcap", mktcap), ("net_income", net_income),
                            ("equity", equity), ("ebitda", ebitda)] if v is None
        )
    )
    return row


# ---------------------------------------------------------------------------
# Summary: peer average multiples + exit multiple
# ---------------------------------------------------------------------------

def _peer_average(rows: list[dict[str, Any]], field: str) -> float | None:
    vals = [_to_float(r.get(field)) for r in rows if _to_float(r.get(field)) is not None]
    if not vals:
        return None
    return sum(vals) / len(vals)


def _peer_median(rows: list[dict[str, Any]], field: str) -> float | None:
    vals = sorted(_to_float(r.get(field)) for r in rows if _to_float(r.get(field)) is not None)  # type: ignore[arg-type]
    if not vals:
        return None
    mid = len(vals) // 2
    return (vals[mid - 1] + vals[mid]) / 2 if len(vals) % 2 == 0 else vals[mid]


def build_peer_multiples_summary(
    rows: list[dict[str, Any]],
    target_stock_code: str,
    target_ebitda: float | None = None,
    target_net_income: float | None = None,
    target_net_debt: float | None = None,
    exit_year: int = 3,
    exit_growth_rate: float = 0.10,   # 연 10% 성장 가정
    diagnostics: list[str] | None = None,
) -> dict[str, Any]:
    """
    Compute peer average multiples and derive:
    - 적정 기업가치(EV) via EV/EBITDA peer avg
    - 적정 시가총액 = EV - 순차입금
    - Exit multiple at exit_year (earnings × exit PER)
    """
    diag = diagnostics or []
    peer_rows = [r for r in rows if not r.get("is_target")]

    avg_per = _peer_average(peer_rows, "per_calc")
    med_per = _peer_median(peer_rows, "per_calc")
    avg_pbr = _peer_average(peer_rows, "pbr_calc")
    avg_psr = _peer_average(peer_rows, "psr_calc")
    avg_ev_ebitda = _peer_average(peer_rows, "ev_ebitda_calc")
    med_ev_ebitda = _peer_median(peer_rows, "ev_ebitda_calc")

    # ---  적정 기업가치 산출 (Step 1-3) ---
    implied_ev: float | None = None
    implied_equity_value: float | None = None
    if avg_ev_ebitda and target_ebitda and target_ebitda > 0:
        implied_ev = target_ebitda * avg_ev_ebitda
        net_debt = target_net_debt or 0.0
        implied_equity_value = implied_ev - net_debt

    # --- Exit multiple (3년 후 상장 시 회수가치) ---
    exit_net_income: float | None = None
    exit_equity_value: float | None = None
    if target_net_income and avg_per:
        exit_net_income = target_net_income * ((1 + exit_growth_rate) ** exit_year)
        exit_equity_value = exit_net_income * avg_per   # exit multiple = peer avg PER

    summary = {
        "created_at": _now(),
        "target_stock_code": _zfill6(target_stock_code),
        "peer_count": len(peer_rows),
        # Peer averages
        "peer_avg_per": avg_per,
        "peer_median_per": med_per,
        "peer_avg_pbr": avg_pbr,
        "peer_avg_psr": avg_psr,
        "peer_avg_ev_ebitda": avg_ev_ebitda,
        "peer_median_ev_ebitda": med_ev_ebitda,
        # Target inputs
        "target_ebitda_input": target_ebitda,
        "target_net_income_input": target_net_income,
        "target_net_debt_input": target_net_debt,
        # Derived valuation
        "implied_ev_via_ev_ebitda": implied_ev,
        "implied_equity_value_via_ev_ebitda": implied_equity_value,
        # Exit multiple
        "exit_year": exit_year,
        "exit_growth_rate_pct": exit_growth_rate * 100,
        "exit_net_income_projected": exit_net_income,
        "exit_equity_value_via_per": exit_equity_value,
        "exit_multiple_used": avg_per,
        "note_kr": (
            "Peer 평균 EV/EBITDA × 대상기업 EBITDA → 적정 EV → EV - 순차입금 = 적정 시가총액. "
            "Exit multiple은 Peer 평균 PER × (현재 순이익 × (1+g)^n)."
        ),
    }
    diag.append(f"Peer multiples summary: peer_count={len(peer_rows)}, avg_per={avg_per:.1f}, avg_ev_ebitda={avg_ev_ebitda}")
    return summary


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def collect_peer_multiples(
    target_ticker: str,
    target_name: str,
    peer_tickers: list[str],
    peer_names: list[str] | None = None,
    dart_api_key: str | None = None,
    diagnostics: list[str] | None = None,
    sleep_sec: float = 0.6,
    target_ebitda: float | None = None,
    target_net_income: float | None = None,
    target_net_debt: float | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """
    Collect PER / PBR / EV/EBITDA for target + peers.

    Returns
    -------
    rows    : list of flat dicts, one per company (target first)
    summary : peer average multiples + implied valuation
    """
    diag: list[str] = diagnostics if diagnostics is not None else []
    names = peer_names or ["" for _ in peer_tickers]
    rows: list[dict[str, Any]] = []

    # Target
    target_row = _build_peer_multiple_row(
        target_ticker, target_name, dart_api_key, diag,
        is_target=True, sleep_sec=sleep_sec,
    )
    # Use target DART figures if callers didn't supply them
    if target_ebitda is None:
        target_ebitda = _to_float(target_row.get("ebitda_proxy"))
    if target_net_income is None:
        target_net_income = _to_float(target_row.get("net_income_controlling") or target_row.get("net_income"))
    if target_net_debt is None:
        target_net_debt = _to_float(target_row.get("net_debt"))
    rows.append(target_row)

    # Peers
    for code, name in zip(peer_tickers, names):
        peer_row = _build_peer_multiple_row(
            code, name or code, dart_api_key, diag,
            is_target=False, sleep_sec=sleep_sec,
        )
        rows.append(peer_row)

    summary = build_peer_multiples_summary(
        rows,
        target_stock_code=target_ticker,
        target_ebitda=target_ebitda,
        target_net_income=target_net_income,
        target_net_debt=target_net_debt,
        diagnostics=diag,
    )
    return rows, summary