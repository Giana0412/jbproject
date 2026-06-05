"""Law target mapping for JB Business/Fit Agent.

This module does not call the law API by itself. It defines which legal,
regulatory, manual, or agent-reference target should be searched or checked
for each JB affiliate and each Deal Role so that a later API client or intake
runner can fetch the actual reference metadata.

Design boundary
---------------
- No API key is stored here.
- No final approve/conditional/supplement/reject decision is made here.
- The mapping is used by JB Business/Fit Agent and Auditor Step 3
  (Policy/Affiliate Fit) as a lookup plan.
- Labels such as approve_candidate or reject_candidate are handled in
  affiliate_policy.py, not here.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Iterable


LAW_TARGET_VERSION = "jb_business_law_targets_v1.3.1_internal_control_governance_consumer_protection_public_disclosure"
LAW_OPEN_API_OC_ENV = "LAW_OPEN_API_OC"

# National Law Information Center OPEN API common endpoints.
# The code only prepares query plans. The actual request is performed by
# law_api_client.py or by a later intake module.
LAW_SEARCH_ENDPOINT = "https://www.law.go.kr/DRF/lawSearch.do"
LAW_SERVICE_ENDPOINT = "https://www.law.go.kr/DRF/lawService.do"


@dataclass(frozen=True)
class LawTarget:
    """One legal/regulatory lookup target for affiliate policy checks.

    api_target follows the National Law Information Center OPEN API target
    category. In this project, legal acts and enforcement decrees use ``law``;
    supervisory rules/regulations are treated as administrative rules and use
    ``admrul``. Manual/internal references keep api_lookup=False.
    """

    target_id: str
    affiliate: str
    role_code: str
    reference_name: str
    reference_type: str
    api_lookup: bool
    api_target: str
    article_hint: str
    query: str
    policy_connection: str
    auditor_step: str = "Step 3. Policy/Affiliate Fit"
    priority: int = 1
    keywords: tuple[str, ...] = field(default_factory=tuple)
    fallback_queries: tuple[str, ...] = field(default_factory=tuple)
    expected_use: tuple[str, ...] = field(default_factory=tuple)
    notes: str = ""
    expected_law_name: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def search_queries(self) -> list[str]:
        """Return deduplicated search queries in fallback order."""
        queries = [self.query, self.reference_name, *self.fallback_queries]
        seen: set[str] = set()
        out: list[str] = []
        for query in queries:
            cleaned = str(query or "").strip()
            if cleaned and cleaned not in seen:
                out.append(cleaned)
                seen.add(cleaned)
        return out


AFFILIATE_LAW_TARGETS: dict[str, list[LawTarget]] = {
    "전북은행": [
        LawTarget(
            target_id="jeonbuk_bank_supervision_rule_article_48",
            affiliate="전북은행",
            role_code="R1_BANK_CREDIT_SCREENING",
            reference_name="은행업감독업무시행세칙 제48조",
            expected_law_name="은행업감독업무시행세칙",
            reference_type="supervisory_rule",
            api_lookup=True,
            api_target="admrul",
            article_hint="제48조",
            query="은행업감독업무시행세칙 제48조 여신심사 승인 사후관리 신용평가시스템",
            fallback_queries=(
                "은행업감독업무시행세칙 제48조",
                "은행업감독업무시행세칙",
                "은행업감독업무 시행세칙",
                "여신심사 신용평가시스템 사후관리",
            ),
            policy_connection="기업여신 취급 가능성, 여신심사·승인, 사후관리 내부시스템 기준과 연결",
            keywords=("제48조", "여신심사", "승인", "사후관리", "신용평가시스템"),
            expected_use=(
                "전북은행 기업여신 후보 판단의 법령/API 근거 확인",
                "Auditor Step 3에서 은행 여신 후보 의견과 정책 정합성 확인",
            ),
            notes="법률 API 조회 후 조문·시행세칙 내용은 source_refs로만 남기고, 최종 판단은 Auditor가 수행한다.",
        )
    ],
    "광주은행": [
        LawTarget(
            target_id="gwangju_bank_supervision_rule_article_48",
            affiliate="광주은행",
            role_code="R1_BANK_CREDIT_SCREENING",
            reference_name="은행업감독업무시행세칙 제48조",
            expected_law_name="은행업감독업무시행세칙",
            reference_type="supervisory_rule",
            api_lookup=True,
            api_target="admrul",
            article_hint="제48조",
            query="은행업감독업무시행세칙 제48조 여신심사 승인 사후관리 신용평가시스템",
            fallback_queries=(
                "은행업감독업무시행세칙 제48조",
                "은행업감독업무시행세칙",
                "은행업감독업무 시행세칙",
                "여신심사 신용평가시스템 사후관리",
            ),
            policy_connection="기업여신 취급 가능성, 여신심사·승인, 사후관리 내부시스템 기준과 연결",
            keywords=("제48조", "여신심사", "승인", "사후관리", "신용평가시스템"),
            expected_use=(
                "광주은행 기업여신 후보 판단의 법령/API 근거 확인",
                "Auditor Step 3에서 은행 여신 후보 의견과 정책 정합성 확인",
            ),
            notes="전북은행과 동일한 은행 여신 정책 축을 사용하되, 지역·중소기업 금융지원 관점은 JB Business/Fit Agent에서 별도로 해석한다.",
        )
    ],
    "JB우리캐피탈": [
        LawTarget(
            target_id="jb_woori_capital_specialized_credit_finance_supervision",
            affiliate="JB우리캐피탈",
            role_code="R2_FACILITY_LEASING_FINANCE",
            reference_name="여신전문금융업감독규정",
            expected_law_name="여신전문금융업감독규정",
            reference_type="supervisory_regulation",
            api_lookup=True,
            api_target="admrul",
            article_hint="리스자산·자산건전성·거래처 신용상태·경영내용",
            query="여신전문금융업감독규정 리스 자산건전성 거래처 신용상태 경영내용",
            fallback_queries=(
                "여신전문금융업감독규정",
                "여신전문금융업 감독규정",
                "리스 자산건전성 거래처 신용상태 경영내용",
                "여신전문금융회사 자산건전성 리스",
            ),
            policy_connection="설비금융·리스 취급 가능성, 리스자산 건전성, 차주 신용상태와 경영내용 검토 기준과 연결",
            keywords=("여신전문금융업감독규정", "리스", "자산건전성", "신용상태", "경영내용"),
            expected_use=(
                "JB우리캐피탈 설비금융·리스 후보 판단의 감독규정 근거 확인",
                "Auditor Step 3에서 리스/설비금융 후보 의견과 정책 정합성 확인",
            ),
            notes="설비 자체의 담보·회수 가능성은 Facility & Leasing Agent가 산출하고, 규정 정합성은 이 target과 연결한다.",
        )
    ],
    "JB자산운용": [
        LawTarget(
            target_id="jb_asset_management_compliance_manual",
            affiliate="JB자산운용",
            role_code="R3_ASSET_MANAGEMENT_PORTFOLIO_FIT",
            reference_name="금융투자회사 컴플라이언스 매뉴얼",
            reference_type="compliance_manual",
            api_lookup=False,
            api_target="manual_or_internal_reference",
            article_hint="법규준수, 내부통제 취약점 식별·개선, 리스크 한도",
            query="금융투자회사 컴플라이언스 매뉴얼 법규준수 내부통제 리스크 한도 포트폴리오 편입",
            fallback_queries=(
                "금융투자회사 컴플라이언스 매뉴얼",
                "금융투자회사 내부통제 법규준수 리스크 한도",
            ),
            policy_connection="포트폴리오 편입 가능성, 법규준수, 내부통제, 리스크 한도 점검과 연결",
            keywords=("법규준수", "내부통제", "리스크 한도", "포트폴리오", "편입"),
            expected_use=(
                "JB자산운용 포트폴리오 편입 후보 판단의 컴플라이언스 근거 확인",
                "Auditor Step 3에서 편입 후보 의견과 내부통제 정합성 확인",
            ),
            notes="이 target은 국가법령정보 OPEN API 직접 조회 대상이 아닐 수 있다. 내부 매뉴얼, PDF, 별도 컴플라이언스 문서 또는 수동 등록 근거로 관리한다.",
        )
    ],
    "JB인베스트먼트": [
        LawTarget(
            target_id="jb_investment_strategy_investment_review_reference",
            affiliate="JB인베스트먼트",
            role_code="R4_VENTURE_STRATEGIC_INVESTMENT",
            reference_name="기술/IP·시장성·사업화·회수 가능성 기반 전략투자 검토 기준",
            reference_type="investment_review_policy",
            api_lookup=False,
            api_target="agent_outputs_and_disclosure_reference",
            article_hint="특허/IP, 시장성, 사업화 근거, 고객사 채택, 성장 잠재력, 회수 가능성",
            query="핵심 기술 핵심 경쟁력 시장 지위 신용평가 기술 IP 사업화 회수 가능성",
            fallback_queries=(
                "핵심 기술 핵심 경쟁력 시장 지위",
                "기술 IP 사업화 회수 가능성",
            ),
            policy_connection="전략투자 후보 판단에서 기술/IP, 시장성, 사업화, 고객채택, 회수 가능성과 연결",
            keywords=("핵심 기술", "시장성", "사업화", "고객사", "회수 가능성", "밸류에이션"),
            expected_use=(
                "JB인베스트먼트 전략투자 후보 판단의 비법령 정책 기준 확인",
                "Auditor Step 3에서 투자 후보 의견과 실사 필요성 확인",
            ),
            notes="이 target은 법률 API 조회 대상이 아니라 Tech/IP, Customer Contract, Valuation, Risk Agent 결과와 공시 근거를 연결하는 정책 target이다.",
        )
    ],
    "JB금융지주": [
        LawTarget(
            target_id="jb_financial_group_holding_company_enforcement_decree_article_11",
            affiliate="JB금융지주",
            role_code="R6_GROUP_STRATEGIC_ALLOCATION",
            reference_name="금융지주회사법 시행령 제11조",
            expected_law_name="금융지주회사법 시행령",
            reference_type="enforcement_decree",
            api_lookup=True,
            api_target="law",
            article_hint="제11조",
            query="금융지주회사법 시행령 제11조 자회사 사업목표 사업계획 경영성과 내부통제 위험관리",
            fallback_queries=(
                "금융지주회사법 시행령 제11조",
                "금융지주회사법 시행령",
                "금융지주회사법",
                "자회사 사업목표 사업계획 경영성과 내부통제 위험관리",
            ),
            policy_connection="그룹 전략, 계열사 배분, 자회사 경영관리, 내부통제·위험관리 관점과 연결",
            keywords=("제11조", "자회사", "사업목표", "사업계획", "경영성과", "내부통제", "위험관리"),
            expected_use=(
                "JB금융지주 그룹 배분·관제 후보 판단의 시행령 근거 확인",
                "Auditor Step 3에서 그룹 전략성과 내부통제 정합성 확인",
            ),
            notes="지주는 개별 계열사의 승인 주체가 아니라 그룹 배분·위험관리·내부통제 관제 렌즈로만 사용한다.",
        ),
        LawTarget(
            target_id="jb_financial_group_holding_company_supervision_regulation",
            affiliate="JB금융지주",
            role_code="R6_GROUP_STRATEGIC_ALLOCATION",
            reference_name="금융지주회사감독규정",
            expected_law_name="금융지주회사감독규정",
            reference_type="supervisory_regulation",
            api_lookup=True,
            api_target="admrul",
            article_hint="내부통제·위험관리·자회사등 관리·그룹 리스크",
            query="금융지주회사감독규정 내부통제 위험관리 자회사등 관리 그룹 리스크",
            fallback_queries=(
                "금융지주회사감독규정",
                "금융지주회사 감독규정",
                "금융지주회사 내부통제 위험관리 자회사등",
            ),
            policy_connection="JB금융지주의 그룹 차원 자회사 관리, 위험관리, 내부통제, 계열사 공동검토 관제 기준과 연결",
            priority=1,
            keywords=("금융지주회사감독규정", "내부통제", "위험관리", "자회사", "그룹 리스크"),
            expected_use=(
                "JB금융지주 그룹 관제 후보 판단에서 금융지주회사 감독규정상 자회사 관리·위험관리 근거 확인",
                "Auditor Step 3에서 그룹 전략성, 계열사 배분, 그룹 리스크 관제 정합성 확인",
            ),
            notes="금융지주회사법 시행령 제11조와 함께 그룹 차원의 자회사 경영관리·위험관리 근거로 사용한다.",
        ),
        LawTarget(
            target_id="jb_financial_group_financial_company_governance_law",
            affiliate="JB금융지주",
            role_code="R6_GROUP_STRATEGIC_ALLOCATION",
            reference_name="금융회사의 지배구조에 관한 법률",
            expected_law_name="금융회사의 지배구조에 관한 법률",
            reference_type="law",
            api_lookup=True,
            api_target="law",
            article_hint="내부통제기준·위험관리기준·이사회·준법감시인·책임구조",
            query="금융회사의 지배구조에 관한 법률 내부통제기준 위험관리기준 이사회 준법감시인 책임구조",
            fallback_queries=(
                "금융회사의 지배구조에 관한 법률",
                "금융사지배구조법 내부통제기준 위험관리기준",
                "금융회사 지배구조 내부통제 준법감시인 위험관리책임자",
            ),
            policy_connection="그룹 차원의 지배구조, 내부통제기준, 위험관리기준, 준법감시·책임구조 관점과 연결",
            priority=1,
            keywords=("지배구조", "내부통제기준", "위험관리기준", "이사회", "준법감시인", "책임구조"),
            expected_use=(
                "JB금융지주 그룹 전략 배분 후보에서 이사회·내부통제·위험관리 체계 확인",
                "Auditor Step 3에서 지배구조와 내부통제 정합성 확인",
            ),
            notes="금융회사의 지배구조에 관한 법률은 금융회사 공통의 내부통제·위험관리·책임구조 근거로 사용한다.",
        ),
        LawTarget(
            target_id="jb_financial_group_financial_company_governance_enforcement_decree",
            affiliate="JB금융지주",
            role_code="R6_GROUP_STRATEGIC_ALLOCATION",
            reference_name="금융회사의 지배구조에 관한 법률 시행령",
            expected_law_name="금융회사의 지배구조에 관한 법률 시행령",
            reference_type="enforcement_decree",
            api_lookup=True,
            api_target="law",
            article_hint="금융회사 범위·내부통제기준·위험관리기준·업무집행책임자",
            query="금융회사의 지배구조에 관한 법률 시행령 내부통제기준 위험관리기준 금융회사 범위",
            fallback_queries=(
                "금융회사의 지배구조에 관한 법률 시행령",
                "금융사지배구조법 시행령 내부통제기준 위험관리기준",
            ),
            policy_connection="지배구조법상 위임사항과 금융회사 범위, 내부통제·위험관리 운영 세부기준과 연결",
            priority=2,
            keywords=("내부통제기준", "위험관리기준", "금융회사", "업무집행책임자"),
            expected_use=(
                "JB금융지주와 계열 금융회사에 적용되는 지배구조법 시행령 세부 근거 확인",
                "Auditor Step 3에서 법률 target을 보완하는 시행령 근거로 사용",
            ),
            notes="법률 본문 target을 보완하는 시행령 target이다.",
        ),
        LawTarget(
            target_id="jb_financial_group_financial_company_governance_supervision_regulation",
            affiliate="JB금융지주",
            role_code="R6_GROUP_STRATEGIC_ALLOCATION",
            reference_name="금융회사지배구조감독규정",
            expected_law_name="금융회사지배구조감독규정",
            reference_type="supervisory_regulation",
            api_lookup=True,
            api_target="admrul",
            article_hint="지배구조 내부규범·내부통제기준·위험관리기준·공시",
            query="금융회사지배구조감독규정 내부통제기준 위험관리기준 지배구조 내부규범 공시",
            fallback_queries=(
                "금융회사지배구조감독규정",
                "금융회사 지배구조 감독규정",
                "금융회사지배구조감독규정 내부통제 위험관리",
            ),
            policy_connection="금융회사 지배구조 감독규정상 내부통제·위험관리·지배구조 공시 운용 기준과 연결",
            priority=2,
            keywords=("지배구조", "내부통제", "위험관리", "공시", "내부규범"),
            expected_use=(
                "JB금융지주 그룹 관제 후보에서 지배구조 감독규정상 운영 기준 확인",
                "Auditor Step 3에서 금융회사 지배구조법 target을 보완",
            ),
            notes="행정규칙 target이며 법률·시행령보다 세부 운용 기준 확인에 사용한다.",
        ),
        LawTarget(
            target_id="jb_financial_group_financial_consumer_protection_law",
            affiliate="JB금융지주",
            role_code="R6_GROUP_STRATEGIC_ALLOCATION",
            reference_name="금융소비자 보호에 관한 법률",
            expected_law_name="금융소비자 보호에 관한 법률",
            reference_type="law",
            api_lookup=True,
            api_target="law",
            article_hint="금융소비자 보호·금융상품판매업자 준수사항·내부통제기준",
            query="금융소비자 보호에 관한 법률 금융상품판매업자 준수사항 내부통제기준 금융소비자 보호",
            fallback_queries=(
                "금융소비자 보호에 관한 법률",
                "금융소비자보호법",
                "금융소비자 보호 내부통제기준 금융상품판매업자 준수사항",
            ),
            policy_connection="계열사 공동검토가 금융상품 판매·권유·여신·투자 구조로 연결될 때 금융소비자 보호와 판매행위 준수 기준과 연결",
            priority=2,
            keywords=("금융소비자", "금융상품판매업자", "준수사항", "내부통제", "권익 보호"),
            expected_use=(
                "JB금융지주 그룹 관제 후보에서 금융소비자 보호 이슈와 내부통제 필요성 확인",
                "Auditor Step 3에서 계열사 연계 구조가 소비자보호 원칙과 충돌하지 않는지 확인",
            ),
            notes="딥테크 기업 대상 B2B 금융이라도 여신·투자·판매 구조가 금융소비자 보호 규율과 연결될 수 있으므로 보조 target으로 둔다.",
        ),
        LawTarget(
            target_id="jb_financial_group_financial_consumer_protection_supervision_regulation",
            affiliate="JB금융지주",
            role_code="R6_GROUP_STRATEGIC_ALLOCATION",
            reference_name="금융소비자 보호에 관한 감독규정",
            expected_law_name="금융소비자 보호에 관한 감독규정",
            reference_type="supervisory_regulation",
            api_lookup=True,
            api_target="admrul",
            article_hint="금융소비자 보호 내부통제·영업행위 준수·분쟁 예방",
            query="금융소비자 보호에 관한 감독규정 내부통제 영업행위 준수 분쟁 예방",
            fallback_queries=(
                "금융소비자 보호에 관한 감독규정",
                "금융소비자보호 감독규정",
                "금융소비자 보호 내부통제 영업행위 준수",
            ),
            policy_connection="금융소비자보호법의 감독규정상 내부통제·영업행위 준수·분쟁 예방 기준과 연결",
            priority=2,
            keywords=("금융소비자", "내부통제", "영업행위", "분쟁", "감독규정"),
            expected_use=(
                "JB금융지주 그룹 관제 후보에서 소비자보호 감독규정상 보완 필요사항 확인",
                "Auditor Step 3에서 금융소비자 보호법 target을 보완",
            ),
            notes="법률 target을 보완하는 행정규칙 target이다.",
        ),
        LawTarget(
            target_id="jb_financial_group_internal_control_reference",
            affiliate="JB금융지주",
            role_code="R6_GROUP_STRATEGIC_ALLOCATION",
            reference_name="내부통제규정 및 그룹 위험관리 기준",
            reference_type="internal_control_reference",
            api_lookup=False,
            api_target="manual_or_internal_reference",
            article_hint="그룹 리스크, 평판 리스크, 규제 리스크, 공동검토 구조",
            query="내부통제 위험관리 그룹 리스크 계열사 공동검토 평판 규제 리스크",
            fallback_queries=(
                "내부통제 위험관리 그룹 리스크",
                "계열사 공동검토 평판 규제 리스크",
            ),
            policy_connection="그룹 차원의 공동검토, 리스크 한도, 평판·규제 리스크 관제와 연결",
            priority=2,
            keywords=("내부통제", "위험관리", "그룹 리스크", "평판 리스크", "규제 리스크"),
            expected_use=(
                "JB금융지주 내부통제·위험관리 보조 기준 확인",
                "Auditor Step 3에서 계열사 공동검토 구조의 정책 적합성 확인",
            ),
            notes="내부통제 기준은 별도 문서 또는 내부 정책 table이 있을 때 source_refs로 연결한다.",
        ),
        LawTarget(
            target_id="jb_financial_group_governance_report_public_disclosure",
            affiliate="JB금융지주",
            role_code="R6_GROUP_STRATEGIC_ALLOCATION",
            reference_name="JB금융그룹 지배구조 보고서",
            reference_type="public_disclosure_governance_report",
            api_lookup=False,
            api_target="public_disclosure_reference",
            article_hint="이사회·위원회·책무구조·내부통제·위험관리·지배구조 공시",
            query="JB금융그룹 지배구조 보고서 이사회 위원회 책무구조 내부통제 위험관리",
            fallback_queries=(
                "JB금융그룹 지배구조 보고서",
                "JB금융지주 지배구조 보고서 내부통제 위험관리",
                "JB금융그룹 기업지배구조 공시 이사회 위원회 책무구조",
            ),
            policy_connection="법령/API target으로 확인한 지배구조·내부통제 원칙을 그룹의 실제 공시 문서와 대조하기 위한 public disclosure fallback",
            priority=2,
            keywords=("지배구조", "이사회", "위원회", "책무구조", "내부통제", "위험관리"),
            expected_use=(
                "JB금융지주 group coordinator 후보에서 그룹 지배구조 운영 근거 확인",
                "Auditor Step 3에서 법령상 지배구조 기준과 그룹 공시의 정합성 확인",
            ),
            notes="국가법령정보센터 API 대상이 아니라 JB금융그룹 홈페이지, 경영공시, 사업보고서, 지배구조 보고서 PDF 등 공개 공시 문서로 수동 또는 별도 크롤러 수집한다.",
        ),
        LawTarget(
            target_id="jb_financial_group_esg_environment_social_risk_public_disclosure",
            affiliate="JB금융지주",
            role_code="R6_GROUP_STRATEGIC_ALLOCATION",
            reference_name="JB금융그룹 ESG 보고서 및 환경·사회 리스크 관리 기준",
            reference_type="public_disclosure_esg_report",
            api_lookup=False,
            api_target="public_disclosure_reference",
            article_hint="ESG, 환경·사회 리스크, 책임금융, 기후·사회 리스크 관리, 지속가능경영",
            query="JB금융그룹 ESG 보고서 환경 사회 리스크 관리 책임금융 지속가능경영",
            fallback_queries=(
                "JB금융그룹 ESG 보고서",
                "JB금융지주 ESG 보고서 환경 사회 리스크 관리",
                "JB금융그룹 지속가능경영 보고서 책임금융 리스크관리",
            ),
            policy_connection="딥테크 기업 후보가 환경·사회 리스크, 평판 리스크, 책임금융 관점에서 그룹 전략과 충돌하지 않는지 확인하기 위한 보조 기준",
            priority=3,
            keywords=("ESG", "환경·사회 리스크", "책임금융", "지속가능경영", "평판 리스크"),
            expected_use=(
                "JB금융지주 그룹 관제 후보에서 ESG/환경·사회 리스크 보조 기준 확인",
                "Auditor Step 3에서 금융소비자보호·지배구조 기준과 ESG 공시의 연결성 확인",
            ),
            notes="법령 API 직접 target이 아니라 JB금융그룹 ESG/지속가능경영 보고서, IR 자료, 경영공시에서 확인하는 공개문서 fallback이다.",
        ),
        LawTarget(
            target_id="jb_financial_group_ir_management_disclosure_reference",
            affiliate="JB금융지주",
            role_code="R6_GROUP_STRATEGIC_ALLOCATION",
            reference_name="JB금융그룹 IR/경영공시",
            reference_type="public_disclosure_ir_management",
            api_lookup=False,
            api_target="public_disclosure_reference",
            article_hint="그룹 전략, 계열사 현황, 자본배분, 경영실적, 리스크관리, 경영공시",
            query="JB금융그룹 IR 경영공시 계열사 현황 자본배분 리스크관리",
            fallback_queries=(
                "JB금융그룹 IR 경영공시",
                "JB금융지주 IR 자료 계열사 현황 자본배분",
                "JB금융그룹 경영공시 리스크관리 계열사",
            ),
            policy_connection="FISIS의 정량 수치와 Law API의 규정 근거를 그룹 IR/경영공시의 계열사 전략·자본배분 설명과 연결",
            priority=3,
            keywords=("IR", "경영공시", "계열사", "자본배분", "그룹 전략", "리스크관리"),
            expected_use=(
                "JB금융지주가 어떤 계열사와 공동검토할 수 있는지 그룹 전략·공시 관점에서 확인",
                "Chair 보고서에서 계열사 배분과 그룹 관제 필요성을 설명하는 보조 근거로 사용",
            ),
            notes="국가법령정보센터 API 수집물이 아니라 JB금융그룹 IR/경영공시 공개자료로 관리한다.",
        ),
    ],
}

ROLE_TO_AFFILIATES: dict[str, tuple[str, ...]] = {
    "R1_BANK_CREDIT_SCREENING": ("전북은행", "광주은행"),
    "R2_FACILITY_LEASING_FINANCE": ("JB우리캐피탈",),
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": ("JB자산운용",),
    "R4_VENTURE_STRATEGIC_INVESTMENT": ("JB인베스트먼트",),
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": ("전북은행", "광주은행", "JB우리캐피탈"),
    "R6_GROUP_STRATEGIC_ALLOCATION": ("JB금융지주",),
}


def iter_law_targets() -> Iterable[LawTarget]:
    """Iterate over all law targets in affiliate order."""
    for targets in AFFILIATE_LAW_TARGETS.values():
        yield from targets


def get_law_targets_for_affiliate(affiliate: str) -> list[LawTarget]:
    """Return law targets configured for one affiliate."""
    return list(AFFILIATE_LAW_TARGETS.get(affiliate, []))


def get_law_targets_for_role(role_code: str) -> list[LawTarget]:
    """Return law targets connected to a Deal Role code."""
    affiliates = ROLE_TO_AFFILIATES.get(role_code, ())
    out: list[LawTarget] = []
    for affiliate in affiliates:
        out.extend(get_law_targets_for_affiliate(affiliate))
    return out


def get_api_lookup_targets() -> list[LawTarget]:
    """Return targets intended for National Law API lookup."""
    return [target for target in iter_law_targets() if target.api_lookup]


def get_manual_reference_targets() -> list[LawTarget]:
    """Return targets handled by manual/internal documents or other agents."""
    return [target for target in iter_law_targets() if not target.api_lookup]


def build_law_api_query_plan(oc: str | None = None) -> list[dict[str, Any]]:
    """Build request plans for targets that can be queried through the law API.

    This function does not execute HTTP requests. Each plan contains both a
    primary query and ``search_attempts`` with fallback queries. The API client
    should run attempts in order and keep the first attempt with hit_count > 0.
    """
    oc_value = oc or f"${{{LAW_OPEN_API_OC_ENV}}}"
    plans: list[dict[str, Any]] = []
    for target in get_api_lookup_targets():
        search_attempts: list[dict[str, Any]] = []
        for index, query in enumerate(target.search_queries()):
            params = {
                "OC": oc_value,
                "target": target.api_target,
                "type": "JSON",
                "query": query,
            }
            search_attempts.append(
                {
                    "attempt_index": index,
                    "query": query,
                    "search_endpoint": LAW_SEARCH_ENDPOINT,
                    "search_params": params,
                }
            )
        primary_params = search_attempts[0]["search_params"] if search_attempts else {}
        plans.append(
            {
                "target_id": target.target_id,
                "affiliate": target.affiliate,
                "role_code": target.role_code,
                "reference_name": target.reference_name,
                "reference_type": target.reference_type,
                "api_target": target.api_target,
                "search_endpoint": LAW_SEARCH_ENDPOINT,
                "search_params": primary_params,
                "search_attempts": search_attempts,
                "article_hint": target.article_hint,
                "keywords": list(target.keywords),
                "fallback_queries": list(target.fallback_queries),
                "expected_use": list(target.expected_use),
                "policy_connection": target.policy_connection,
            }
        )
    return plans


def build_law_target_prompt_block(affiliates: list[str] | None = None) -> str:
    """Build a deterministic prompt block for JB Business/Fit Agent."""
    selected: list[LawTarget] = []
    if affiliates:
        for affiliate in affiliates:
            selected.extend(get_law_targets_for_affiliate(affiliate))
    else:
        selected = list(iter_law_targets())

    lines = [
        "[JB Business/Fit 법령·정책 API 조회 Target]",
        "이 블록은 법령 원문이 아니라, 법률 API 또는 내부문서 조회 대상을 정의한다.",
        "JB Business/Fit Agent는 이 기준을 최종 판단으로 확정하지 않고 Auditor Step 3에 넘길 정책 정합성 후보로만 사용한다.",
        "",
    ]
    for target in selected:
        api_mode = "law_api" if target.api_lookup else "manual/internal/agent_reference"
        lines.extend(
            [
                f"- target_id: {target.target_id}",
                f"  affiliate: {target.affiliate}",
                f"  role_code: {target.role_code}",
                f"  reference_name: {target.reference_name}",
                f"  lookup_mode: {api_mode}",
                f"  api_target: {target.api_target}",
                f"  article_hint: {target.article_hint}",
                f"  query: {target.query}",
                f"  fallback_queries: {', '.join(target.fallback_queries) if target.fallback_queries else '-'}",
                f"  policy_connection: {target.policy_connection}",
                f"  auditor_step: {target.auditor_step}",
                f"  notes: {target.notes}",
                "",
            ]
        )
    return "\n".join(lines).strip()


def build_auditor_law_target_payload(affiliates: list[str] | None = None) -> dict[str, Any]:
    """Build a compact payload for Auditor Step 3 handoff."""
    selected: list[LawTarget] = []
    if affiliates:
        for affiliate in affiliates:
            selected.extend(get_law_targets_for_affiliate(affiliate))
    else:
        selected = list(iter_law_targets())

    return {
        "law_target_version": LAW_TARGET_VERSION,
        "auditor_stage": "Step 3. Policy/Affiliate Fit",
        "final_decision_allowed": False,
        "api_key_env": LAW_OPEN_API_OC_ENV,
        "api_lookup_targets": [target.to_dict() for target in selected if target.api_lookup],
        "manual_reference_targets": [target.to_dict() for target in selected if not target.api_lookup],
        "note": "이 payload는 Auditor가 정책 정합성을 검토할 때 참고하는 법령·정책 조회 target이며, 최종 승인/조건부/유보/부결을 직접 결정하지 않는다.",
    }


__all__ = [
    "AFFILIATE_LAW_TARGETS",
    "LAW_OPEN_API_OC_ENV",
    "LAW_SEARCH_ENDPOINT",
    "LAW_SERVICE_ENDPOINT",
    "LAW_TARGET_VERSION",
    "ROLE_TO_AFFILIATES",
    "LawTarget",
    "build_auditor_law_target_payload",
    "build_law_api_query_plan",
    "build_law_target_prompt_block",
    "get_api_lookup_targets",
    "get_law_targets_for_affiliate",
    "get_law_targets_for_role",
    "get_manual_reference_targets",
    "iter_law_targets",
]
