from __future__ import annotations

"""DMA realized-outcome target definitions for JB Future Deal Screening AI.

Important separation used by the backtest/evaluation layer:
- domain_signal/component_signal: Agent가 기준일(signal_date/data_cut_off)에 낸 예측·판단 값
- target_value: 그 기준일 이후 실제로 관측된 사후 결과값

This module is imported by evaluation scripts only. Compact Agent JSON outputs must
not embed methodology text, paper names, or references.
"""

AGENTS = [
    "finance",
    "valuation",
    "liquidity",
    "market",
    "macro",
    "risk",
    "credit_collateral",
    "customer_contract",
    "facility_leasing",
    "tech",
    "jb_business",
]

DMA_CORE = {
    "posterior_update": "w_tk = prior_tk * predictive_likelihood_tk / sum_j(prior_tj * predictive_likelihood_tj)",
    "forgetting_update": "prior_next_k = posterior_tk ** alpha / sum_j(posterior_tj ** alpha)",
    "default_alpha": 0.99,
    "occam_floor_ratio": 0.05,
    "notes": [
        "Posterior weights are updated only after realized target_value observations exist.",
        "When target_value is blank, equal prior/prior-like weights are expected behavior.",
        "Hard-gate events should remain constraints and should not be averaged away by posterior weights.",
    ],
}

# Canonical realized targets requested for the JB contest backtest.
# direction: +1 means higher target_value is favorable, -1 means higher target_value is unfavorable.
TARGET_SPECS: dict[str, dict[str, object]] = {
    # Finance
    "cash_flow_deterioration_flag": {"unit": "0/1", "direction": -1, "horizon": "next_disclosure"},
    "interest_coverage_next": {"unit": "배", "direction": 1, "horizon": "next_disclosure"},
    "net_debt_ebitda_next": {"unit": "배", "direction": -1, "horizon": "next_disclosure"},
    # Valuation
    "next_60d_excess_return": {"unit": "%", "direction": 1, "horizon": "60_trading_days"},
    "max_drawdown_60d": {"unit": "%", "direction": -1, "horizon": "60_trading_days"},
    # Liquidity
    "next_20d_slippage_proxy": {"unit": "%", "direction": -1, "horizon": "20_trading_days"},
    "volume_dry_up_flag": {"unit": "0/1", "direction": -1, "horizon": "20_trading_days"},
    # Market
    "next_20d_excess_return": {"unit": "%", "direction": 1, "horizon": "20_trading_days"},
    "regime_reversal_flag": {"unit": "0/1", "direction": -1, "horizon": "20_trading_days"},
    # Macro, kept for the 11-Agent pipeline. These are calculated when enough market proxy data exists.
    "sector_return_next": {"unit": "%", "direction": 1, "horizon": "60_trading_days"},
    "fx_sensitive_return_next": {"unit": "%", "direction": 1, "horizon": "60_trading_days"},
    "credit_spread_change_next": {"unit": "bp", "direction": -1, "horizon": "next_macro_window"},
    "macro_stress_event_flag": {"unit": "0/1", "direction": -1, "horizon": "next_macro_window"},
    # Risk
    "future_hard_gate_flag": {"unit": "0/1", "direction": -1, "horizon": "next_disclosure_or_60d"},
    "restatement_next_flag": {"unit": "0/1", "direction": -1, "horizon": "next_disclosure_or_90d"},
    # Customer Contract
    "revenue_persistence_next": {"unit": "%", "direction": 1, "horizon": "next_disclosure"},
    "receivable_deterioration_flag": {"unit": "0/1", "direction": -1, "horizon": "next_disclosure"},
    # Credit / Collateral
    "credit_enhancement_required_flag": {"unit": "0/1", "direction": -1, "horizon": "actual_review"},
    "collateral_shortfall_flag": {"unit": "0/1", "direction": -1, "horizon": "actual_review"},
    "debt_ratio_deterioration_flag": {"unit": "0/1", "direction": -1, "horizon": "next_disclosure_proxy"},
    "collateral_proxy_shortfall_flag": {"unit": "0/1", "direction": -1, "horizon": "next_disclosure_proxy"},
    # Facility Leasing
    "facility_approval_flag": {"unit": "0/1", "direction": 1, "horizon": "actual_review"},
    "residual_value_shortfall_flag": {"unit": "0/1", "direction": -1, "horizon": "actual_review"},
    "capex_execution_next": {"unit": "%", "direction": 1, "horizon": "next_disclosure_proxy"},
    "residual_value_shortfall_proxy": {"unit": "0/1", "direction": -1, "horizon": "next_disclosure_proxy"},
    # Tech
    "commercialization_event_next": {"unit": "건", "direction": 1, "horizon": "next_disclosure_or_180d"},
    "citation_growth_next": {"unit": "%", "direction": 1, "horizon": "next_patent_window"},
    # JB Business
    "actual_committee_decision": {"unit": "0/1", "direction": 1, "horizon": "actual_review"},
    "condition_count": {"unit": "건", "direction": -1, "horizon": "actual_review"},
    "simulated_committee_decision": {"unit": "0/1", "direction": 1, "horizon": "post_signal_proxy"},
    "condition_count_proxy": {"unit": "건", "direction": -1, "horizon": "post_signal_proxy"},
    # Affiliate-level extra targets used by the router/final fit history.
    "actual_affiliate_assignment": {"unit": "0/1", "direction": 1, "horizon": "actual_review"},
    "post_decision_risk_event": {"unit": "0/1", "direction": -1, "horizon": "after_review"},
    "deal_success_flag": {"unit": "0/1", "direction": 1, "horizon": "after_review"},
    "group_exposure_flag": {"unit": "0/1", "direction": -1, "horizon": "after_review"},
}

