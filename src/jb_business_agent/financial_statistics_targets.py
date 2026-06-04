"""Financial statistics target mapping for JB Business Agent.

This module defines the Financial Statistics Information System / FSS Open API
collection targets used by ``JB Business Intake``.  It does not call the API by
itself.  It only answers: "what industry/affiliate capacity data should be
looked up, and which JB affiliate lens will use it?"

Boundary
--------
- Law API modules handle law / supervision / internal-control alignment.
- Finance Agent handles the target company's own financial statements.
- Facility & Leasing Agent handles company CAPEX / equipment / G2B evidence.
- Liquidity, Valuation, Market, Tech, Customer, Risk agents keep their own
  domain-specific evidence.
- This module covers financial-sector environment and affiliate capacity context
  from FISIS/FSS Open API.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Iterable, Sequence


FINANCIAL_STATISTICS_TARGET_VERSION = "jb_business_financial_statistics_targets_v1.3_sector_context_policy"
FISIS_API_BASE_URL = "http://fisis.fss.or.kr/openapi"
FISIS_API_KEY_ENV_CANDIDATES: tuple[str, ...] = (
    "FISIS_API_KEY",
    "FSS_OPEN_API_KEY",
    "FINANCIAL_STATISTICS_API_KEY",
    "FIN_STATS_API_KEY",
)
API_SOURCE_NAME = "금융통계정보시스템 / 금융감독원 FISIS Open API"
AUDITOR_STAGE = "Step 3. Policy/Affiliate Fit"

# FISIS 금융권역코드.  The codes follow the FISIS API guide's partDiv/lrgDiv
# vocabulary.  They are used for companySearch and statisticsListSearch.
FISIS_SECTOR_CODES: dict[str, str] = {
    "domestic_bank": "A",          # 국내은행
    "credit_card": "C",            # 신용카드사
    "lease_company": "K",          # 리스사
    "installment_finance": "T",    # 할부금융사
    "new_technology_finance": "N", # 신기술금융사
    "asset_management": "G",       # 집합투자업자/자산운용사
    "financial_holding": "L",      # 금융지주회사
}

# FISIS 통계표분류 코드.  Not every sector supports every category; the client
# records no-hit outcomes instead of failing.
FISIS_STAT_CATEGORY_CODES: dict[str, str] = {
    "general": "A",        # 일반현황
    "financial": "B",      # 재무현황
    "management": "C",     # 주요경영지표
    "operations": "D",     # 주요영업활동
    "press_statistics": "P", # 보도자료통계
}


@dataclass(frozen=True)
class FinancialStatisticsMetricTarget:
    """One metric family to discover/fetch from FISIS."""

    metric_id: str
    metric_name_ko: str
    purpose: str
    candidate_dataset_names: tuple[str, ...] = field(default_factory=tuple)
    candidate_keywords: tuple[str, ...] = field(default_factory=tuple)
    expected_period: str = "from_2021_to_latest_available"
    preferred_frequency: str = "quarterly_or_yearly"
    unit_hint: str = ""
    used_for: tuple[str, ...] = field(default_factory=tuple)
    owner_boundary: str = "jb_business_intake_collects_sector_context_only"
    missing_policy: str = "leave_missing_true_and_add_required_followup"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class AffiliateFinancialStatisticsPlan:
    """FISIS collection plan for one JB affiliate lens."""

    affiliate: str
    role_code: str
    business_lens: str
    collection_purpose: str
    api_lookup: bool
    api_source: str
    api_target_type: str
    fisis_part_divs: tuple[str, ...] = field(default_factory=tuple)
    fisis_stat_categories: tuple[str, ...] = field(default_factory=tuple)
    metrics: tuple[FinancialStatisticsMetricTarget, ...] = field(default_factory=tuple)
    linked_agent_outputs: tuple[str, ...] = field(default_factory=tuple)
    auditor_step: str = AUDITOR_STAGE
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["metrics"] = [metric.to_dict() for metric in self.metrics]
        return data


def _metric(metric_id: str, name: str, purpose: str, datasets: Sequence[str], keywords: Sequence[str], unit: str, used_for: Sequence[str]) -> FinancialStatisticsMetricTarget:
    return FinancialStatisticsMetricTarget(
        metric_id=metric_id,
        metric_name_ko=name,
        purpose=purpose,
        candidate_dataset_names=tuple(datasets),
        candidate_keywords=tuple(keywords),
        unit_hint=unit,
        used_for=tuple(used_for),
    )


BANK_COMMON_METRICS: tuple[FinancialStatisticsMetricTarget, ...] = (
    _metric("bank_balance_sheet", "은행권 재무상태표", "은행권 자산·부채·자본 여건 확인", ("재무상태표", "연결 재무상태표", "국내은행 재무상태표"), ("재무상태표", "총자산", "부채", "자본"), "KRW", ("은행권 자산 규모", "여신 취급 환경")),
    _metric("bank_income_statement", "은행권 손익계산서·부문별 손익", "은행권 수익성 및 대손 부담 확인", ("손익계산서", "부문별 손익"), ("손익", "이자수익", "대손", "부문별"), "KRW", ("수익성 환경", "대손 부담")),
    _metric("bank_capital_adequacy", "은행권 자본적정성", "기업여신 검토 시 은행권 자본 버퍼 확인", ("자본적정성", "BIS 자기자본비율"), ("자본적정성", "BIS", "자기자본비율", "기본자본"), "%", ("자본 버퍼", "여신 취급 여력")),
    _metric("bank_liquidity", "은행권 유동성", "유동성 여건이 한도·만기 조건에 미치는 영향 확인", ("유동성", "유동성커버리지비율", "예대율"), ("유동성", "LCR", "유동성커버리지", "예대율"), "%", ("유동성 환경", "한도·만기 조건")),
    _metric("bank_delinquency_rate", "은행권 연체율", "대출 건전성 환경 확인", ("연체율", "국내은행 연체율"), ("연체율", "기업대출", "중소기업대출"), "%", ("신용위험 환경", "대출 건전성")),
    _metric("bank_substandard_loan_ratio", "고정이하여신 비율", "부실여신 수준 확인", ("고정이하여신", "자산건전성"), ("고정이하여신", "부실채권", "자산건전성", "NPL"), "%", ("자산건전성", "신용위험 보수성")),
    _metric("bank_loan_by_type", "유형별 대출채권", "기업대출·중소기업대출 등 포트폴리오 환경 확인", ("유형별 대출채권", "대출채권 유형별 현황"), ("대출채권", "기업대출", "중소기업대출", "가계대출"), "KRW", ("기업여신 포트폴리오", "업권 익스포저")),
)

AFFILIATE_FINANCIAL_STATISTICS_TARGETS: dict[str, AffiliateFinancialStatisticsPlan] = {
    "전북은행": AffiliateFinancialStatisticsPlan(
        affiliate="전북은행",
        role_code="R1_BANK_CREDIT_SCREENING",
        business_lens="은행 기업여신",
        collection_purpose="전북은행이 딥테크 기업여신을 검토할 때 은행권 대출 건전성, 연체율, 유동성, 자본적정성 환경을 반영",
        api_lookup=True,
        api_source=API_SOURCE_NAME,
        api_target_type="banking_sector_statistics",
        fisis_part_divs=(FISIS_SECTOR_CODES["domestic_bank"],),
        fisis_stat_categories=(FISIS_STAT_CATEGORY_CODES["financial"], FISIS_STAT_CATEGORY_CODES["management"], FISIS_STAT_CATEGORY_CODES["operations"]),
        metrics=BANK_COMMON_METRICS,
        linked_agent_outputs=("finance", "credit_collateral", "customer_contract", "risk", "macro"),
        notes="회사 재무제표 수집은 Finance Agent가 담당하고, 여기서는 은행권 업권 환경과 취급 여력만 다룬다.",
    ),
    "광주은행": AffiliateFinancialStatisticsPlan(
        affiliate="광주은행",
        role_code="R1_BANK_CREDIT_SCREENING",
        business_lens="은행 기업여신·지역/중소기업 금융지원",
        collection_purpose="광주은행이 딥테크 기업여신을 검토할 때 은행권 대출 건전성, 연체율, 유동성, 자본적정성 환경을 반영",
        api_lookup=True,
        api_source=API_SOURCE_NAME,
        api_target_type="banking_sector_statistics",
        fisis_part_divs=(FISIS_SECTOR_CODES["domestic_bank"],),
        fisis_stat_categories=(FISIS_STAT_CATEGORY_CODES["financial"], FISIS_STAT_CATEGORY_CODES["management"], FISIS_STAT_CATEGORY_CODES["operations"]),
        metrics=BANK_COMMON_METRICS,
        linked_agent_outputs=("finance", "credit_collateral", "customer_contract", "risk", "macro"),
        notes="전북은행과 동일한 은행권 업권 데이터 축을 사용한다.",
    ),
    "JB우리캐피탈": AffiliateFinancialStatisticsPlan(
        affiliate="JB우리캐피탈",
        role_code="R2_FACILITY_LEASING_FINANCE",
        business_lens="설비금융·리스·기업금융",
        collection_purpose="반도체 장비·설비금융 검토 시 비카드 여전업권 재무상태, 자산건전성, 대출/리스 운용 여건을 반영",
        api_lookup=True,
        api_source=API_SOURCE_NAME,
        api_target_type="specialized_credit_finance_statistics",
        fisis_part_divs=(FISIS_SECTOR_CODES["lease_company"], FISIS_SECTOR_CODES["installment_finance"], FISIS_SECTOR_CODES["new_technology_finance"], FISIS_SECTOR_CODES["credit_card"]),
        fisis_stat_categories=(FISIS_STAT_CATEGORY_CODES["financial"], FISIS_STAT_CATEGORY_CODES["management"], FISIS_STAT_CATEGORY_CODES["operations"]),
        metrics=(
            _metric("non_card_credit_finance_balance_sheet", "비카드여전사 재무상태표", "비카드 여전업권의 자산·부채·자본 규모와 조달 여건 확인", ("비카드여전사 재무상태표", "여신전문금융회사 재무상태표", "재무상태표"), ("비카드", "여신전문", "리스", "할부", "신기술", "재무상태표", "총자산", "차입"), "KRW", ("설비금융 업권 여력", "조달 부담")),
            _metric("credit_card_company_balance_sheet_reference", "신용카드사 재무상태표 참고", "여전업권 내 카드/비카드 구조 비교 참고", ("신용카드사 재무상태표", "재무상태표"), ("신용카드", "재무상태표", "총자산"), "KRW", ("여전업권 비교" ,)),
            _metric("credit_finance_asset_quality", "여전업권 자산건전성", "리스자산·대출채권 건전성 환경 확인", ("자산건전성", "연체율", "고정이하여신"), ("자산건전성", "연체", "고정이하", "부실"), "%", ("회수가능성", "리스자산 건전성")),
            _metric("credit_finance_loan_lease_operations", "여전업권 대출·리스 운용 현황", "설비금융/리스 취급 환경과 운용 규모 확인", ("주요영업활동", "리스", "대출", "할부금융"), ("리스", "대출", "할부", "운용", "채권"), "KRW", ("리스 취급 여력", "운용 환경")),
        ),
        linked_agent_outputs=("finance", "facility_leasing", "credit_collateral", "customer_contract", "risk", "macro"),
        notes="CAPEX·장비 목록 자체는 Facility & Leasing Agent가 담당한다. FISIS direct sample은 제이비우리캐피탈이 매칭되는 할부금융사(T)를 우선 사용하고, 리스사(K)·신기술금융사(N)·신용카드사(C)는 여전업권 source_ref/context로 유지한다.",
    ),
    "JB자산운용": AffiliateFinancialStatisticsPlan(
        affiliate="JB자산운용",
        role_code="R3_ASSET_MANAGEMENT_PORTFOLIO_FIT",
        business_lens="자산운용 포트폴리오 편입",
        collection_purpose="상장 딥테크 포트폴리오 편입 후보 검토 시 자산운용업권 안정성 context 보강",
        api_lookup=True,
        api_source=API_SOURCE_NAME,
        api_target_type="asset_management_sector_statistics",
        fisis_part_divs=(FISIS_SECTOR_CODES["asset_management"],),
        fisis_stat_categories=(FISIS_STAT_CATEGORY_CODES["financial"], FISIS_STAT_CATEGORY_CODES["management"], FISIS_STAT_CATEGORY_CODES["operations"]),
        metrics=(
            _metric("asset_management_balance_sheet", "자산운용사 재무상태", "자산운용업권의 재무 안정성과 영업 기반 확인", ("자산운용사 재무상태", "재무상태표"), ("자산운용", "집합투자", "재무상태표", "자본"), "KRW", ("업권 안정성", "운용사 재무 기반")),
            _metric("asset_management_sector_stability", "자산운용업권 안정성", "운용업권 수익성·영업활동·위험 환경 확인", ("주요경영지표", "주요영업활동"), ("자산운용", "영업수익", "수수료", "순자산", "펀드"), "KRW|%", ("포트폴리오 편입 환경", "업권 안정성")),
        ),
        linked_agent_outputs=("liquidity", "valuation", "market", "risk", "macro"),
        notes="종목별 거래대금·시총·변동성은 Liquidity/Valuation이 담당한다. FISIS에서 JB자산운용 직접 financeCd가 매칭되지 않으면 자산운용업권 source_ref/context로 유지하고, 계열사 자체 재무정보는 공식 공시/금융투자협회/JB금융지주 자료로 보완한다.",
    ),
    "JB인베스트먼트": AffiliateFinancialStatisticsPlan(
        affiliate="JB인베스트먼트",
        role_code="R4_VENTURE_STRATEGIC_INVESTMENT",
        business_lens="벤처·전략투자",
        collection_purpose="전략투자 판단은 FISIS 직접 수치보다 KIPRIS/DART/Agent 결과가 중심이며, FISIS는 직접 target을 두지 않는다.",
        api_lookup=False,
        api_source="KIPRIS / DART / Specialist Agent outputs",
        api_target_type="agent_outputs_only",
        metrics=(),
        linked_agent_outputs=("tech", "customer_contract", "valuation", "liquidity", "risk", "market", "macro"),
        notes="특허/IP, 고객사 계약, CB/BW/유상증자, 회수 가능성은 각 전담 Agent 결과를 연결한다.",
    ),
    "JB금융지주": AffiliateFinancialStatisticsPlan(
        affiliate="JB금융지주",
        role_code="R6_GROUP_STRATEGIC_ALLOCATION",
        business_lens="그룹 전략·계열사 배분·공동검토",
        collection_purpose="그룹 차원의 자산 규모, 자본 구조, 연결 재무 안정성, 계열사 확장 여력 확인",
        api_lookup=True,
        api_source=API_SOURCE_NAME,
        api_target_type="financial_holding_group_statistics",
        fisis_part_divs=(FISIS_SECTOR_CODES["financial_holding"], FISIS_SECTOR_CODES["domestic_bank"], FISIS_SECTOR_CODES["lease_company"], FISIS_SECTOR_CODES["asset_management"]),
        fisis_stat_categories=(FISIS_STAT_CATEGORY_CODES["financial"], FISIS_STAT_CATEGORY_CODES["management"], FISIS_STAT_CATEGORY_CODES["operations"], FISIS_STAT_CATEGORY_CODES["press_statistics"]),
        metrics=(
            _metric("financial_holding_asset_scale", "금융지주/그룹 자산 규모", "그룹 차원의 자산 규모와 계열사 확장 여력 확인", ("금융지주회사 재무상태", "재무상태표", "연결 재무상태표"), ("금융지주", "총자산", "연결", "재무상태"), "KRW", ("그룹 capacity", "계열사 확장 여력")),
            _metric("financial_holding_capital_structure", "금융지주 자본 구조", "그룹 차원의 자본 구조와 손실흡수 여력 확인", ("자본", "자본적정성", "재무상태표"), ("자본", "자기자본", "BIS", "자본적정성"), "KRW|%", ("자본 구조", "그룹 리스크 여력")),
            _metric("financial_holding_consolidated_stability", "연결 재무 안정성", "연결 기준 재무 안정성과 계열사 배분 여력 확인", ("연결 재무상태표", "주요경영지표"), ("연결", "안정성", "수익성", "건전성"), "KRW|%", ("연결 안정성", "공동검토 여력")),
            _metric("affiliate_capacity_map", "계열사별 업권 취급 여력 map", "은행·여전·자산운용·금융지주 업권 통계를 한 번에 묶어 그룹 배분 참고", ("재무현황", "주요경영지표", "주요영업활동"), ("국내은행", "리스", "자산운용", "금융지주", "재무"), "mixed", ("계열사 배분", "그룹 전략성", "공동검토")),
        ),
        linked_agent_outputs=("jb_business", "finance", "risk", "macro", "market", "liquidity", "valuation"),
        notes="그룹 리스크 중 재무 리스크 자체는 Finance/Risk와 함께 해석하고, JB Business Agent는 계열사 배분과 업권 capacity context를 연결한다. FISIS direct sample은 금융지주회사(L)의 JB금융지주 financeCd를 사용하고, 국내은행(A)·리스사(K)·자산운용사(G)는 계열사 취급 여력 map을 위한 업권 source_ref/context로 유지한다.",
    ),
}


def list_affiliates() -> list[str]:
    return list(AFFILIATE_FINANCIAL_STATISTICS_TARGETS.keys())


def get_financial_statistics_plan(affiliate: str) -> AffiliateFinancialStatisticsPlan:
    return AFFILIATE_FINANCIAL_STATISTICS_TARGETS[affiliate]


def get_api_lookup_plans(affiliates: Iterable[str] | None = None) -> list[AffiliateFinancialStatisticsPlan]:
    names = list(affiliates or list_affiliates())
    return [AFFILIATE_FINANCIAL_STATISTICS_TARGETS[name] for name in names if name in AFFILIATE_FINANCIAL_STATISTICS_TARGETS and AFFILIATE_FINANCIAL_STATISTICS_TARGETS[name].api_lookup]


def get_manual_reference_plans(affiliates: Iterable[str] | None = None) -> list[AffiliateFinancialStatisticsPlan]:
    names = list(affiliates or list_affiliates())
    return [AFFILIATE_FINANCIAL_STATISTICS_TARGETS[name] for name in names if name in AFFILIATE_FINANCIAL_STATISTICS_TARGETS and not AFFILIATE_FINANCIAL_STATISTICS_TARGETS[name].api_lookup]


def build_financial_statistics_query_plan(affiliates: Iterable[str] | None = None, auth_placeholder: str = "${FISIS_API_KEY}") -> list[dict[str, Any]]:
    plans = []
    for plan in get_api_lookup_plans(affiliates):
        item = plan.to_dict()
        item["endpoints"] = {
            "company_search": f"{FISIS_API_BASE_URL}/companySearch.json",
            "statistics_list_search": f"{FISIS_API_BASE_URL}/statisticsListSearch.json",
            "account_list_search": f"{FISIS_API_BASE_URL}/accountListSearch.json",
            "statistics_info_search": f"{FISIS_API_BASE_URL}/statisticsInfoSearch.json",
        }
        item["public_request_template"] = {
            "lang": "kr",
            "auth": auth_placeholder,
            "partDiv/lrgDiv": list(plan.fisis_part_divs),
            "smlDiv": list(plan.fisis_stat_categories),
            "term": "Q|Y",
            "startBaseMm": "202103 by default for Q term",
            "endBaseMm": "latest closed base month by term",
        }
        plans.append(item)
    return plans


def build_auditor_financial_statistics_payload(affiliates: Iterable[str] | None = None) -> dict[str, Any]:
    return {
        "payload_type": "financial_statistics_target_reference",
        "financial_statistics_target_version": FINANCIAL_STATISTICS_TARGET_VERSION,
        "api_source": API_SOURCE_NAME,
        "api_key_env_candidates": list(FISIS_API_KEY_ENV_CANDIDATES),
        "api_lookup_targets": [plan.to_dict() for plan in get_api_lookup_plans(affiliates)],
        "manual_reference_targets": [plan.to_dict() for plan in get_manual_reference_plans(affiliates)],
        "query_plan": build_financial_statistics_query_plan(affiliates),
        "auditor_stage": AUDITOR_STAGE,
        "final_decision_allowed": False,
        "usage": "JB Business Agent와 Auditor가 계열사별 업권 여력·industry capacity context를 확인하는 데 사용한다.",
    }


def build_financial_statistics_target_prompt_block(affiliates: Iterable[str] | None = None) -> str:
    payload = build_auditor_financial_statistics_payload(affiliates)
    lines = [
        "[금융통계정보시스템/FISIS 업권 데이터 Target]",
        f"- target_version: {payload['financial_statistics_target_version']}",
        "- 기본 수집 기간: 2021년부터 최신 확정 데이터까지. Q term 기준 시작 base month는 202103이다.",
        "- 이 블록은 최종 승인 판단이 아니라 업권 여력·계열사 capacity context를 제공한다.",
    ]
    for target in payload["api_lookup_targets"]:
        lines.append(f"\n## {target['affiliate']} / {target['business_lens']}")
        lines.append(f"- role_code: {target['role_code']}")
        lines.append(f"- collection_purpose: {target['collection_purpose']}")
        lines.append(f"- FISIS partDiv: {', '.join(target.get('fisis_part_divs') or [])}")
        lines.append(f"- FISIS smlDiv: {', '.join(target.get('fisis_stat_categories') or [])}")
        metric_names = [metric.get("metric_name_ko") for metric in target.get("metrics", [])]
        lines.append("- metrics: " + ", ".join([name for name in metric_names if name]))
    for target in payload["manual_reference_targets"]:
        lines.append(f"\n## {target['affiliate']} / manual-agent-output linkage")
        lines.append(f"- collection_purpose: {target['collection_purpose']}")
        lines.append(f"- linked_agent_outputs: {', '.join(target.get('linked_agent_outputs') or [])}")
    return "\n".join(lines).strip()


__all__ = [
    "FINANCIAL_STATISTICS_TARGET_VERSION",
    "FISIS_API_BASE_URL",
    "FISIS_API_KEY_ENV_CANDIDATES",
    "FISIS_SECTOR_CODES",
    "FISIS_STAT_CATEGORY_CODES",
    "FinancialStatisticsMetricTarget",
    "AffiliateFinancialStatisticsPlan",
    "AFFILIATE_FINANCIAL_STATISTICS_TARGETS",
    "list_affiliates",
    "get_financial_statistics_plan",
    "get_api_lookup_plans",
    "get_manual_reference_plans",
    "build_financial_statistics_query_plan",
    "build_auditor_financial_statistics_payload",
    "build_financial_statistics_target_prompt_block",
]
