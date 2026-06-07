from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping

LITERATURE_BRIDGE_VERSION = "affiliate_fit_literature_bridge_v3_reference_papers"

SCORE_ADJUSTMENT_POLICY = (
    "no_direct_score_adjustment: 참고논문은 routing_score/route_type을 직접 보정하지 않고, "
    "criteria_blueprint·required_followups·auditor_checklist로만 연결한다. "
    "최종 승인/조건부 승인/유보·보완요청/부결은 Auditor Step 4와 Chair가 결정한다."
)

AFFILIATE_FIT_REFERENCE_PAPERS: dict[str, dict[str, Any]] = {
    "bank_fit": {
        "reference_group": "bank_fit_reference_papers_credit_scoring_and_bank_risk",
        "reference_label_ko": "참고논문",
        "core_findings": [
            "SME/혁신기업 여신평가는 재무제표 숫자만으로는 부족하므로 상환능력, 유동성, 신용이력, 상환기간, 재무유연성, 정성정보를 함께 보아야 한다.",
            "불확실성이 큰 신용평가는 단일 점수보다 category membership, sensitivity, uncertainty, veto/soft-information check를 같이 두는 구조가 적합하다.",
            "은행 적합도는 '빌려줘도 갚을 수 있는가'를 중심으로 Finance, Credit & Collateral, Customer Contract, Risk, Macro 결과를 받아 Auditor가 재검증한다.",
        ],
        "references": [
            {
                "title": "A multicriteria credit scoring model for SMEs using hybrid BWM and TOPSIS",
                "authors_or_source": "Pranith Kumar Roy and Krishnendu Shaw, Financial Innovation, 2021",
                "file_name": "2021_Article__260606_152841.pdf / a-multicriteria-credit-scoring-model-for-smes-using-hybrid-1afdblc3hj.pdf",
                "method": "BWM으로 기준 가중치를 산정하고 TOPSIS로 SME credit score를 산출",
                "connected_points": [
                    "credit history, cash liquidity, repayment period를 은행 적합도 핵심 체크로 연결",
                    "return on capital, financial flexibility, integrity를 보조 정성/정량 체크로 연결",
                    "sensitivity analysis를 Auditor의 weight/review 안정성 점검으로 연결",
                ],
            },
            {
                "title": "A multicriteria decision support tool for modelling bank credit ratings",
                "authors_or_source": "Gaganis, Papadimitri and Tasiou, Annals of Operations Research, 2021",
                "file_name": "A_Multicriteria_Decision_Support_Tool_for_Modellin_260606_151928.pdf",
                "method": "SMAA-Fuzzy-FlowSort 기반 bank credit rating category membership",
                "connected_points": [
                    "crisp 등급 하나가 아니라 membership/uncertainty를 같이 기록",
                    "heterogeneous financial fundamentals를 다기준 rating bucket으로 해석",
                    "확정 판단 전 Auditor가 category boundary와 uncertainty를 재검증",
                ],
            },
            {
                "title": "The Financing of Innovative SMEs: a multicriteria credit rating model",
                "authors_or_source": "Silvia Angilella and Sebastiano Mazzù, 2014",
                "file_name": "1308.0889v2.pdf",
                "method": "ELECTRE-TRI + SMAA-TRI를 활용한 innovative SME judgmental rating",
                "connected_points": [
                    "혁신 SME는 track record가 부족해 soft information과 qualitative criteria가 필요",
                    "관계금융, 담보, 정성 판단, veto criteria를 은행 적합도 보완 체크로 연결",
                    "딥테크/반도체 기업의 불완전 재무자료를 missing/followup으로 명시",
                ],
            },
            {
                "title": "Examining the Impact of Credit Risk Management Challenges on Bank Performance: The Mediating Role of Best Practices",
                "authors_or_source": "Dacre et al., 2025 working paper/preprint",
                "file_name": "ssrn-5024281_260606_152758.pdf",
                "method": "CRM challenges, CRM best practices, bank performance relationship analysis",
                "connected_points": [
                    "operational/regulatory/technological CRM challenge를 은행 적합도 risk note로 연결",
                    "best-practice 기반 정책·내부통제 점검을 Auditor Step 3로 연결",
                ],
            },
        ],
        "criteria_blueprint": [
            {
                "metric_key": "credit_history_and_integrity",
                "paper_connection": "Roy & Shaw의 credit history/integrity + 혁신 SME soft information",
                "internal_data_owner": ["Finance Agent", "Credit & Collateral Agent", "Risk Agent"],
                "required_data": ["연체/부도/불성실공시", "차입금 이력", "우발채무", "정보공시 신뢰성"],
                "usage": "은행 적합도에서 hard credit data와 soft integrity signal을 함께 확인",
            },
            {
                "metric_key": "cash_liquidity_and_repayment_capacity",
                "paper_connection": "Roy & Shaw의 cash liquidity, repayment period",
                "internal_data_owner": ["Finance Agent", "Customer Contract Agent"],
                "required_data": ["영업현금흐름", "이자보상", "현금성자산", "매출채권 회수", "수주/계약 기반 상환재원"],
                "usage": "'빌려줘도 갚을 수 있는가'를 수치와 계약 기반으로 검증",
            },
            {
                "metric_key": "bank_rating_uncertainty_membership",
                "paper_connection": "SMAA-Fuzzy-FlowSort의 rating membership/uncertainty",
                "internal_data_owner": ["JB Business Agent", "Auditor Step 3"],
                "required_data": ["category_status", "fit_confidence", "missing_required_count", "source_ref_count"],
                "usage": "확정 등급 대신 후보 category와 불확실성 표시",
            },
        ],
        "required_followups": [
            "은행 적합도는 Finance·Credit & Collateral·Customer Contract·Risk summary가 없으면 확정 해석하지 않는다.",
            "cash liquidity와 repayment period 관련 수치가 없으면 임의 점수를 만들지 않고 missing=true/followup으로 남긴다.",
        ],
    },
    "capital_fit": {
        "reference_group": "capital_fit_reference_papers_lease_financing_and_equipment_risk",
        "reference_label_ko": "참고논문",
        "core_findings": [
            "설비금융·리스 적합도는 차주 상환능력뿐 아니라 장비의 가치, 잔존가치, 회수·처분 가능성, documentation, tax/insurance, ALM 리스크를 함께 점검해야 한다.",
            "리스는 SME 금융의 대체 financing tool-set이지만 정보비대칭과 담보/회수 구조를 명확히 해야 하므로 Facility & Leasing, Finance, Credit & Collateral, Risk 결과가 필요하다.",
        ],
        "references": [
            {
                "title": "Lease Financing, Comptroller's Handbook",
                "authors_or_source": "Office of the Comptroller of the Currency, Version 2.0, 2023/2025 update",
                "file_name": "pub-ch-lease-financing_260606_153519.pdf",
                "method": "lease underwriting, residual analysis, documentation, risk management checklist",
                "connected_points": [
                    "financial and repayment capacity analysis를 캐피탈 적합도 핵심 체크로 연결",
                    "valuation and residual analysis를 장비 회수 가능성/잔존가치로 연결",
                    "lease documentation standards, control systems, credit review를 보완 체크로 연결",
                ],
            },
            {
                "title": "Making the Case for an Enterprise Risk Management Program",
                "authors_or_source": "Journal of Equipment Leasing and Finance, 2012",
                "file_name": "JELFSpr12ERM_260606_153447.pdf",
                "method": "equipment leasing/finance company ERM perspective",
                "connected_points": [
                    "transaction-level credit risk와 portfolio-level residual/asset risk를 분리",
                    "silo 방식이 아니라 ERM 관점으로 장비금융 리스크를 통합 관리",
                ],
            },
            {
                "title": "The importance of leasing for SME finance",
                "authors_or_source": "Kraemer-Eis and Lang, EIF Working Paper 2012/15",
                "file_name": "eif-wp-15_260606_153420.pdf",
                "method": "SME finance에서 leasing의 역할과 credit enhancement 사례",
                "connected_points": [
                    "은행대출 외 leasing/factoring 같은 alternative finance를 SME financing tool-set으로 연결",
                    "market imperfections/asymmetric information을 보완하는 구조로 리스 적합도 해석",
                    "credit enhancement를 보증·담보·구조화 followup으로 연결",
                ],
            },
            {
                "title": "Equipment Leasing and Lending: A Guide for Microfinance",
                "authors_or_source": "Glenn D. Westley, Inter-American Development Bank, 2003",
                "file_name": "Equipment-Leasing-and-Lending-A-Guide-for-Microfin_260606_153342.pdf",
                "method": "equipment loan vs lease risk/best-practice comparison",
                "connected_points": [
                    "damage risk, residual value risk, second-hand market risk를 장비금융 특유 리스크로 연결",
                    "downpayment/collateral/term/insurance/property tax를 followup checklist로 연결",
                ],
            },
        ],
        "criteria_blueprint": [
            {
                "metric_key": "capex_equipment_and_use_of_funds",
                "paper_connection": "OCC underwriting standards + equipment finance best-practice",
                "internal_data_owner": ["Facility & Leasing Agent"],
                "required_data": ["CAPEX 계획", "장비 목록", "견적/가격 근거", "자금 사용목적"],
                "usage": "리스/설비금융 목적과 asset-backed structure 여부 확인",
            },
            {
                "metric_key": "residual_value_and_recovery_market",
                "paper_connection": "OCC residual analysis + Westley residual/second-hand market risk",
                "internal_data_owner": ["Facility & Leasing Agent", "Risk Agent"],
                "required_data": ["잔존가치", "중고시장/매각 가능성", "회수·처분 절차", "보험/소유권/담보권"],
                "usage": "차주 부실 시 장비 회수로 손실을 줄일 수 있는지 점검",
            },
            {
                "metric_key": "lease_repayment_capacity_and_alm",
                "paper_connection": "OCC financial/repayment capacity + ERM/ALM perspective",
                "internal_data_owner": ["Finance Agent", "JB Business Agent"],
                "required_data": ["리스료 상환재원", "금리 민감도", "유동성 리스크", "만기 구조"],
                "usage": "캐피탈성 취급의 현금흐름·금리·유동성 부담 확인",
            },
        ],
        "required_followups": [
            "장비 목록·견적·잔존가치·회수 가능성 중 하나라도 없으면 캐피탈 적합도는 조건/보완 중심으로 유지한다.",
            "리스 documentation, insurance, tax, ownership/control 관련 항목은 최종 전 Auditor가 재확인한다.",
        ],
    },
    "asset_management_fit": {
        "reference_group": "asset_management_fit_reference_papers_portfolio_mcdm",
        "reference_label_ko": "참고논문",
        "core_findings": [
            "자산운용 적합도는 단순 매수 후보가 아니라 포트폴리오 편입 가능성을 liquidity, risk, profitability, constraint 관점에서 확인해야 한다.",
            "MCDM ranking은 screening에는 유용하지만 실제 편입은 예산, 리스크 허용도, 섹터 제한, 거래비용, 환매/유동성 제약을 함께 고려해야 한다.",
        ],
        "references": [
            {
                "title": "AHP-TOPSIS Methodology for Stock Portfolio Investments",
                "authors_or_source": "Vásquez, Escobar and Manotas, Risks, 2022",
                "file_name": "risks-10-00004_260606_153746.pdf",
                "method": "AHP-TOPSIS로 liquidity, risk, profitability를 통합 평가",
                "connected_points": [
                    "liquidity·risk·profitability를 자산운용 적합도 핵심 축으로 연결",
                    "정량/정성 기준을 계층적으로 평가하는 구조를 Auditor check로 연결",
                ],
            },
            {
                "title": "An integrated TOPSIS and ARAS method multi-criteria decision-making approach for optimizing investment portfolios using goal programming and genetic algorithm model",
                "authors_or_source": "Pisal et al., Scientific Reports, 2025",
                "file_name": "s41598-025-17604-y_260606_153809.pdf",
                "method": "TOPSIS-ARAS ranking + Goal Programming/Genetic Algorithm allocation",
                "connected_points": [
                    "ranking만으로는 부족하고 allocation constraints가 필요하다는 점을 portfolio fit에 연결",
                    "risk tolerance, return target, liquidity, sector preference, capacity를 편입 제약으로 연결",
                    "TOPSIS와 ARAS 결합을 rank stability/normalization sensitivity 보완 체크로 연결",
                ],
            },
        ],
        "criteria_blueprint": [
            {
                "metric_key": "portfolio_liquidity_capacity",
                "paper_connection": "AHP-TOPSIS의 liquidity 기준 + allocation constraint",
                "internal_data_owner": ["Liquidity Agent"],
                "required_data": ["시가총액", "거래대금", "거래량", "회전율", "편입 가능 한도"],
                "usage": "펀드가 실제로 사고팔 수 있는 규모인지 확인",
            },
            {
                "metric_key": "risk_profitability_balance",
                "paper_connection": "AHP-TOPSIS의 risk/profitability 기준",
                "internal_data_owner": ["Valuation Agent", "Risk Agent"],
                "required_data": ["PER/PBR/EV multiple", "변동성", "MDD", "리스크 이벤트", "적정가 범위"],
                "usage": "수익성·밸류에이션 매력과 손실/변동성 리스크의 균형 확인",
            },
            {
                "metric_key": "portfolio_constraint_fit",
                "paper_connection": "TOPSIS-ARAS + GP/GA의 allocation constraint",
                "internal_data_owner": ["JB Business Agent", "Liquidity Agent"],
                "required_data": ["섹터 편중", "거래비용", "목표수익/위험허용도", "포트폴리오 비중 제한"],
                "usage": "ranking 후 실제 편입 가능 제약을 분리 기록",
            },
        ],
        "required_followups": [
            "자산운용 적합도는 Liquidity Agent가 없으면 포트폴리오 편입 가능성을 확정하지 않는다.",
            "rank 결과와 allocation 가능성은 분리해 기록하고, 거래비용·편입한도·섹터 편중은 Auditor가 재확인한다.",
        ],
    },
    "investment_fit": {
        "reference_group": "investment_fit_reference_papers_venture_capital_startup_screening",
        "reference_label_ko": "참고논문",
        "core_findings": [
            "벤처·전략투자 판단은 특허/IP와 성장성만 보는 것이 아니라 창업자/팀, 계획전략, 제품·서비스, 시장, 재무, 회수 가능성, third-party certification을 함께 보는 다기준 screening 구조가 필요하다.",
            "한국 혁신 스타트업 AHP 연구에서는 entrepreneur 영역이 가장 높고, 세부적으로 business suitability와 reliability가 핵심으로 제시된다.",
            "VC scorecard/ML 연구는 planning strategy와 team management가 강한 예측 요인이고 qualitative criteria가 기본 정량지표보다 중요할 수 있음을 보여준다.",
            "AHP startup 투자대안 연구는 12개 potential block과 consistency ratio/global priority vector를 통해 여러 투자대안의 우선순위를 투명하게 계산하는 구조를 제시한다.",
            "VC screening 연구는 deal origination→screening→evaluation→structuring→post-investment, 그리고 exit까지 이어지는 단계적 process와 third-party certification을 강조한다.",
        ],
        "references": [
            {
                "title": "Startup Investment Decision Support: Application of Venture Capital Scorecards Using Machine Learning Approaches",
                "authors_or_source": "Sarah Bai and Yijun Zhao, Systems, 2021",
                "file_name": "systems-09-00055_260606_153954.pdf",
                "method": "VC scorecard + six machine-learning classifiers + feature selection",
                "connected_points": [
                    "planning strategy와 team management를 인베스트먼트 적합도 핵심 qualitative criteria로 연결",
                    "founding team, product quality, marketing strategy, sector/thesis fit를 scorecard blueprint로 연결",
                    "ML 결과는 Focus of Attention 도구로만 쓰고 최종 투자확정으로 쓰지 않음",
                ],
            },
            {
                "title": "Multi-Criteria Analysis of Startup Investment Alternatives Using the Hierarchy Method",
                "authors_or_source": "Tamara Kyrylych and Yuriy Povstenko, Entropy, 2023",
                "file_name": "entropy-25-00723_260606_153922.pdf",
                "method": "Saaty AHP 기반 startup investment alternatives 비교",
                "connected_points": [
                    "financial strength, product/service, marketing, organizational, scientific/technical, staff, political/economic, time, autonomy, ecological, social, information potential을 투자대안 체크리스트로 연결",
                    "consistency ratio와 global priority vector를 Auditor의 기준 일관성 검증으로 연결",
                    "tranche-funding, reverse repurchase, investor control을 투자조건/회수 가능성 체크로 연결",
                ],
            },
            {
                "title": "Critical Factors Affecting Venture Capital Investment Decision on Innovative Startups: A Case of South Korea",
                "authors_or_source": "Hyo-Eun Seong and Bo-Young Kim, International Journal of Management, 2021",
                "file_name": "CriticalFactorsAffectingVentureCapitalInvestmentDe_260606_165622.pdf",
                "method": "AHP로 entrepreneur, product/service, market, finance 4개 영역과 19개 평가항목의 중요도 산정",
                "connected_points": [
                    "entrepreneur 영역, business suitability, reliability를 인베스트먼트 적합도 핵심 gate로 연결",
                    "market size/growth, product value/innovation, finance/cash flow를 후속 체크로 연결",
                    "초기기업은 financial factor가 일반기업과 다르게 작동하므로 재무 부족은 바로 부결이 아니라 followup/missing으로 기록",
                ],
            },
            {
                "title": "Venture Capitalists' Investment Decision Criteria for New Ventures: An Exploratory Study in Morocco",
                "authors_or_source": "Brahim Bouzahir and Slimane ed-Dafali, Turkish Journal of Business Ethics, 2018",
                "file_name": "112bouzahir_260606_165440.pdf",
                "method": "VC 및 제3자 컨설턴트 심층 인터뷰 기반 screening/evaluation criteria 분석",
                "connected_points": [
                    "deal origination, screening, evaluation, structuring, post-investment, exit 단계 구분을 투자 프로세스 체크로 연결",
                    "team quality, market, product/service, profitability, business plan clarity를 초기 screening checklist로 연결",
                    "third-party recommendation, expert validation, external certification을 정보비대칭 완화 장치로 연결",
                ],
            },
        ],
        "criteria_blueprint": [
            {
                "metric_key": "entrepreneur_reliability_and_business_suitability",
                "paper_connection": "한국 혁신 스타트업 AHP 연구의 entrepreneur, business suitability, reliability 우선순위",
                "internal_data_owner": ["Tech/IP Agent", "Customer Contract Agent", "Risk Agent"],
                "required_data": ["사업 적합성", "고객/시장 정의", "대표·팀 신뢰성", "정보공시 투명성", "중대 리스크"],
                "usage": "JB인베스트먼트 전략투자 후보에서 사람/팀/사업 적합성을 핵심 gate로 둔다.",
            },
            {
                "metric_key": "team_management_and_planning_strategy",
                "paper_connection": "VC scorecard/ML 연구의 planning strategy, team management 핵심 예측요인",
                "internal_data_owner": ["Tech/IP Agent", "Customer Contract Agent"],
                "required_data": ["사업계획 구체성", "양산/PoC/매출 전환 계획", "팀 실행력", "경영진 관련 경험"],
                "usage": "기술력만이 아니라 실행 계획과 팀 역량을 투자 적합도 설명에 포함한다.",
            },
            {
                "metric_key": "product_service_innovation_and_ip_strength",
                "paper_connection": "AHP startup criteria의 scientific/technical potential + VC criteria의 product differentiation",
                "internal_data_owner": ["Tech/IP Agent"],
                "required_data": ["특허/IP", "기술 차별성", "제품/서비스 가치", "모방난이도", "기술 실현계획"],
                "usage": "딥테크·반도체 전략투자 후보의 기술/IP 강점과 제품화 가능성을 연결한다.",
            },
            {
                "metric_key": "market_size_growth_and_competition",
                "paper_connection": "한국 AHP 연구의 market size/growth + Morocco VC criteria의 market attractiveness",
                "internal_data_owner": ["Market Agent", "Customer Contract Agent"],
                "required_data": ["시장규모", "시장성장률", "경쟁강도", "규제 존재", "신시장 창출 가능성"],
                "usage": "기술기업이 투자대상 시장에서 성장할 수 있는지와 경쟁/규제 부담을 함께 확인한다.",
            },
            {
                "metric_key": "financial_strength_runway_and_tranche_condition",
                "paper_connection": "AHP startup criteria의 financial strength, tranche funding, risk level + 한국 AHP 연구의 finance factors",
                "internal_data_owner": ["Valuation Agent", "Finance Agent"],
                "required_data": ["현금흐름", "런웨이", "투자단계", "기업가치", "수익성", "단계별 투자조건"],
                "usage": "초기기업 재무정보 부족은 바로 부정판단이 아니라 단계투자·조건부 검토 항목으로 기록한다.",
            },
            {
                "metric_key": "exit_and_cash_out_potential",
                "paper_connection": "VC criteria의 cash-out potential + AHP startup criteria의 reverse repurchase/investor control",
                "internal_data_owner": ["Valuation Agent", "Risk Agent", "Liquidity Agent"],
                "required_data": ["Peer multiple", "exit multiple", "IPO/M&A 가능성", "오버행/희석", "회수 구조"],
                "usage": "전략투자 후 회수 가능성과 투자조건을 분리해 Auditor/Chair에 전달한다.",
            },
            {
                "metric_key": "third_party_certification_and_information_asymmetry",
                "paper_connection": "Morocco VC screening 연구의 third-party recommendation/external certification",
                "internal_data_owner": ["Risk Agent", "Tech/IP Agent", "Customer Contract Agent"],
                "required_data": ["외부 인증", "정부지원/보조금", "전문가 검증", "주요 고객사 검증", "정보 출처 신뢰성"],
                "usage": "정보비대칭이 큰 딥테크 기업에서 제3자 검증을 신뢰도 보완 근거로 남긴다.",
            },
        ],
        "required_followups": [
            "JB인베스트먼트 적합도는 Tech/IP, Customer Contract, Valuation, Risk summary가 없으면 전략투자 후보를 확정하지 않는다.",
            "인베스트먼트 적합도에서는 entrepreneur/team, product/service, market, finance, exit, third-party certification을 분리해서 확인한다.",
            "참고논문은 투자확정 근거가 아니라 Auditor가 확인할 checklist와 Focus of Attention 기준으로만 사용한다.",
        ],
    },
}


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return [value]