AGENT_OUTCOME_TARGETS: dict[str, dict[str, object]] = {
    "finance": {
        "targets": ["cash_flow_deterioration_flag", "interest_coverage_next", "net_debt_ebitda_next"],
        "good_when": "현금흐름 악화가 없고, 다음 공시 기준 이자보상배율은 높으며, 순차입금/EBITDA는 낮을수록 좋다.",
    },
    "valuation": {
        "targets": ["next_60d_excess_return", "max_drawdown_60d"],
        "good_when": "이후 60거래일 초과수익률이 높고, 최대하락폭은 작을수록 좋다.",
    },
    "liquidity": {
        "targets": ["next_20d_slippage_proxy", "volume_dry_up_flag"],
        "good_when": "이후 20거래일 가격충격/슬리피지와 거래대금 급감이 낮을수록 좋다.",
    },
    "market": {
        "targets": ["next_20d_excess_return", "regime_reversal_flag"],
        "good_when": "이후 20거래일 초과수익률이 높고, 급반전이 없을수록 좋다.",
    },
    "macro": {
        "targets": ["sector_return_next", "fx_sensitive_return_next", "credit_spread_change_next", "macro_stress_event_flag"],
        "good_when": "거시 신호가 이후 업종/민감도 수익률과 스트레스 발생을 잘 설명할수록 좋다.",
    },
    "risk": {
        "targets": ["future_hard_gate_flag", "restatement_next_flag"],
        "good_when": "위험 신호가 이후 하드게이트 또는 정정공시 발생을 잘 설명할수록 좋다. 단, 하드게이트는 별도 제약으로 유지한다.",
    },
    "credit_collateral": {
        "targets": ["debt_ratio_deterioration_flag", "collateral_proxy_shortfall_flag"],
        "good_when": "다음 공시의 부채비율 악화와 담보부족 proxy를 잘 설명할수록 좋다. 실제 담보·보증 요구는 수동 target으로 별도 보존한다.",
    },
    "customer_contract": {
        "targets": ["revenue_persistence_next", "receivable_deterioration_flag"],
        "good_when": "다음 공시의 매출 지속성과 매출채권 악화를 잘 설명할수록 좋다.",
    },
    "facility_leasing": {
        "targets": ["capex_execution_next", "residual_value_shortfall_proxy"],
        "good_when": "다음 공시의 CAPEX 집행률과 잔존가치 부족 proxy를 잘 설명할수록 좋다. 실제 설비금융 승인 여부는 수동 target으로 별도 보존한다.",
    },
    "tech": {
        "targets": ["commercialization_event_next", "citation_growth_next"],
        "good_when": "양산·PoC·제품 적용 이벤트와 특허 인용 증가를 잘 설명할수록 좋다.",
    },
    "jb_business": {
        "targets": ["simulated_committee_decision", "condition_count_proxy"],
        "good_when": "사후 proxy 기반 simulated decision과 조건 개수 proxy를 잘 설명할수록 좋다. 실제 심사결과는 수동 target으로 별도 보존한다.",
    },
}

AFFILIATE_OUTCOME_TARGETS: dict[str, list[str]] = {
    "전북은행": ["actual_committee_decision", "condition_count"],
    "광주은행": ["actual_committee_decision", "condition_count"],
    "JB우리캐피탈": ["facility_approval_flag", "residual_value_shortfall_flag", "condition_count"],
    "JB자산운용": ["next_60d_excess_return", "volume_dry_up_flag", "max_drawdown_60d"],
    "JB인베스트먼트": ["commercialization_event_next", "deal_success_flag"],
    "JB금융지주": ["actual_affiliate_assignment", "post_decision_risk_event", "group_exposure_flag"],
}

CANONICAL_OUTPUT_UNITS = {
    "percent": "%",
    "multiple": "배",
    "money": "KRW",
    "per_share": "원/주",
    "count": "건",
    "text_frequency": "회",
    "spread": "bp",
    "index": "index",
    "amihud": "|수익률|/거래대금",
}

FORBIDDEN_OUTPUT_TOKENS = [
    "schema_version",
    "runtime",
    "references",
    "method_references",
    "paper_basis",
    "domain_signal_meaning",
    "formula_catalog_file",
    "N/A",
    "null",
    "numeric_or_mentions",
    "KRW_or_ratio",
    "count_or_ratio",
    "관찰치",
    "방향 신호 산정",
    "DMA 평균",
]


def target_unit_for_name(target_name: str) -> str:
    spec = TARGET_SPECS.get(str(target_name or ""), {})
    return str(spec.get("unit") or "표준화수치")


def target_direction_for_name(target_name: str) -> str:
    spec = TARGET_SPECS.get(str(target_name or ""), {})
    direction = spec.get("direction", 1)
    try:
        return "-1" if float(direction) < 0 else "1"
    except Exception:
        return "1"


def target_horizon_for_name(target_name: str) -> str:
    spec = TARGET_SPECS.get(str(target_name or ""), {})
    return str(spec.get("horizon") or "")
