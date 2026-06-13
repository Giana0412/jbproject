from __future__ import annotations

"""JB Agent-specific DMA formula catalog.

This file is intentionally separated from prompts.py and from the compact JSON output.
It documents how each Agent maps its own Intake CSV/JSON columns to directional
components, and how component signals are combined before Auditor/Chair posterior
DMA updates. The compact Agent output refers to this file by path, but does not embed
long paper/reference lists to keep GitHub files small.

Core DMA idea used by the code:
- Each component or Specialist Agent is treated as a candidate model.
- Before realized outcome history exists, component weights are equal priors.
- After realized outcome history exists, Auditor/Chair should update posterior model
  probabilities from predictive likelihood and forgetting.
- Hard-gate risks are constraints, not quantities to be averaged away.
"""

DMA_CORE_PAPERS = [
    "Raftery, Kárný and Ettler (2010), Online Prediction Under Model Uncertainty via Dynamic Model Averaging: Application to a Cold Rolling Mill",
    "Koop and Korobilis (2012), Forecasting Inflation Using Dynamic Model Averaging",
    "Catania and Nonejad (2018), Dynamic Model Averaging for Practitioners in Economics and Finance: The eDMA Package",
    "Onorante and Raftery (2016), Dynamic Model Averaging in Large Model Spaces Using Dynamic Occam's Window",
]

AGENT_PAPERS = {
    "finance": [
        "Altman (1968), Financial Ratios, Discriminant Analysis and the Prediction of Corporate Bankruptcy",
        "Ohlson (1980), Financial Ratios and the Probabilistic Prediction of Bankruptcy",
        "Campbell, Hilscher and Szilagyi (2008), In Search of Distress Risk",
    ],
    "valuation": [
        "Kaplan and Ruback (1995), The Valuation of Cash Flow Forecasts: An Empirical Analysis",
        "Lie and Lie (2002), Multiples Used to Estimate Corporate Value",
        "Liu, Nissim and Thomas (2002), Equity Valuation Using Multiples",
    ],
    "liquidity": [
        "Amihud (2002), Illiquidity and Stock Returns: Cross-section and Time-series Effects",
        "Pástor and Stambaugh (2003), Liquidity Risk and Expected Stock Returns",
        "Brunnermeier and Pedersen (2009), Market Liquidity and Funding Liquidity",
    ],
    "market": [
        "Jegadeesh and Titman (1993), Returns to Buying Winners and Selling Losers: Implications for Stock Market Efficiency",
        "Fama and French (1993), Common Risk Factors in the Returns on Stocks and Bonds",
        "Moskowitz and Grinblatt (1999), Do Industries Explain Momentum?",
        "Tetlock (2007), Giving Content to Investor Sentiment: The Role of Media in the Stock Market",
    ],
    "macro": [
        "Stock and Watson (1999), Forecasting Inflation",
        "Bernanke and Kuttner (2005), What Explains the Stock Market's Reaction to Federal Reserve Policy?",
        "Koop and Korobilis (2012), Forecasting Inflation Using Dynamic Model Averaging",
    ],
    "risk": [
        "Karpoff, Lee and Martin (2008), The Cost to Firms of Cooking the Books",
        "Dechow, Ge, Larson and Sloan (2011), Predicting Material Accounting Misstatements",
        "Hennes, Leone and Miller (2008), The Importance of Distinguishing Errors from Irregularities in Restatement Research",
    ],
    "credit_collateral": [
        "Rampini and Viswanathan (2013), Collateral and Capital Structure",
        "Benmelech and Bergman (2009), Collateral Pricing",
        "Altman (1968), Financial Ratios, Discriminant Analysis and the Prediction of Corporate Bankruptcy",
    ],
    "customer_contract": [
        "Petersen and Rajan (1997), Trade Credit: Theories and Evidence",
        "Raman and Shahrur (2008), Relationship-specific Investments and Earnings Management",
        "Cohen and Frazzini (2008), Economic Links and Predictable Returns",
    ],
    "facility_leasing": [
        "Eisfeldt and Rampini (2009), Leasing, Ability to Repossess, and Debt Capacity",
        "Rampini and Viswanathan (2013), Collateral and Capital Structure",
        "Benmelech and Bergman (2009), Collateral Pricing",
    ],
    "tech": [
        "Trajtenberg (1990), A Penny for Your Quotes: Patent Citations and the Value of Innovations",
        "Hall, Jaffe and Trajtenberg (2005), Market Value and Patent Citations",
        "Harhoff, Scherer and Vopel (2003), Citations, Family Size, Opposition and the Value of Patent Rights",
        "Lanjouw and Schankerman (2004), Patent Quality and Research Productivity: Measuring Innovation with Multiple Indicators",
    ],
    "jb_business": [
        "Raftery, Kárný and Ettler (2010), Online Prediction Under Model Uncertainty via Dynamic Model Averaging: Application to a Cold Rolling Mill",
        "Onorante and Raftery (2016), Dynamic Model Averaging in Large Model Spaces Using Dynamic Occam's Window",
    ],
}

