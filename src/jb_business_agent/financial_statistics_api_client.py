from __future__ import annotations

import argparse
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from .financial_statistics_targets import (
    AFFILIATE_FINANCIAL_STATISTICS_TARGETS,
    FISIS_API_BASE_URL,
    FISIS_API_KEY_ENV_CANDIDATES,
    FINANCIAL_STATISTICS_TARGET_VERSION,
    AffiliateFinancialStatisticsPlan,
    build_financial_statistics_query_plan,
    get_api_lookup_plans,
    get_manual_reference_plans,
)

CLIENT_VERSION = "jb_business_financial_statistics_api_client_v1.4.5_jb_capital_direct_sample_expansion"
AGENT_NAME = "jb_business_financial_statistics_api_client"
DISPLAY_NAME = "JB Business Financial Statistics API Client"
DEFAULT_TIMEOUT_SECONDS = 20
DEFAULT_MAX_ROWS_PER_LOOKUP = 1000
DEFAULT_START_YEAR = 2021
DEFAULT_SAMPLE_MATCHES_PER_METRIC = 2
DEFAULT_TRUNCATION_RETRY_LOOKBACK_YEARS = 1



@dataclass
class FisisApiCall:
    service: str
    endpoint: str
    request_params_public: dict[str, Any]
    lookup_status: str
    elapsed_ms: int
    total_count: int = 0
    rows: list[dict[str, Any]] = field(default_factory=list)
    error_code: str = ""
    error_message: str = ""
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class FinancialStatisticsFetchResult:
    affiliate: str
    role_code: str
    business_lens: str
    api_target_type: str
    collection_purpose: str
    lookup_status: str
    part_divs: list[str]
    stat_categories: list[str]
    company_search_results: list[dict[str, Any]] = field(default_factory=list)
    selected_finance_entities: list[dict[str, Any]] = field(default_factory=list)
    finance_selection_status: str = "not_evaluated"
    direct_sample_part_divs: list[str] = field(default_factory=list)
    sector_context_part_divs: list[str] = field(default_factory=list)
    sample_policy: str = "affiliate_direct_only"
    statistics_list_results: list[dict[str, Any]] = field(default_factory=list)
    metric_matches: list[dict[str, Any]] = field(default_factory=list)
    statistics_samples: list[dict[str, Any]] = field(default_factory=list)
    source_refs: list[dict[str, Any]] = field(default_factory=list)
    official_fallback_sources: list[dict[str, Any]] = field(default_factory=list)
    data_gap_classifications: list[dict[str, Any]] = field(default_factory=list)
    data_gap_resolution_plan: list[dict[str, Any]] = field(default_factory=list)
    data_gaps: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def mask_key(value: str | None) -> str:
    if not value:
        return ""
    if len(value) <= 8:
        return "***"
    return f"{value[:4]}***{value[-4:]}"


def _resolve_api_key(explicit: str | None = None, env_name: str | None = None) -> tuple[str, str]:
    if explicit:
        return explicit, "explicit_argument"
    env_candidates = [env_name] if env_name else []
    env_candidates += [name for name in FISIS_API_KEY_ENV_CANDIDATES if name not in env_candidates]
    for name in env_candidates:
        if not name:
            continue
        value = os.getenv(name)
        if value:
            return value, name
    return "", env_candidates[0] if env_candidates else "FISIS_API_KEY"


def _split_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def _normalize_field(value: Any, default: str = "반도체") -> str:
    return str(value or default or "반도체")


def _resolve_out_dir(company_dir: str, field: str = "반도체", out_dir: str | None = None) -> Path:
    if out_dir:
        path = Path(out_dir)
    else:
        try:
            from common.data_paths import company_agent_dir  # type: ignore

            path = company_agent_dir(company_dir, "jb_business", create=True)
        except Exception:
            root = Path(os.getenv("ALPHAPROVE_ROOT", Path.cwd()))
            path = root / "data" / _normalize_field(field, "반도체") / company_dir / "jb_business"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _public_params(params: Mapping[str, Any]) -> dict[str, Any]:
    public = dict(params)
    if "auth" in public:
        auth_value = str(public.get("auth") or "")
        public["auth"] = auth_value if auth_value.startswith("${") else mask_key(auth_value)
    return public


def _endpoint(service: str, response_format: str = "json", api_base_url: str = FISIS_API_BASE_URL) -> str:
    base = api_base_url.rstrip("/")
    return f"{base}/{service}.{response_format}"


def _extract_rows(payload: Any) -> tuple[str, str, int, list[dict[str, Any]]]:
    if not isinstance(payload, dict):
        return "", "non_object_response", 0, []
    result = payload.get("result") if isinstance(payload.get("result"), dict) else payload
    err_cd = str(result.get("err_cd") or result.get("errCd") or "")
    err_msg = str(result.get("err_msg") or result.get("errMsg") or "")
    try:
        total_count = int(result.get("total_count") or result.get("totalCount") or 0)
    except Exception:
        total_count = 0
    rows: list[dict[str, Any]] = []
    list_obj = result.get("list")
    if isinstance(list_obj, dict):
        row_obj = list_obj.get("row")
        if isinstance(row_obj, list):
            rows = [row for row in row_obj if isinstance(row, dict)]
        elif isinstance(row_obj, dict):
            rows = [row_obj]
    elif isinstance(list_obj, list):
        rows = [row for row in list_obj if isinstance(row, dict)]
    return err_cd, err_msg, total_count, rows


def _request_json(
    *,
    service: str,
    params: Mapping[str, Any],
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    api_base_url: str = FISIS_API_BASE_URL,
    response_format: str = "json",
    max_rows: int = DEFAULT_MAX_ROWS_PER_LOOKUP,
) -> FisisApiCall:
    endpoint = _endpoint(service, response_format=response_format, api_base_url=api_base_url)
    start = time.time()
    params_clean = {key: value for key, value in params.items() if value not in (None, "")}
    url = endpoint + "?" + urllib.parse.urlencode(params_clean, doseq=True)
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            body = response.read().decode("utf-8-sig", errors="replace")
        payload = json.loads(body)
        err_cd, err_msg, total_count, rows = _extract_rows(payload)
        status = "success" if err_cd in {"", "000"} else "api_error"
        elapsed_ms = int((time.time() - start) * 1000)
        return FisisApiCall(
            service=service,
            endpoint=endpoint,
            request_params_public=_public_params(params_clean),
            lookup_status=status,
            elapsed_ms=elapsed_ms,
            total_count=total_count or len(rows),
            rows=rows[:max_rows],
            error_code=err_cd,
            error_message=err_msg,
        )
    except urllib.error.URLError as exc:
        elapsed_ms = int((time.time() - start) * 1000)
        return FisisApiCall(
            service=service,
            endpoint=endpoint,
            request_params_public=_public_params(params_clean),
            lookup_status="network_error",
            elapsed_ms=elapsed_ms,
            error=str(exc),
        )
    except Exception as exc:
        elapsed_ms = int((time.time() - start) * 1000)
        return FisisApiCall(
            service=service,
            endpoint=endpoint,
            request_params_public=_public_params(params_clean),
            lookup_status="error",
            elapsed_ms=elapsed_ms,
            error=str(exc),
        )



def _base_mm_digits(value: str | None) -> str:
    return re.sub(r"[^0-9]", "", str(value or ""))[:6]


