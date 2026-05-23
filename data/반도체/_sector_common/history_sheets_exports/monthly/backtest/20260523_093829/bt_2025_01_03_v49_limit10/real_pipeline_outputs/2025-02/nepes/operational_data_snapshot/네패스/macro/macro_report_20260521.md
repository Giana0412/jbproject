# 📊 매크로 분석 리포트 (반도체 딥테크 섹터)

## 📘 지표 설명

### 🔢 점수 Score
- 매크로 환경을 종합한 점수입니다.
- 양수는 위험자산에 우호적, 음수는 위험자산에 비우호적입니다.

| 점수 구간 | 의미 |
|---|---|
| +4 이상 | 강한 매수 환경 |
| +2 ~ +3 | 매수 우위 |
| -1 ~ +1 | 중립 |
| -2 ~ -3 | 매도 우위 |
| -4 이하 | 강한 매도 환경 |

### ⚠️ 위험도 Risk Level

| 위험도 | 의미 |
|---|---|
| LOW | 매우 안정 |
| MEDIUM_LOW | 비교적 안정 |
| NEUTRAL | 중립 / 방향성 불확실 |
| MEDIUM_HIGH | 리스크 증가 |
| HIGH | 매우 위험 |

### 🎯 신뢰도 Confidence
- 0에 가까울수록 불확실, 1에 가까울수록 확신이 강합니다.
- 데이터 커버리지가 낮으면 penalty가 적용됩니다.

| 신뢰도 | 의미 |
|---|---|
| 0.7 이상 | 높은 신뢰 |
| 0.4 ~ 0.7 | 중간 신뢰 |
| 0.4 이하 | 낮은 신뢰 |

---

## 🧾 요약

- 생성 시각: 2026-05-21 21:12:25
- 신호: **SELL**
- 점수: -6
- 위험도: HIGH
- 신뢰도: 1.0
- 커버리지: 100% (penalty: 0.0)

---

## 📌 한 줄 요약

매크로 환경 점수는 -6점으로, 위험자산에 비우호적인 환경입니다. 위험도는 HIGH입니다.

---

## 📡 데이터 커버리지

- 사용 가능: ecos_일별, ext_일별, 시장벤치마크, ecos_월별, ecos_분기별, ext_월별, 뉴스, 규제
- 누락: 없음
- 커버리지 비율: 100%

---

## 🔍 판단 근거

- 국고채_10년 고수준 구간 하락 → 유동성 환경 개선 (고금리 완화)
- 국고채_3년 고수준 구간 하락 → 유동성 환경 개선 (고금리 완화)
- cd금리_91일 하락 → 유동성 환경 개선
- 국내 장단기 금리차 축소 → 경기 기대 약화 신호
- 원달러 고수준 구간 추가 상승 → 환율 리스크 심화
- 신용스프레드_bbb- 확대 → 신용 리스크 증가
- 신용스프레드_aa- 확대 → 신용 리스크 증가
- 전체 시장 20일 수익률 양수 → 시장/섹터 방향성 우호
- 한국 시장 20일 수익률 양수 → 시장/섹터 방향성 우호
- 미국 시장 20일 수익률 양수 → 시장/섹터 방향성 우호
- 반도체 섹터 20일 수익률 양수 → 시장/섹터 방향성 우호
- 전체 시장 20/60일 모멘텀 음수 → 추세 약화
- 반도체 섹터 20/60일 모멘텀 음수 → 추세 약화
- 시장 risk-off 비율 50% 이상 → 벤치마크 과반이 약세
- CPI 전년비 119.4% — 고물가 구간 → 금리 인하 기대 약화
- BSI 전망 71.0 — 기업 경기 비관 우위
- GDP 전년비 3.6% — 고성장 구간 → 경기 우호적
- GDP 전기비 1.7% — 전분기 대비 가속 성장
- 부정 뉴스 키워드 우세 → 투자심리 부담
- 규제 리스크 키워드 일부 발견 → 투자심리 부담
- ecos_일별/미국_국채_2년: rolling z-score 상단 3σ 이상 (변화율 0.00%, z=3.10)
- ecos_일별/sox_반도체_지수_변동성_z_252일: rolling z-score 상단 3σ 이상 (변화율 0.00%, z=3.53)
- ecos_일별/국고채_10년: rolling z-score 상단 2σ 이상 (변화율 -0.57%, z=2.11)
- ecos_일별/미국_국채_10년: rolling z-score 상단 2σ 이상 (변화율 0.00%, z=2.84)
- ext_일별/미국_국채_2년: rolling z-score 상단 3σ 이상 (변화율 0.00%, z=3.10)
- ext_일별/sox_반도체_지수_변동성_z_252일: rolling z-score 상단 3σ 이상 (변화율 0.00%, z=3.53)
- ext_일별/국고채_10년: rolling z-score 상단 2σ 이상 (변화율 -0.57%, z=2.11)
- ext_일별/미국_국채_10년: rolling z-score 상단 2σ 이상 (변화율 0.00%, z=2.84)
- 후공정/HBM·메모리 연계 기업 + 메모리/반도체 수요 proxy 개선 → 수요 민감도 우호
- 딥테크/장기 성장 기업 + 금리 상승 압력 → 할인율·자금조달 민감도 부담
- 부채비율 상위 20% 기업 + 신용스프레드 확대 압력 → 차입/신용 민감도 부담

---