# direction: positive means larger component raises the agent signal; negative means larger component lowers it.
# transform: runtime chooses the conservative normalization associated with the metric group.
AGENT_FORMULAS = {
    "finance": [
        {"name":"sales_growth", "patterns":["sales_growth","revenue_growth","매출.*성장"], "direction":"positive", "formula":"최근 매출 성장률 또는 전년 대비 매출 변화율"},
        {"name":"operating_margin", "patterns":["operating_margin","op_margin","영업이익률"], "direction":"positive", "formula":"영업이익 / 매출액"},
        {"name":"interest_coverage", "patterns":["interest_coverage","이자보상"], "direction":"positive", "formula":"영업이익 / 이자비용"},
        {"name":"ocf_coverage", "patterns":["ocf_coverage","영업현금흐름.*차입","ocf.*debt"], "direction":"positive", "formula":"영업현금흐름 / 이자성차입금"},
        {"name":"debt_ratio", "patterns":["debt_ratio","부채비율"], "direction":"negative", "formula":"부채총계 / 자본총계"},
        {"name":"current_ratio", "patterns":["current_ratio","유동비율"], "direction":"positive", "formula":"유동자산 / 유동부채"},
        {"name":"net_debt_ebitda", "patterns":["net_debt.*ebitda","순차입금.*ebitda"], "direction":"negative", "formula":"순차입금 / EBITDA"},
    ],
    "valuation": [
        {"name":"per", "patterns":["per","p/e"], "direction":"negative", "formula":"현재주가 / EPS 또는 시가총액 / 순이익"},
        {"name":"pbr", "patterns":["pbr","p/b"], "direction":"negative", "formula":"시가총액 / 자본총계"},
        {"name":"ev_ebitda", "patterns":["ev.*ebitda","ev_ebitda"], "direction":"negative", "formula":"기업가치 / EBITDA"},
        {"name":"fair_value_floor", "patterns":["fair_value_floor","floor","하단"], "direction":"positive", "formula":"보수적 배수 × 기준 이익 / 희석주식수"},
        {"name":"fair_value_ceiling", "patterns":["fair_value_ceiling","ceiling","상단"], "direction":"positive", "formula":"기준 배수 × 기준 이익 / 현재주식수"},
        {"name":"dilution_overhang", "patterns":["dilution","overhang","희석","잠재신주"], "direction":"negative", "formula":"잠재신주수 / 현재 발행주식수"},
    ],
    "liquidity": [
        {"name":"adv_20d", "patterns":["adv.*20","avg.*trading.*20","거래대금.*20"], "direction":"positive", "formula":"20일 평균 거래대금"},
        {"name":"adv_60d", "patterns":["adv.*60","거래대금.*60"], "direction":"positive", "formula":"60일 평균 거래대금"},
        {"name":"turnover", "patterns":["turnover","회전율"], "direction":"positive", "formula":"거래량 / 상장주식수"},
        {"name":"amihud_illiquidity", "patterns":["amihud","illiq"], "direction":"negative", "formula":"|수익률| / 거래대금"},
        {"name":"position_capacity", "patterns":["capacity","position_capacity","편입.*가능"], "direction":"positive", "formula":"ADV × 참여율 정책변수"},
        {"name":"liquidity_pressure", "patterns":["pressure","absorption","stress","소화.*압력"], "direction":"negative", "formula":"편입 규모 대비 유동성 소화 부담"},
    ],
    "market": [
        {"name":"momentum_1m", "patterns":["momentum.*1m","return.*1m","1m"], "direction":"positive", "formula":"최근 1개월 수익률"},
        {"name":"momentum_3m", "patterns":["momentum.*3m","return.*3m","3m"], "direction":"positive", "formula":"최근 3개월 수익률"},
        {"name":"momentum_6m", "patterns":["momentum.*6m","return.*6m","6m"], "direction":"positive", "formula":"최근 6개월 수익률"},
        {"name":"sector_relative", "patterns":["sector","sox","relative","peer"], "direction":"positive", "formula":"업종/벤치마크 대비 상대 모멘텀"},
        {"name":"attention_event", "patterns":["attention","news","sentiment","이벤트"], "direction":"mixed", "formula":"뉴스·관심도·수요 신호의 방향성"},
    ],
    "macro": [
        {"name":"interest_rate_regime", "patterns":["interest","rate","금리"], "direction":"negative", "formula":"금리 상승/하락 국면의 자금조달·할인율 영향"},
        {"name":"fx_regime", "patterns":["fx","exchange","usd","환율"], "direction":"mixed", "formula":"환율 변동의 매출·원가 민감도"},
        {"name":"credit_spread", "patterns":["spread","credit","신용스프레드"], "direction":"negative", "formula":"신용스프레드 확대 여부"},
        {"name":"semiconductor_cycle", "patterns":["semiconductor","sox","cycle","반도체"], "direction":"positive", "formula":"반도체 업황 사이클 proxy"},
        {"name":"macro_stress", "patterns":["stress","volatility","vix","vkospi"], "direction":"negative", "formula":"시장 스트레스·변동성 proxy"},
    ],
    "risk": [
        {"name":"audit_opinion", "patterns":["audit","opinion","감사의견","의견거절","부적정","한정"], "direction":"negative", "formula":"감사의견·감사보고서 리스크 이벤트"},
        {"name":"going_concern", "patterns":["going.*concern","계속기업"], "direction":"negative", "formula":"계속기업 불확실성 이벤트"},
        {"name":"litigation_sanction", "patterns":["litigation","lawsuit","sanction","소송","제재","과징금"], "direction":"negative", "formula":"소송·제재·분쟁 이벤트"},
        {"name":"unfaithful_disclosure", "patterns":["unfaithful","불성실"], "direction":"negative", "formula":"불성실공시 관련 이벤트"},
        {"name":"trading_halt_warning", "patterns":["trading.*halt","거래정지","관리종목","상장폐지"], "direction":"negative", "formula":"거래정지·관리종목·상장폐지 warning"},
        {"name":"restatement_correction", "patterns":["restatement","correction","정정","수정"], "direction":"negative", "formula":"공시 정정·재무제표 수정 이벤트"},
    ],
    "credit_collateral": [
        {"name":"pledged_assets", "patterns":["pledge","collateral","담보","질권"], "direction":"positive", "formula":"담보제공자산 또는 담보 관련 금액/근거"},
        {"name":"guarantees", "patterns":["guarantee","보증","지급보증"], "direction":"positive", "formula":"보증·지급보증·신용보강 근거"},
        {"name":"contingent_liabilities", "patterns":["contingent","commitment","우발","약정"], "direction":"negative", "formula":"우발채무·약정사항 위험 근거"},
        {"name":"collateral_coverage", "patterns":["coverage","cover","담보.*커버"], "direction":"positive", "formula":"담보가치 / 관련 채무"},
        {"name":"covenant_or_commitment_risk", "patterns":["covenant","commitment","약정","제한"], "direction":"negative", "formula":"약정·계약상 제한·의무 리스크"},
    ],
    "customer_contract": [
        {"name":"major_customer_dependency", "patterns":["major.*customer","customer.*concentration","주요.*고객","고객.*집중"], "direction":"negative", "formula":"상위 고객 매출 / 총매출"},
        {"name":"order_backlog", "patterns":["backlog","수주잔고"], "direction":"positive", "formula":"수주잔고 또는 계약잔액"},
        {"name":"supply_contract_signal", "patterns":["supply.*contract","단일판매","공급계약"], "direction":"positive", "formula":"공급계약 공시 및 계약금액/기간"},
        {"name":"receivable_collection_risk", "patterns":["receivable","allowance","매출채권","대손"], "direction":"negative", "formula":"매출채권 회전·대손충당금 proxy"},
        {"name":"commercialization_proof", "patterns":["commercialization","양산","채택","제품","매출전환"], "direction":"positive", "formula":"고객 채택·양산·제품 적용 근거"},
    ],
    "facility_leasing": [
        {"name":"capex_intensity", "patterns":["capex","유형자산.*취득","설비투자"], "direction":"positive", "formula":"CAPEX / 매출액 또는 유형자산 취득 proxy"},
        {"name":"ppe_asset_base", "patterns":["ppe","property","plant","equipment","유형자산"], "direction":"positive", "formula":"유형자산·설비자산 규모/증가 근거"},
        {"name":"lease_liability", "patterns":["lease","리스","사용권"], "direction":"mixed", "formula":"리스부채·사용권자산 근거"},
        {"name":"residual_value_proxy", "patterns":["residual","recover","재판매","회수","잔존"], "direction":"positive", "formula":"담보·회수·재판매 가능성 proxy"},
        {"name":"g2b_reference", "patterns":["g2b","나라장터","조달","입찰"], "direction":"positive", "formula":"외부 장비 가격·입찰 참조"},
    ],
    "tech": [
        {"name":"patent_activity", "patterns":["patent","application","registration","특허","출원","등록"], "direction":"positive", "formula":"특허 출원·등록·활성 포트폴리오 건수/비율"},
        {"name":"claim_scope", "patterns":["claim","청구항"], "direction":"positive", "formula":"청구항 수·청구항 범위 proxy"},
        {"name":"citation_influence", "patterns":["citation","인용"], "direction":"positive", "formula":"특허 인용 건수/특허당 평균 인용"},
        {"name":"family_extension", "patterns":["family","패밀리","global","해외"], "direction":"positive", "formula":"패밀리·해외 확장 건수/비율"},
        {"name":"commercialization_bridge", "patterns":["commercialization","bridge","양산","고객","제품","매출"], "direction":"positive", "formula":"기술→사업화 연결 근거"},
        {"name":"ip_right_status", "patterns":["legal","right","status","권리","존속","등록률"], "direction":"positive", "formula":"권리상태·존속·등록 안정성 proxy"},
    ],
}

