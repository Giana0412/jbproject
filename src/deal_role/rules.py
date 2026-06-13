from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .schemas import DealRolePolicyContext, RoleDefinition

POLICY_VERSION = "deal_role_v2.0_dma_role_lens"

# -----------------------------------------------------------------------------
# JB 계열사 연결 힌트
# -----------------------------------------------------------------------------
# 이 맵은 계열사 최종 배정이 아니라 JB Affiliate Router가 읽을 후보군 힌트다.
# 0단계는 "이 딜이 어떤 금융업무 역할인가"만 정리하고, 최종 승인/유보/부결은 하지 않는다.
JB_AFFILIATE_ALIGNMENT: dict[str, dict[str, Any]] = {
    "전북은행": {
        "role_codes": ("R1_BANK_CREDIT_SCREENING", "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"),
        "business_scope": "은행 기업여신, 운전자금, 시설자금, 매출채권·구매확약 기반 운전자금, 지역기업 금융지원",
        "router_rule": "상환재원·차입·기업여신이 중심이면 R1, 구매자 신용·매출채권·공급망금융이 중심이면 R5 후보로 둔다.",
    },
    "광주은행": {
        "role_codes": ("R1_BANK_CREDIT_SCREENING", "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"),
        "business_scope": "은행 기업여신, 지역·중소·중견기업 금융지원, 매출채권·납품계약 기반 운전자금 검토",
        "router_rule": "은행성 신용공여·지역기업 금융·거래관계 기반 여신이면 전북은행과 병렬 후보로 둔다.",
    },
    "JB우리캐피탈": {
        "role_codes": ("R2_FACILITY_LEASING_FINANCE", "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"),
        "business_scope": "설비금융, 리스, 장비금융, 캐피탈성 기업금융, 동산·매출채권 연계 구조화 가능성",
        "router_rule": "설비·장비·리스는 R2 1차 후보, 매출채권·구매확약·SCF와 장비금융이 결합되면 R5 공동 후보로 둔다.",
    },
    "JB자산운용": {
        "role_codes": ("R3_ASSET_MANAGEMENT_PORTFOLIO_FIT",),
        "business_scope": "상장자산 포트폴리오 편입, 펀드 운용, 유동성·거래비용·환매 리스크 관리",
        "router_rule": "상장주식·채권·펀드 편입 가능성과 운용상 유동성 관리가 핵심이면 1차 후보로 둔다.",
    },
    "JB인베스트먼트": {
        "role_codes": ("R4_VENTURE_STRATEGIC_INVESTMENT",),
        "business_scope": "벤처·전략투자, 신기술·신성장 사업 발굴, 투자 후 모니터링, 전환증권·조건부 투자 검토",
        "router_rule": "기술/IP, 고객채택, 전략적 제휴, 투자조건, 성장성·회수 가능성 검토가 핵심이면 1차 후보로 둔다.",
    },
    "JB금융지주": {
        "role_codes": (
            "R1_BANK_CREDIT_SCREENING",
            "R2_FACILITY_LEASING_FINANCE",
            "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT",
            "R4_VENTURE_STRATEGIC_INVESTMENT",
            "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE",
            "R6_GROUP_STRATEGIC_ALLOCATION",
        ),
        "business_scope": "그룹 포트폴리오 배분, 계열사 공동검토, 위험전이·이해상충·내부통제·자본배분 관제",
        "router_rule": "복수 계열사 후보, 내부자본시장 배분, 그룹 리스크·규제·지배구조 쟁점이 있으면 공동검토·관제 후보로 둔다.",
    },
}

CUSTOMER_COMMERCIAL_SIGNAL_KEYWORDS: tuple[str, ...] = (
    "고객사", "수주", "수주잔고", "order backlog", "backlog", "납품", "공급계약", "장기공급",
    "장기공급계약", "purchase order", "offtake", "양산", "mass production", "매출채권",
    "accounts receivable", "receivables", "trade receivable", "매입채무", "accounts payable", "invoice",
    "인보이스", "팩토링", "factoring", "reverse factoring", "공급망금융", "supply chain finance",
    "scf", "구매확약", "buyer guarantee", "payment terms", "대금회수", "회수조건", "forecast sharing",
)

POST_MONITORING_KEYWORDS: tuple[str, ...] = (
    "사후관리", "monitoring", "covenant", "약정", "trigger", "early warning", "조기경보",
    "watchlist", "리스크 이벤트", "default", "부도", "연체", "지연", "payment delay", "환매",
)

GROUP_ALLOCATION_KEYWORDS: tuple[str, ...] = (
    "금융지주", "그룹", "계열사", "공동검토", "내부자본시장", "internal capital market", "capital allocation",
    "그룹 배분", "자본배분", "위험전이", "이해상충", "rent-seeking", "cross-subsidy", "winner-picking",
    "내부통제", "bank governance", "ownership", "risk taking", "regulation", "deposit insurance", "capital regulation",
)