## 📊 항목별 핵심 수치 (Score Breakdown)

### ecos_일별
- 국고채_10년_level: 4.174
- 국고채_10년_diff: -0.024
- 국고채_10년_criteria: {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 3.4306, 'low': 1.792, 'high_q': 0.8, 'low_q': 0.2}
- 국고채_3년_level: 3.753
- 국고채_3년_diff: -0.007
- 국고채_3년_criteria: {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 3.307, 'low': 1.36, 'high_q': 0.8, 'low_q': 0.2}
- 콜금리_level: 2.517
- 콜금리_diff: 0.0
- 콜금리_criteria: {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 3.3935999999999997, 'low': 0.8679999999999995, 'high_q': 0.8, 'low_q': 0.2}
- cd금리_91일_level: 2.81
- cd금리_91일_diff: -0.01
- cd금리_91일_criteria: {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 3.53, 'low': 1.17, 'high_q': 0.8, 'low_q': 0.2}
- 국고채_10년_3년_스프레드: 0.421
- 국고채_10년_3년_스프레드_criteria: {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 0.4885999999999999, 'low': 0.0979999999999998, 'high_q': 0.8, 'low_q': 0.2}
- 원달러_level: 1509.7
- 원달러_diff: 5.9
- 원달러_criteria: {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 1380.5, 'low': 1130.9, 'high_q': 0.8, 'low_q': 0.2}
- 신용스프레드_bbb-_level: 6.431
- 신용스프레드_bbb-_diff: 0.004
- 신용스프레드_aa-_level: 0.628
- 신용스프레드_aa-_diff: 0.002
- 국고채_10년_zone: `high`
- 국고채_3년_zone: `high`
- 콜금리_zone: `neutral`
- cd금리_91일_zone: `neutral`
- 원달러_zone: `high`
- 신용스프레드_bbb-_zone: `low`
- 신용스프레드_aa-_zone: `neutral`

### ext_일별
- 미국_국채_10년_2년_스프레드: 0.537
- 미국_국채_10년_2년_스프레드_diff: 0.0
- 미국_국채_10년_2년_스프레드_criteria: {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 0.6040000176429748, 'low': -0.31499988937377915, 'high_q': 0.8, 'low_q': 0.2}
- 미국_국채_10년_level: 4.572
- 미국_국채_10년_diff: 0.0
- 미국_국채_10년_criteria: {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 4.21999979019165, 'low': 1.570400023460388, 'high_q': 0.8, 'low_q': 0.2}
- 미국_국채_13주_level: 3.557
- 미국_국채_13주_diff: 0.0
- 미국_국채_13주_criteria: {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 4.516800022125244, 'low': 0.1199999973177909, 'high_q': 0.8, 'low_q': 0.2}
- 달러인덱스_dxy_level: 99.11
- 달러인덱스_dxy_diff: 0.0
- 달러인덱스_dxy_criteria: {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 104.03199920654296, 'low': 94.11400146484375, 'high_q': 0.8, 'low_q': 0.2}
- 유가_평균_diff: 0.0
- 유가_wti_diff: 0.0
- 유가_brent_diff: 0.0
- 구리_diff: 0.0
- 미국_하이일드_스프레드_level: 2.86
- 미국_하이일드_스프레드_diff: 0.0
- 미국_국채_10년_zone: `high`
- 미국_국채_13주_zone: `neutral`
- 달러인덱스_dxy_zone: `neutral`

### ecos_월별
- 한국_기준금리_level: 2.5
- 한국_기준금리_diff: 0.0
- 한국_기준금리_criteria: {'method': 'empirical_percentile', 'lookback_observations': 101, 'high': 3.5, 'low': 1.0, 'high_q': 0.8, 'low_q': 0.2}
- cpi_전년비_level: 119.37
- bsi_전산업_전망_level: 71.0
- 실업률_level: 2.85
- 한국_기준금리_zone: `neutral`
- cpi_전년비_zone: `high`
- bsi_전산업_전망_zone: `low`

### ecos_분기별
- gdp성장률_전년비_level: 3.6
- gdp성장률_전기비_level: 1.7

### ext_월별
- 미국_기준금리_ffr_level: 3.64
- 미국_기준금리_ffr_diff: 0.0
- 미국_기준금리_ffr_criteria: {'method': 'empirical_percentile', 'lookback_observations': 101, 'high': 4.64, 'low': 0.09, 'high_q': 0.8, 'low_q': 0.2}
- 미국_실업률_level: 4.3
- oecd_cli_한국_level: 102.502
- oecd_cli_한국_diff: 0.0
- oecd_cli_미국_level: 100.8471
- oecd_cli_미국_diff: 0.0
- g20_cli_level: 100.6478
- g20_cli_diff: 0.0
- 미국_기준금리_ffr_zone: `neutral`
- 미국_실업률_zone: `neutral`
- oecd_cli_한국_zone: `high`
- oecd_cli_미국_zone: `neutral`
- g20_cli_zone: `neutral`

### 뉴스
- positive_keyword_count: 3
- negative_keyword_count: 16

### 규제
- regulation_risk_keyword_count: 2

---

## 🤖 LLM 보조 분석 (반도체 딥테크 섹터 관점)