def _truncation_retry_start_base_mm(start_base_mm: str, end_base_mm: str, term: str = "Q") -> str:
    """Return a recent-window startBaseMm for row-limit retry calls.

    Example: endBaseMm=202603 -> 202501 in quarterly mode.  This keeps the
    retry small enough to avoid max_rows truncation while preserving the latest
    confirmed FISIS quarters that the Auditor needs.
    """
    start_digits = _base_mm_digits(start_base_mm)
    end_digits = _base_mm_digits(end_base_mm)
    if len(end_digits) < 6:
        return start_digits or start_base_mm
    try:
        end_year = int(end_digits[:4])
        min_year = int(start_digits[:4]) if len(start_digits) >= 4 else end_year - DEFAULT_TRUNCATION_RETRY_LOOKBACK_YEARS
    except Exception:
        return start_digits or start_base_mm
    retry_year = max(min_year, end_year - DEFAULT_TRUNCATION_RETRY_LOOKBACK_YEARS)
    term_u = (term or "Q").upper()
    if term_u == "Y":
        retry_month = "12"
    elif term_u == "H":
        retry_month = "06"
    else:
        retry_month = "01"
    return f"{retry_year}{retry_month}"


def _row_identity(row: Mapping[str, Any]) -> tuple[str, str, str, str, str]:
    return (
        str(row.get("base_month") or row.get("baseMonth") or ""),
        str(row.get("finance_cd") or row.get("financeCd") or ""),
        str(row.get("account_cd") or row.get("accountCd") or ""),
        str(row.get("account_nm") or row.get("accountNm") or ""),
        str(row.get("a") or ""),
    )


def _dedupe_fisis_rows(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[str, str, str, str, str]] = set()
    result: list[dict[str, Any]] = []
    for row in rows:
        row_dict = dict(row)
        key = _row_identity(row_dict)
        if key in seen:
            continue
        seen.add(key)
        result.append(row_dict)
    return result


def _is_truncated_fisis_call(call: FisisApiCall) -> bool:
    return call.lookup_status == "success" and int(call.total_count or 0) > len(call.rows) and bool(call.rows)


def _should_retry_truncated_sample(
    affiliate: str,
    list_no: str,
    call: FisisApiCall,
    *,
    enable_truncation_retry: bool,
) -> bool:
    if not enable_truncation_retry:
        return False
    if str(list_no or "") not in TRUNCATION_RETRY_TARGET_LISTNOS_BY_AFFILIATE.get(affiliate, set()):
        return False
    return _is_truncated_fisis_call(call)


def _text_score(text: str, keywords: Sequence[str]) -> int:
    normalized = re.sub(r"\s+", "", text.lower())
    score = 0
    for keyword in keywords:
        k = re.sub(r"\s+", "", str(keyword).lower())
        if k and k in normalized:
            score += 1
    return score


PREFERRED_LIST_NO_ORDER_BY_METRIC: dict[str, tuple[str, ...]] = {
    # JB우리캐피탈은 companySearch에서 할부금융사(T) financeCd=0010267로 직접 매칭된다.
    # 따라서 직접 sample은 T 권역의 최신 표(ST*)를 우선한다. K/N/C는 업권 context/source_ref로만 남긴다.
    "non_card_credit_finance_balance_sheet": ("ST103", "ST104", "ST003", "ST004", "SK103", "SK104", "SN103", "SN104"),
    "credit_finance_asset_quality": ("ST117", "ST008", "SK117", "SN117", "SC117"),
    "credit_finance_loan_lease_operations": ("ST021", "ST109", "ST114", "ST108", "ST113", "SK021", "SK109", "SK114"),
    "credit_card_company_balance_sheet_reference": ("SC103", "SC104", "SC003", "SC004"),
    # FISIS 자산운용사 재무상태표에는 과거 기준 표와 최신 기준 표가 함께 노출된다.
    # sample row가 비는 구표(SG002/SG102)를 먼저 치지 않도록 최신 표를 우선한다.
    "asset_management_balance_sheet": ("SG202", "SG203", "SG208", "SG102", "SG002"),
    "asset_management_sector_stability": ("SG038", "SG025", "SG033", "SG205", "SG206", "SG207", "SG004", "SG005"),
    "financial_holding_asset_scale": ("SL003", "SL004", "SL019", "SL020"),
    "financial_holding_capital_structure": ("SL008", "SL026", "SL004"),
    "financial_holding_consolidated_stability": ("SL003", "SL004", "SL009", "SL010", "SL014"),
    "affiliate_capacity_map": ("SL003", "SL004", "SL006", "SL007", "SA022", "SA023", "SK003", "SK004", "SG202"),
}

SAMPLE_MATCHES_PER_METRIC_BY_METRIC: dict[str, int] = {
    # JB우리캐피탈 direct sample 보강: ST103/ST104, ST117, ST021/ST109/ST114를 확보한다.
    "non_card_credit_finance_balance_sheet": 2,
    "credit_finance_asset_quality": 1,
    "credit_finance_loan_lease_operations": 3,
    # 카드사 재무상태표는 JB우리캐피탈 직접 financeCd가 아니라 여전업권 비교 source_ref/context로 둔다.
    "credit_card_company_balance_sheet_reference": 0,
    # JB자산운용 재무상태는 SG202 같은 최신 표에서 sample이 잡히면
    # SG208/SG102/SG002 같은 legacy/대체 표를 계속 호출하지 않는다.
    "asset_management_balance_sheet": 1,
    # SG205(수익성 최신표)는 제이비자산운용에서 sample row가 비는 경우가 있어
    # SG038/SG025/SG033 등 관련 최신 표 3개가 확보되면 SG205를 필수 호출 대상으로 보지 않는다.
    "asset_management_sector_stability": 3,
    "financial_holding_asset_scale": 2,
    "financial_holding_capital_structure": 2,
    "financial_holding_consolidated_stability": 3,
    "affiliate_capacity_map": 4,
}

# 일부 statisticsInfoSearch 표는 2021년 이후 전체 기간을 한 번에 조회하면
# API max_rows에 먼저 도달하여 최신 확정 분기 row가 뒤쪽에서 잘릴 수 있다.
# 아래 표는 audit에서 실제 P3 completeness 확인 대상으로 잡힌 항목만 최신 기간 창으로
# 자동 보강 재조회한다. 숫자를 임의 생성하지 않고 동일 FISIS 공식 API만 재호출한다.
TRUNCATION_RETRY_TARGET_LISTNOS_BY_AFFILIATE: dict[str, set[str]] = {
    "전북은행": {"SA004"},
    "광주은행": {"SA004"},
    "JB자산운용": {"SG202"},
}


def _preferred_list_no_rank(metric_id: str, list_no: str) -> int:
    preferred = PREFERRED_LIST_NO_ORDER_BY_METRIC.get(metric_id, ())
    try:
        return preferred.index(list_no)
    except ValueError:
        return 999


def _list_recency_score(list_nm: str) -> int:
    """Prefer current FISIS table definitions over legacy/pre-revision tables."""
    text = str(list_nm or "")
    score = 0
    if "이후" in text:
        score += 20
    if "이전" in text:
        score -= 20
    # 표명에 들어간 YY.MM 기준을 보조 정렬값으로 사용한다. 예: 11.06월 이후 > 07.06월 이후.
    matches = re.findall(r"(\d{2})\.(\d{2})", text)
    if matches:
        year, month = matches[-1]
        try:
            score += int(year) * 12 + int(month)
        except Exception:
            pass
    return score


