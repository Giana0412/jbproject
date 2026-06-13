# Liquidity Agent Packet - 두산테스나

- Status: `LIQUIDITY_AGENT_READY`
- Domain label: `caution`
- Domain signal: `-0.45`
- Ticker: `131970`
- Field: `반도체`

## Summary
두산테스나의 Liquidity Agent 판단은 caution입니다. 20일 평균 거래대금은 707.7억원, 20일 참여율 기준 편입 가능 금액은 35.4억원, 유동성 소화 압력지수는 60.76입니다. Universe percentile은 확인 필요입니다.

## Key Findings
- Liquidity Intake와 universe rank 기반 유동성 지표가 Agent packet으로 변환되었습니다.

## Key Risks
- 유동성 소화 압력지수 60.76로 단기 편입 부담을 점검해야 합니다.

## Metric Snapshots
### liquidity_depth
- Missing: `False`
- Formula: `ADV20, ADV60, avg_volume, turnover_20d`
- Interpretation: 거래대금·거래량·회전율 기반 시장 진입/청산 가능성
```json
{
  "adv_20d_krw": 70771544555.0,
  "adv_60d_krw": 61641453628.333336,
  "latest_volume": 742371,
  "avg_volume_20d": 443274.9,
  "avg_volume_60d": 492782.8333333333,
  "turnover_20d": 0.022935242997473307
}
```
### market_accessibility
- Missing: `False`
- Formula: `market_cap, listed_shares, market, ticker, beta`
- Interpretation: 상장시장·시가총액·상장주식수 기반 편입 가능성
```json
{
  "latest_market_cap_krw": 3382266650000.0,
  "market": "KOSDAQ",
  "ticker": "131970",
  "latest_shares_outstanding": 19327238,
  "beta": 1.0844098483480529
}
```
### spread_cost_proxy
- Missing: `False`
- Formula: `mean((high-low)/close)`
- Interpretation: 값이 클수록 일중 가격폭과 체결비용 proxy가 높음
```json
{
  "spread_proxy_20d": 0.10443967187364449,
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
  "adv20_capacity_krw": 3538577227.75,
  "adv60_capacity_krw": 3082072681.416667,
  "capacity_to_market_cap_20d": 0.001046214741155905
}
```
### liquidity_absorption
- Missing: `False`
- Formula: `volatility_adjusted_capacity, days_to_trade_1pct_market_cap, pressure_index`
- Interpretation: 거래대금·변동성·스프레드 기반 유동성 소화 가능성
```json
{
  "volatility_adjusted_capacity_20d_krw": 3538577227.75,
  "days_to_trade_1pct_market_cap_at_adv20_limit": 9.55826715742081,
  "pressure_index": 60.755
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
  "amihud_illiquidity_1y": 0.0008735721941294063,
  "amihud_illiquidity_full_period": 0.0008735721941294063,
  "liquidity_stress_flag": false,
  "liquidity_stress_level": "normal",
  "liquidity_stress_adv20_to_adv120_ratio": 1.702573317396902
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
- `liquidity.cl.adv20`: 20일 평균 거래대금은 707.7억원입니다.
- `liquidity.cl.position_capacity`: 20일 ADV와 내부 참여율 기준 편입 가능 금액은 35.4억원입니다.
- `liquidity.cl.absorption_pressure`: 유동성 소화 압력지수는 60.76입니다.

## Evidences
- `liquidity.ev.intake_manifest`: data/반도체/두산테스나/liquidity/intake/liquidity_intake_manifest.json (local_json)
- `liquidity.ev.raw_json`: C:\Agent_6.9\data\반도체\두산테스나\liquidity\intake\liquidity_raw.json (local_json)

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
