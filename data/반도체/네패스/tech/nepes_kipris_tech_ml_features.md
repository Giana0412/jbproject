# 네패스 KIPRIS Tech ML Features

## 1. Source
- source_csv: `data\반도체\네패스\tech\nepes_kipris_patents_normalized.csv`
- enriched_csv: `data\반도체\네패스\tech\nepes_kipris_tech_ml_enriched.csv`
- generated_at: 2026-05-12T05:24:10

## 2. Core Counts
- total_patents: 420
- registered_patents_estimated: 310
- alive_patents_estimated: 291
- recent_5y_application_patents: 108
- h01l_core_patents: 6
- semiconductor_related_ipc_patents: 241
- ipc_subclass_count: 65
- tech_keyword_match_total: 851

## 3. Core Rates
- registration_rate_estimated: 0.7381
- alive_rate_among_registered_estimated: 0.9387
- recent_5y_application_rate: 0.2571
- h01l_core_rate: 0.0143
- semiconductor_related_ipc_rate: 0.5738

## 4. Year Features
- application_year_range: 1998 ~ 2025
- application_year_span: 28

## 5. Scores
- legal_stability_score_estimated: 81.67
- portfolio_momentum_score: 74.0
- ip_technology_fit_score: 65.37
- kipris_tech_ml_score: 74.48

## 6. Tech-to-Value Bridge Adjustment
- bridge_signal: IP_QUALITY_POSITIVE
- bridge_adjustment_points: 2.0
- usage_rule: Add this as a conservative KIPRIS/IP feature adjustment to Tech-to-Value Bridge, but do not treat it as direct commercialization evidence.

## 7. Top IPC Subclass
- H10W: 159
- H10B: 25
- H01M: 25
- G06F: 24
- H10P: 14
- C09D: 13
- G02F: 12
- C09K: 10
- C09J: 8
- H10H: 7
- F21V: 6
- C07F: 6
- G03F: 5
- H05K: 5
- B32B: 4

## 8. Cautions
- final_disposal is not present in the source CSV, so legal status is estimated from register_status/register_number/register_date.
- register_date appears unavailable or unparsable in the current source, so registration year range should not be overclaimed.
- KIPRIS/IP score supports technology defensibility, but customer adoption, mass production, sales conversion, and FCF conversion must be verified separately.
