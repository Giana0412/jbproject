# Liquidity Agent Packet - 코아시아

- Status: `LIQUIDITY_AGENT_READY`
- Domain label: `critical`
- Domain signal: `-0.9`
- Ticker: `045970`
- Field: `반도체`

## Summary
코아시아의 Liquidity Agent 판단은 critical입니다. 20일 평균 거래대금은 7.3억원, 20일 참여율 기준 편입 가능 금액은 3,650.8만원, 유동성 소화 압력지수는 62.19입니다. Universe percentile은 확인 필요입니다.

## Key Findings
- Liquidity Intake와 universe rank 기반 유동성 지표가 Agent packet으로 변환되었습니다.

## Key Risks
- 유동성 소화 압력지수 62.19로 단기 편입 부담을 점검해야 합니다.
- 최근 ADV가 장기 ADV 대비 급감한 liquidity stress 신호가 있습니다.
- 시총 1% 편입을 5% 참여율로 소화하는 데 약 28.4거래일이 필요합니다.
- 20일 ADV 기반 편입 가능 금액이 시가총액 대비 0.035%로 낮습니다.

## Metric Snapshots
### liquidity_depth
- Missing: `False`
- Formula: `ADV20, ADV60, avg_volume, turnover_20d`
- Interpretation: 거래대금·거래량·회전율 기반 시장 진입/청산 가능성
```json
{
  "adv_20d_krw": 730163191.5,
  "adv_60d_krw": 1088553134.5833333,
  "latest_volume": 134651,
  "avg_volume_20d": 166122.1,
  "avg_volume_60d": 212739.05,
  "turnover_20d": 0.006312858931959246
}
```
### market_accessibility
- Missing: `False`
- Formula: `market_cap, listed_shares, market, ticker, beta`
- Interpretation: 상장시장·시가총액·상장주식수 기반 편입 가능성
```json
{
  "latest_market_cap_krw": 103680611440.0,
  "market": "KOSDAQ",
  "ticker": "045970",
  "latest_shares_outstanding": 26314876,
  "beta": 1.2278096853434566
}
```
### spread_cost_proxy
- Missing: `False`
- Formula: `mean((high-low)/close)`
- Interpretation: 값이 클수록 일중 가격폭과 체결비용 proxy가 높음
```json
{
  "spread_proxy_20d": 0.09243583049531642,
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
  "adv20_capacity_krw": 36508159.575,
  "adv60_capacity_krw": 54427656.729166664,
  "capacity_to_market_cap_20d": 0.0003521213760986285
}
```
### liquidity_absorption
- Missing: `False`
- Formula: `volatility_adjusted_capacity, days_to_trade_1pct_market_cap, pressure_index`
- Interpretation: 거래대금·변동성·스프레드 기반 유동성 소화 가능성
```json
{
  "volatility_adjusted_capacity_20d_krw": 36508159.575,
  "days_to_trade_1pct_market_cap_at_adv20_limit": 28.399298306726543,
  "pressure_index": 62.1913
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
  "amihud_illiquidity_1y": 0.08677336193786626,
  "amihud_illiquidity_full_period": 0.08677336193786626,
  "liquidity_stress_flag": true,
  "liquidity_stress_level": "stress",
  "liquidity_stress_adv20_to_adv120_ratio": 0.44200315952631375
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
- `liquidity.cl.adv20`: 20일 평균 거래대금은 7.3억원입니다.
- `liquidity.cl.position_capacity`: 20일 ADV와 내부 참여율 기준 편입 가능 금액은 3,650.8만원입니다.
- `liquidity.cl.absorption_pressure`: 유동성 소화 압력지수는 62.19입니다.

## Evidences
- `liquidity.ev.intake_manifest`: data/반도체/코아시아/liquidity/intake/liquidity_intake_manifest.json (local_json)
- `liquidity.ev.raw_json`: C:\Agent_6.9\data\반도체\코아시아\liquidity\intake\liquidity_raw.json (local_json)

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
