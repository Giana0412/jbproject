# 원익머트리얼즈 KIPRIS Tech ML Features

## 1. Source
- source_csv: `data\반도체\원익머트리얼즈\tech\wonik_materials_kipris_patents_normalized.csv`
- enriched_csv: `data\반도체\원익머트리얼즈\tech\wonik_materials_kipris_tech_ml_enriched.csv`
- generated_at: 2026-05-20T05:51:49

## 2. Core Counts
- total_patents: 0
- registered_patents_estimated: 0
- alive_patents_estimated: 0
- recent_5y_application_patents: 0
- h01l_core_patents: 0
- semiconductor_related_ipc_patents: 0
- ipc_subclass_count: 0
- tech_keyword_match_total: 0

## 3. Core Rates
- registration_rate_estimated: None
- alive_rate_among_registered_estimated: None
- recent_5y_application_rate: None
- h01l_core_rate: None
- semiconductor_related_ipc_rate: None

## 4. Year Features
- application_year_range: None ~ None
- application_year_span: None

## 5. Scores
- legal_stability_score_estimated: 10.0
- portfolio_momentum_score: 0.0
- ip_technology_fit_score: 0.0
- kipris_tech_ml_score: 4.0

## 6. Tech-to-Value Bridge Adjustment
- bridge_signal: IP_QUALITY_WEAK
- bridge_adjustment_points: -2.0
- usage_rule: Add this as a conservative KIPRIS/IP feature adjustment to Tech-to-Value Bridge, but do not treat it as direct commercialization evidence.

## 7. Top IPC Subclass

## 8. Cautions
- final_disposal is not present in the source CSV, so legal status is estimated from register_status/register_number/register_date.
- register_date appears unavailable or unparsable in the current source, so registration year range should not be overclaimed.
- KIPRIS/IP score supports technology defensibility, but customer adoption, mass production, sales conversion, and FCF conversion must be verified separately.