def _match_metric_to_statistics(metric: Mapping[str, Any], statistics_rows: Sequence[Mapping[str, Any]], *, top_n: int = 8) -> list[dict[str, Any]]:
    metric_id = str(metric.get("metric_id") or "")
    keywords = list(metric.get("candidate_keywords") or []) + list(metric.get("candidate_dataset_names") or [])
    matches: list[dict[str, Any]] = []
    for row in statistics_rows:
        list_nm = str(row.get("list_nm") or row.get("listNm") or "")
        lrg = str(row.get("lrg_div_nm") or row.get("lrgDivNm") or "")
        sml = str(row.get("sml_div_nm") or row.get("smlDivNm") or "")
        list_no = str(row.get("list_no") or row.get("listNo") or "")
        score = _text_score(" ".join([list_nm, lrg, sml, list_no]), keywords)
        if score > 0:
            matches.append({
                "metric_id": metric.get("metric_id"),
                "metric_name_ko": metric.get("metric_name_ko"),
                "match_score": score,
                "preferred_list_rank": _preferred_list_no_rank(metric_id, list_no),
                "list_recency_score": _list_recency_score(list_nm),
                "list_no": list_no,
                "list_nm": list_nm,
                "lrg_div_nm": lrg,
                "sml_div_nm": sml,
                "raw_row": dict(row),
            })
    matches.sort(
        key=lambda item: (
            -int(item.get("match_score") if item.get("match_score") is not None else 0),
            int(item.get("preferred_list_rank") if item.get("preferred_list_rank") is not None else 999),
            -int(item.get("list_recency_score") if item.get("list_recency_score") is not None else 0),
            str(item.get("list_no") or ""),
        )
    )
    return matches[:top_n]


PREFERRED_FISIS_FINANCE_NAME_PATTERNS: dict[str, list[str]] = {
    "전북은행": ["전북은행"],
    "광주은행": ["광주은행"],
    "JB우리캐피탈": [
        "JB우리캐피탈",
        "제이비우리캐피탈",
        "우리캐피탈",
        "JB Woori Capital",
        "Woori Capital",
    ],
    "JB자산운용": [
        "JB자산운용",
        "제이비자산운용",
        "제이비자산운용주식회사",
        "JB Asset Management",
        "JB자산",
        "제이비자산",
    ],
    "JB금융지주": ["JB금융지주", "제이비금융지주", "JB Financial Group"],
}

# statisticsInfoSearch는 반드시 실제 계열사 financeCd가 확인된 권역에서만 호출한다.
# 나머지 권역은 업권 환경 source_ref로만 보존한다.
DIRECT_SAMPLE_PART_DIVS_BY_AFFILIATE: dict[str, tuple[str, ...]] = {
    "전북은행": ("A",),
    "광주은행": ("A",),
    # JB우리캐피탈은 FISIS에서 할부금융사(T)로 직접 매칭되는 경우가 안정적이다.
    # K(리스사), N(신기술금융사), C(신용카드사)는 여전업권 환경 참고 source_ref로만 둔다.
    "JB우리캐피탈": ("T",),
    "JB자산운용": ("G",),
    # JB금융지주는 L을 직접 sample 대상으로 삼고, A/K/G는 계열사 업권 capacity map source_ref로 둔다.
    "JB금융지주": ("L",),
}

SECTOR_CONTEXT_ONLY_PART_DIVS_BY_AFFILIATE: dict[str, tuple[str, ...]] = {
    "JB우리캐피탈": ("K", "N", "C"),
    "JB금융지주": ("A", "K", "G"),
}

PART_DIV_DISPLAY_NAMES: dict[str, str] = {
    "A": "국내은행",
    "C": "신용카드사",
    "K": "리스사",
    "T": "할부금융사",
    "N": "신기술금융사",
    "G": "자산운용사/집합투자업자",
    "L": "금융지주회사",
}

OFFICIAL_FALLBACK_SOURCES_BY_AFFILIATE: dict[str, list[dict[str, Any]]] = {
    "JB자산운용": [
        {
            "source_id": "fisis_asset_management_current_listno_retry",
            "source_type": "fisis_open_api_retry",
            "source_name": "금융통계정보시스템/FISIS 자산운용사 최신 재무상태표 listNo 재시도",
            "official_owner": "금융감독원",
            "base_url": FISIS_API_BASE_URL,
            "collection_method": "financeCd=0011974, partDiv=G에서 SG202, SG208, SG102, SG002 순서로 statisticsInfoSearch를 재호출하고, sample row가 있는 첫 공식 표를 사용한다.",
            "covers_metrics": ["asset_management_balance_sheet", "asset_management_sector_stability"],
            "trigger_when": "SG002/SG102처럼 과거 기준 자산운용사 재무상태표 sample row가 비는 경우",
            "integration_path": "financial_statistics_results.statistics_samples + official_fallback_sources",
        },
        {
            "source_id": "kofia_asset_management_disclosure",
            "source_type": "kofia_disclosure_or_openapi",
            "source_name": "금융투자협회 전자공시서비스/KOFIA OpenAPI",
            "official_owner": "금융투자협회",
            "base_url": "https://dis.kofia.or.kr / https://openapi.kofia.or.kr",
            "collection_method": "KOFIA OpenAPI 활용신청이 가능하면 API로 조회하고, API 권한이 없으면 전자공시서비스 화면/다운로드에서 회사명 '제이비자산운용'의 회사별 경영공시·재무현황·영업실적을 수동 저장해 보완한다.",
            "covers_metrics": ["asset_management_balance_sheet", "asset_management_sector_stability"],
            "trigger_when": "FISIS statisticsInfoSearch가 해당 회사/표 조합에서 정상 응답이지만 total_count=0인 경우",
            "integration_path": "data/<field>/<company_dir>/jb_business/official_fallback/jb_asset_management_kofia_disclosure.json",
        },
        {
            "source_id": "dart_jb_asset_management_filings",
            "source_type": "dart_opendart_or_dart_web",
            "source_name": "금융감독원 DART/OpenDART",
            "official_owner": "금융감독원",
            "base_url": "https://opendart.fss.or.kr",
            "collection_method": "제이비자산운용 관련 감사보고서/사업보고서 제출 여부를 corpCode 또는 회사명으로 검색하고 재무제표·감사의견을 보조 근거로 저장한다.",
            "covers_metrics": ["asset_management_balance_sheet", "risk_reference"],
            "trigger_when": "KOFIA 또는 FISIS에서 계열사 자체 재무상태표가 충분하지 않은 경우",
            "integration_path": "data/<field>/<company_dir>/jb_business/official_fallback/jb_asset_management_dart_filings.json",
        },
        {
            "source_id": "jbfg_business_report_asset_management_subsidiary",
            "source_type": "jbfg_ir_disclosure",
            "source_name": "JB금융그룹 IR/사업보고서",
            "official_owner": "JB금융그룹",
            "base_url": "https://www.jbfg.com/ko/ir/overview.do",
            "collection_method": "JB금융지주 사업보고서/분기보고서의 종속기업·계열회사 현황, 요약 재무정보, 자회사 현황에서 제이비자산운용 관련 수치를 보완한다.",
            "covers_metrics": ["asset_management_balance_sheet", "group_capacity_context"],
            "trigger_when": "FISIS/KOFIA 개별 수치가 공백이거나 그룹 연결 관점으로 설명해야 하는 경우",
            "integration_path": "data/<field>/<company_dir>/jb_business/official_fallback/jbfg_ir_asset_management_reference.json",
        },
    ],
    "JB금융지주": [
        {
            "source_id": "fisis_financial_holding_supported_tables",
            "source_type": "fisis_open_api_supported_tables",
            "source_name": "금융통계정보시스템/FISIS 금융지주회사 지원 통계표",
            "official_owner": "금융감독원",
            "base_url": FISIS_API_BASE_URL,
            "collection_method": "partDiv=L에서 SL003, SL004, SL008, SL026처럼 sample row가 존재하는 공식 통계표를 그룹 자산 규모·자본 구조·연결 안정성 근거로 사용한다.",
            "covers_metrics": ["financial_holding_asset_scale", "financial_holding_capital_structure", "financial_holding_consolidated_stability"],
            "trigger_when": "partDiv=L, smlDiv=D처럼 지원되지 않는 세부분류가 비는 경우에도 B/C/P 지원 표로 목적 지표를 대체할 수 있는 경우",
            "integration_path": "financial_statistics_results.statistics_samples",
        },
        {
            "source_id": "dart_jbfg_periodic_reports",
            "source_type": "dart_opendart",
            "source_name": "금융감독원 DART/OpenDART 정기보고서",
            "official_owner": "금융감독원",
            "base_url": "https://opendart.fss.or.kr",
            "collection_method": "JB금융지주 사업보고서/반기보고서/분기보고서의 연결 재무제표, 자본, 종속기업, 위험관리, 계열회사 현황을 조회한다.",
            "covers_metrics": ["financial_holding_asset_scale", "financial_holding_capital_structure", "financial_holding_consolidated_stability", "affiliate_capacity_map"],
            "trigger_when": "FISIS 통계분류 조합이 공식적으로 비어 있거나 계열사별 상세 주석이 필요한 경우",
            "integration_path": "data/<field>/<company_dir>/jb_business/official_fallback/jbfg_dart_periodic_reports.json",
        },
        {
            "source_id": "jbfg_ir_reports",
            "source_type": "jbfg_ir_disclosure",
            "source_name": "JB금융그룹 IR/공시정보",
            "official_owner": "JB금융그룹",
            "base_url": "https://www.jbfg.com/ko/ir/overview.do",
            "collection_method": "JB금융그룹 IR의 실적발표, 사업보고서, 분기보고서, 공시정보에서 그룹 재무 안정성·계열사 현황·전략 자료를 확인한다.",
            "covers_metrics": ["financial_holding_asset_scale", "financial_holding_capital_structure", "affiliate_capacity_map", "group_strategy_context"],
            "trigger_when": "그룹 전략성, 계열사 배분, 연결 재무 안정성을 FISIS 수치와 함께 설명해야 하는 경우",
            "integration_path": "data/<field>/<company_dir>/jb_business/official_fallback/jbfg_ir_reports.json",
        },
    ],
}