def get_affiliate_fit_literature(fit_key: str) -> dict[str, Any]:
    """Return a deep copy of the reference-paper bridge for one fit bucket."""

    return deepcopy(AFFILIATE_FIT_REFERENCE_PAPERS.get(fit_key, {}))


def apply_affiliate_fit_literature_bridge(category_fits: Mapping[str, Any]) -> dict[str, Any]:
    """Attach reference-paper criteria to an existing affiliate_category_fit map.

    The function is intentionally conservative.  It preserves every existing
    score/status/route field and appends reference-paper metadata only.
    """

    result: dict[str, Any] = deepcopy(dict(category_fits or {}))
    for fit_key, bridge in AFFILIATE_FIT_REFERENCE_PAPERS.items():
        item = _as_dict(result.get(fit_key))
        if not item:
            continue
        item["literature_basis"] = {
            "version": LITERATURE_BRIDGE_VERSION,
            "reference_label_ko": bridge.get("reference_label_ko", "참고논문"),
            "reference_group": bridge.get("reference_group", fit_key),
            "score_adjustment_policy": SCORE_ADJUSTMENT_POLICY,
            "core_findings": deepcopy(bridge.get("core_findings", [])),
            "references": deepcopy(bridge.get("references", [])),
        }
        item["criteria_blueprint"] = deepcopy(bridge.get("criteria_blueprint", []))
        item["literature_required_followups"] = deepcopy(bridge.get("required_followups", []))
        item["paper_to_system_mapping"] = [
            {
                "paper_title": ref.get("title", ""),
                "file_name": ref.get("file_name", ""),
                "method": ref.get("method", ""),
                "connected_points": deepcopy(ref.get("connected_points", [])),
            }
            for ref in _as_list(bridge.get("references"))
            if isinstance(ref, dict)
        ]
        notes = list(item.get("notes") or [])
        note = "참고논문은 category fit의 판단 체크리스트와 보완질문을 정교화하는 용도이며 기존 routing_score를 직접 변경하지 않는다."
        if note not in notes:
            notes.append(note)
        item["notes"] = notes
        result[fit_key] = item

    optimal = _as_dict(result.get("optimal_allocation"))
    if optimal:
        optimal["literature_bridge_policy"] = SCORE_ADJUSTMENT_POLICY
        basis = list(optimal.get("basis") or [])
        bridge_note = "은행·캐피탈·자산운용·인베스트먼트별 참고논문 기준은 최적 배분 점수의 직접 보정이 아니라 Auditor 확인 checklist로 사용한다."
        if bridge_note not in basis:
            basis.append(bridge_note)
        optimal["basis"] = basis
        result["optimal_allocation"] = optimal
    return result