### 요약
현재 매크로 환경은 중립 비우호적이며, 높은 리스크 레벨을 나타냅니다. 이는 전반적인 투자 심리 위축과 규제 리스크 부각으로 인해 국내 반도체 딥테크 상장기업에 부정적인 영향을 미칠 수 있습니다. 특히 원달러 환율 상승과 미중 반도체 수출 규제 관련 뉴스가 투자 결정에 주요 고려 사항이 될 것으로 보입니다.

### 매크로 해석
유동성 측면에서 국고채 금리 및 콜금리, CD 금리가 과거 80% 분위수 대비 낮은 수준을 유지하고 있으나, 이는 현재 시장의 유동성 공급이 풍부함을 시사하기보다는 금리 인하 기대감이 반영된 결과로 해석될 수 있습니다. 반도체 섹터는 고금리 장기화 우려로 인해 성장주 밸류에이션 할인 요인이 지속될 수 있습니다. 신용 리스크는 BBB- 신용 스프레드가 소폭 상승했으나 여전히 낮은 수준을 유지하고 있어 단기적인 신용 경색 우려는 제한적입니다. 환율/달러 측면에서 원달러 환율이 1509.7원으로 과거 80% 분위수 상단을 상회하며 높은 수준을 기록하고 있습니다. 이는 수출 비중이 높은 반도체 기업의 단기 실적에 긍정적일 수 있으나, 과도한 환율 상승은 글로벌 수요 둔화 우려를 야기할 수 있습니다. 인플레이션은 CPI 전년비 레벨이 119.37로 제시되었으나, 구체적인 수치 해석이 어려워 직접적인 영향 판단은 유보합니다. 투자심리/뉴스 측면에서 부정적 키워드 수가 긍정적 키워드 수를 크게 상회하고 있어 투자 심리가 위축된 상황입니다. 이는 반도체 섹터의 투자 심리에도 부정적인 영향을 미칠 수 있습니다. 규제 리스크 측면에서 규제 관련 키워드 수가 2건으로 나타나 미중 반도체 수출 규제와 같은 지정학적 리스크가 여전히 상존함을 시사합니다. 이는 반도체 기업의 사업 계획 및 공급망에 직접적인 영향을 줄 수 있습니다.

### 🔬 반도체 섹터 종합 영향
현재 중립 비우호적인 매크로 환경과 높은 리스크 레벨은 국내 반도체 딥테크 상장기업에 부담으로 작용할 수 있습니다. 특히 높은 원달러 환율은 단기적으로 긍정적일 수 있으나, 글로벌 수요 둔화 우려와 미중 반도체 수출 규제와 같은 지정학적 리스크는 장기적인 성장성에 대한 불확실성을 높입니다.

### 주요 리스크
- 높은 원달러 환율 레벨 (1509.7원)
- 부정적 뉴스 키워드 수 우위 (16건 vs 3건)
- 규제 리스크 키워드 존재 (2건)

### 📌 확인 포인트 (Watch Points)

| 지표 | 현재 상태 | 주의 기준 | 반도체 관련성 |
|---|---|---|---|
| 원달러 환율 | 1509.7원으로 높은 수준 유지 | 지속적인 상승 또는 1550원 돌파 시 추가적인 수요 둔화 우려 | 수출 기업의 수익성에 직접적인 영향 및 글로벌 경쟁력 변화 요인 |
| 미국 국채 10년물 금리 | 4.572%로 과거 80% 분위수 상단 상회 | 추가적인 상승 시 성장주 밸류에이션 부담 가중 | 고금리 환경은 반도체 딥테크 기업의 자금 조달 비용 증가 및 투자 심리 위축으로 이어질 수 있음 |
| 뉴스 키워드 동향 | 부정적 키워드 수가 긍정적 키워드 수를 크게 상회 | 부정적 키워드 수 지속 증가 또는 주요 규제 관련 부정적 뉴스 발생 | 투자 심리 위축 및 기업별 사업 리스크 부각 가능성 |

### 🔗 근거 연결 (Evidence Links)

- **[macro_ev_1]** 원달러 환율이 과거 80% 분위수 상단을 상회하며 높은 수준을 기록하고 있습니다. _(출처: ecos_일별)_
- **[macro_ev_2]** 부정적 키워드 수가 긍정적 키워드 수를 크게 상회하여 투자 심리가 위축된 상황입니다. _(출처: 뉴스)_
- **[macro_ev_3]** 규제 관련 키워드 수가 2건으로 나타나 지정학적 리스크가 상존함을 시사합니다. _(출처: 규제)_
- **[macro_ev_4]** 미국 국채 10년물 금리가 과거 80% 분위수 상단을 상회하는 수준입니다. _(출처: ext_일별)_
- **[macro_ev_5]** 국고채 10년물 금리가 과거 80% 분위수 상단을 상회하는 수준입니다. _(출처: ecos_일별)_

---

## 📂 상세 데이터