UNSUPPORTED_FISIS_CATEGORY_PAIRS_BY_AFFILIATE: dict[str, set[tuple[str, str]]] = {
    "JB금융지주": {("L", "D"), ("G", "P")},
}

# FISIS API spec 기준으로 권역별 지원하지 않는 통계표 분류 조합은
# 네트워크 호출 자체를 생략하고, data_gaps가 아니라 notes로 남긴다.
# - 자산운용사(G)는 P(보도자료통계)를 지원하지 않는다.
# - 금융지주회사(L)는 D(주요영업활동)를 지원하지 않는다.
FISIS_UNSUPPORTED_CATEGORY_PAIRS: set[tuple[str, str]] = {
    ("G", "P"),
    ("L", "D"),
}

# JB자산운용에서 과거 기준/대체 기준 표가 total_count=0인 경우,
# 같은 metric의 최신 표(SG202/SG203/SG038/SG025/SG033 등)를 사용한다.
# 이 항목들은 재수집 실패가 아니라 official fallback 또는 관련 최신 표로 해소 가능한 legacy/optional gap이다.
RESOLVED_EMPTY_FISIS_LISTNOS_BY_AFFILIATE: dict[str, dict[str, dict[str, Any]]] = {
    "JB자산운용": {
        "SG208": {"resolution_status": "resolved_by_current_fisis_table", "replacement_list_no": "SG202"},
        "SG102": {"resolution_status": "resolved_by_current_fisis_table", "replacement_list_no": "SG202"},
        "SG002": {"resolution_status": "resolved_by_current_fisis_table", "replacement_list_no": "SG202"},
        "SG004": {"resolution_status": "resolved_by_current_or_non_fisis_official_fallback", "replacement_list_no": "SG205/SG206/SG207 or KOFIA/DART/JBFG IR"},
        "SG205": {"resolution_status": "resolved_by_related_current_fisis_table", "replacement_list_no": "SG038/SG025/SG033 or KOFIA/DART/JBFG IR"},
    }
}


_EXCLUDED_FINANCE_NAME_TOKENS: tuple[str, ...] = (
    "[폐]",
    "(폐)",
    "폐업",
    "폐지",
    "구)",
    "(구)",
    "_구",
)


def _normalize_finance_name(value: Any) -> str:
    text = str(value or "").lower()
    text = text.replace("주식회사", "").replace("㈜", "").replace("(주)", "")
    text = re.sub(r"[\s\-_/\\.,·()\[\]{}]+", "", text)
    return text


def _is_excluded_finance_row(row: Mapping[str, Any]) -> bool:
    name = str(row.get("finance_nm") or row.get("financeNm") or "")
    path = str(row.get("finance_path") or row.get("financePath") or "")
    haystack = f"{name} {path}"
    return any(token in haystack for token in _EXCLUDED_FINANCE_NAME_TOKENS)


def _finance_row_identity(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "finance_cd": row.get("finance_cd") or row.get("financeCd") or "",
        "finance_nm": row.get("finance_nm") or row.get("financeNm") or "",
        "finance_path": row.get("finance_path") or row.get("financePath") or "",
    }