ROLE_DEFINITIONS: dict[str, RoleDefinition] = {
    "R1_BANK_CREDIT_SCREENING": RoleDefinition(
        code="R1_BANK_CREDIT_SCREENING",
        name_ko="기업여신",
        name_en="Bank Credit Screening",
        definition=(
            "은행이 기업의 운전자금·시설자금·한도성 여신·담보/보증 여신을 검토할 때 필요한 "
            "상환능력, 현금흐름, 재무비율, 신용스코어링, 관계형 금융, 담보·매출채권 보강 가능성을 사전 분류하는 역할"
        ),
        core_question="이 건은 은행이 상환재원·부도위험·차주 정보비대칭 완화·여신조건을 중심으로 검토해야 하는 기업여신인가?",
        literature_principles=(
            "신용위험 측정은 주관적 expert judgment에서 재무비율·PD·LGD·포트폴리오 신용위험·RAROC 중심으로 발전했다.",
            "SME 금융은 hard information 기반 거래형 대출과 soft information 기반 관계형 대출을 구분한다.",
            "관계형 금융은 금리·담보·한도 조건을 완화할 수 있는 정보 축적 효과가 있지만, 부실 차주 자동 승인 근거는 아니다.",
            "성장단계에 따라 은행대출, 사모자본, 매출채권금융, 내부자금의 적합성이 달라질 수 있다.",
        ),
        decision_questions=(
            "자금 목적이 운전자금, 시설자금, 차환, 신용한도, 지급보증 중 어디에 가까운가?",
            "상환재원이 영업현금흐름, 매출채권 회수, 담보처분, 보증기관 보강 중 무엇인가?",
            "재무비율 기반 부실징후와 관계형 금융으로 완화 가능한 정보비대칭을 구분했는가?",
            "금리·수수료·담보·약정조건이 위험 수준과 맞는가?",
        ),
        trigger_keywords=(
            "기업여신", "여신", "대출", "신용공여", "운전자금", "시설자금", "한도", "신용한도", "line of credit",
            "상환", "상환능력", "dscr", "이자보상", "신용위험", "부도", "default", "credit risk", "credit scoring",
            "pd", "lgd", "ead", "raroc", "stress testing", "차입", "차입금", "부채", "이자", "담보", "보증",
            "관계형 금융", "relationship lending", "sme finance", "working capital", "facility loan", "loan", "bank loan",
            "financial ratio", "z-score", "bankruptcy", "파산", "부실", "재무비율",
        ),
        strong_trigger_keywords=("기업여신", "운전자금", "시설자금", "신용공여", "relationship lending", "credit scoring", "pd", "lgd", "dscr"),
        primary_agents=("Finance", "Credit & Collateral"),
        supporting_agents=("Risk", "Customer Contract", "Macro", "JB Business/Fit"),
        affiliate_hint_primary=("전북은행", "광주은행"),
        affiliate_hint_secondary=("JB금융지주",),
        default_business_tags=("bank_credit_opportunity", "working_capital_opportunity", "facility_loan_opportunity"),
        exclusion_rules=(
            "주가 상승 가능성, 테마성, 기술 기대감만으로 R1을 선택하지 않는다.",
            "리스 대상 자산·잔존가치·회수권이 핵심이면 R2를 우선하고 R1은 보조로 둔다.",
            "펀드 편입·환매·청산 가능성이 핵심이면 R3를 우선한다.",
            "매출채권·구매자 신용·공급망 대금회수가 중심이면 R5를 독립 Role로 고려한다.",
        ),
        scoring_dimensions=("상환재원 명확성", "재무비율 안정성", "정보비대칭 완화", "담보/보증 보강", "위험대비 가격조건"),
        risk_flags=("현금흐름 적자 지속", "이자보상배율 악화", "단기차입 급증", "담보가치 불확실", "관계형 금융 과신"),
        next_best_action_focus=("기업여신 상담 후보 등록", "운전자금·시설자금 구분", "상환재원·담보 보강 검토", "조건부 취급 시 Covenant 후보 정리"),
        post_monitoring_focus=("차입금 증가", "이자 부담 확대", "현금흐름 악화", "감사의견 변화", "약정위반", "신용위험 이벤트"),
        priority=1,
    ),
    "R2_FACILITY_LEASING_FINANCE": RoleDefinition(
        code="R2_FACILITY_LEASING_FINANCE",
        name_ko="설비금융·리스",
        name_en="Facility & Leasing Finance",
        definition=(
            "장비·설비·공장·동산·IT/제조설비를 금융대상 자산으로 보고, 리스·렌탈·설비대출·sale-and-leaseback의 "
            "회수권, 잔존가치, 자산특수성, 차주 신용제약, 리스와 부채의 대체/보완 관계를 사전 분류하는 역할"
        ),
        core_question="이 건은 기업 자체 신용보다 설비자산의 사용가치·회수가능성·잔존가치·리스구조가 핵심인가?",
        literature_principles=(
            "리스-구매 의사결정은 세금효과만이 아니라 유지보수, 계약비용, 옵션 조항, 자산특수성, 잔존가치에 좌우된다.",
            "외부자금 조달비용이 높은 기업은 리스를 통해 설비투자 접근성을 높일 수 있지만, 이는 기회와 리스크가 동시에 존재한다.",
            "리스는 소유권과 회수권을 금융제공자에게 남겨 담보대출 대비 debt capacity를 높일 수 있다.",
            "리스와 부채는 항상 대체재가 아니며, 총 고정지급 부담과 계약상대방 위험을 함께 봐야 한다.",
        ),
        decision_questions=(
            "금융대상이 기업 전체 신용인가, 특정 장비·설비자산인가?",
            "리스제공자가 회수·재리스·매각할 수 있는 범용성과 법적 권리가 있는가?",
            "차주는 신용제약 때문에 리스를 선택하는가, 경제적으로 리스가 더 효율적인가?",
            "리스와 기존 부채가 대체인지 보완인지, 총 고정지급 부담은 얼마인가?",
        ),
        trigger_keywords=(
            "설비", "장비", "capex", "리스", "lease", "leasing", "렌탈", "장비금융", "설비금융", "시설투자",
            "유형자산", "공장", "fab", "클린룸", "반도체 장비", "equipment", "machinery", "sale and leaseback",
            "sale-and-leaseback", "잔존가치", "residual value", "회수권", "repossession", "재리스", "asset specificity",
            "자산특수성", "debt capacity", "100% financing", "preserved capital", "lease rate", "리스료", "운용리스", "금융리스",
        ),
        strong_trigger_keywords=("capex", "리스", "leasing", "장비", "설비", "잔존가치", "회수권", "repossession", "sale-and-leaseback"),
        primary_agents=("Facility & Leasing",),
        supporting_agents=("Finance", "Credit & Collateral", "Risk", "Valuation", "Customer Contract"),
        affiliate_hint_primary=("JB우리캐피탈",),
        affiliate_hint_secondary=("전북은행", "광주은행", "JB금융지주"),
        default_business_tags=("facility_leasing_opportunity", "asset_repossession_based_finance"),
        exclusion_rules=(
            "단순 운전자금·신용공여가 핵심이고 특정 설비자산이 없으면 R1을 우선한다.",
            "상장 포트폴리오 편입·거래비용 문제가 핵심이면 R3를 우선한다.",
            "계약·매출채권이 핵심이고 설비가 부차적이면 R5를 우선한다.",
        ),
        scoring_dimensions=("자산 범용성", "회수권 실행가능성", "잔존가치 안정성", "리스료 상환능력", "부채/리스 보완위험"),
        risk_flags=("자산특수성 과다", "잔존가치 불확실", "유지보수 책임 불명확", "리스부채 은폐", "총고정비 부담 증가"),
        next_best_action_focus=("리스/설비금융 후보 등록", "자산명세·잔존가치 검토", "회수권·보험·정비 조건 검토", "은행여신 병행 여부 확인"),
        post_monitoring_focus=("설비 가동률", "리스료 연체", "자산 훼손", "중고가 하락", "CAPEX 지연", "차주 신용악화"),
        priority=2,
    ),
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": RoleDefinition(
        code="R3_ASSET_MANAGEMENT_PORTFOLIO_FIT",
        name_ko="자산운용 포트폴리오 편입",
        name_en="Asset Management Portfolio Fit",
        definition=(
            "상장자산을 펀드·포트폴리오에 편입할 수 있는지 유동성, 거래비용, 시장충격, 환매 대응, 리밸런싱 가능성, "
            "운용상 제약 관점에서 사전 분류하는 역할"
        ),
        core_question="이 건은 기업여신/리스/전략투자가 아니라 운용 가능한 상장자산 편입 문제인가?",
        literature_principles=(
            "자산운용 편입은 수익률보다 유동성, 거래대금, 시장충격, 환매 대응 가능성이 먼저 확인되어야 한다.",
            "비유동성은 기대수익률과 위험프리미엄에 영향을 주며, 거래량 기반 제약은 포트폴리오 선택에 직접 반영된다.",
            "VWAP/TWAP, 거래비용, 슬리피지, 편입 가능 금액은 운용 현실성을 좌우한다.",
            "집합투자기구는 환매 조건과 보유자산 유동성의 mismatch를 관리해야 한다.",
        ),
        decision_questions=(
            "이 자산은 펀드가 실제로 사고팔 수 있는 충분한 거래대금과 시장깊이를 갖추었는가?",
            "편입/청산 시 시장충격, 슬리피지, 거래비용이 운용한도를 초과하지 않는가?",
            "환매·리밸런싱·스트레스 구간에서 유동성 mismatch가 발생하지 않는가?",
            "기술성·성장성이 있어도 운용 가능한 자산이라는 별도 요건을 충족하는가?",
        ),
        trigger_keywords=(
            "자산운용", "포트폴리오", "펀드", "편입", "운용", "유동성", "거래대금", "거래량", "market impact",
            "시장충격", "slippage", "슬리피지", "transaction cost", "거래비용", "vwap", "twap", "amihud", "illiquidity",
            "비유동성", "환매", "redemption", "liquidity risk", "liquidity constraint", "volume-based", "turnover", "mdd",
            "volatility", "변동성", "rebalance", "리밸런싱", "position capacity", "청산", "liquidation",
        ),
        strong_trigger_keywords=("자산운용", "포트폴리오", "펀드", "편입", "거래대금", "유동성", "환매", "vwap", "twap", "amihud"),
        primary_agents=("Liquidity", "Valuation"),
        supporting_agents=("Risk", "Market", "Macro", "JB Business/Fit"),
        affiliate_hint_primary=("JB자산운용",),
        affiliate_hint_secondary=("JB금융지주",),
        default_business_tags=("portfolio_inclusion_opportunity", "liquidity_risk_review"),
        exclusion_rules=(
            "대출 상환재원·담보·차입금이 핵심이면 R1을 우선한다.",
            "장비·설비·리스 회수권이 핵심이면 R2를 우선한다.",
            "비상장 또는 투자계약 중심의 기술사업화 검토이면 R4를 우선한다.",
        ),
        scoring_dimensions=("거래대금 충분성", "시장충격 가능성", "환매 대응력", "포지션 용량", "변동성·MDD 관리"),
        risk_flags=("거래대금 부족", "편입 후 청산 곤란", "환매 mismatch", "슬리피지 과대", "테마성 과열"),
        next_best_action_focus=("포트폴리오 편입 후보 등록", "운용 한도 검토", "유동성·거래비용 시뮬레이션", "편입/청산 조건 정리"),
        post_monitoring_focus=("거래대금 급감", "변동성 확대", "MDD 확대", "환매 압력", "거래정지·공시 리스크"),
        priority=3,
    ),
    "R4_VENTURE_STRATEGIC_INVESTMENT": RoleDefinition(
        code="R4_VENTURE_STRATEGIC_INVESTMENT",
        name_ko="벤처·전략투자",
        name_en="Venture & Strategic Investment",
        definition=(
            "특허/IP, 흡수역량, 기술사업화, 고객채택, 파트너 endorsement, 투자조건, 투자 후 모니터링을 기준으로 "
            "벤처·전략투자 가능성을 사전 분류하는 역할"
        ),
        core_question="이 건은 대출이나 리스보다 기술/IP와 사업화 upside를 기반으로 투자 검토해야 하는가?",
        literature_principles=(
            "특허는 초기기업 금융에서 정보비대칭을 줄이는 신호로 작동하지만, 특허 수량만으로 투자 적합성을 확정할 수 없다.",
            "특허 인용, R&D, 지식자산은 시장가치와 연결될 수 있으며, 외부지식 흡수역량이 중요하다.",
            "VC 검토는 시장, 전략, 기술, 고객채택, 경쟁, 경영진, 거래조건, 사후 모니터링을 함께 본다.",
            "파트너 endorsement와 전략적 제휴는 초기 기술기업의 신뢰도와 상업화 가능성을 보완할 수 있다.",
        ),
        decision_questions=(
            "특허/IP가 단순 보유를 넘어 사업화·방어력·시장접근성을 설명하는가?",
            "고객채택, PoC, 양산, 파트너 endorsement가 기술 리스크를 낮추는가?",
            "거래조건과 투자 후 모니터링 구조가 downside risk를 통제하는가?",
            "은행여신보다 지분/전환증권/전략투자 방식이 더 적합한가?",
        ),
        trigger_keywords=(
            "벤처", "전략투자", "투자", "vc", "venture", "strategic investment", "신기술", "신성장", "기술투자",
            "특허", "patent", "citation", "인용", "ip", "지식재산", "r&d", "연구개발", "absorptive capacity", "흡수역량",
            "partner endorsement", "endorsement", "제휴", "파트너", "poc", "양산", "mass production", "고객채택",
            "valuation cap", "safe", "kiss", "convertible", "cb", "bw", "전환사채", "신주인수권", "exit", "회수",
            "monitoring cost", "투자 후 모니터링", "downside", "upside",
        ),
        strong_trigger_keywords=("벤처", "전략투자", "vc", "특허", "patent", "ip", "poc", "safe", "kiss", "valuation cap", "exit"),
        primary_agents=("Tech/IP", "Valuation"),
        supporting_agents=("Customer Contract", "Market", "Risk", "Liquidity", "JB Business/Fit"),
        affiliate_hint_primary=("JB인베스트먼트",),
        affiliate_hint_secondary=("JB금융지주", "JB우리캐피탈"),
        default_business_tags=("strategic_investment_opportunity", "technology_partnership_opportunity"),
        exclusion_rules=(
            "특허 수량만으로 R4를 선택하지 않는다.",
            "명확한 리스 대상 자산·잔존가치가 핵심이면 R2를 우선한다.",
            "상장 포트폴리오 편입의 거래대금·환매 문제가 핵심이면 R3를 우선한다.",
            "구매확약·매출채권·공급망금융이 핵심이면 R5를 함께 검토한다.",
        ),
        scoring_dimensions=("IP 신호의 질", "사업화·고객채택", "시장·경쟁 구도", "거래조건 통제력", "투자 후 모니터링 가능성"),
        risk_flags=("특허 수량 과신", "PoC 미전환", "과도한 밸류에이션", "후속투자 희석", "exit 불확실"),
        next_best_action_focus=("투자검토 메모 후보", "기술/IP·고객채택 검토", "거래조건/전환증권 구조 검토", "전략적 제휴 가능성 확인"),
        post_monitoring_focus=("기술사업화 지연", "고객채택 변화", "후속투자·희석 이벤트", "핵심특허 분쟁", "exit 가능성 변화"),
        priority=4,
    ),
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": RoleDefinition(
        code="R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE",
        name_ko="고객계약·공급망금융",
        name_en="Customer Contract & Supply Chain Finance",
        definition=(
            "고객사 계약, 구매확약, 매출채권, 지급조건, 팩토링·역팩토링, 공급망금융, 수요예측 공유를 기준으로 "
            "은행·캐피탈·투자 검토를 연결하는 역할"
        ),
        core_question="이 건의 핵심 상환재원 또는 사업화 검증이 고객계약·매출채권·공급망 결제흐름에서 나오는가?",
        literature_principles=(
            "매출채권과 구매자 신용은 정보비대칭이 큰 기업의 자금조달 가능성을 높일 수 있다.",
            "공급망금융은 판매자 신용뿐 아니라 구매자 신용, 지급조건, 관계 지속성, 수요예측 신뢰성을 함께 본다.",
            "고객계약은 은행에는 상환재원, 캐피탈에는 리스료 회수 가능성, 투자에는 사업화 validation으로 연결된다.",
            "단순 고객사명 언급은 충분하지 않고, 계약·발주·채권·지급조건의 질이 중요하다.",
        ),
        decision_questions=(
            "고객사 신용 또는 구매확약이 상환재원·리스료 회수·사업화 검증으로 작동하는가?",
            "매출채권의 회수조건과 지급기간이 금융구조와 맞는가?",
            "수요예측 공유나 장기계약이 실질적인 금융 리스크 완화로 이어지는가?",
            "은행, 캐피탈, 인베스트먼트 중 어떤 계열사와 결합할 때 가장 자연스러운가?",
        ),
        trigger_keywords=CUSTOMER_COMMERCIAL_SIGNAL_KEYWORDS,
        strong_trigger_keywords=("수주", "공급계약", "장기공급계약", "매출채권", "팩토링", "reverse factoring", "공급망금융", "구매확약"),
        primary_agents=("Customer Contract",),
        supporting_agents=("Finance", "Credit & Collateral", "Risk", "Facility & Leasing", "Tech/IP", "JB Business/Fit"),
        affiliate_hint_primary=("전북은행", "광주은행", "JB우리캐피탈"),
        affiliate_hint_secondary=("JB인베스트먼트", "JB금융지주"),
        default_business_tags=("customer_contract_finance_opportunity", "supply_chain_finance_opportunity"),
        exclusion_rules=(
            "고객사 이름만 있고 계약·발주·채권·지급조건이 없으면 R5 신뢰도를 낮춘다.",
            "설비자산과 회수권이 핵심이면 R2를 우선하고 R5는 보조로 둔다.",
            "특허/IP와 투자조건이 핵심이면 R4를 우선한다.",
        ),
        scoring_dimensions=("계약 지속성", "구매자 신용", "매출채권 회수성", "지급조건 안정성", "공급망 관계 강도"),
        risk_flags=("고객집중도 과다", "계약 해지 가능성", "매출채권 회수 지연", "구매자 신용 악화", "수요예측 불일치"),
        next_best_action_focus=("고객계약 기반 금융 후보", "매출채권/구매확약 구조 검토", "공급망금융 가능성 검토", "은행·캐피탈 공동검토 여부 확인"),
        post_monitoring_focus=("계약 갱신/해지", "매출채권 회수 지연", "주요 고객사 신용 변화", "납품 지연", "수요예측 변동"),
        priority=5,
    ),
    "R6_GROUP_STRATEGIC_ALLOCATION": RoleDefinition(
        code="R6_GROUP_STRATEGIC_ALLOCATION",
        name_ko="금융지주 그룹 배분",
        name_en="Group Strategic Allocation",
        definition=(
            "금융지주 관점에서 계열사 배분, 공동검토 필요성, 그룹 리스크, 위험전이, 이해상충, 내부통제, 고객정보 관리, "
            "자본배분 관점을 사전 분류하는 역할"
        ),
        core_question="이 딜은 특정 계열사 단독 검토보다 금융지주 차원의 계열사 배분·위험전이·내부통제 관제가 필요한가?",
        literature_principles=(
            "금융지주회사의 목적은 금융회사 대형화·겸업화의 장점을 살리되 위험전이와 과도한 지배력 확장을 방지하는 데 있다.",
            "금융지주 역할은 자회사 경영관리와 그룹 건전성 확보이지 개별 계열사의 승인 판단을 대체하는 것이 아니다.",
            "내부자본시장은 winner-picking, cross-subsidy, rent-seeking 가능성을 모두 고려해야 한다.",
            "업무위탁, 공동사용, 고객정보 제공은 위험전이·이해상충·내부통제·정보관리 절차 안에서만 다뤄야 한다.",
        ),
        decision_questions=(
            "복수 계열사 후보가 동시에 활성화되는가?",
            "그룹 차원의 자본배분, 익스포저 집중, 위험전이, 이해상충 관리가 필요한가?",
            "공동검토 시 고객정보 공유와 내부통제 절차를 분리해서 관리해야 하는가?",
            "지주는 승인자가 아니라 주관/공동검토 계열사 배분과 리스크 관제 역할에 머무르는가?",
        ),
        trigger_keywords=GROUP_ALLOCATION_KEYWORDS,
        strong_trigger_keywords=("금융지주", "그룹", "계열사", "공동검토", "위험전이", "이해상충", "내부통제", "internal capital market"),
        primary_agents=("JB Business/Fit",),
        supporting_agents=("Risk", "Macro", "Finance", "Credit & Collateral"),
        affiliate_hint_primary=("JB금융지주",),
        affiliate_hint_secondary=("전북은행", "광주은행", "JB우리캐피탈", "JB자산운용", "JB인베스트먼트"),
        default_business_tags=("group_allocation_required", "joint_affiliate_review_required"),
        exclusion_rules=(
            "R6를 개별 계열사의 승인 판단으로 표현하지 않는다.",
            "단일 계열사 업무가 명확하고 그룹 이슈가 없으면 R6를 primary로 두지 않는다.",
            "고객정보 공유가 필요하다는 이유만으로 정보 제공이 허용된다고 단정하지 않는다.",
        ),
        scoring_dimensions=("계열사 공동검토 필요성", "위험전이 가능성", "이해상충 가능성", "그룹 익스포저 집중", "내부통제 필요성"),
        risk_flags=("그룹 익스포저 집중", "계열사 간 이해상충", "위험전이", "고객정보 관리 미비", "지주 역할 과잉"),
        next_best_action_focus=("주관 계열사 후보 정리", "공동검토 계열사 지정", "그룹 리스크 관제 항목 정리", "내부통제 검토 경로 분리"),
        post_monitoring_focus=("그룹 익스포저", "위험전이", "이해상충", "자본배분 변화", "내부통제 이슈"),
        priority=6,
    ),
}


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().lower()