### 시장벤치마크
- market_benchmark_available: True
- kospi_지수: 7208.9502
- kosdaq_지수: 1056.0699
- krx_반도체_프록시_kodex반도체: 140995.0
- 코스피200: 1125.51
- 나스닥: 26270.36
- sox_반도체_지수: 11813.29
- s&p500: 7432.97
- 시장수익률_20일: 3.1031
- 시장수익률_60일: 7.4002
- 시장변동성_20일: 24.4781
- 시장변동성_z_252일: 0.1738
- 시장모멘텀_20_60: -4.2971
- 시장_risk_off_비율: 0.5714
- 한국시장수익률_20일: 6.143
- 미국시장수익률_20일: 5.3373
- 반도체섹터수익률_20일: 19.9348
- 반도체섹터변동성_20일: 51.1496
- 반도체섹터모멘텀_20_60: -23.1604
- available_market_benchmark_columns: ['kospi_지수', 'kosdaq_지수', 'krx_반도체_프록시_kodex반도체', '코스피200', '나스닥', 'sox_반도체_지수', 's&p500', '시장수익률_20일', '시장수익률_60일', '시장변동성_20일', '시장변동성_z_252일', '시장모멘텀_20_60', '시장_risk_off_비율', '한국시장수익률_20일', '미국시장수익률_20일', '반도체섹터수익률_20일', '반도체섹터변동성_20일', '반도체섹터모멘텀_20_60']
- semiconductor_benchmark_note: KRX 반도체 지수 원천값이 없어서 KODEX 반도체 ETF 프록시만 사용 가능

### 변화율_rolling_기준
- score_raw: 0
- score_capped: 0
- details: {'ecos_일별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': -5, 'dataset_score_capped': -2, 'triggered_count': 21, 'triggered_items': [{'indicator': '미국_국채_2년', 'direction_rule': 'risk_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 3.1022, 'score_impact': -2}, {'indicator': 'sox_반도체_지수_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 3.5297, 'score_impact': 2}, {'indicator': '국고채_10년', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': -0.5717, 'latest_zscore': 2.1084, 'score_impact': -1}, {'indicator': '미국_국채_10년', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.837, 'score_impact': -1}, {'indicator': '미국_국채_10년_13주_스프레드', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.2718, 'score_impact': -1}, {'indicator': 'kospi_지수', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.0031, 'score_impact': 1}, {'indicator': '나스닥', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.8486, 'score_impact': 1}, {'indicator': 'sox_반도체_지수', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.8624, 'score_impact': 1}, {'indicator': 's&p500', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.7025, 'score_impact': 1}, {'indicator': 'kospi_지수_수익률_5일', 'direction_rule': 'market_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.2597, 'score_impact': -1}, {'indicator': 'kosdaq_지수_수익률_5일', 'direction_rule': 'market_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.6285, 'score_impact': -1}, {'indicator': 'kosdaq_지수_수익률_20일', 'direction_rule': 'market_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.2838, 'score_impact': -1}]}, 'ext_일별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': -5, 'dataset_score_capped': -2, 'triggered_count': 21, 'triggered_items': [{'indicator': '미국_국채_2년', 'direction_rule': 'risk_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 3.1022, 'score_impact': -2}, {'indicator': 'sox_반도체_지수_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 3.5297, 'score_impact': 2}, {'indicator': '국고채_10년', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': -0.5717, 'latest_zscore': 2.1084, 'score_impact': -1}, {'indicator': '미국_국채_10년', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.837, 'score_impact': -1}, {'indicator': '미국_국채_10년_13주_스프레드', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.2718, 'score_impact': -1}, {'indicator': 'kospi_지수', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.0031, 'score_impact': 1}, {'indicator': '나스닥', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.8486, 'score_impact': 1}, {'indicator': 'sox_반도체_지수', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.8624, 'score_impact': 1}, {'indicator': 's&p500', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.7025, 'score_impact': 1}, {'indicator': 'kospi_지수_수익률_5일', 'direction_rule': 'market_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.2597, 'score_impact': -1}, {'indicator': 'kosdaq_지수_수익률_5일', 'direction_rule': 'market_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.6285, 'score_impact': -1}, {'indicator': 'kosdaq_지수_수익률_20일', 'direction_rule': 'market_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.2838, 'score_impact': -1}]}, 'ecos_월별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': 4, 'dataset_score_capped': 2, 'triggered_count': 23, 'triggered_items': [{'indicator': 'sox_반도체_지수_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': 2, 'latest_1_period_change_pct': 992.6631, 'latest_zscore': 1.5477, 'score_impact': 2}, {'indicator': '구리', 'direction_rule': 'risk_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 6.1509, 'latest_zscore': 3.2309, 'score_impact': -2}, {'indicator': 'kospi_지수', 'direction_rule': 'market_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 9.2452, 'latest_zscore': 4.8537, 'score_impact': 2}, {'indicator': 'sox_반도체_지수', 'direction_rule': 'market_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 12.4679, 'latest_zscore': 4.5362, 'score_impact': 2}, {'indicator': 'kospi_지수_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': 1, 'latest_1_period_change_pct': 734.8738, 'latest_zscore': 0.4284, 'score_impact': 1}, {'indicator': 'kosdaq_지수_수익률_60일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -1, 'latest_1_period_change_pct': -350.9272, 'latest_zscore': -1.0154, 'score_impact': -1}, {'indicator': '나스닥', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 5.536, 'latest_zscore': 2.6111, 'score_impact': 1}, {'indicator': 's&p500', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 3.1067, 'latest_zscore': 2.3519, 'score_impact': 1}, {'indicator': 'kospi_지수_수익률_5일', 'direction_rule': 'market_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': -526.0429, 'latest_zscore': -2.6931, 'score_impact': -1}, {'indicator': 'kospi_지수_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 32.0441, 'latest_zscore': 2.056, 'score_impact': 1}, {'indicator': 'kosdaq_지수_수익률_5일', 'direction_rule': 'market_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': -768.4679, 'latest_zscore': -2.7856, 'score_impact': -1}, {'indicator': 'sox_반도체_지수_수익률_60일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 4.3727, 'latest_zscore': 2.2383, 'score_impact': 1}]}, 'ext_월별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': 4, 'dataset_score_capped': 2, 'triggered_count': 23, 'triggered_items': [{'indicator': 'sox_반도체_지수_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': 2, 'latest_1_period_change_pct': 992.6631, 'latest_zscore': 1.5477, 'score_impact': 2}, {'indicator': '구리', 'direction_rule': 'risk_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 6.1509, 'latest_zscore': 3.2309, 'score_impact': -2}, {'indicator': 'kospi_지수', 'direction_rule': 'market_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 9.2452, 'latest_zscore': 4.8537, 'score_impact': 2}, {'indicator': 'sox_반도체_지수', 'direction_rule': 'market_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 12.4679, 'latest_zscore': 4.5362, 'score_impact': 2}, {'indicator': 'kospi_지수_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': 1, 'latest_1_period_change_pct': 734.8738, 'latest_zscore': 0.4284, 'score_impact': 1}, {'indicator': 'kosdaq_지수_수익률_60일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -1, 'latest_1_period_change_pct': -350.9272, 'latest_zscore': -1.0154, 'score_impact': -1}, {'indicator': '나스닥', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 5.536, 'latest_zscore': 2.6111, 'score_impact': 1}, {'indicator': 's&p500', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 3.1067, 'latest_zscore': 2.3519, 'score_impact': 1}, {'indicator': 'kospi_지수_수익률_5일', 'direction_rule': 'market_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': -526.0429, 'latest_zscore': -2.6931, 'score_impact': -1}, {'indicator': 'kospi_지수_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 32.0441, 'latest_zscore': 2.056, 'score_impact': 1}, {'indicator': 'kosdaq_지수_수익률_5일', 'direction_rule': 'market_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': -768.4679, 'latest_zscore': -2.7856, 'score_impact': -1}, {'indicator': 'sox_반도체_지수_수익률_60일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 4.3727, 'latest_zscore': 2.2383, 'score_impact': 1}]}}

