# Market Agent Packet - 제주반도체

- status: `READY_WITH_MARKET_INTAKE`
- company_dir: `jeju_semicon`
- stock_code: `080220`
- as_of: `2026-06-12`
- domain_label: `positive`
- domain_signal: `0.37`

## Summary
제주반도체 Market Agent는 2026-06-12 기준 Market Intake를 읽어 가격 모멘텀, peer/SOX 상대성과, 시장민감도, lead-lag, price-attention proxy를 평가했습니다. domain_label=positive, domain_signal=0.3700입니다. 3개월 수익률은 135.9033%, peer 대비 상대수익률은 145.3841%p, SOX 대비 상대수익률은 None%p입니다. 이는 최종 계열사 decision_removed/decision_removed 또는 투자추천이 아니라 Auditor와 Chair에 전달되는 Market 도메인 신호입니다.

## Domain components
| component | status | signal |
|---|---:|---:|
| price_momentum_signal | strong_positive | 0.15 |
| relative_sector_momentum_signal | outperform | 0.18 |
| market_sensitivity_signal | interpretable_market_sensitivity | 0.09 |
| lead_lag_signal | positive_lag_response | 0.05 |
| sentiment_overheating_signal | attention_limited_overheating_candidate | -0.1 |

## Key findings
- 3개월 가격 모멘텀이 강한 양(+)의 시장 반응을 보입니다.
- 최근 1개월을 제외한 12개월 모멘텀이 양호합니다.
- 반도체 peer basket 대비 3개월 상대성과가 강합니다.
- 반도체 peer index와의 동조성이 충분해 시장 반응 해석 가능성이 높습니다.
- 대형/시장그룹 선행수익률 대비 기업 후행 반응이 상대적으로 양호합니다.

## Key risks
- close-price-only 수익률이 크므로 가격조정/권리락/무상증자 여부를 수동 확인해야 합니다.
- SOX 상대성과는 local SOX CSV 부재 또는 관측치 부족 시 null일 수 있습니다.
- SOX beta는 local SOX CSV 부재 또는 관측치 부족 시 null일 수 있습니다.
- 강한 가격 모멘텀 대비 attention source가 제한되어 과열 후보로 남깁니다.

## Required follow-ups
- 가격 모멘텀이 큰 기업은 액면분할·무상증자·권리락·가격조정 여부를 수동 확인합니다.

## Data gaps
- `가격조정 여부 미검증: corporate_action_review_recommended=true`
- `SOX 외부지수 CSV 미사용 또는 관측치 부족`

## Metric snapshots
| metric | value | unit | period | missing | interpretation |
|---|---:|---|---|---:|---|
| price_momentum_signal | 0.15 | signal | 2026-06-12 | False | strong_positive |
| relative_sector_momentum_signal | 0.18 | signal | 2026-06-12 | False | outperform |
| market_sensitivity_signal | 0.09 | signal | 252 trading days | False | interpretable_market_sensitivity |
| lead_lag_signal | 0.05 | signal | 2026-06-12 | False | positive_lag_response |
| sentiment_overheating_signal | -0.1 | signal | 2026-06-12 | False | attention_limited_overheating_candidate |

## Scope exclusions
- `liquidity_capacity`: excluded; owned by Liquidity Agent
- `risk_events`: excluded; owned by Risk Agent
- `customer_contracts`: excluded; owned by Customer Contract Agent
- `financial_statement_stability`: excluded; owned by Finance Agent
- `valuation`: excluded; owned by Valuation Agent
- `technology_ip`: excluded; owned by Tech/IP Agent
- `macro_raw_indicators`: excluded; owned by Macro Agent
- `volatility_downside_risk`: excluded by user request; Finance-side scope