def build_affiliate_fit_literature_metric_value(category_fits: Mapping[str, Any]) -> dict[str, Any]:
    """Return a compact metric snapshot value for Auditor/Chair."""

    compact: dict[str, Any] = {
        "version": LITERATURE_BRIDGE_VERSION,
        "reference_label_ko": "참고논문",
        "score_adjustment_policy": SCORE_ADJUSTMENT_POLICY,
        "fit_keys": {},
    }
    for fit_key in ["bank_fit", "capital_fit", "asset_management_fit", "investment_fit"]:
        item = _as_dict(category_fits.get(fit_key))
        basis = _as_dict(item.get("literature_basis"))
        compact["fit_keys"][fit_key] = {
            "display_name": item.get("display_name", fit_key),
            "reference_group": basis.get("reference_group", ""),
            "reference_count": len(_as_list(basis.get("references"))),
            "criteria_count": len(_as_list(item.get("criteria_blueprint"))),
            "required_followups": deepcopy(item.get("literature_required_followups") or []),
        }
    return compact


def build_affiliate_fit_literature_prompt_block() -> str:
    """Return a Korean prompt block summarizing how the papers are used."""

    lines = [
        "[계열사 배분 적합도 2차 고도화: 참고논문 기반 Literature Bridge]",
        "- 참고논문은 계열사별 routing_score를 직접 바꾸지 않는다.",
        "- 참고논문은 criteria_blueprint, required_followups, Auditor checklist를 보강하는 근거로만 사용한다.",
        "- 최종 승인/조건부 승인/유보·보완요청/부결은 Auditor Step 4와 Chair가 결정한다.",
        "",
    ]
    for fit_key, bridge in AFFILIATE_FIT_REFERENCE_PAPERS.items():
        lines.append(f"## {fit_key}: {bridge.get('reference_group', '')}")
        for ref in bridge.get("references", []):
            title = ref.get("title", "")
            method = ref.get("method", "")
            lines.append(f"- 참고논문: {title} / 활용: {method}")
            for point in ref.get("connected_points", []):
                lines.append(f"  - 연결점: {point}")
        lines.append("")
    return "\n".join(lines).strip()


__all__ = [
    "LITERATURE_BRIDGE_VERSION",
    "SCORE_ADJUSTMENT_POLICY",
    "AFFILIATE_FIT_REFERENCE_PAPERS",
    "get_affiliate_fit_literature",
    "apply_affiliate_fit_literature_bridge",
    "build_affiliate_fit_literature_metric_value",
    "build_affiliate_fit_literature_prompt_block",
]