### 기업별_macro_민감도
- score: -3
- reasons: ['후공정/HBM·메모리 연계 기업 + 메모리/반도체 수요 proxy 개선 → 수요 민감도 우호', '딥테크/장기 성장 기업 + 금리 상승 압력 → 할인율·자금조달 민감도 부담', '부채비율 상위 20% 기업 + 신용스프레드 확대 압력 → 차입/신용 민감도 부담']
- details: {'company': '네패스', 'company_dir': 'nepes', 'field': '반도체', 'method': 'company_exposure_from_local_disclosures_and_yaml + macro_shock_from_official_timeseries_rolling_criteria', 'score_raw': -3, 'score_capped': -3, 'basis': {'macro_level': '한국은행 ECOS/FRED 등 공식 시계열의 과거분포 20/80 분위 기준', 'macro_rolling': 'rolling z-score ±2σ watch, ±3σ extreme 및 과거분포 5/95·1/99 분위 급등/급락 cutoff', 'export_fx': 'DART 사업보고서의 내수/수출·지역별 매출 또는 사용자가 입력한 외부 CSV export_ratio를 우선 사용', 'raw_material': 'DART 사업보고서 원재료/생산설비·원재료 가격 추이 또는 company.yaml의 명시 제품/소재 키워드 사용', 'equipment_regulation': 'BIS/수출통제 등 규제 뉴스 텍스트와 company.yaml의 반도체 장비 키워드 매칭', 'memory_hbm_demand': 'WSTS/SIA 등 반도체·메모리 수요 proxy 또는 로컬 시장/월별 데이터의 메모리/HBM/반도체 지표 변화율 사용', 'rate_sensitivity': 'DCF/현재가치 원리에 따라 미래 현금흐름 비중이 큰 딥테크·적자·FCF 음수 기업은 금리 충격에 민감하게 표시', 'credit_spread': '회사채/신용스프레드 확대와 기업별 부채비율 cross-section 분위수 결합'}, 'context': {'slug': 'nepes', 'company_name': '네패스', 'field': '반도체', 'config_path': 'C:\\Agent_6.8\\data\\반도체\\네패스\\_company_common\\company.yaml', 'finance_csv_path': 'C:\\Agent_6.8\\data\\반도체\\네패스\\finance\\네패스_재무.csv', 'external_sensitivity_path': 'C:\\Agent_6.8\\data\\반도체\\_sector_common\\macro_company_sensitivity\\company_sensitivity_external.csv', 'role_flags': {'material_company': False, 'equipment_company': False, 'backend_packaging_company': True, 'hbm_memory_linked': True, 'deeptech_company': True, 'export_keyword_hint': False}, 'role_evidence': {'material_company': [], 'equipment_company': [], 'backend_packaging_company': ['후공정', '패키징', 'packaging', 'wlp', 'plp', 'fan-out'], 'hbm_memory_linked': ['첨단 패키징', '후공정', '패키징', 'wlp', 'fan-out', 'plp'], 'deeptech_company': ['기술', '패키징'], 'export_keyword_hint': []}, 'metrics': {'sales': 521439287008.0, 'operating_income': 23761125843.0, 'net_income': 20158821632.0, 'fcf': 48916811853.0, 'debt_ratio_pct': 183.67051891918013, 'operating_margin_pct': 4.55683459896942, 'loss_making': False, 'fcf_negative': False}, 'metric_percentiles': {'debt_ratio_pct': {'available': True, 'observations': 60, 'current': 183.67051891918013, 'pctl_rank': 0.8667, 'q20': 19.50589025876336, 'q50': 31.756309575260122, 'q80': 99.5871247418233, 'method': 'same_field_cross_section_percentile_latest_finance_csv'}, 'operating_margin_pct': {'available': True, 'observations': 60, 'current': 4.55683459896942, 'pctl_rank': 0.3, 'q20': -0.3670062945932294, 'q50': 11.753710328816975, 'q80': 19.453273837564474, 'method': 'same_field_cross_section_percentile_latest_finance_csv'}, 'fcf': {'available': True, 'observations': 60, 'current': 48916811853.0, 'pctl_rank': 0.7, 'q20': -7134276155.5999975, 'q50': 24854117993.5, 'q80': 100973388492.00003, 'method': 'same_field_cross_section_percentile_latest_finance_csv'}}}, 'axes': {'export_fx_sensitivity': {'score': 0, 'exposure_level': 'unknown', 'exposure_metric': None, 'role_keyword_hint': False, 'macro_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': '원달러', 'latest': 1509.7, 'diff': 33.600000000000136, 'chg1_pct': 2.2762685454915, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.8729049787148735, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '원달러', 'latest': 1509.7, 'diff': 33.600000000000136, 'chg1_pct': 2.2762685454915, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.8729049787148735, 'pressure_component': 1}, {'dataset': 'ecos_분기별', 'indicator': '원달러', 'latest': 1427.0, 'diff': 3.7999999999999545, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': 1}, {'dataset': 'ecos_일별', 'indicator': '원달러', 'latest': 1509.7, 'diff': 5.900000000000091, 'chg1_pct': 0.39233940683602864, 'chg20_pct': 2.2762685454915, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.6962496174450616, 'pressure_component': 1}, {'dataset': 'ext_일별', 'indicator': '원달러', 'latest': 1509.7, 'diff': 5.900000000000091, 'chg1_pct': 0.39233940683602864, 'chg20_pct': 2.2762685454915, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.6962496174450616, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '달러인덱스_dxy', 'latest': 99.11000061035156, 'diff': 1.0299987792968892, 'chg1_pct': 1.0501618679321423, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.5077023168762513, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '달러인덱스_dxy', 'latest': 99.11000061035156, 'diff': 1.0299987792968892, 'chg1_pct': 1.0501618679321423, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.5077023168762513, 'pressure_component': 1}, {'dataset': 'ecos_분기별', 'indicator': '달러인덱스_dxy', 'latest': 96.98999786376952, 'diff': -2.8100051879882812, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': -1}]}, 'basis': 'DART 사업보고서의 내수/수출·지역별 매출 또는 사용자가 입력한 외부 CSV export_ratio를 우선 사용'}, 'raw_material_sensitivity': {'score': 0, 'material_role': False, 'role_evidence': [], 'raw_material_ratio_pct': None, 'raw_material_ratio_level': 'unknown', 'macro_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': '구리', 'latest': 6.290500164031982, 'diff': 0.3645000457763672, 'chg1_pct': 6.150861263966045, 'chg20_pct': None, 'z_alert': 2, 'shock_flag': 0, 'zscore': 3.2308819059200067, 'pressure_component': 2}, {'dataset': 'ext_월별', 'indicator': '구리', 'latest': 6.290500164031982, 'diff': 0.3645000457763672, 'chg1_pct': 6.150861263966045, 'chg20_pct': None, 'z_alert': 2, 'shock_flag': 0, 'zscore': 3.2308819059200067, 'pressure_component': 2}, {'dataset': 'ecos_월별', 'indicator': '유가_wti', 'latest': 98.26000213623048, 'diff': -6.809997558593736, 'chg1_pct': -6.481391052035191, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.618524570946811, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '유가_brent', 'latest': 105.0199966430664, 'diff': -8.990005493164077, 'chg1_pct': -7.885277892041376, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.5636691032167052, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '유가_평균', 'latest': 101.63999938964844, 'diff': -7.900001525878906, 'chg1_pct': -7.211978692579213, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.5935956188873883, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '유가_브렌트_wti_스프레드', 'latest': 6.7599945068359375, 'diff': -2.1800079345703125, 'chg1_pct': -24.38486956640473, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.6966177874445608, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '유가_wti', 'latest': 98.26000213623048, 'diff': -6.809997558593736, 'chg1_pct': -6.481391052035191, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.618524570946811, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '유가_brent', 'latest': 105.0199966430664, 'diff': -8.990005493164077, 'chg1_pct': -7.885277892041376, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.5636691032167052, 'pressure_component': -1}]}, 'basis': 'DART 사업보고서 원재료/생산설비·원재료 가격 추이 또는 company.yaml의 명시 제품/소재 키워드 사용'}, 'equipment_regulation_sensitivity': {'score': 0, 'equipment_role': False, 'role_evidence': [], 'macro_pressure': {'available': True, 'pressure': 1, 'keyword_count': 1, 'method': 'recent_regulation_keyword_count_tail30'}, 'basis': 'BIS/수출통제 등 규제 뉴스 텍스트와 company.yaml의 반도체 장비 키워드 매칭'}, 'backend_hbm_memory_demand_sensitivity': {'score': 1, 'backend_role': True, 'hbm_memory_linked': True, 'role_evidence': ['fan-out', 'packaging', 'plp', 'wlp', '첨단 패키징', '패키징', '후공정'], 'macro_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': 'krx_반도체_프록시_kodex반도체', 'latest': 140995.0, 'diff': 17145.0, 'chg1_pct': 13.843358901897451, 'chg20_pct': None, 'z_alert': 2, 'shock_flag': 0, 'zscore': 5.466515806672207, 'pressure_component': 2}, {'dataset': 'ecos_월별', 'indicator': 'sox_반도체_지수', 'latest': 11813.2900390625, 'diff': 1309.58984375, 'chg1_pct': 12.467890547127691, 'chg20_pct': None, 'z_alert': 2, 'shock_flag': 0, 'zscore': 4.536239886244325, 'pressure_component': 2}, {'dataset': 'ecos_월별', 'indicator': 'sox_반도체_지수_수익률_60일', 'latest': 39.51447458136923, 'diff': 1.6554457657548056, 'chg1_pct': 4.372657771590904, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 0, 'zscore': 2.2383168391400674, 'pressure_component': 2}, {'dataset': 'ecos_월별', 'indicator': 'sox_반도체_지수_변동성_z_252일', 'latest': 1.852575271443204, 'diff': 1.6830284769880821, 'chg1_pct': 992.6631066053975, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 2, 'zscore': 1.5476979705913014, 'pressure_component': 2}, {'dataset': 'ext_월별', 'indicator': 'krx_반도체_프록시_kodex반도체', 'latest': 140995.0, 'diff': 17145.0, 'chg1_pct': 13.843358901897451, 'chg20_pct': None, 'z_alert': 2, 'shock_flag': 0, 'zscore': 5.466515806672207, 'pressure_component': 2}, {'dataset': 'ext_월별', 'indicator': 'sox_반도체_지수', 'latest': 11813.2900390625, 'diff': 1309.58984375, 'chg1_pct': 12.467890547127691, 'chg20_pct': None, 'z_alert': 2, 'shock_flag': 0, 'zscore': 4.536239886244325, 'pressure_component': 2}, {'dataset': 'ext_월별', 'indicator': 'sox_반도체_지수_수익률_60일', 'latest': 39.51447458136923, 'diff': 1.6554457657548056, 'chg1_pct': 4.372657771590904, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 0, 'zscore': 2.2383168391400674, 'pressure_component': 2}, {'dataset': 'ext_월별', 'indicator': 'sox_반도체_지수_변동성_z_252일', 'latest': 1.852575271443204, 'diff': 1.6830284769880821, 'chg1_pct': 992.6631066053975, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 2, 'zscore': 1.5476979705913014, 'pressure_component': 2}]}, 'basis': 'WSTS/SIA 등 반도체·메모리 수요 proxy 또는 로컬 시장/월별 데이터의 메모리/HBM/반도체 지표 변화율 사용'}, 'deeptech_loss_rate_sensitivity': {'score': -2, 'deeptech_role': True, 'loss_making': False, 'fcf_negative': False, 'operating_margin_pct': 4.55683459896942, 'net_margin_pct': None, 'fcf': 48916811853.0, 'macro_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': '국고채_10년', 'latest': 4.174, 'diff': 0.25100000000000033, 'chg1_pct': 6.39816466989549, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.7393093141586529, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '국고채_3년', 'latest': 3.753, 'diff': 0.15799999999999992, 'chg1_pct': 4.394993045897078, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.131979719470277, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '콜금리', 'latest': 2.517, 'diff': -0.03699999999999992, 'chg1_pct': -1.4487079091620947, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.1826510890128182, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '회사채_aa-', 'latest': 4.381, 'diff': 0.133, 'chg1_pct': 3.130885122410554, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.8593391521618011, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '회사채_bbb-', 'latest': 10.184, 'diff': 0.15399999999999991, 'chg1_pct': 1.5353938185443727, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.5603818391297835, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '국고채_10년_3년_스프레드', 'latest': 0.4210000000000002, 'diff': 0.09300000000000042, 'chg1_pct': 28.353658536585513, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.918338225789653, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '미국_콜금리_effr', 'latest': 3.62, 'diff': -0.020000000000000018, 'chg1_pct': -0.5494505494505475, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.06836679420408634, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '국고채_10년', 'latest': 4.174, 'diff': 0.25100000000000033, 'chg1_pct': 6.39816466989549, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.7393093141586529, 'pressure_component': 1}]}, 'basis': 'DCF/현재가치 원리에 따라 미래 현금흐름 비중이 큰 딥테크·적자·FCF 음수 기업은 금리 충격에 민감하게 표시'}, 'high_debt_credit_spread_sensitivity': {'score': -2, 'debt_ratio_pct': 183.67051891918013, 'debt_ratio_percentile': {'available': True, 'observations': 60, 'current': 183.67051891918013, 'pctl_rank': 0.8667, 'q20': 19.50589025876336, 'q50': 31.756309575260122, 'q80': 99.5871247418233, 'method': 'same_field_cross_section_percentile_latest_finance_csv'}, 'high_debt_by_same_field_p80': True, 'macro_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': '회사채_aa-', 'latest': 4.381, 'diff': 0.133, 'chg1_pct': 3.130885122410554, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.8593391521618011, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '회사채_bbb-', 'latest': 10.184, 'diff': 0.15399999999999991, 'chg1_pct': 1.5353938185443727, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.5603818391297835, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '신용스프레드_aa-', 'latest': 0.6280000000000001, 'diff': -0.02499999999999991, 'chg1_pct': -3.8284839203675203, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.22190873506421033, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '신용스프레드_bbb-', 'latest': 6.430999999999999, 'diff': -0.0039999999999995595, 'chg1_pct': -0.062160062160054874, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.7770785592466597, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '회사채_aa-', 'latest': 4.381, 'diff': 0.133, 'chg1_pct': 3.130885122410554, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.8593391521618011, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '회사채_bbb-', 'latest': 10.184, 'diff': 0.15399999999999991, 'chg1_pct': 1.5353938185443727, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.5603818391297835, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '신용스프레드_aa-', 'latest': 0.6280000000000001, 'diff': -0.02499999999999991, 'chg1_pct': -3.8284839203675203, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.22190873506421033, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '신용스프레드_bbb-', 'latest': 6.430999999999999, 'diff': -0.0039999999999995595, 'chg1_pct': -0.062160062160054874, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.7770785592466597, 'pressure_component': -1}]}, 'basis': '회사채/신용스프레드 확대와 기업별 부채비율 cross-section 분위수 결합'}}, 'note': '숫자 노출도가 없으면 임의 수치를 만들지 않고 company.yaml 명시 키워드와 로컬 산출물만 사용합니다.'}