def _flatten_company_rows(company_results: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for bucket in company_results:
        part_div = str(bucket.get("part_div") or bucket.get("partDiv") or "")
        raw_rows = bucket.get("rows", [])
        if not isinstance(raw_rows, list):
            continue
        for row in raw_rows:
            if not isinstance(row, dict):
                continue
            identity = _finance_row_identity(row)
            if not identity.get("finance_cd"):
                continue
            enriched = dict(row)
            enriched["_part_div"] = part_div
            rows.append(enriched)
    return rows


def _score_finance_name(row: Mapping[str, Any], patterns: Sequence[str]) -> tuple[int, list[str]]:
    name = str(row.get("finance_nm") or row.get("financeNm") or "")
    path = str(row.get("finance_path") or row.get("financePath") or "")
    name_norm = _normalize_finance_name(name)
    path_norm = _normalize_finance_name(path)
    matched: list[str] = []
    score = 0
    for pattern in patterns:
        pattern_norm = _normalize_finance_name(pattern)
        if not pattern_norm:
            continue
        if name_norm == pattern_norm:
            score += 100
            matched.append(pattern)
        elif name_norm.endswith(pattern_norm) or name_norm.startswith(pattern_norm):
            score += 80
            matched.append(pattern)
        elif pattern_norm in name_norm:
            score += 60
            matched.append(pattern)
        elif pattern_norm in path_norm:
            score += 25
            matched.append(pattern)
    if _is_excluded_finance_row(row):
        score -= 1000
    return score, matched


def _select_preferred_finance_entities(
    affiliate: str,
    company_results: Sequence[Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], str, list[str]]:
    """Select affiliate-specific FISIS financeCd rows instead of first-row samples.

    The previous client used the first companySearch row for statisticsInfoSearch.
    That could pick unrelated or closed institutions such as old/폐 records.  This
    selector scans all companySearch rows, removes closed/old rows, scores exact
    and contains matches against affiliate-specific name patterns, and returns at
    most one selected financeCd per partDiv.
    """
    patterns = PREFERRED_FISIS_FINANCE_NAME_PATTERNS.get(affiliate, [affiliate])
    all_rows = _flatten_company_rows(company_results)
    notes: list[str] = []
    candidates: list[dict[str, Any]] = []
    for row in all_rows:
        score, matched_patterns = _score_finance_name(row, patterns)
        if score <= 0:
            continue
        identity = _finance_row_identity(row)
        candidates.append({
            "part_div": row.get("_part_div") or "",
            **identity,
            "selection_score": score,
            "matched_patterns": matched_patterns,
            "excluded_by_name_filter": _is_excluded_finance_row(row),
            "selection_method": "affiliate_name_exact_or_contains_match",
        })

    candidates.sort(
        key=lambda item: (
            str(item.get("part_div") or ""),
            -int(item.get("selection_score") or 0),
            str(item.get("finance_nm") or ""),
        )
    )

    selected_by_part: dict[str, dict[str, Any]] = {}
    for item in candidates:
        part_div = str(item.get("part_div") or "")
        if not part_div or part_div in selected_by_part:
            continue
        if item.get("excluded_by_name_filter"):
            continue
        selected_by_part[part_div] = item

    selected = list(selected_by_part.values())
    if selected:
        status = "affiliate_finance_cd_selected"
    elif all_rows:
        status = "no_affiliate_finance_cd_match_sector_source_ref_only"
        notes.append(
            f"{affiliate}: companySearch rows exist but no active affiliate-name financeCd match was selected. "
            "statisticsInfoSearch samples are skipped for unmatched partDivs; statisticsListSearch source_refs remain sector context only."
        )
    else:
        status = "no_company_rows"
        notes.append(f"{affiliate}: companySearch returned no usable finance rows.")
    return selected, status, notes


def _finance_cd_for_part_div(selected_entities: Sequence[Mapping[str, Any]], part_div: str) -> str:
    for entity in selected_entities:
        if str(entity.get("part_div") or "") == str(part_div or "") and entity.get("finance_cd"):
            return str(entity.get("finance_cd"))
    return ""


def _direct_sample_part_divs_for_plan(plan: AffiliateFinancialStatisticsPlan) -> list[str]:
    configured = DIRECT_SAMPLE_PART_DIVS_BY_AFFILIATE.get(plan.affiliate)
    if configured is None:
        return list(plan.fisis_part_divs)
    return [part for part in plan.fisis_part_divs if part in configured]


def _sector_context_part_divs_for_plan(plan: AffiliateFinancialStatisticsPlan, direct_parts: Sequence[str]) -> list[str]:
    configured = SECTOR_CONTEXT_ONLY_PART_DIVS_BY_AFFILIATE.get(plan.affiliate)
    if configured is not None:
        return [part for part in plan.fisis_part_divs if part in configured]
    direct_set = set(direct_parts)
    return [part for part in plan.fisis_part_divs if part not in direct_set]


def _sample_policy_for_plan(plan: AffiliateFinancialStatisticsPlan, direct_parts: Sequence[str], context_parts: Sequence[str]) -> str:
    if plan.affiliate == "JB우리캐피탈":
        return "direct_sample_only_for_T_installment_finance; K/N/C kept_as_sector_context_source_refs"
    if plan.affiliate == "JB금융지주":
        return "direct_sample_only_for_L_financial_holding; A/K/G kept_as_affiliate_capacity_map_source_refs"
    if plan.affiliate == "JB자산운용":
        return "direct_sample_for_G_only_if_affiliate_name_match_exists; otherwise sector_source_ref_only"
    return "affiliate_direct_only"


def _is_unsupported_fisis_category_pair(affiliate: str, part_div: str, sml_div: str) -> bool:
    return (part_div, sml_div) in FISIS_UNSUPPORTED_CATEGORY_PAIRS or (
        part_div, sml_div
    ) in UNSUPPORTED_FISIS_CATEGORY_PAIRS_BY_AFFILIATE.get(affiliate, set())


def _resolved_empty_fisis_listno(affiliate: str, list_no: str) -> dict[str, Any] | None:
    return RESOLVED_EMPTY_FISIS_LISTNOS_BY_AFFILIATE.get(affiliate, {}).get(str(list_no or ""))


def _has_successful_sample_for_metric(samples: Sequence[Mapping[str, Any]], metric_id: str) -> bool:
    for sample in samples:
        if str(sample.get("metric_id") or "") != metric_id:
            continue
        if sample.get("lookup_status") == "success" and int(sample.get("total_count") or 0) > 0:
            return True
    return False


def _official_fallback_sources_for_affiliate(affiliate: str) -> list[dict[str, Any]]:
    return [dict(item) for item in OFFICIAL_FALLBACK_SOURCES_BY_AFFILIATE.get(affiliate, [])]


def _classify_financial_statistics_gap(affiliate: str, gap: str) -> dict[str, Any]:
    status = "unclassified"
    severity = "MEDIUM"
    resolution = "공식 source_ref 또는 fallback source를 확인해 보완한다."
    part_match = re.search(r"partDiv=([^,\s]+),\s*smlDiv=([^,\s]+)", gap)
    if part_match:
        pair = (part_match.group(1), part_match.group(2))
        if pair in UNSUPPORTED_FISIS_CATEGORY_PAIRS_BY_AFFILIATE.get(affiliate, set()):
            status = "unsupported_fisis_category_official_fallback_available"
            severity = "LOW"
            resolution = "FISIS에서 해당 세부분류 조합이 비어 있는 것으로 처리하고, 동일 목적의 지원 통계표와 DART/JB금융그룹 IR 공식 공시로 보완한다."
        else:
            status = "fisis_statistics_list_empty"
            resolution = "statisticsListSearch 분류 조합을 재확인하고 필요 시 같은 partDiv의 B/C/P 지원 표로 대체한다."
    if "statisticsInfoSearch sample no rows" in gap:
        status = "fisis_sample_empty_official_fallback_available"
        severity = "MEDIUM"
        resolution = "같은 metric의 최신/대체 listNo를 우선순위대로 재시도하고, 계속 비면 공식 외부 공시를 fallback으로 연결한다."
        if affiliate == "JB자산운용" and ("listNo=SG002" in gap or "listNo=SG102" in gap):
            status = "legacy_asset_management_table_empty_retry_current_listno"
            resolution = "SG002/SG102는 과거 기준 표일 수 있으므로 SG202/SG208을 우선 재시도한 뒤, KOFIA/DART/JB금융그룹 IR 공식 공시로 보완한다."
        elif affiliate == "JB자산운용" and "listNo=SG205" in gap:
            status = "resolved_by_related_current_fisis_table"
            severity = "LOW"
            resolution = "SG205가 제이비자산운용에서 비면 SG038/SG025/SG033 등 관련 최신 FISIS sample로 자산운용업권 안정성 proxy를 구성하고, 필요 시 KOFIA/DART/JB금융그룹 IR 공식 fallback을 연결한다."
    return {
        "affiliate": affiliate,
        "gap": gap,
        "status": status,
        "severity": severity,
        "resolution": resolution,
    }


def _build_gap_resolution_plan(affiliate: str, data_gaps: Sequence[str]) -> list[dict[str, Any]]:
    fallback_sources = _official_fallback_sources_for_affiliate(affiliate)
    plan: list[dict[str, Any]] = []
    for gap in dict.fromkeys(str(item) for item in data_gaps if str(item)):
        classified = _classify_financial_statistics_gap(affiliate, gap)
        status = str(classified.get("status") or "")
        if status == "legacy_asset_management_table_empty_retry_current_listno":
            source_ids = [
                "fisis_asset_management_current_listno_retry",
                "kofia_asset_management_disclosure",
                "dart_jb_asset_management_filings",
                "jbfg_business_report_asset_management_subsidiary",
            ]
        elif status == "unsupported_fisis_category_official_fallback_available":
            source_ids = ["fisis_financial_holding_supported_tables", "dart_jbfg_periodic_reports", "jbfg_ir_reports"]
        elif status == "fisis_sample_empty_official_fallback_available":
            source_ids = [source.get("source_id") for source in fallback_sources]
        else:
            source_ids = [source.get("source_id") for source in fallback_sources]
        official_sources = [source for source in fallback_sources if source.get("source_id") in set(source_ids)]
        plan.append({**classified, "official_sources": official_sources})
    return plan


def _source_ref_for_list(affiliate: str, row: Mapping[str, Any], part_div: str, sml_div: str) -> dict[str, Any]:
    return {
        "source_type": "fisis_open_api",
        "affiliate": affiliate,
        "part_div": part_div,
        "sml_div": sml_div,
        "list_no": row.get("list_no") or row.get("listNo"),
        "list_nm": row.get("list_nm") or row.get("listNm"),
        "lrg_div_nm": row.get("lrg_div_nm") or row.get("lrgDivNm"),
        "sml_div_nm": row.get("sml_div_nm") or row.get("smlDivNm"),
        "api_service": "statisticsListSearch",
        "api_source": "금융통계정보시스템 FISIS Open API",
    }


def fetch_affiliate_financial_statistics(
    plan: AffiliateFinancialStatisticsPlan,
    *,
    api_key: str,
    start_base_mm: str,
    end_base_mm: str,
    term: str = "Q",
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    fetch_statistics: bool = False,
    max_rows: int = DEFAULT_MAX_ROWS_PER_LOOKUP,
    api_base_url: str = FISIS_API_BASE_URL,
    enable_truncation_retry: bool = True,
) -> FinancialStatisticsFetchResult:
    company_results: list[dict[str, Any]] = []
    statistics_results: list[dict[str, Any]] = []
    all_statistics_rows: list[dict[str, Any]] = []
    source_refs: list[dict[str, Any]] = []
    data_gaps: list[str] = []
    notes: list[str] = []

    for part_div in plan.fisis_part_divs:
        company_call = _request_json(
            service="companySearch",
            params={"lang": "kr", "auth": api_key, "partDiv": part_div},
            timeout=timeout,
            api_base_url=api_base_url,
            max_rows=max(max_rows, DEFAULT_MAX_ROWS_PER_LOOKUP),
        )
        company_results.append({"part_div": part_div, **company_call.to_dict()})
        if company_call.lookup_status != "success" or company_call.total_count == 0:
            data_gaps.append(f"{plan.affiliate}: FISIS companySearch no usable rows for partDiv={part_div}")

        for sml_div in plan.fisis_stat_categories:
            if _is_unsupported_fisis_category_pair(plan.affiliate, part_div, sml_div):
                notes.append(
                    f"{plan.affiliate}: FISIS statisticsListSearch partDiv={part_div}, smlDiv={sml_div}는 "
                    "공식 API 권역/분류 조합에서 지원하지 않아 호출을 생략하고 official fallback으로 처리"
                )
                continue
            stats_call = _request_json(
                service="statisticsListSearch",
                params={"lang": "kr", "auth": api_key, "lrgDiv": part_div, "smlDiv": sml_div},
                timeout=timeout,
                api_base_url=api_base_url,
                max_rows=max_rows,
            )
            statistics_results.append({"part_div": part_div, "sml_div": sml_div, **stats_call.to_dict()})
            if stats_call.lookup_status == "success" and stats_call.rows:
                for row in stats_call.rows:
                    enriched = dict(row)
                    enriched["_part_div"] = part_div
                    enriched["_sml_div"] = sml_div
                    all_statistics_rows.append(enriched)
                    ref = _source_ref_for_list(plan.affiliate, enriched, part_div, sml_div)
                    if ref.get("list_no") and ref not in source_refs:
                        source_refs.append(ref)
            else:
                data_gaps.append(f"{plan.affiliate}: FISIS statisticsListSearch no rows for partDiv={part_div}, smlDiv={sml_div}")

    metric_matches: list[dict[str, Any]] = []
    for metric in plan.to_dict().get("metrics", []):
        matches = _match_metric_to_statistics(metric, all_statistics_rows)
        metric_matches.append({
            "metric_id": metric.get("metric_id"),
            "metric_name_ko": metric.get("metric_name_ko"),
            "matches": matches,
            "missing": not bool(matches),
            "missing_policy": metric.get("missing_policy"),
        })
        if not matches:
            data_gaps.append(f"{plan.affiliate}: FISIS matched statistics list 없음 - {metric.get('metric_name_ko')}")

    selected_finance_entities, finance_selection_status, selection_notes = _select_preferred_finance_entities(plan.affiliate, company_results)
    direct_sample_part_divs = _direct_sample_part_divs_for_plan(plan)
    sector_context_part_divs = _sector_context_part_divs_for_plan(plan, direct_sample_part_divs)
    sample_policy = _sample_policy_for_plan(plan, direct_sample_part_divs, sector_context_part_divs)
    notes.extend(selection_notes)
    if selected_finance_entities:
        notes.append(
            f"{plan.affiliate}: affiliate-name based financeCd selected for partDiv(s): "
            + ", ".join(f"{item.get('part_div')}={item.get('finance_cd')}({item.get('finance_nm')})" for item in selected_finance_entities)
        )
    if sector_context_part_divs:
        notes.append(
            f"{plan.affiliate}: partDiv(s) {', '.join(sector_context_part_divs)} "
            "are kept as sector/affiliate-capacity source_refs only and are not used for statisticsInfoSearch direct samples."
        )
    if direct_sample_part_divs:
        notes.append(
            f"{plan.affiliate}: statisticsInfoSearch direct sample partDiv(s): "
            + ", ".join(f"{part}({PART_DIV_DISPLAY_NAMES.get(part, part)})" for part in direct_sample_part_divs)
        )

    statistics_samples: list[dict[str, Any]] = []
    if fetch_statistics:
        if not selected_finance_entities:
            data_gaps.append(
                f"{plan.affiliate}: statisticsInfoSearch용 affiliate-specific financeCd를 찾지 못함; first-row/sector-representative fallback 사용하지 않음"
            )
        else:
            seen_pairs: set[tuple[str, str]] = set()
            direct_part_set = set(direct_sample_part_divs)
            context_part_set = set(sector_context_part_divs)
            for bucket in metric_matches:
                metric_id = str(bucket.get("metric_id") or "")
                sample_limit = SAMPLE_MATCHES_PER_METRIC_BY_METRIC.get(metric_id, DEFAULT_SAMPLE_MATCHES_PER_METRIC)
                if sample_limit <= 0:
                    notes.append(
                        f"{plan.affiliate}: metric={metric_id}는 source_ref/context 전용으로 유지하고 statisticsInfoSearch direct sample은 생략"
                    )
                    continue
                # 먼저 direct sample 허용 partDiv만 남긴 뒤 sample_limit을 적용한다.
                # 기존 방식은 K/N/C context 표가 상위 N개를 차지하면 T 권역의 ST103/ST104/ST117 등이
                # slice 밖으로 밀려 JB우리캐피탈 직접 sample이 ST021 중심으로 얇아지는 문제가 있었다.
                direct_matches = [
                    match for match in bucket.get("matches", [])
                    if str((match.get("raw_row") or {}).get("_part_div") or "") in direct_part_set
                ]
                context_or_skipped_matches = [
                    match for match in bucket.get("matches", [])
                    if str((match.get("raw_row") or {}).get("_part_div") or "") not in direct_part_set
                ]
                for skipped in context_or_skipped_matches[:3]:
                    skipped_part_div = str((skipped.get("raw_row") or {}).get("_part_div") or "")
                    skipped_list_no = str(skipped.get("list_no") or "")
                    if skipped_part_div in context_part_set:
                        notes.append(
                            f"{plan.affiliate}: partDiv={skipped_part_div}, listNo={skipped_list_no}는 업권 context source_ref로만 유지하고 direct sample은 생략"
                        )
                for match in direct_matches[:sample_limit]:
                    list_no = str(match.get("list_no") or "")
                    part_div = str((match.get("raw_row") or {}).get("_part_div") or "")
                    if not list_no:
                        continue
                    if part_div not in direct_part_set:
                        if part_div in context_part_set:
                            notes.append(
                                f"{plan.affiliate}: partDiv={part_div}, listNo={list_no}는 업권 context source_ref로만 유지하고 direct sample은 생략"
                            )
                        else:
                            data_gaps.append(
                                f"{plan.affiliate}: partDiv={part_div}, listNo={list_no}는 direct sample policy 대상이 아님"
                            )
                        continue
                    finance_cd = _finance_cd_for_part_div(selected_finance_entities, part_div)
                    if not finance_cd:
                        data_gaps.append(
                            f"{plan.affiliate}: partDiv={part_div}, listNo={list_no}에 대해 affiliate-specific financeCd 없음; sector representative sample 생략"
                        )
                        continue
                    pair = (finance_cd, list_no)
                    if pair in seen_pairs:
                        continue
                    seen_pairs.add(pair)
                    selected_entity = next(
                        (item for item in selected_finance_entities if str(item.get("part_div") or "") == part_div and str(item.get("finance_cd") or "") == finance_cd),
                        {},
                    )
                    info_call = _request_json(
                        service="statisticsInfoSearch",
                        params={
                            "lang": "kr",
                            "auth": api_key,
                            "financeCd": finance_cd,
                            "listNo": list_no,
                            "term": term,
                            "startBaseMm": start_base_mm,
                            "endBaseMm": end_base_mm,
                        },
                        timeout=timeout,
                        api_base_url=api_base_url,
                        max_rows=max_rows,
                    )
                    truncation_retry: dict[str, Any] | None = None
                    sample_truncated_resolved = False
                    effective_rows: list[dict[str, Any]] = [dict(row) for row in info_call.rows]
                    if _should_retry_truncated_sample(
                        plan.affiliate,
                        list_no,
                        info_call,
                        enable_truncation_retry=enable_truncation_retry,
                    ):
                        retry_start_base_mm = _truncation_retry_start_base_mm(start_base_mm, end_base_mm, term)
                        retry_call = _request_json(
                            service="statisticsInfoSearch",
                            params={
                                "lang": "kr",
                                "auth": api_key,
                                "financeCd": finance_cd,
                                "listNo": list_no,
                                "term": term,
                                "startBaseMm": retry_start_base_mm,
                                "endBaseMm": end_base_mm,
                            },
                            timeout=timeout,
                            api_base_url=api_base_url,
                            max_rows=max_rows,
                        )
                        truncation_retry = {
                            "retry_policy": "latest_window_period_split",
                            "retry_reason": "original statisticsInfoSearch response hit max_rows before the latest confirmed period could be guaranteed",
                            "retry_startBaseMm": retry_start_base_mm,
                            "retry_endBaseMm": end_base_mm,
                            **retry_call.to_dict(),
                        }
                        if retry_call.lookup_status == "success" and retry_call.rows:
                            effective_rows = _dedupe_fisis_rows([*info_call.rows, *retry_call.rows])
                            sample_truncated_resolved = True
                            notes.append(
                                f"{plan.affiliate}: listNo={list_no} max_rows truncation 가능성을 "
                                f"{retry_start_base_mm}~{end_base_mm} 최신 기간 분할 재조회로 보강"
                            )
                        else:
                            notes.append(
                                f"{plan.affiliate}: listNo={list_no} truncation 보강 재조회가 usable rows를 반환하지 않음; "
                                "P3 completeness 확인 대상으로 유지"
                            )

                    sample_record = {
                        "metric_id": bucket.get("metric_id"),
                        "metric_name_ko": bucket.get("metric_name_ko"),
                        "finance_cd": finance_cd,
                        "finance_nm": selected_entity.get("finance_nm", ""),
                        "finance_path": selected_entity.get("finance_path", ""),
                        "finance_selection_method": selected_entity.get("selection_method", "affiliate_name_exact_or_contains_match"),
                        "part_div": part_div,
                        "list_no": list_no,
                        **info_call.to_dict(),
                    }
                    if truncation_retry:
                        sample_record["original_total_count"] = info_call.total_count
                        sample_record["original_sample_row_count"] = len(info_call.rows)
                        sample_record["sample_truncated"] = True
                        sample_record["sample_truncated_resolved"] = sample_truncated_resolved
                        sample_record["truncation_retry_status"] = "resolved_latest_window" if sample_truncated_resolved else "retry_no_usable_rows"
                        sample_record["truncation_retry"] = truncation_retry
                        sample_record["latest_window_start_base_mm"] = truncation_retry.get("retry_startBaseMm")
                        sample_record["latest_window_end_base_mm"] = truncation_retry.get("retry_endBaseMm")
                        sample_record["latest_window_row_count"] = len(truncation_retry.get("rows") or []) if isinstance(truncation_retry, dict) else 0
                        if sample_truncated_resolved:
                            sample_record["rows"] = effective_rows
                            sample_record["effective_sample_row_count"] = len(effective_rows)
                    resolved_empty = _resolved_empty_fisis_listno(plan.affiliate, list_no)
                    if resolved_empty and (info_call.lookup_status != "success" or info_call.total_count == 0):
                        sample_record["empty_sample_resolution"] = resolved_empty
                        sample_record["lookup_status"] = "officially_empty_resolved"
                        notes.append(
                            f"{plan.affiliate}: listNo={list_no} sample row 없음은 {resolved_empty.get('resolution_status')}로 처리 "
                            f"(replacement={resolved_empty.get('replacement_list_no')})"
                        )
                    statistics_samples.append(sample_record)
                    if info_call.lookup_status != "success" or info_call.total_count == 0:
                        if resolved_empty:
                            continue
                        data_gaps.append(
                            f"{plan.affiliate}: statisticsInfoSearch sample no rows for financeCd={finance_cd}, partDiv={part_div}, listNo={list_no}"
                        )
                    if metric_id in {"asset_management_balance_sheet"} and _has_successful_sample_for_metric(statistics_samples, metric_id):
                        notes.append(
                            f"{plan.affiliate}: metric={metric_id}는 최신 FISIS 표에서 sample row를 확보했으므로 legacy/대체 listNo 추가 호출을 중단"
                        )
                        break
    else:
        notes.append("fetch_statistics=False이므로 statisticsInfoSearch 원자료 호출은 수행하지 않고 discovery 결과만 저장했다.")

    official_fallback_sources = _official_fallback_sources_for_affiliate(plan.affiliate)
    unique_data_gaps = list(dict.fromkeys(data_gaps))
    data_gap_classifications = [_classify_financial_statistics_gap(plan.affiliate, gap) for gap in unique_data_gaps]
    data_gap_resolution_plan = _build_gap_resolution_plan(plan.affiliate, unique_data_gaps)
    has_any_source = bool(source_refs or statistics_samples or official_fallback_sources)
    status = "success" if bool(source_refs or statistics_samples) else ("official_fallback_available" if official_fallback_sources else "partial_or_no_hit")
    return FinancialStatisticsFetchResult(
        affiliate=plan.affiliate,
        role_code=plan.role_code,
        business_lens=plan.business_lens,
        api_target_type=plan.api_target_type,
        collection_purpose=plan.collection_purpose,
        lookup_status=status,
        part_divs=list(plan.fisis_part_divs),
        stat_categories=list(plan.fisis_stat_categories),
        company_search_results=company_results,
        selected_finance_entities=selected_finance_entities,
        finance_selection_status=finance_selection_status,
        direct_sample_part_divs=direct_sample_part_divs,
        sector_context_part_divs=sector_context_part_divs,
        sample_policy=sample_policy,
        statistics_list_results=statistics_results,
        metric_matches=metric_matches,
        statistics_samples=statistics_samples,
        source_refs=source_refs,
        official_fallback_sources=official_fallback_sources,
        data_gap_classifications=data_gap_classifications,
        data_gap_resolution_plan=data_gap_resolution_plan,
        data_gaps=unique_data_gaps,
        notes=notes,
    )


def _latest_closed_base_mm(term: str = "Q", now: datetime | None = None) -> str:
    """Return the latest normally closed FISIS base month for the term.

    FISIS quarterly data usually uses 03/06/09/12 base months.  For quarterly
    mode we use the latest completed quarter-end month.  This avoids inventing a
    future base month while still following the user's requirement of fetching
    data through the latest available period.
    """
    now = now or datetime.now()
    term_u = (term or "Q").upper()
    year = now.year
    month = now.month

    if term_u == "Y":
        # Use the latest completed fiscal/statistical year.
        return f"{year - 1}12" if month < 12 else f"{year}12"

    if term_u == "H":
        if month >= 7:
            return f"{year}06"
        return f"{year - 1}12"

    # Default: quarterly.
    if month >= 10:
        q_month = 9
    elif month >= 7:
        q_month = 6
    elif month >= 4:
        q_month = 3
    else:
        q_month = 12
        year -= 1
    return f"{year}{q_month:02d}"


def _start_base_mm_for_year(start_year: int = DEFAULT_START_YEAR, term: str = "Q") -> str:
    """Return the earliest base month for the requested start year and term.

    The project requirement is 2021 through the latest data.  In quarterly mode,
    the first usable FISIS quarter is 202103; in annual mode it is 202112; in
    half-year mode it is 202106.  Users can still override this with
    --start-base-mm when they need a different convention.
    """
    start_year = max(1900, int(start_year or DEFAULT_START_YEAR))
    term_u = (term or "Q").upper()
    if term_u == "Y":
        return f"{start_year}12"
    if term_u == "H":
        return f"{start_year}06"
    if term_u == "Q":
        return f"{start_year}03"
    return f"{start_year}01"


def _default_period(term: str = "Q", start_year: int = DEFAULT_START_YEAR) -> tuple[str, str]:
    return _start_base_mm_for_year(start_year=start_year, term=term), _latest_closed_base_mm(term=term)


def run_financial_statistics_api_client(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    affiliates: Sequence[str] | None = None,
    api_key: str | None = None,
    api_key_env: str | None = None,
    start_base_mm: str | None = None,
    end_base_mm: str | None = None,
    term: str = "Q",
    start_year: int = DEFAULT_START_YEAR,
    out_dir: str | None = None,
    dry_run: bool = False,
    fetch_statistics: bool = False,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    max_rows: int = DEFAULT_MAX_ROWS_PER_LOOKUP,
    api_base_url: str = FISIS_API_BASE_URL,
    enable_truncation_retry: bool = True,
) -> dict[str, Any]:
    start_default, end_default = _default_period(term=term, start_year=start_year)
    start_base_mm = start_base_mm or start_default
    end_base_mm = end_base_mm or end_default
    selected_affiliates = list(affiliates or AFFILIATE_FINANCIAL_STATISTICS_TARGETS.keys())
    lookup_plans = get_api_lookup_plans(selected_affiliates)
    manual_plans = get_manual_reference_plans(selected_affiliates)
    key, key_source = _resolve_api_key(api_key, api_key_env)

    out_path = _resolve_out_dir(company_dir, field, out_dir) / "financial_statistics_results.json"

    if dry_run or not key:
        results = {
            "query_plan": build_financial_statistics_query_plan(selected_affiliates, auth_placeholder=f"${{{key_source}}}"),
            "fetched_targets": [],
            "manual_reference_targets": [plan.to_dict() for plan in manual_plans],
            "note": "dry_run=True 또는 API key 없음으로 실제 FISIS API 호출은 수행하지 않았다.",
        }
        network_mode = "dry_run" if dry_run else "missing_api_key"
    else:
        fetched = [
            fetch_affiliate_financial_statistics(
                plan,
                api_key=key,
                start_base_mm=start_base_mm,
                end_base_mm=end_base_mm,
                term=term,
                timeout=timeout,
                fetch_statistics=fetch_statistics,
                max_rows=max_rows,
                api_base_url=api_base_url,
                enable_truncation_retry=enable_truncation_retry,
            ).to_dict()
            for plan in lookup_plans
        ]
        success_count = sum(1 for item in fetched if item.get("lookup_status") == "success")
        no_hit_count = sum(1 for item in fetched if item.get("lookup_status") != "success")
        results = {
            "fetched_targets": fetched,
            "manual_reference_targets": [plan.to_dict() for plan in manual_plans],
            "success_count": success_count,
            "no_hit_count": no_hit_count,
            "note": "이 결과는 금융업권 환경·계열사 capacity context이며 최종 판단을 직접 수행하지 않는다.",
        }
        network_mode = "live_discovery_and_sample_fetch" if fetch_statistics else "live_discovery_only"

    payload = {
        "agent": AGENT_NAME,
        "agent_display_name": DISPLAY_NAME,
        "client_version": CLIENT_VERSION,
        "financial_statistics_target_version": FINANCIAL_STATISTICS_TARGET_VERSION,
        "company_dir": company_dir,
        "company": company,
        "field": _normalize_field(field, "반도체"),
        "generated_at": _now(),
        "api_source": "FISIS Financial Statistics Open API",
        "api_base_url": api_base_url,
        "api_key_env": key_source,
        "api_key_present": bool(key),
        "api_key_masked": mask_key(key),
        "network_mode": network_mode,
        "period": {
            "term": term,
            "startBaseMm": start_base_mm,
            "endBaseMm": end_base_mm,
            "period_scope": f"{start_base_mm[:4]}_to_latest_available",
            "default_start_year": start_year,
            "latest_period_policy": "latest_closed_period_by_term",
            "note": "기본값은 2021년부터 최신 확정 base month까지이며, --start-base-mm/--end-base-mm로 수동 조정 가능",
            "truncation_retry_policy": "전북은행 SA004, 광주은행 SA004, JB자산운용 SG202는 max_rows truncation 감지 시 최신 기간 분할 재조회로 보강",
            "truncation_retry_enabled": enable_truncation_retry,
        },
        "financial_statistics_results": results,
        "auditor_handoff": {
            "auditor_stage": "Step 3. Policy/Affiliate Fit",
            "final_decision_allowed": False,
            "usage": "JB Business Agent와 Auditor가 계열사별 industry capacity, affiliate capacity, group capacity context로 사용한다.",
        },
        "output_files": {"financial_statistics_results_json": str(out_path)},
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run JB Business FISIS financial statistics API client")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--affiliates", default="")
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--api-key-env", default="FISIS_API_KEY")
    parser.add_argument("--start-base-mm", default=None)
    parser.add_argument("--end-base-mm", default=None)
    parser.add_argument("--term", default="Q", choices=["Q", "Y", "H"])
    parser.add_argument("--start-year", type=int, default=DEFAULT_START_YEAR, help="Default collection start year when --start-base-mm is omitted. Default: 2021")
    parser.add_argument("--out-dir", default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--fetch-statistics", action="store_true")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_SECONDS)
    parser.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS_PER_LOOKUP)
    parser.add_argument("--api-base-url", default=FISIS_API_BASE_URL)
    parser.add_argument("--disable-truncation-retry", action="store_true", help="Disable targeted latest-window retry for known max_rows-truncated FISIS listNo samples")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    payload = run_financial_statistics_api_client(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        affiliates=_split_csv(args.affiliates) or None,
        api_key=args.api_key,
        api_key_env=args.api_key_env,
        start_base_mm=args.start_base_mm,
        end_base_mm=args.end_base_mm,
        term=args.term,
        start_year=args.start_year,
        out_dir=args.out_dir,
        dry_run=args.dry_run,
        fetch_statistics=args.fetch_statistics,
        timeout=args.timeout,
        max_rows=args.max_rows,
        api_base_url=args.api_base_url,
        enable_truncation_retry=not args.disable_truncation_retry,
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())


__all__ = [
    "CLIENT_VERSION",
    "run_financial_statistics_api_client",
    "fetch_affiliate_financial_statistics",
    "_default_period",
    "_latest_closed_base_mm",
    "_start_base_mm_for_year",
    "PREFERRED_FISIS_FINANCE_NAME_PATTERNS",
    "PREFERRED_LIST_NO_ORDER_BY_METRIC",
    "OFFICIAL_FALLBACK_SOURCES_BY_AFFILIATE",
    "_select_preferred_finance_entities",
    "main",
]
