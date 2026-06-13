# Liquidity Agent Packet - 넥스틴

- Status: `LIQUIDITY_AGENT_READY`
- Domain label: `caution`
- Domain signal: `-0.45`
- Ticker: `348210`
- Field: `반도체`

## Summary
넥스틴의 Liquidity Agent 판단은 caution입니다. 20일 평균 거래대금은 86.3억원, 20일 참여율 기준 편입 가능 금액은 4.3억원, 유동성 소화 압력지수는 59.89입니다. Universe percentile은 확인 필요입니다.

## Key Findings
- Liquidity Intake와 universe rank 기반 유동성 지표가 Agent packet으로 변환되었습니다.

## Key Risks
- 유동성 소화 압력지수 59.89로 단기 편입 부담을 점검해야 합니다.

## Metric Snapshots
### liquidity_depth
- Missing: `False`
- Formula: `ADV20, ADV60, avg_volume, turnover_20d`
- Interpretation: 거래대금·거래량·회전율 기반 시장 진입/청산 가능성
```json
{
  "adv_20d_krw": 8633957295.0,
  "adv_60d_krw": 7049459023.333333,
  "latest_volume": 165401,
  "avg_volume_20d": 134739.5,
  "avg_volume_60d": 101903.31666666667,
  "turnover_20d": 0.012860497823566946
}
```
### market_accessibility
- Missing: `False`
- Formula: `market_cap, listed_shares, market, ticker, beta`
- Interpretation: 상장시장·시가총액·상장주식수 기반 편입 가능성
```json
{
  "latest_market_cap_krw": 643288107000.0,
  "market": "KOSDAQ",
  "ticker": "348210",
  "latest_shares_outstanding": 10477005,
  "beta": 1.1657769914581517
}
```
### spread_cost_proxy
- Missing: `False`
- Formula: `mean((high-low)/close)`
- Interpretation: 값이 클수록 일중 가격폭과 체결비용 proxy가 높음
```json
{
  "spread_proxy_20d": 0.09200183039732462,
  "spread_proxy_60d": null,
  "spread_proxy_120d": null
}
```
### position_capacity
- Missing: `False`
- Formula: `ADV × participation_rate`
- Interpretation: 내부 참여율 기준 편입 가능 금액과 시총 대비 비중
```json
{
  "participation_rate": 0.05,
  "adv20_capacity_krw": 431697864.75,
  "adv60_capacity_krw": 352472951.1666667,
  "capacity_to_market_cap_20d": 0.0006710801273215517
}
```
### liquidity_absorption
- Missing: `False`
- Formula: `volatility_adjusted_capacity, days_to_trade_1pct_market_cap, pressure_index`
- Interpretation: 거래대금·변동성·스프레드 기반 유동성 소화 가능성
```json
{
  "volatility_adjusted_capacity_20d_krw": 431697864.75,
  "days_to_trade_1pct_market_cap_at_adv20_limit": 14.901350215677665,
  "pressure_index": 59.8904
}
```
### literature_liquidity
- Missing: `False`
- Formula: `zero-return, zero-volume, Liu-style, Amihud, liquidity stress`
- Interpretation: 논문 기반 비유동성·거래부재·stress proxy
```json
{
  "zero_return_ratio_1y": 0.0,
  "zero_volume_ratio_1y": 0.0,
  "liu_liquidity_measure_1y": null,
  "amihud_illiquidity_120d": null,
  "amihud_illiquidity_1y": 0.006912005783830931,
  "amihud_illiquidity_full_period": 0.006912005783830931,
  "liquidity_stress_flag": false,
  "liquidity_stress_level": "normal",
  "liquidity_stress_adv20_to_adv120_ratio": 1.1139283669226783
}
```
### universe_rank
- Missing: `True`
- Formula: `universe-level percentile/rank`
- Interpretation: 후보군 내 상대적 편입 용이성
```json
{
  "liquidity_composite_rank": null,
  "liquidity_composite_percentile": null,
  "adv_20d_krw_percentile": null,
  "position_capacity_20d_krw_percentile": null,
  "amihud_illiquidity_1y_quality_percentile": null,
  "zero_return_ratio_1y_quality_percentile": null,
  "zero_volume_ratio_1y_quality_percentile": null,
  "liu_liquidity_measure_1y_quality_percentile": null,
  "liquidity_absorption_pressure_index_quality_percentile": null,
  "rank_source": null
}
```

## Claims
- `liquidity.cl.adv20`: 20일 평균 거래대금은 86.3억원입니다.
- `liquidity.cl.position_capacity`: 20일 ADV와 내부 참여율 기준 편입 가능 금액은 4.3억원입니다.
- `liquidity.cl.absorption_pressure`: 유동성 소화 압력지수는 59.89입니다.

## Evidences
- `liquidity.ev.intake_manifest`: data/반도체/넥스틴/liquidity/intake/liquidity_intake_manifest.json (local_json)
- `liquidity.ev.raw_json`: C:\Agent_6.9\data\반도체\넥스틴\liquidity\intake\liquidity_raw.json (local_json)

## DMA Inputs
```json
{
  "data_coverage": 0.9231,
  "source_authority_score": 0.78,
  "recency_score": 1.0,
  "conflict_count": 0,
  "missing_critical_count": 1
}
```