### macro_numeric_criteria
- ecos_일별: {'국고채_10년': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 3.4306, 'low': 1.792, 'high_q': 0.8, 'low_q': 0.2, 'latest': 4.174, 'zone': 'high'}, '국고채_3년': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 3.307, 'low': 1.36, 'high_q': 0.8, 'low_q': 0.2, 'latest': 3.753, 'zone': 'high'}, '콜금리': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 3.3935999999999997, 'low': 0.8679999999999995, 'high_q': 0.8, 'low_q': 0.2, 'latest': 2.517, 'zone': 'neutral'}, 'cd금리_91일': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 3.53, 'low': 1.17, 'high_q': 0.8, 'low_q': 0.2, 'latest': 2.81, 'zone': 'neutral'}, '국고채_10년_3년_스프레드': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 0.4885999999999999, 'low': 0.0979999999999998, 'high_q': 0.8, 'low_q': 0.2, 'latest': 0.4210000000000002, 'zone': 'neutral'}, '회사채_aa-': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 4.029, 'low': 2.1574, 'high_q': 0.8, 'low_q': 0.2, 'latest': 4.381, 'zone': 'high'}, '회사채_bbb-': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 10.1696, 'low': 8.33, 'high_q': 0.8, 'low_q': 0.2, 'latest': 10.184, 'zone': 'high'}, '신용스프레드_aa-': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 0.8490000000000002, 'low': 0.48639999999999994, 'high_q': 0.8, 'low_q': 0.2, 'latest': 0.6280000000000001, 'zone': 'neutral'}, '신용스프레드_bbb-': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 7.194, 'low': 6.442, 'high_q': 0.8, 'low_q': 0.2, 'latest': 6.430999999999999, 'zone': 'low'}, '원달러': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 1380.5, 'low': 1130.9, 'high_q': 0.8, 'low_q': 0.2, 'latest': 1509.7, 'zone': 'high'}}
- ext_일별: {'달러인덱스_dxy': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 104.03199920654296, 'low': 94.11400146484375, 'high_q': 0.8, 'low_q': 0.2, 'latest': 99.11000061035156, 'zone': 'neutral'}, '미국_국채_10년': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 4.21999979019165, 'low': 1.570400023460388, 'high_q': 0.8, 'low_q': 0.2, 'latest': 4.572000026702881, 'zone': 'high'}, '미국_국채_13주': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 4.516800022125244, 'low': 0.1199999973177909, 'high_q': 0.8, 'low_q': 0.2, 'latest': 3.556999921798706, 'zone': 'neutral'}, '미국_국채_10년_13주_스프레드': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 1.1385999649763106, 'low': -0.6220002174377441, 'high_q': 0.8, 'low_q': 0.2, 'latest': 1.0150001049041748, 'zone': 'neutral'}, '미국_국채_10년_2년_스프레드': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 0.6040000176429748, 'low': -0.31499988937377915, 'high_q': 0.8, 'low_q': 0.2, 'latest': 0.5369998168945314, 'zone': 'neutral'}, '유가_wti': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 80.37399902343749, 'low': 56.65999984741211, 'high_q': 0.8, 'low_q': 0.2, 'latest': 98.26000213623048, 'zone': 'high'}, '유가_brent': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 84.87799987792968, 'low': 62.290000915527344, 'high_q': 0.8, 'low_q': 0.2, 'latest': 105.0199966430664, 'zone': 'high'}, '유가_평균': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 82.76700134277344, 'low': 59.439999389648435, 'high_q': 0.8, 'low_q': 0.2, 'latest': 101.63999938964844, 'zone': 'high'}, '천연가스': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 3.9863999366760248, 'low': 2.328000068664551, 'high_q': 0.8, 'low_q': 0.2, 'latest': 3.003999948501587, 'zone': 'neutral'}, '구리': {'method': 'empirical_percentile', 'lookback_observations': 3063, 'high': 4.518499851226807, 'low': 2.804199981689453, 'high_q': 0.8, 'low_q': 0.2, 'latest': 6.290500164031982, 'zone': 'high'}}

