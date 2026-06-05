"""JB금융지주 그룹 전략성 public disclosure target map.

This module defines official public-reference targets that are not National Law
Information Center API targets and not FISIS tables.  They exist to close the
Step 2 planning gap for ``JB금융지주``:

- 그룹 전략성
- 반도체·딥테크와 미래금융 / 기업금융 / 투자사업 연결성
- JB 사업방향 / 공모전 정의와 1:1 매칭

No network request is performed here.  ``group_strategy_client.py`` converts the
static official target map plus existing router / law / FISIS artifacts into a
structured ``group_strategy_results.json`` that JB Business Intake and Agent can
consume.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

GROUP_STRATEGY_TARGET_VERSION = "jb_group_strategy_targets_v1.0_public_disclosure_affiliate_linkage"


@dataclass(frozen=True)
class GroupStrategyTarget:
    """One official public-disclosure reference target."""

    target_id: str
    affiliate: str
    reference_name: str
    reference_type: str
    official_source_type: str
    official_url: str
    collection_method: str
    strategy_axis: str
    linkage_scope: tuple[str, ...]
    policy_connection: str
    evidence_keywords: tuple[str, ...] = field(default_factory=tuple)
    expected_use: tuple[str, ...] = field(default_factory=tuple)
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_source_ref(self) -> dict[str, Any]:
        return {
            "source_type": "jb_group_public_disclosure",
            "target_id": self.target_id,
            "affiliate": self.affiliate,
            "reference_name": self.reference_name,
            "reference_type": self.reference_type,
            "official_source_type": self.official_source_type,
            "official_url": self.official_url,
            "strategy_axis": self.strategy_axis,
            "linkage_scope": list(self.linkage_scope),
            "policy_connection": self.policy_connection,
            "evidence_keywords": list(self.evidence_keywords),
        }


JB_GROUP_STRATEGY_TARGETS: tuple[GroupStrategyTarget, ...] = (
    GroupStrategyTarget(
        target_id="jb_group_ir_overview_affiliate_business_direction",
        affiliate="JB금융지주",
        reference_name="JB금융그룹 Investor Relations / 계열사 사업 방향",
        reference_type="official_ir_overview",
        official_source_type="JB금융그룹 공식 홈페이지",
        official_url="https://www.jbfg.com/ko/ir/overview.do",
        collection_method="JB금융그룹 공식 IR 페이지에서 계열사별 사업 설명, IR 자료, ESG 보고서, 기업가치 제고계획, 공시정보 연결을 확인한다.",
        strategy_axis="group_strategy_enterprise_and_investment_business_linkage",
        linkage_scope=("기업금융", "설비금융", "자산운용", "전략투자", "그룹전략"),
        policy_connection="전북은행·광주은행·JB우리캐피탈·JB자산운용·JB인베스트먼트가 각각 어떤 사업 렌즈로 연결되는지 확인하는 공식 IR source_ref",
        evidence_keywords=("전북은행", "광주은행", "JB우리캐피탈", "JB자산운용", "JB인베스트먼트", "기업가치 제고계획", "공시정보"),
        expected_use=(
            "JB금융지주 group_coordinator 후보에서 기업금융·투자사업 연결성의 공식 공개근거 확인",
            "공모전 정의의 계열사별 활용 목적과 JB금융그룹 공개 계열사 설명을 1:1 매핑",
        ),
    ),
    GroupStrategyTarget(
        target_id="jb_group_dart_disclosure_business_reports",
        affiliate="JB금융지주",
        reference_name="JB금융그룹 공시자료 / DART 연계 공시",
        reference_type="official_disclosure_dart_linkage",
        official_source_type="JB금융그룹 공식 홈페이지 / DART 정보제공",
        official_url="https://www.jbfg.com/ko/ir/disclosure/dart.do",
        collection_method="공시자료 페이지에서 수시공시, 경영공시, 사업보고서, 분기보고서, IR 안내공시를 확인한다.",
        strategy_axis="group_strategy_public_disclosure_basis",
        linkage_scope=("그룹전략", "공시", "사업보고서", "IR"),
        policy_connection="JB금융지주 전략성·계열사 배분·기업가치 제고 관련 판단을 DART/공식 공시 원문으로 추적하기 위한 source_ref",
        evidence_keywords=("공시자료", "경영공시", "사업보고서", "분기보고서", "IR"),
        expected_use=(
            "그룹 전략성 판단 시 사업보고서와 IR 자료를 공시 원천으로 역추적",
            "Auditor Step 3에서 JB금융지주 source authority 보강",
        ),
    ),
    GroupStrategyTarget(
        target_id="jb_group_business_report_management_discussion",
        affiliate="JB금융지주",
        reference_name="JB금융그룹 사업보고서 / 영업보고서",
        reference_type="official_business_report",
        official_source_type="JB금융그룹 공식 홈페이지 / 사업보고서",
        official_url="https://www.jbfg.com/ko/ir/disclosure/businessReport.do",
        collection_method="사업보고서·분기보고서·영업보고서에서 사업의 내용, 영업 현황, 내부통제, 재무건전성 및 계열사 현황을 확인한다.",
        strategy_axis="group_strategy_business_report_basis",
        linkage_scope=("그룹전략", "기업금융", "투자사업", "계열사현황", "내부통제"),
        policy_connection="반도체·딥테크 딜을 계열사별 금융·투자 사업 렌즈로 배분할 때 사업보고서상 사업 내용과 연결",
        evidence_keywords=("사업보고서", "영업보고서", "사업의 내용", "영업의 현황", "내부통제"),
        expected_use=(
            "JB 사업방향과 공모전 정의 1:1 매칭의 공식 공시 근거",
            "기업금융 연결성 및 투자사업 연결성의 공시 기반 보강",
        ),
    ),
    GroupStrategyTarget(
        target_id="jb_group_governance_disclosure_group_coordination",
        affiliate="JB금융지주",
        reference_name="JB금융그룹 지배구조 공시",
        reference_type="official_governance_disclosure",
        official_source_type="JB금융그룹 공식 홈페이지 / 기업지배구조",
        official_url="https://www.jbfg.com/ko/governance/disclosure.do",
        collection_method="지배구조공시에서 이사회, 위원회, 책무구조, 지배구조 내부규범, 내부통제 관련 공개문서를 확인한다.",
        strategy_axis="group_strategy_governance_internal_control",
        linkage_scope=("그룹전략", "계열사배분", "내부통제", "위험관리"),
        policy_connection="JB금융지주가 개별 계열사 실행을 최종 승인하는 주체가 아니라 그룹 관제·내부통제·계열사 배분 렌즈로 작동한다는 근거",
        evidence_keywords=("지배구조", "이사회", "위원회", "책무구조", "내부통제"),
        expected_use=(
            "group_coordinator 후보의 내부통제·계열사 배분 근거 보강",
            "Auditor Step 3에서 그룹 전략성과 지배구조 정합성 확인",
        ),
    ),
    GroupStrategyTarget(
        target_id="jb_group_esg_report_responsible_finance",
        affiliate="JB금융지주",
        reference_name="JB금융그룹 ESG 보고서",
        reference_type="official_esg_report",
        official_source_type="JB금융그룹 공식 홈페이지 / ESG",
        official_url="https://www.jbfg.com/ko/esg/report.do",
        collection_method="ESG 보고서에서 책임금융, 환경·사회 리스크, 지속가능경영, 그룹 비재무 전략을 확인한다.",
        strategy_axis="group_strategy_future_finance_esg_risk",
        linkage_scope=("미래금융", "책임금융", "투자사업", "기업금융", "환경사회리스크"),
        policy_connection="반도체·딥테크 딜이 기업금융·투자사업으로 연결될 때 평판·ESG·환경사회 리스크를 그룹 차원에서 확인하는 근거",
        evidence_keywords=("ESG", "책임금융", "환경", "사회", "리스크", "지속가능경영"),
        expected_use=(
            "미래금융·책임금융·ESG 리스크 관점의 그룹 전략성 보조 근거",
            "Risk Agent 결과와 JB Business Agent의 그룹 관제 조건 연결",
        ),
    ),
    GroupStrategyTarget(
        target_id="jb_group_esg_guideline_environment_social_risk",
        affiliate="JB금융지주",
        reference_name="JB금융그룹 ESG 정책 및 가이드라인",
        reference_type="official_esg_policy_guideline",
        official_source_type="JB금융그룹 공식 홈페이지 / ESG 정책",
        official_url="https://www.jbfg.com/ko/esg/guideline.do",
        collection_method="ESG 정책 및 가이드라인에서 환경·사회 리스크 관리와 금융활동별 정책 적용 가능성을 확인한다.",
        strategy_axis="group_strategy_esg_policy_alignment",
        linkage_scope=("기업금융", "투자사업", "자산운용", "환경사회리스크"),
        policy_connection="딥테크 기업의 여신·리스·투자·포트폴리오 편입 후보를 ESG/환경사회 리스크 관리 기준과 연결",
        evidence_keywords=("ESG 정책", "가이드라인", "환경", "사회", "리스크 관리"),
        expected_use=(
            "기업금융·투자사업 연결성에 ESG/환경사회 리스크 조건을 붙일지 검토",
            "Auditor Step 3/4에서 그룹 리스크 보조자료로 사용",
        ),
    ),
)


AFFILIATE_STRATEGIC_LINKAGE_MAP: dict[str, dict[str, Any]] = {
    "enterprise_finance_linkage": {
        "affiliates": ["전북은행", "광주은행", "JB우리캐피탈"],
        "deal_role_codes": ["R1_BANK_CREDIT_SCREENING", "R2_FACILITY_LEASING_FINANCE", "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"],
        "connection": "은행 기업여신, 지역·중소기업 금융지원, 설비금융·리스·기업금융을 반도체·딥테크 딜의 기업금융 실행 축으로 연결",
        "required_specialist_agents": ["finance", "credit_collateral", "facility_leasing", "customer_contract", "risk"],
    },
    "investment_business_linkage": {
        "affiliates": ["JB자산운용", "JB인베스트먼트"],
        "deal_role_codes": ["R3_ASSET_MANAGEMENT_PORTFOLIO_FIT", "R4_VENTURE_STRATEGIC_INVESTMENT"],
        "connection": "자산운용 포트폴리오 편입과 전략투자 후보 검토를 반도체·딥테크 투자사업 축으로 연결",
        "required_specialist_agents": ["liquidity", "valuation", "customer_contract", "tech", "risk", "market"],
    },
    "group_strategy_linkage": {
        "affiliates": ["JB금융지주"],
        "deal_role_codes": ["R6_GROUP_STRATEGIC_ALLOCATION"],
        "connection": "그룹 전략성, 계열사 배분, 공동검토 구조, 그룹 리스크 관제를 묶는 group coordinator 축",
        "required_specialist_agents": ["risk", "macro"],
    },
}


def get_group_strategy_targets() -> list[GroupStrategyTarget]:
    return list(JB_GROUP_STRATEGY_TARGETS)


def build_group_strategy_target_reference() -> dict[str, Any]:
    return {
        "target_version": GROUP_STRATEGY_TARGET_VERSION,
        "official_public_disclosure_targets": [target.to_dict() for target in get_group_strategy_targets()],
        "affiliate_strategic_linkage_map": AFFILIATE_STRATEGIC_LINKAGE_MAP,
    }


__all__ = [
    "GROUP_STRATEGY_TARGET_VERSION",
    "GroupStrategyTarget",
    "JB_GROUP_STRATEGY_TARGETS",
    "AFFILIATE_STRATEGIC_LINKAGE_MAP",
    "get_group_strategy_targets",
    "build_group_strategy_target_reference",
]