def _flatten_values(value: Any) -> list[str]:
    """입력 payload에서 라우팅에 쓸 텍스트를 재귀적으로 추출한다."""
    out: list[str] = []
    if value is None:
        return out
    if isinstance(value, str):
        if value.strip():
            out.append(value.strip())
        return out
    if isinstance(value, (int, float, bool)):
        out.append(str(value))
        return out
    if isinstance(value, list | tuple | set):
        for item in value:
            out.extend(_flatten_values(item))
        return out
    if isinstance(value, dict):
        for key, item in value.items():
            if key in {"output_files", "prompt_snapshot", "raw_html"}:
                continue
            out.extend(_flatten_values(item))
        return out
    return out


def collect_routing_text(payload: dict[str, Any]) -> str:
    preferred_keys = [
        "deal_summary",
        "summary",
        "routing_signals",
        "signals",
        "flags",
        "deal_signals",
        "business_opportunity_tags",
        "memo",
        "description",
    ]
    chunks: list[str] = []
    for key in preferred_keys:
        if key in payload:
            chunks.extend(_flatten_values(payload.get(key)))
    if not chunks:
        chunks.extend(_flatten_values(payload))
    return _normalize(" ".join(chunks))


def _keyword_hits(text: str, keywords: tuple[str, ...]) -> list[str]:
    hits: list[str] = []
    for keyword in keywords:
        k = _normalize(keyword)
        if not k:
            continue
        if k in text and keyword not in hits:
            hits.append(keyword)
    return hits