AFFILIATE_SIGNAL_MODELS = {
    "전북은행": ["finance", "credit_collateral", "customer_contract", "risk"],
    "광주은행": ["finance", "credit_collateral", "customer_contract", "risk"],
    "JB우리캐피탈": ["facility_leasing", "finance", "credit_collateral", "risk"],
    "JB자산운용": ["liquidity", "market", "valuation", "risk"],
    "JB인베스트먼트": ["tech", "customer_contract", "valuation", "market", "risk"],
    "JB금융지주": ["jb_group_strategy", "finance", "risk", "market", "tech"],
}

HARD_GATE_KEYWORDS = [
    "의견거절", "부적정", "한정의견", "거래정지", "관리종목", "상장폐지", "불성실공시", "횡령", "배임", "영업정지",
    "adverse opinion", "disclaimer", "trading halt", "unfaithful disclosure", "embezzlement", "breach of trust", "delisting",
]

DMA_POSTERIOR_FORMULA = (
    "w_t,k = w_{t|t-1,k} * L_k(y_t|history) / sum_j w_{t|t-1,j} * L_j(y_t|history); "
    "w_{t+1|t,k} = w_{t|t,k}^alpha / sum_j w_{t|t,j}^alpha"
)

FORMULA_CATALOG_NOTE = "src/common/jb_agent_formula_catalog.py"


