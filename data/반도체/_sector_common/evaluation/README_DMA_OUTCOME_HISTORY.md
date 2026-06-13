# JB DMA outcome history

이 폴더는 Agent 결과 JSON에 논문명·DMA 설명을 넣지 않고, 별도 평가 단계에서 posterior weight를 계산하기 위한 공간입니다.
Agent 결과는 예측/판단이고, outcome history의 target_value는 그 이후 실제로 발생한 사후성과입니다.

## 파일 역할
- agent_signal_export.csv: 30개 기업 × 11개 Agent JSON에서 추출한 domain/component signal. 자동 생성 파일입니다.
- agent_outcome_history_template.csv: signal export를 기반으로 생성한 사후성과 입력용 골격입니다. target_value만 나중에 채우면 됩니다.
- agent_outcome_history.csv: 실제로 사용되는 사후성과 history입니다. 기존 파일이 있으면 자동으로 덮어쓰지 않습니다.
- affiliate_outcome_history_template.csv / affiliate_outcome_history.csv: JB 계열사 라우팅 사후성과용 파일입니다.
- dma_posterior_weights.json/csv: target_value가 채워진 history가 있을 때 posterior weight가 계산됩니다. 없으면 prior 상태를 유지합니다.

## target_value 입력 원칙
- target_value에는 원천 금액 자체가 아니라 예측 이후 실제 결과를 입력합니다.
- 원화 금액은 가능하면 비율·변화율·0/1 flag로 변환합니다. 예: 매출채권 49억 원이 아니라 매출채권/매출액 23.5%, 대손충당금 증가 flag 1.
- target_direction=1은 값이 클수록 좋은 결과, -1은 값이 클수록 나쁜 결과입니다.
- hard-gate는 posterior weight로 평균내지 않고 별도 constraint로 유지합니다.

## Agent별 권장 target
- finance: cash_flow_deterioration_flag, credit_event_flag, net_debt_ebitda_next, interest_coverage_next
- valuation: next_60d_excess_return, next_120d_excess_return, max_drawdown_60d, valuation_range_hit_flag
- liquidity: next_20d_slippage_proxy, volume_dry_up_flag, exit_pressure_flag, max_drawdown_during_rebalance
- market: next_20d_excess_return, next_60d_excess_return, sector_relative_return_next, regime_reversal_flag
- macro: sector_return_next, fx_sensitive_return_next, credit_spread_change_next, macro_stress_event_flag
- risk: future_hard_gate_flag, restatement_next_flag, trading_halt_next_flag, drawdown_after_risk_event
- credit_collateral: credit_enhancement_required_flag, collateral_shortfall_flag, contingent_liability_realized_flag, condition_count
- customer_contract: revenue_persistence_next, receivable_deterioration_flag, contract_cancellation_flag, customer_shock_return_next
- facility_leasing: facility_approval_flag, residual_value_shortfall_flag, repossession_quality_flag, lease_capacity_used_next
- tech: commercialization_event_next, customer_contract_event_next, citation_growth_next, revenue_conversion_next
- jb_business: actual_affiliate_assignment, actual_committee_decision, condition_count, post_decision_risk_event, deal_success_flag

## 계열사별 권장 target
- 전북은행: actual_committee_decision, credit_event_flag, condition_count
- 광주은행: actual_committee_decision, credit_event_flag, condition_count
- JB우리캐피탈: facility_approval_flag, residual_value_shortfall_flag, condition_count
- JB자산운용: next_60d_excess_return, volume_dry_up_flag, max_drawdown_60d
- JB인베스트먼트: commercialization_event_next, deal_success_flag, exit_followup_flag
- JB금융지주: actual_affiliate_assignment, post_decision_risk_event, group_exposure_flag