def classify_roles(payload: dict[str, Any]) -> tuple[str, list[str], dict[str, int], dict[str, list[str]]]:
    """입력 payload를 R1~R6 중 하나의 primary_role과 복수 secondary_roles로 분류한다."""
    text = collect_routing_text(payload)
    role_scores: dict[str, int] = {code: 0 for code in ROLE_DEFINITIONS}
    role_trigger_hits: dict[str, list[str]] = {code: [] for code in ROLE_DEFINITIONS}

    for code, role in ROLE_DEFINITIONS.items():
        weak_hits = _keyword_hits(text, role.trigger_keywords)
        strong_hits = _keyword_hits(text, role.strong_trigger_keywords)
        merged_hits = []
        for item in [*strong_hits, *weak_hits]:
            if item not in merged_hits:
                merged_hits.append(item)
        role_trigger_hits[code] = merged_hits
        role_scores[code] = len(weak_hits) + (2 * len(strong_hits))

    # 고객계약/상업화 신호는 R1/R2/R4의 보조 논리에도 쓰이지만 v1.1에서는 R5 독립 Role로 유지한다.
    customer_hits = _keyword_hits(text, CUSTOMER_COMMERCIAL_SIGNAL_KEYWORDS)
    if customer_hits:
        role_scores["R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"] += len(customer_hits)
        for hit in customer_hits:
            if hit not in role_trigger_hits["R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"]:
                role_trigger_hits["R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"].append(hit)

    group_hits = _keyword_hits(text, GROUP_ALLOCATION_KEYWORDS)
    if group_hits:
        role_scores["R6_GROUP_STRATEGIC_ALLOCATION"] += len(group_hits)
        for hit in group_hits:
            if hit not in role_trigger_hits["R6_GROUP_STRATEGIC_ALLOCATION"]:
                role_trigger_hits["R6_GROUP_STRATEGIC_ALLOCATION"].append(hit)

    nonzero = [(code, score) for code, score in role_scores.items() if score > 0]
    if not nonzero:
        return "UNCLASSIFIED_REQUIRES_REVIEW", [], role_scores, role_trigger_hits

    # 점수 우선, 동점이면 priority가 낮은 업무부터 선택한다.
    nonzero.sort(key=lambda item: (-item[1], ROLE_DEFINITIONS[item[0]].priority))
    primary_role = nonzero[0][0]
    primary_score = nonzero[0][1]

    secondary_roles: list[str] = []
    for code, score in nonzero[1:]:
        if code == primary_role:
            continue
        # primary 대비 너무 약한 노이즈는 제외한다.
        if score >= max(1, int(primary_score * 0.35)):
            secondary_roles.append(code)

    # 복수 사업계열사 또는 공동검토 신호가 있으면 R6를 secondary로 보강한다.
    business_roles = [r for r in [primary_role, *secondary_roles] if r not in {"R6_GROUP_STRATEGIC_ALLOCATION"}]
    if len(business_roles) >= 2 and "R6_GROUP_STRATEGIC_ALLOCATION" not in [primary_role, *secondary_roles]:
        secondary_roles.append("R6_GROUP_STRATEGIC_ALLOCATION")
        role_scores["R6_GROUP_STRATEGIC_ALLOCATION"] = max(role_scores["R6_GROUP_STRATEGIC_ALLOCATION"], 2)
        if "복수 Role 공동검토" not in role_trigger_hits["R6_GROUP_STRATEGIC_ALLOCATION"]:
            role_trigger_hits["R6_GROUP_STRATEGIC_ALLOCATION"].append("복수 Role 공동검토")

    return primary_role, secondary_roles, role_scores, role_trigger_hits