# =============================================================================
# JB-36 paper-grounded DMA 고도화 메모
# =============================================================================
# Compact Agent JSON에는 아래 paper names나 DMA 설명을 쓰지 않는다.
# 이 catalog는 산식/해석 기준을 코드 내부에서만 유지하기 위한 문서형 상수다.

PAPER_GROUNDED_COMPONENT_LOGIC = {
    "finance": {
        "basis": "Altman의 ratio-analysis + discriminant-analysis 관점: 수익성·유동성·지급능력·레버리지 비율은 단일 규칙이 아니라 결합 판단해야 한다.",
        "unit_policy": {"growth_margin_debt_liquidity": "%", "coverage_and_leverage_multiples": "배"},
        "outcome_targets": ["cash_flow_deterioration_flag", "credit_event_flag", "net_debt_ebitda_next", "interest_coverage_next"],
    },
    "liquidity": {
        "basis": "Amihud ILLIQ = 평균 |수익률| / 거래대금. 작은 값일수록 가격충격 비용이 낮고, ADV·turnover·capacity와 함께 집행 가능성을 본다.",
        "unit_policy": {"adv_capacity": "KRW", "turnover_momentum": "%", "amihud": "|수익률|/거래대금"},
        "outcome_targets": ["next_20d_slippage_proxy", "volume_dry_up_flag", "exit_pressure_flag"],
    },
    "risk": {
        "basis": "Karpoff-Lee-Martin: 재무왜곡·회계부정은 법적 벌금보다 평판·계약·자금조달 비용 손실이 크므로 hard-gate와 soft-risk를 분리한다.",
        "unit_policy": {"events": "건", "text_frequency": "회"},
        "outcome_targets": ["future_hard_gate_flag", "restatement_next_flag", "trading_halt_next_flag", "drawdown_after_risk_event"],
    },
    "credit_collateral": {
        "basis": "Rampini-Viswanathan: 담보가능 유형자산은 약속된 지급의 집행가능성과 자본구조를 제약한다. 금액·커버리지·약정위험을 분리한다.",
        "unit_policy": {"actual_amount": "KRW", "event_count": "건", "coverage": "%"},
        "outcome_targets": ["credit_enhancement_required_flag", "collateral_shortfall_flag", "contingent_liability_realized_flag"],
    },
    "customer_contract": {
        "basis": "Cohen-Frazzini: 공개된 고객-공급망 링크는 현금흐름 기대와 가격반응에 시차를 만들 수 있으므로 고객집중도·수주·매출채권을 함께 본다.",
        "unit_policy": {"customer_dependency": "%", "backlog_contract_amount": "KRW", "event_count": "건/회"},
        "outcome_targets": ["revenue_persistence_next", "receivable_deterioration_flag", "customer_shock_return_next"],
    },
    "facility_leasing": {
        "basis": "Eisfeldt-Rampini: 리스는 회수/재점유가 쉬워 secured lending보다 debt capacity가 클 수 있으나, 소유·통제 분리의 agency cost가 있다. Rampini-Viswanathan의 collateral constraint와 함께 본다.",
        "unit_policy": {"capex_ppe_lease": "KRW", "capex_intensity": "%", "repossession_residual_event": "건/회"},
        "outcome_targets": ["facility_approval_flag", "residual_value_shortfall_flag", "repossession_quality_flag"],
    },
    "tech": {
        "basis": "Hall-Jaffe-Trajtenberg: 단순 특허 수보다 citation intensity, R&D/asset, patents/R&D 등 지식스톡 proxy가 시장가치와 연결된다. 특허번호는 magnitude가 아니다.",
        "unit_policy": {"patent_claim_citation_family": "건", "right_status": "%", "commercialization_mentions": "회"},
        "outcome_targets": ["commercialization_event_next", "customer_contract_event_next", "citation_growth_next", "revenue_conversion_next"],
    },
    "jb_business": {
        "basis": "각 계열사 라우팅은 후보모델이며, 실제 배정·승인·조건·사후 리스크가 쌓인 뒤 posterior weight로 갱신한다. hard-gate는 평균하지 않는다.",
        "unit_policy": {"decision": "label", "conditions": "건", "risk_event": "건"},
        "outcome_targets": ["actual_affiliate_assignment", "actual_committee_decision", "condition_count", "post_decision_risk_event"],
    },
}

POSTERIOR_DMA_HISTORY_FILES = {
    "agent_signal_export": "data/반도체/_sector_common/evaluation/agent_signal_export.csv",
    "agent_outcome_history": "data/반도체/_sector_common/evaluation/agent_outcome_history.csv",
    "affiliate_outcome_history": "data/반도체/_sector_common/evaluation/affiliate_outcome_history.csv",
    "posterior_weights": "data/반도체/_sector_common/evaluation/dma_posterior_weights.json",
}