def _ordered_unique(items: list[str] | tuple[str, ...]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item and item not in seen:
            out.append(item)
            seen.add(item)
    return out


def _role_confidence(primary_role: str, role_scores: dict[str, int]) -> float:
    if primary_role == "UNCLASSIFIED_REQUIRES_REVIEW":
        return 0.0
    primary = role_scores.get(primary_role, 0)
    total = sum(score for score in role_scores.values() if score > 0)
    if total <= 0:
        return 0.0
    raw = primary / total
    # 단일 Role이 명확하면 0.95까지 올리고, 혼재하면 낮춘다.
    confidence = min(0.95, max(0.35, 0.45 + raw * 0.55))
    return round(confidence, 2)


def _business_tags(primary_role: str, secondary_roles: list[str], payload: dict[str, Any]) -> list[str]:
    tags: list[str] = []
    roles = [primary_role, *secondary_roles]
    for code in roles:
        role = ROLE_DEFINITIONS.get(code)
        if role:
            tags.extend(role.default_business_tags)

    text = collect_routing_text(payload)
    if _keyword_hits(text, POST_MONITORING_KEYWORDS):
        tags.append("post_monitoring_required")
    if len([r for r in roles if r.startswith("R") and r != "R6_GROUP_STRATEGIC_ALLOCATION"]) >= 2:
        tags.append("joint_affiliate_review_required")
    if "R6_GROUP_STRATEGIC_ALLOCATION" in roles:
        tags.append("joint_affiliate_review_required")
    return _ordered_unique(tags)


def _affiliate_mapping_hint(primary_role: str, secondary_roles: list[str]) -> dict[str, list[str]]:
    primary: list[str] = []
    secondary: list[str] = []
    roles = [primary_role, *secondary_roles]
    for idx, code in enumerate(roles):
        role = ROLE_DEFINITIONS.get(code)
        if not role:
            continue
        if idx == 0:
            primary.extend(role.affiliate_hint_primary)
            secondary.extend(role.affiliate_hint_secondary)
        else:
            secondary.extend(role.affiliate_hint_primary)
            secondary.extend(role.affiliate_hint_secondary)
    return {
        "primary": _ordered_unique(primary),
        "secondary": [x for x in _ordered_unique(secondary) if x not in set(primary)],
    }


def _jb_affiliate_alignment(primary_role: str, secondary_roles: list[str]) -> dict[str, Any]:
    active_roles = {primary_role, *secondary_roles}
    out: dict[str, Any] = {}
    for affiliate, meta in JB_AFFILIATE_ALIGNMENT.items():
        matched = [role for role in meta["role_codes"] if role in active_roles]
        if matched:
            out[affiliate] = {
                "matched_roles": matched,
                "business_scope": meta["business_scope"],
                "router_rule": meta["router_rule"],
            }
    return out


def _list_from_roles(primary_role: str, secondary_roles: list[str], attr: str) -> list[str]:
    values: list[str] = []
    for code in [primary_role, *secondary_roles]:
        role = ROLE_DEFINITIONS.get(code)
        if role:
            values.extend(getattr(role, attr))
    return _ordered_unique(values)


def _role_reason(primary_role: str, secondary_roles: list[str], role_scores: dict[str, int]) -> str:
    if primary_role == "UNCLASSIFIED_REQUIRES_REVIEW":
        return (
            "입력 routing signal에서 R1~R6 중 특정 금융업무 역할을 확정할 만큼의 trigger가 확인되지 않아 "
            "UNCLASSIFIED_REQUIRES_REVIEW로 분류했다. 계열사 최종 배정이나 승인 판단은 수행하지 않는다."
        )
    role = ROLE_DEFINITIONS[primary_role]
    secondary_text = ", ".join(secondary_roles) if secondary_roles else "없음"
    return (
        f"입력 routing signal 기준으로 {primary_role} trigger가 가장 강하게 확인되어 primary_role을 "
        f"{primary_role}({role.name_ko})로 분류했다. secondary_roles={secondary_text}. "
        "이 단계는 논문·법령에서 도출한 업무 라우팅 원칙을 코드화한 것이며, "
        "최종 승인/조건부 승인/유보/부결 판단은 수행하지 않는다."
    )


def _next_router_instruction(primary_role: str, mapping: dict[str, list[str]]) -> str:
    if primary_role == "UNCLASSIFIED_REQUIRES_REVIEW":
        return "JB Affiliate Router는 계열사 후보를 확정하지 말고, 입력 보강 또는 수동검토 대상으로 넘긴다."
    primary = ", ".join(mapping.get("primary") or []) or "없음"
    secondary = ", ".join(mapping.get("secondary") or []) or "없음"
    return (
        f"JB Affiliate Router는 {primary}을 1차 후보로 두고, {secondary}을 2차/공동검토 후보로 검토한다. "
        "계열사 최종 배정, 조건부 승인, 유보, 부결은 Auditor와 Chair 단계에서만 정리한다."
    )


def _auditor_handoff(
    primary_role: str,
    secondary_roles: list[str],
    role_scores: dict[str, int],
    role_trigger_hits: dict[str, list[str]],
) -> dict[str, Any]:
    active_roles = [role for role in [primary_role, *secondary_roles] if role in ROLE_DEFINITIONS]
    return {
        "auditor_stage": "4-step",
        "use_in_step_1_data_integrity": False,
        "use_in_step_2_domain_logic": True,
        "use_in_step_3_policy_affiliate_fit": True,
        "use_in_step_4_dma_reconciliation": True,
        "role_codes_for_policy_fit": active_roles,
        "role_scores": role_scores,
        "role_trigger_hits": role_trigger_hits,
        "policy_fit_focus_by_role": {
            code: {
                "scoring_dimensions": list(ROLE_DEFINITIONS[code].scoring_dimensions),
                "risk_flags": list(ROLE_DEFINITIONS[code].risk_flags),
                "exclusion_rules": list(ROLE_DEFINITIONS[code].exclusion_rules),
            }
            for code in active_roles
        },
        "note": "0단계는 업무 역할과 계열사 라우팅 맥락 및 DMA role prior만 제공한다. 세부 도메인 판단과 최종 의사결정은 기존 11개 Agent, Auditor, Chair가 수행한다.",
    }


def _dma_role_priors(role_scores: dict[str, int]) -> dict[str, float]:
    """Convert deterministic routing scores into DMA-ready role prior weights.

    This is not a probability of approval. It is only a routing prior for Auditor
    Step 4 and later DMA reconciliation. The priors intentionally keep zero-score
    roles at 0.0 so Dynamic Occam's Window can prune inactive roles downstream.
    """
    scores = {code: max(0, int(role_scores.get(code, 0))) for code in ROLE_DEFINITIONS}
    total = sum(scores.values())
    if total <= 0:
        return {code: 0.0 for code in ROLE_DEFINITIONS}
    return {code: round(score / total, 4) for code, score in scores.items()}


def _dma_reset_policy(primary_role: str) -> dict[str, Any]:
    """Role-specific DMA reset/forgetting guidance from the planning document.

    Fast-changing market/liquidity roles get shorter reset cycles. Slower
    financial/IP/policy roles keep longer memory but still use a conservative
    forgetting factor to avoid overfitting to stale evidence.
    """
    table: dict[str, dict[str, Any]] = {
        "R1_BANK_CREDIT_SCREENING": {
            "forgetting_factor_hint": 0.90,
            "reset_cycle": "quarterly_or_new_financial_statement",
            "reason": "재무제표·차입금·현금흐름 갱신 주기를 반영한다.",
        },
        "R2_FACILITY_LEASING_FINANCE": {
            "forgetting_factor_hint": 0.90,
            "reset_cycle": "quarterly_or_major_capex_disclosure",
            "reason": "CAPEX·설비투자·장비 공시가 나오면 role prior를 재평가한다.",
        },
        "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": {
            "forgetting_factor_hint": 0.85,
            "reset_cycle": "weekly_to_monthly_or_volatility_shock",
            "reason": "거래대금·변동성·MDD는 빠르게 변하므로 짧은 기억을 사용한다.",
        },
        "R4_VENTURE_STRATEGIC_INVESTMENT": {
            "forgetting_factor_hint": 0.92,
            "reset_cycle": "quarterly_or_ip_customer_event",
            "reason": "특허/IP·고객채택·회수전략은 비교적 느리게 바뀌지만 이벤트 발생 시 즉시 갱신한다.",
        },
        "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": {
            "forgetting_factor_hint": 0.88,
            "reset_cycle": "monthly_or_contract_receivable_event",
            "reason": "수주·매출채권·고객사 지급조건은 계약/회수 이벤트에 민감하다.",
        },
        "R6_GROUP_STRATEGIC_ALLOCATION": {
            "forgetting_factor_hint": 0.90,
            "reset_cycle": "monthly_or_cross_affiliate_risk_event",
            "reason": "계열사 배분·그룹 리스크·내부통제 이벤트 발생 시 재조정한다.",
        },
    }
    return table.get(primary_role, {
        "forgetting_factor_hint": 0.80,
        "reset_cycle": "manual_review_required",
        "reason": "role trigger가 부족하므로 자동 가중치보다 수동검토를 우선한다.",
    })


def _payload_signal_presence(payload: dict[str, Any]) -> dict[str, bool]:
    text = collect_routing_text(payload)
    return {
        "has_company": bool(str(payload.get("company") or "").strip()),
        "has_field": bool(str(payload.get("field") or "").strip()),
        "has_deal_summary": bool(str(payload.get("deal_summary") or payload.get("summary") or "").strip()),
        "has_routing_signals": bool(payload.get("routing_signals") or payload.get("signals") or payload.get("deal_signals")),
        "has_seed_basis": bool(payload.get("seed_basis")),
        "has_source_refs": bool(payload.get("source_refs") or payload.get("sources")),
        "has_as_of": bool(payload.get("as_of") or payload.get("as_of_date") or payload.get("period")),
        "has_any_routing_text": bool(text),
    }


def _dma_inputs(
    payload: dict[str, Any],
    primary_role: str,
    secondary_roles: list[str],
    role_scores: dict[str, int],
    role_trigger_hits: dict[str, list[str]],
) -> dict[str, Any]:
    pres = _payload_signal_presence(payload)
    present_ratio = sum(1 for v in pres.values() if v) / max(1, len(pres))
    total_hits = sum(len(v) for v in role_trigger_hits.values())
    signal_strength = min(1.0, total_hits / 12.0)
    nonzero_scores = [s for s in role_scores.values() if s > 0]
    max_score = max(nonzero_scores) if nonzero_scores else 0
    close_competitors = sum(1 for s in nonzero_scores if max_score and s >= max_score * 0.7) - (1 if max_score else 0)
    data_coverage = round(min(1.0, 0.20 + 0.35 * present_ratio + 0.45 * signal_strength), 3)
    source_authority_score = 0.65 if pres.get("has_seed_basis") else 0.55
    if pres.get("has_source_refs"):
        source_authority_score = 0.75
    recency_score = 0.65 if pres.get("has_as_of") else 0.50
    if primary_role == "UNCLASSIFIED_REQUIRES_REVIEW":
        data_coverage = min(data_coverage, 0.35)
    return {
        "data_coverage": data_coverage,
        "source_authority_score": round(source_authority_score, 3),
        "recency_score": round(recency_score, 3),
        "signal_strength": round(signal_strength, 3),
        "conflict_count": max(0, close_competitors),
        "missing_critical_count": 1 if primary_role == "UNCLASSIFIED_REQUIRES_REVIEW" else 0,
        "active_role_count": len([primary_role, *secondary_roles]) if primary_role != "UNCLASSIFIED_REQUIRES_REVIEW" else 0,
        "input_signal_presence": pres,
        "reset_policy": _dma_reset_policy(primary_role),
        "dynamic_occams_window_hint": {
            "prune_if_prior_below": 0.10,
            "never_prune_if_hard_gate_or_group_risk_triggered": True,
            "note": "0단계는 role prior만 제공한다. downstream Auditor Step 4에서 agent 품질지표와 결합한다.",
        },
    }


def _dma_handoff(
    primary_role: str,
    secondary_roles: list[str],
    role_priors: dict[str, float],
    dma_inputs: dict[str, Any],
) -> dict[str, Any]:
    active_roles = [role for role in [primary_role, *secondary_roles] if role in ROLE_DEFINITIONS]
    return {
        "target_stage": "Auditor Step 4 - DMA Reconciliation",
        "purpose": "role routing prior와 데이터 품질 신호를 후속 11개 Specialist Agent의 domain_signal 가중치 계산에 전달",
        "not_decision_label": True,
        "active_roles": active_roles,
        "role_priors": role_priors,
        "quality_inputs": {
            "data_coverage": dma_inputs.get("data_coverage"),
            "source_authority_score": dma_inputs.get("source_authority_score"),
            "recency_score": dma_inputs.get("recency_score"),
            "conflict_count": dma_inputs.get("conflict_count"),
            "missing_critical_count": dma_inputs.get("missing_critical_count"),
        },
        "reset_policy": dma_inputs.get("reset_policy", {}),
        "model_space_control": dma_inputs.get("dynamic_occams_window_hint", {}),
    }


def build_policy_context(payload: dict[str, Any]) -> DealRolePolicyContext:
    primary_role, secondary_roles, role_scores, role_trigger_hits = classify_roles(payload)
    business_tags = _business_tags(primary_role, secondary_roles, payload)
    mapping = _affiliate_mapping_hint(primary_role, secondary_roles)
    alignment = _jb_affiliate_alignment(primary_role, secondary_roles)
    dma_role_priors = _dma_role_priors(role_scores)
    dma_inputs = _dma_inputs(payload, primary_role, secondary_roles, role_scores, role_trigger_hits)
    dma_handoff = _dma_handoff(primary_role, secondary_roles, dma_role_priors, dma_inputs)

    if primary_role in ROLE_DEFINITIONS:
        primary_def = ROLE_DEFINITIONS[primary_role]
        core_question = primary_def.core_question
        primary_agents = list(primary_def.primary_agents)
        supporting_agents = _list_from_roles(primary_role, secondary_roles, "supporting_agents")
    else:
        core_question = "입력 딜이 어떤 JB 금융업무 역할에 해당하는지 추가 확인이 필요한가?"
        primary_agents = []
        supporting_agents = ["JB Business/Fit", "Risk"]

    return DealRolePolicyContext(
        primary_role=primary_role,
        secondary_roles=secondary_roles,
        business_opportunity_tags=business_tags,
        role_reason=_role_reason(primary_role, secondary_roles, role_scores),
        core_question=core_question,
        role_confidence=_role_confidence(primary_role, role_scores),
        primary_agents=primary_agents,
        supporting_agents=supporting_agents,
        affiliate_mapping_hint=mapping,
        jb_affiliate_alignment=alignment,
        decision_questions=_list_from_roles(primary_role, secondary_roles, "decision_questions"),
        exclusion_rules=_list_from_roles(primary_role, secondary_roles, "exclusion_rules"),
        scoring_dimensions=_list_from_roles(primary_role, secondary_roles, "scoring_dimensions"),
        risk_flags=_list_from_roles(primary_role, secondary_roles, "risk_flags"),
        next_best_action_focus=_list_from_roles(primary_role, secondary_roles, "next_best_action_focus"),
        post_monitoring_focus=_list_from_roles(primary_role, secondary_roles, "post_monitoring_focus"),
        next_router_instruction=_next_router_instruction(primary_role, mapping),
        auditor_handoff=_auditor_handoff(primary_role, secondary_roles, role_scores, role_trigger_hits),
        role_scores=role_scores,
        role_trigger_hits=role_trigger_hits,
        dma_role_priors=dma_role_priors,
        dma_inputs=dma_inputs,
        dma_handoff=dma_handoff,
        decision_label_scope="role_routing_only__approval_labels_reserved_for_auditor_and_chair",
        source_policy_version=POLICY_VERSION,
    )


def load_payload(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("payload JSON must be an object")
    return data
