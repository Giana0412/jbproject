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

- 생성 시각: 2026-05-22 04:00:39
- 신호: **HOLD**
- 점수: -0.839603
- 위험도: NEUTRAL
- 신뢰도: 0.14
- 커버리지: 100% (penalty: 0.0)

---

## 📌 한 줄 요약

매크로 환경 점수는 -0.839603점으로, 뚜렷한 매수/매도 우위가 없어 관망 판단입니다. 위험도는 NEUTRAL입니다.

---

## 📡 데이터 커버리지

- 사용 가능: business_cycle, credit_liquidity, ecos_분기별, ecos_월별, ecos_일별, ext_월별, ext_일별, fx_exposure, inflation_commodity, interest_rate, market_risk, semiconductor_cycle, yield_curve, 규제, 뉴스, 시장벤치마크
- 누락: 없음
- 커버리지 비율: 100%

---

## 🔍 판단 근거

- objective macro factor signal=-0.1050, coverage=1.00
- interest_rate: -0.1335
- yield_curve: 0.1897
- credit_liquidity: 0.3000
- fx_exposure: 0.0044
- inflation_commodity: -0.0170
- business_cycle: -0.1629
- market_risk: 0.1707
- semiconductor_cycle: 0.0500
- 국고채_3년 상승 → 금리 부담 증가
- 콜금리 하락 → 유동성 환경 개선
- 국내 장단기 금리차 축소 → 경기 기대 약화 신호
- 원달러 고수준 구간 하락 → 환율 부담 완화
- 신용스프레드_bbb- 축소 → 신용 리스크 완화

---

## 📊 항목별 핵심 수치 (Score Breakdown)

### ecos_일별
- 국고채_10년_level: 2.859
- 국고채_10년_diff: 0.0
- 국고채_10년_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 3.4055999999999997, 'low': 1.683, 'high_q': 0.8, 'low_q': 0.2}
- 국고채_3년_level: 2.573
- 국고채_3년_diff: 0.003
- 국고채_3년_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 3.329, 'low': 1.2584, 'high_q': 0.8, 'low_q': 0.2}
- 콜금리_level: 3.074
- 콜금리_diff: -0.017
- 콜금리_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 3.4646, 'low': 0.74, 'high_q': 0.8, 'low_q': 0.2}
- cd금리_91일_level: 3.03
- cd금리_91일_diff: 0.0
- cd금리_91일_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 3.59, 'low': 1.05, 'high_q': 0.8, 'low_q': 0.2}
- 국고채_10년_3년_스프레드: 0.286
- 국고채_10년_3년_스프레드_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 0.5090000000000002, 'low': 0.084, 'high_q': 0.8, 'low_q': 0.2}
- 원달러_level: 1433.3
- 원달러_diff: -3.8
- 원달러_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 1330.4, 'low': 1125.8, 'high_q': 0.8, 'low_q': 0.2}
- 신용스프레드_bbb-_level: 6.39
- 신용스프레드_bbb-_diff: -0.008
- 신용스프레드_aa-_level: 0.631
- 신용스프레드_aa-_diff: -0.009
- 국고채_10년_zone: `neutral`
- 국고채_3년_zone: `neutral`
- 콜금리_zone: `neutral`
- cd금리_91일_zone: `neutral`
- 원달러_zone: `high`
- 신용스프레드_bbb-_zone: `low`
- 신용스프레드_aa-_zone: `neutral`

### ext_일별
- 미국_국채_10년_2년_스프레드: 0.349
- 미국_국채_10년_2년_스프레드_diff: 0.017
- 미국_국채_10년_2년_스프레드_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 0.6159999799728393, 'low': -0.3670000648498535, 'high_q': 0.8, 'low_q': 0.2}
- 미국_국채_10년_level: 4.569
- 미국_국채_10년_diff: 0.057
- 미국_국채_10년_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 3.9489998817443848, 'low': 1.4893999814987182, 'high_q': 0.8, 'low_q': 0.2}
- 미국_국채_13주_level: 4.188
- 미국_국채_13주_diff: 0.006
- 미국_국채_13주_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 4.862999916076659, 'low': 0.0900000035762786, 'high_q': 0.8, 'low_q': 0.2}
- 달러인덱스_dxy_level: 108.37
- 달러인덱스_dxy_diff: 0.57
- 달러인덱스_dxy_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 104.20999908447266, 'low': 93.41800231933594, 'high_q': 0.8, 'low_q': 0.2}
- 유가_평균_diff: -0.155
- 유가_wti_diff: -0.2
- 유가_brent_diff: -0.11
- 구리_diff: -0.026
- 미국_하이일드_스프레드_level: 2.68
- 미국_하이일드_스프레드_diff: 0.01
- 미국_국채_10년_zone: `high`
- 미국_국채_13주_zone: `neutral`
- 달러인덱스_dxy_zone: `high`

### ecos_월별
- 한국_기준금리_level: 3.0
- 한국_기준금리_diff: 0.0
- 한국_기준금리_criteria: {'method': 'empirical_percentile', 'lookback_observations': 85, 'high': 3.5, 'low': 0.75, 'high_q': 0.8, 'low_q': 0.2}
- cpi_전년비_level: 115.71
- bsi_전산업_전망_level: 62.0
- 실업률_level: 3.25
- 한국_기준금리_zone: `neutral`
- cpi_전년비_zone: `high`
- bsi_전산업_전망_zone: `low`

### ecos_분기별
- gdp성장률_전년비_level: 0.0
- gdp성장률_전기비_level: -0.2

### ext_월별
- 미국_기준금리_ffr_level: 4.33
- 미국_기준금리_ffr_diff: -0.15
- 미국_기준금리_ffr_criteria: {'method': 'empirical_percentile', 'lookback_observations': 85, 'high': 4.876, 'low': 0.09, 'high_q': 0.8, 'low_q': 0.2}
- 미국_실업률_level: 4.0
- oecd_cli_한국_level: 99.585
- oecd_cli_한국_diff: 0.027
- oecd_cli_미국_level: 99.9349
- oecd_cli_미국_diff: 0.0091
- g20_cli_level: 100.0314
- g20_cli_diff: 0.0109
- 미국_기준금리_ffr_zone: `neutral`
- 미국_실업률_zone: `neutral`
- oecd_cli_한국_zone: `neutral`
- oecd_cli_미국_zone: `neutral`
- g20_cli_zone: `neutral`

### 뉴스
- positive_keyword_count: 0
- negative_keyword_count: 0

### 규제
- regulation_risk_keyword_count: 0

---

## 🤖 LLM 보조 분석 (반도체 딥테크 섹터 관점)

### 요약
현재 매크로 환경은 중립적인 수준으로 평가되며, 리스크 레벨은 'medium'으로 나타났습니다. 전반적으로 금리 수준은 과거 대비 높은 편이나 급격한 변동은 관찰되지 않았으며, 환율은 상승 압력을 받고 있습니다. 이러한 환경은 반도체 딥테크 기업에 혼재된 영향을 미칠 수 있습니다.

### 매크로 해석
유동성 측면에서 국고채 10년물 금리(2.859%)와 3년물 금리(2.573%), 콜금리(3.074%), CD금리 91일물(3.03%) 모두 과거 평균 대비 높은 수준에 위치하고 있으나, 최근 변동성은 크지 않아 유동성 환경이 급격히 악화되지는 않은 것으로 판단됩니다. 이는 반도체 섹터의 자금 조달 환경에 큰 부담을 주지는 않으나, 성장주 투자 매력을 일부 제한할 수 있습니다.
신용 리스크 측면에서 신용스프레드(BBB- 6.39%, AA- 0.631%)는 안정적인 수준을 유지하고 있어 신용 경색 우려는 낮습니다. 이는 반도체 기업들의 재무 건전성에 긍정적인 요인으로 작용할 수 있습니다.
환율 측면에서 원달러 환율(1433.3원)은 과거 평균 대비 높은 수준이며, 달러 인덱스(108.37) 역시 상승세를 보이고 있습니다. 이는 수출 비중이 높은 반도체 기업들에게 단기적으로는 실적 개선 요인이 될 수 있으나, 과도한 원화 약세는 글로벌 수요 둔화 우려를 야기할 수 있습니다.
인플레이션 측면에서 CPI 전년비 레벨(115.71)은 과거 평균 대비 높은 수준이나, 최근 유가 및 구리 가격의 하락세는 원자재 가격 상승 압력을 일부 완화시킬 수 있습니다. 이는 반도체 제조 원가에 간접적인 영향을 미칠 수 있습니다.
투자심리 측면에서 BSI 전산업 전망(62.0) 및 OECD CLI 한국(99.585), 미국(99.9349), G20(100.0314) 지표들은 전반적으로 개선세를 보이지 않고 있어 투자 심리가 적극적으로 개선되기는 어려운 상황입니다. 이는 반도체 섹터의 밸류에이션에 부담으로 작용할 수 있습니다.
규제 리스크 측면에서 관련 키워드 카운트가 없어 현재로서는 직접적인 규제 리스크는 부각되지 않고 있습니다. 이는 반도체 섹터의 사업 환경에 불확실성을 낮추는 요인입니다.

### 🔬 반도체 섹터 종합 영향
현재 중립적인 매크로 환경과 'medium' 리스크 레벨은 반도체 딥테크 기업에 혼재된 영향을 미칠 것으로 예상됩니다. 높은 원달러 환율은 수출 기업의 단기 실적에 긍정적일 수 있으나, 글로벌 수요 둔화 가능성을 내포하고 있습니다. 고금리 환경은 성장주 밸류에이션에 지속적인 할인 요인으로 작용할 수 있습니다.

### 주요 리스크
- 원달러 환율의 지속적인 상승 압력 (1433.3원)
- 미국 국채 10년물 금리 레벨 (4.569%) 및 달러 인덱스 상승 (108.37)
- 낮은 수준의 OECD CLI 지표로 인한 투자 심리 위축 가능성

### 📌 확인 포인트 (Watch Points)

| 지표 | 현재 상태 | 주의 기준 | 반도체 관련성 |
|---|---|---|---|
| 원달러 환율 | 1433.3원으로 높은 수준 유지 | 1450원 이상 지속 시 수요 둔화 우려 심화 | 수출 기업의 실적 및 가격 경쟁력에 직접적인 영향 |
| 미국 국채 10년물 금리 | 4.569%로 높은 수준 유지 | 4.7% 이상 상승 시 성장주 밸류에이션 추가 할인 압력 | 자금 조달 비용 증가 및 투자 매력 감소 요인 |
| OECD CLI (한국) | 99.585로 기준선 하회 | 99.0 이하 하락 시 경기 둔화 신호 강화 | 반도체 수요 전망에 대한 부정적 신호 |

### 🔗 근거 연결 (Evidence Links)

- **[macro_ev_1]** 원달러 환율이 과거 평균 대비 높은 수준을 유지하고 있습니다. _(출처: ecos_일별)_
- **[macro_ev_2]** 달러 인덱스가 상승세를 보이고 있습니다. _(출처: ext_일별)_
- **[macro_ev_3]** 미국 국채 10년물 금리가 높은 수준을 유지하고 있습니다. _(출처: ext_일별)_
- **[macro_ev_4]** OECD CLI 한국 지표가 기준선 하회하고 있습니다. _(출처: ext_월별)_
- **[macro_ev_5]** 고금리 환경이 지속되고 있습니다. _(출처: ecos_월별)_

---

## 📂 상세 데이터

### 시장벤치마크
- market_benchmark_available: True
- kospi_지수: 2517.3701
- kosdaq_지수: 728.29
- krx_반도체_프록시_kodex반도체: 32014.3125
- 코스피200: 333.36
- 나스닥: 19627.44
- sox_반도체_지수: 5015.8501
- s&p500: 6040.53
- 시장수익률_20일: 1.9904
- 시장수익률_60일: 0.363
- 시장변동성_20일: 16.2173
- 시장변동성_z_252일: -0.0204
- 시장모멘텀_20_60: 1.6274
- 시장_risk_off_비율: 0.2143
- 한국시장수익률_20일: 3.057
- 미국시장수익률_20일: 0.8398
- 반도체섹터수익률_20일: 1.8393
- 반도체섹터변동성_20일: 40.4201
- 반도체섹터모멘텀_20_60: 3.2331
- available_market_benchmark_columns: ['kospi_지수', 'kosdaq_지수', 'krx_반도체_프록시_kodex반도체', '코스피200', '나스닥', 'sox_반도체_지수', 's&p500', '시장수익률_20일', '시장수익률_60일', '시장변동성_20일', '시장변동성_z_252일', '시장모멘텀_20_60', '시장_risk_off_비율', '한국시장수익률_20일', '미국시장수익률_20일', '반도체섹터수익률_20일', '반도체섹터변동성_20일', '반도체섹터모멘텀_20_60']
- semiconductor_benchmark_note: KRX 반도체 지수 원천값이 없어서 KODEX 반도체 ETF 프록시만 사용 가능

### 변화율_rolling_기준
- score_raw: 4
- score_capped: 4
- details: {'ecos_일별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': 0, 'dataset_score_capped': 0, 'triggered_count': 5, 'triggered_items': [{'indicator': 'cd금리_91일', 'direction_rule': 'risk_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.4272, 'score_impact': 1}, {'indicator': '국고채_10년_3년_스프레드', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': -1.0381, 'latest_zscore': 2.2645, 'score_impact': -1}, {'indicator': 'bsi_전산업_전망', 'direction_rule': 'neutral', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.3971, 'score_impact': 0}, {'indicator': 'cpi_전년비', 'direction_rule': 'neutral', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.1565, 'score_impact': 0}, {'indicator': 'gdp성장률_전년비', 'direction_rule': 'neutral', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': -100.0, 'latest_zscore': -2.1389, 'score_impact': 0}]}, 'ext_일별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': 0, 'dataset_score_capped': 0, 'triggered_count': 5, 'triggered_items': [{'indicator': 'cd금리_91일', 'direction_rule': 'risk_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.4272, 'score_impact': 1}, {'indicator': '국고채_10년_3년_스프레드', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': -1.0381, 'latest_zscore': 2.2645, 'score_impact': -1}, {'indicator': 'bsi_전산업_전망', 'direction_rule': 'neutral', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.3971, 'score_impact': 0}, {'indicator': 'cpi_전년비', 'direction_rule': 'neutral', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.1565, 'score_impact': 0}, {'indicator': 'gdp성장률_전년비', 'direction_rule': 'neutral', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': -100.0, 'latest_zscore': -2.1389, 'score_impact': 0}]}, 'ecos_월별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': 4, 'dataset_score_capped': 2, 'triggered_count': 4, 'triggered_items': [{'indicator': '나스닥', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 1.6398, 'latest_zscore': 2.3205, 'score_impact': 1}, {'indicator': 's&p500', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 2.7016, 'latest_zscore': 2.2788, 'score_impact': 1}, {'indicator': '미국_하이일드_스프레드', 'direction_rule': 'risk_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': -8.2192, 'latest_zscore': -2.5046, 'score_impact': 1}, {'indicator': '미국_ig_스프레드', 'direction_rule': 'risk_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.3427, 'score_impact': 1}]}, 'ext_월별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': 4, 'dataset_score_capped': 2, 'triggered_count': 4, 'triggered_items': [{'indicator': '나스닥', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 1.6398, 'latest_zscore': 2.3205, 'score_impact': 1}, {'indicator': 's&p500', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 2.7016, 'latest_zscore': 2.2788, 'score_impact': 1}, {'indicator': '미국_하이일드_스프레드', 'direction_rule': 'risk_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': -8.2192, 'latest_zscore': -2.5046, 'score_impact': 1}, {'indicator': '미국_ig_스프레드', 'direction_rule': 'risk_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.3427, 'score_impact': 1}]}}

### 기업별_macro_민감도
- score: 3
- reasons: ['후공정/HBM·메모리 연계 기업 + 메모리/반도체 수요 proxy 개선 → 수요 민감도 우호', '딥테크/장기 성장 기업 + 금리 하락 압력 → 할인율·자금조달 부담 완화', '부채비율 상위 20% 기업 + 신용스프레드 축소 압력 → 차입/신용 부담 완화']
- details: {'company': '네패스', 'company_dir': 'nepes', 'field': '반도체', 'method': 'company_exposure_from_local_disclosures_and_yaml + macro_shock_from_official_timeseries_rolling_criteria', 'score_raw': 3, 'score_capped': 3, 'basis': {'macro_level': '한국은행 ECOS/FRED 등 공식 시계열의 과거분포 20/80 분위 기준', 'macro_rolling': 'rolling z-score ±2σ watch, ±3σ extreme 및 과거분포 5/95·1/99 분위 급등/급락 cutoff', 'export_fx': 'DART 사업보고서의 내수/수출·지역별 매출 또는 사용자가 입력한 외부 CSV export_ratio를 우선 사용', 'raw_material': 'DART 사업보고서 원재료/생산설비·원재료 가격 추이 또는 company.yaml의 명시 제품/소재 키워드 사용', 'equipment_regulation': 'BIS/수출통제 등 규제 뉴스 텍스트와 company.yaml의 반도체 장비 키워드 매칭', 'memory_hbm_demand': 'WSTS/SIA 등 반도체·메모리 수요 proxy 또는 로컬 시장/월별 데이터의 메모리/HBM/반도체 지표 변화율 사용', 'rate_sensitivity': 'DCF/현재가치 원리에 따라 미래 현금흐름 비중이 큰 딥테크·적자·FCF 음수 기업은 금리 충격에 민감하게 표시', 'credit_spread': '회사채/신용스프레드 확대와 기업별 부채비율 cross-section 분위수 결합'}, 'context': {'slug': 'nepes', 'company_name': '네패스', 'field': '반도체', 'config_path': 'C:\\Agent_6.8\\data\\반도체\\네패스\\_company_common\\company.yaml', 'finance_csv_path': 'C:\\Agent_6.8\\data\\반도체\\네패스\\finance\\네패스_재무.csv', 'external_sensitivity_path': 'C:\\Agent_6.8\\data\\반도체\\_sector_common\\macro_company_sensitivity\\company_sensitivity_external.csv', 'role_flags': {'material_company': False, 'equipment_company': False, 'backend_packaging_company': True, 'hbm_memory_linked': True, 'deeptech_company': True, 'export_keyword_hint': False}, 'role_evidence': {'material_company': [], 'equipment_company': [], 'backend_packaging_company': ['후공정', '패키징', 'packaging', 'wlp', 'plp', 'fan-out'], 'hbm_memory_linked': ['첨단 패키징', '후공정', '패키징', 'wlp', 'fan-out', 'plp'], 'deeptech_company': ['기술', '패키징'], 'export_keyword_hint': []}, 'metrics': {'sales': 521439287008.0, 'operating_income': 23761125843.0, 'net_income': 20158821632.0, 'fcf': 48916811853.0, 'debt_ratio_pct': 183.67051891918013, 'operating_margin_pct': 4.55683459896942, 'loss_making': False, 'fcf_negative': False}, 'metric_percentiles': {'debt_ratio_pct': {'available': True, 'observations': 60, 'current': 183.67051891918013, 'pctl_rank': 0.8667, 'q20': 19.50589025876336, 'q50': 31.756309575260122, 'q80': 99.5871247418233, 'method': 'same_field_cross_section_percentile_latest_finance_csv'}, 'operating_margin_pct': {'available': True, 'observations': 60, 'current': 4.55683459896942, 'pctl_rank': 0.3, 'q20': -0.3670062945932294, 'q50': 11.753710328816975, 'q80': 19.453273837564474, 'method': 'same_field_cross_section_percentile_latest_finance_csv'}, 'fcf': {'available': True, 'observations': 60, 'current': 48916811853.0, 'pctl_rank': 0.7, 'q20': -7134276155.5999975, 'q50': 24854117993.5, 'q80': 100973388492.00003, 'method': 'same_field_cross_section_percentile_latest_finance_csv'}}}, 'axes': {'export_fx_sensitivity': {'score': 0, 'exposure_level': 'unknown', 'exposure_metric': None, 'role_keyword_hint': False, 'macro_pressure': {'available': True, 'pressure': -2, 'events': [{'dataset': 'ecos_월별', 'indicator': '원달러', 'latest': 1433.3, 'diff': -36.700000000000045, 'chg1_pct': -2.4965986394557826, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.8032231183175185, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '원달러', 'latest': 1433.3, 'diff': -36.700000000000045, 'chg1_pct': -2.4965986394557826, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.8032231183175185, 'pressure_component': -1}, {'dataset': 'ecos_분기별', 'indicator': '원달러', 'latest': 1433.3, 'diff': 50.0, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': 1}, {'dataset': 'ecos_일별', 'indicator': '원달러', 'latest': 1433.3, 'diff': -3.7999999999999545, 'chg1_pct': -0.26442140421681914, 'chg20_pct': -1.7075846934576977, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.1811256129128451, 'pressure_component': -1}, {'dataset': 'ext_일별', 'indicator': '원달러', 'latest': 1433.3, 'diff': -3.7999999999999545, 'chg1_pct': -0.26442140421681914, 'chg20_pct': -1.7075846934576977, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.1811256129128451, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '달러인덱스_dxy', 'latest': 108.37000274658205, 'diff': -0.11999511718747158, 'chg1_pct': -0.11060477421904746, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.4471272865573326, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '달러인덱스_dxy', 'latest': 108.37000274658205, 'diff': -0.11999511718747158, 'chg1_pct': -0.11060477421904746, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.4471272865573326, 'pressure_component': -1}, {'dataset': 'ecos_분기별', 'indicator': '달러인덱스_dxy', 'latest': 108.37000274658205, 'diff': 4.389999389648452, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': 1}]}, 'basis': 'DART 사업보고서의 내수/수출·지역별 매출 또는 사용자가 입력한 외부 CSV export_ratio를 우선 사용'}, 'raw_material_sensitivity': {'score': 0, 'material_role': False, 'role_evidence': [], 'raw_material_ratio_pct': None, 'raw_material_ratio_level': 'unknown', 'macro_pressure': {'available': True, 'pressure': -2, 'events': [{'dataset': 'ecos_월별', 'indicator': '유가_wti', 'latest': 72.52999877929688, 'diff': 0.80999755859375, 'chg1_pct': 1.129388657009578, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.0900110344548785, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '유가_brent', 'latest': 76.76000213623047, 'diff': 2.1200027465820312, 'chg1_pct': 2.8403038101793454, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.07050261999290205, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '유가_평균', 'latest': 74.64500045776367, 'diff': 1.4650001525878906, 'chg1_pct': 2.001913291170454, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.08004749088615722, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '유가_브렌트_wti_스프레드', 'latest': 4.230003356933594, 'diff': 1.3100051879882812, 'chg1_pct': 44.863219501998806, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.14118584991608704, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '유가_wti', 'latest': 72.52999877929688, 'diff': 0.80999755859375, 'chg1_pct': 1.129388657009578, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.0900110344548785, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '유가_brent', 'latest': 76.76000213623047, 'diff': 2.1200027465820312, 'chg1_pct': 2.8403038101793454, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.07050261999290205, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '유가_평균', 'latest': 74.64500045776367, 'diff': 1.4650001525878906, 'chg1_pct': 2.001913291170454, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.08004749088615722, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '유가_브렌트_wti_스프레드', 'latest': 4.230003356933594, 'diff': 1.3100051879882812, 'chg1_pct': 44.863219501998806, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.14118584991608704, 'pressure_component': 1}]}, 'basis': 'DART 사업보고서 원재료/생산설비·원재료 가격 추이 또는 company.yaml의 명시 제품/소재 키워드 사용'}, 'equipment_regulation_sensitivity': {'score': 0, 'equipment_role': False, 'role_evidence': [], 'macro_pressure': {'available': True, 'pressure': 0, 'keyword_count': 0, 'method': 'recent_regulation_keyword_count_tail30'}, 'basis': 'BIS/수출통제 등 규제 뉴스 텍스트와 company.yaml의 반도체 장비 키워드 매칭'}, 'backend_hbm_memory_demand_sensitivity': {'score': 1, 'backend_role': True, 'hbm_memory_linked': True, 'role_evidence': ['fan-out', 'packaging', 'plp', 'wlp', '첨단 패키징', '패키징', '후공정'], 'macro_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': 'krx_반도체_프록시_kodex반도체', 'latest': 32014.3125, 'diff': 3507.337890625, 'chg1_pct': 12.30343780315275, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.18331557890038772, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': 'sox_반도체_지수', 'latest': 5015.85009765625, 'diff': 35.919921875, 'chg1_pct': 0.7212936849935847, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.6646211220983145, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': 'krx_반도체_프록시_kodex반도체_수익률_1일', 'latest': 0.3792886729442557, 'diff': 0.3447182972477592, 'chg1_pct': 997.1494098708749, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.35420305097648613, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': 'krx_반도체_프록시_kodex반도체_수익률_5일', 'latest': -5.5515188839594725, 'diff': -8.35841416393054, 'chg1_pct': -297.78147491190686, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.2527543212676036, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': 'krx_반도체_프록시_kodex반도체_수익률_20일', 'latest': 6.540982325769562, 'diff': 0.6683148516634763, 'chg1_pct': 11.380090131277253, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.6879667665088928, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': 'krx_반도체_프록시_kodex반도체_수익률_60일', 'latest': 1.041668143539054, 'diff': 12.338421798583655, 'chg1_pct': -109.22095121613893, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.04109655093342648, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': 'krx_반도체_프록시_kodex반도체_변동성_20일', 'latest': 35.52303117978294, 'diff': 3.4223090233793982, 'chg1_pct': 10.661158981735586, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.6181252900585328, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': 'krx_반도체_프록시_kodex반도체_변동성_z_252일', 'latest': 0.2116499623501054, 'diff': 0.1569389341802883, 'chg1_pct': 286.8506394966054, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.11496041415598768, 'pressure_component': 1}]}, 'basis': 'WSTS/SIA 등 반도체·메모리 수요 proxy 또는 로컬 시장/월별 데이터의 메모리/HBM/반도체 지표 변화율 사용'}, 'deeptech_loss_rate_sensitivity': {'score': 1, 'deeptech_role': True, 'loss_making': False, 'fcf_negative': False, 'operating_margin_pct': 4.55683459896942, 'net_margin_pct': None, 'fcf': 48916811853.0, 'macro_pressure': {'available': True, 'pressure': -3, 'events': [{'dataset': 'ecos_월별', 'indicator': '국고채_10년', 'latest': 2.859, 'diff': 0.0040000000000000036, 'chg1_pct': 0.14010507880910517, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.09465585920968961, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '국고채_3년', 'latest': 2.573, 'diff': -0.02300000000000013, 'chg1_pct': -0.8859784283513195, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.0988952356963113, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '콜금리', 'latest': 3.074, 'diff': -0.2530000000000001, 'chg1_pct': -7.604448452058921, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.6867205424612344, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': 'cd금리_91일', 'latest': 3.03, 'diff': -0.3600000000000003, 'chg1_pct': -10.619469026548678, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.5352815888370408, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '회사채_aa-', 'latest': 3.204, 'diff': -0.07999999999999963, 'chg1_pct': -2.436053593179044, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.08695263179744805, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '회사채_bbb-', 'latest': 8.963, 'diff': -0.09100000000000108, 'chg1_pct': -1.0050806273470436, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.4646386413768238, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '국고채_10년_3년_스프레드', 'latest': 0.286, 'diff': 0.02700000000000008, 'chg1_pct': 10.42471042471047, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.0950108580554697, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '국고채_10년', 'latest': 2.859, 'diff': 0.0040000000000000036, 'chg1_pct': 0.14010507880910517, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.09465585920968961, 'pressure_component': 1}]}, 'basis': 'DCF/현재가치 원리에 따라 미래 현금흐름 비중이 큰 딥테크·적자·FCF 음수 기업은 금리 충격에 민감하게 표시'}, 'high_debt_credit_spread_sensitivity': {'score': 1, 'debt_ratio_pct': 183.67051891918013, 'debt_ratio_percentile': {'available': True, 'observations': 60, 'current': 183.67051891918013, 'pctl_rank': 0.8667, 'q20': 19.50589025876336, 'q50': 31.756309575260122, 'q80': 99.5871247418233, 'method': 'same_field_cross_section_percentile_latest_finance_csv'}, 'high_debt_by_same_field_p80': True, 'macro_pressure': {'available': True, 'pressure': -3, 'events': [{'dataset': 'ecos_월별', 'indicator': '회사채_aa-', 'latest': 3.204, 'diff': -0.07999999999999963, 'chg1_pct': -2.436053593179044, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.08695263179744805, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '회사채_bbb-', 'latest': 8.963, 'diff': -0.09100000000000108, 'chg1_pct': -1.0050806273470436, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.4646386413768238, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '신용스프레드_aa-', 'latest': 0.6310000000000002, 'diff': -0.056999999999999496, 'chg1_pct': -8.284883720930159, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.6489016323900529, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '신용스프레드_bbb-', 'latest': 6.389999999999999, 'diff': -0.06800000000000139, 'chg1_pct': -1.0529575720037432, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.4609312370435463, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '회사채_aa-', 'latest': 3.204, 'diff': -0.07999999999999963, 'chg1_pct': -2.436053593179044, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.08695263179744805, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '회사채_bbb-', 'latest': 8.963, 'diff': -0.09100000000000108, 'chg1_pct': -1.0050806273470436, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.4646386413768238, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '신용스프레드_aa-', 'latest': 0.6310000000000002, 'diff': -0.056999999999999496, 'chg1_pct': -8.284883720930159, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.6489016323900529, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '신용스프레드_bbb-', 'latest': 6.389999999999999, 'diff': -0.06800000000000139, 'chg1_pct': -1.0529575720037432, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.4609312370435463, 'pressure_component': -1}]}, 'basis': '회사채/신용스프레드 확대와 기업별 부채비율 cross-section 분위수 결합'}}, 'note': '숫자 노출도가 없으면 임의 수치를 만들지 않고 company.yaml 명시 키워드와 로컬 산출물만 사용합니다.'}

### objective_macro_factor_model
- as_of_date: 2025-01-31
- final_signal: -0.10495039
- core_signal: 0.04504961
- event_overlay: -0.15
- score_equivalent: -0.839603
- factors: [{'name': 'interest_rate', 'signal': -0.13350982584845847, 'weight': 0.2, 'available': True, 'source_columns': ['ecos_월별.국고채_10년', 'ecos_월별.국고채_3년', 'ecos_월별.콜금리', 'ecos_월별.cd금리_91일', 'ecos_월별.국고채_10년_3년_스프레드', 'ecos_월별.한국은행_기준금리', 'ecos_월별.미국_연방기금금리_dff', 'ecos_월별.미국_정책금리_상단'], 'notes': ['Chen-Roll-Ross(1986): 금리와 위험프리미엄은 주식수익률의 거시 요인'], 'evidence': {'ecos_월별.국고채_10년': {'latest': 2.859, 'robust_z_level': 0.2566081714668451, 'robust_z_momentum': -0.5240388050827618, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.국고채_3년': {'latest': 2.573, 'robust_z_level': 0.3235874200426437, 'robust_z_momentum': -0.2158027634009677, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.콜금리': {'latest': 3.074, 'robust_z_level': 0.9524603024574667, 'robust_z_momentum': -0.12177512510639678, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.cd금리_91일': {'latest': 3.03, 'robust_z_level': 0.8045605381165919, 'robust_z_momentum': -0.10278008620368999, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.국고채_10년_3년_스프레드': {'latest': 0.286, 'robust_z_level': 0.1519478021978029, 'robust_z_momentum': 0.7292613861386138, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.한국은행_기준금리': {'latest': 3.0, 'robust_z_level': 0.8993333333333333, 'robust_z_momentum': -0.11859340659340659, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.미국_연방기금금리_dff': {'latest': 4.33, 'robust_z_level': 0.6624553571428572, 'robust_z_momentum': -0.0291647186045261, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.미국_정책금리_상단': {'latest': 4.5, 'robust_z_level': 0.6745, 'robust_z_momentum': -0.034756843800322075, 'periods': 20, 'higher_is_good': False}}}, {'name': 'yield_curve', 'signal': 0.18965649365276024, 'weight': 0.13, 'available': True, 'source_columns': ['ecos_월별.국고채_10년_3년_스프레드', 'ecos_월별.미국_국채_10년_13주_스프레드', 'ecos_월별.미국_국채_10년_2년_스프레드', 'ecos_월별.국고채_10년_3년_스프레드_diff', 'ecos_월별.국고채_10년_3년_스프레드_pct_change', 'ecos_월별.국고채_10년_3년_스프레드_ma5', 'ecos_월별.국고채_10년_3년_스프레드_ma20', 'ecos_월별.국고채_10년_3년_스프레드_trend'], 'notes': ['Estrella-Hardouvelis(1991): 장단기 금리차 축소/역전은 경기둔화 신호'], 'evidence': {'ecos_월별.국고채_10년_3년_스프레드': {'latest': 0.286, 'robust_z_level': 0.1519478021978029, 'robust_z_momentum': 0.7292613861386138, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.미국_국채_10년_13주_스프레드': {'latest': 0.3809995651245117, 'robust_z_level': 0.0, 'robust_z_momentum': 1.3756094462239592, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.미국_국채_10년_2년_스프레드': {'latest': 0.348999767303467, 'robust_z_level': 0.2438767899192071, 'robust_z_momentum': 1.3396720431847133, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.국고채_10년_3년_스프레드_diff': {'latest': 0.02700000000000008, 'robust_z_level': 0.39408988764046193, 'robust_z_momentum': 0.0, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.국고채_10년_3년_스프레드_pct_change': {'latest': 0.1042471042471047, 'robust_z_level': 0.479783530739977, 'robust_z_momentum': -0.09318199653707888, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.국고채_10년_3년_스프레드_ma5': {'latest': 0.20679999999999993, 'robust_z_level': -0.12043246376811599, 'robust_z_momentum': 0.7445389898989905, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.국고채_10년_3년_스프레드_ma20': {'latest': 0.12825, 'robust_z_level': -1.1338113817633104, 'robust_z_momentum': 0.1800458047485878, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.국고채_10년_3년_스프레드_trend': {'latest': 0.07854999999999993, 'robust_z_level': 0.7392978105451296, 'robust_z_momentum': 0.15497621734924216, 'periods': 20, 'higher_is_good': True}}}, {'name': 'credit_liquidity', 'signal': 0.3000446248951345, 'weight': 0.14, 'available': True, 'source_columns': ['ecos_월별.회사채_aa-', 'ecos_월별.회사채_bbb-', 'ecos_월별.신용스프레드_aa-', 'ecos_월별.신용스프레드_bbb-', 'ecos_월별.미국_회사채_aaa', 'ecos_월별.미국_회사채_bbb', 'ecos_월별.미국_하이일드_스프레드', 'ecos_월별.미국_ig_스프레드'], 'notes': ['Han(2017), Lamont-Polk-Saa-Requejo(2001): 신용/조달 여건은 기대수익률과 재무제약 기업에 중요'], 'evidence': {'ecos_월별.회사채_aa-': {'latest': 3.204, 'robust_z_level': 0.3351457742484402, 'robust_z_momentum': -0.45801092969497575, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.회사채_bbb-': {'latest': 8.963, 'robust_z_level': 0.19686898839137604, 'robust_z_momentum': -1.2803438076986784, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.신용스프레드_aa-': {'latest': 0.6310000000000002, 'robust_z_level': 0.0, 'robust_z_momentum': -0.23259734790959727, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.신용스프레드_bbb-': {'latest': 6.389999999999999, 'robust_z_level': -0.845545454545457, 'robust_z_momentum': -0.8837044019625171, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.미국_회사채_aaa': {'latest': 4.9, 'robust_z_level': 1.9462048229668867, 'robust_z_momentum': 10.252399999999962, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.미국_회사채_bbb': {'latest': 5.51, 'robust_z_level': -1.1557120790251267, 'robust_z_momentum': -1.0121079412587617, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.미국_하이일드_스프레드': {'latest': 2.68, 'robust_z_level': -3.3593013906114266, 'robust_z_momentum': -3.2279642857142847, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.미국_ig_스프레드': {'latest': 0.82, 'robust_z_level': -3.1966623278269566, 'robust_z_momentum': -4.047000000000002, 'periods': 20, 'higher_is_good': False}}}, {'name': 'fx_exposure', 'signal': 0.004355662701780644, 'weight': 0.1, 'available': True, 'source_columns': ['ecos_월별.원달러', 'ecos_월별.달러인덱스_dxy', 'ecos_월별.원달러_diff', 'ecos_월별.원달러_pct_change'], 'notes': ['Jorion(1990): 환율 노출은 기업별 수출·수입원가·외화부채 민감도에 따라 다르게 해석'], 'evidence': {'ecos_월별.원달러': {'latest': 1433.3, 'robust_z_level': 1.6817195056421286, 'robust_z_momentum': 0.23374212751982795, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.달러인덱스_dxy': {'latest': 108.37000274658205, 'robust_z_level': 1.5297640396086467, 'robust_z_momentum': 0.0785329262214312, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.원달러_diff': {'latest': -36.700000000000045, 'robust_z_level': -1.5324334277620368, 'robust_z_momentum': -0.5410961182994475, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.원달러_pct_change': {'latest': -0.024965986394557826, 'robust_z_level': -1.2921420788763545, 'robust_z_momentum': -0.43795162651475245, 'periods': 20, 'higher_is_good': True}, 'company_fx_exposure': {'fx_net_exposure': -0.1, 'source': 'vc_role_prior'}}}, {'name': 'inflation_commodity', 'signal': -0.01701245025134214, 'weight': 0.1, 'available': True, 'source_columns': ['ecos_월별.유가_wti', 'ecos_월별.유가_brent', 'ecos_월별.천연가스', 'ecos_월별.유가_평균', 'ecos_월별.유가_브렌트_wti_스프레드', 'ecos_월별.구리_천연가스_평균', 'ecos_월별.cpi_전년비', 'ecos_월별.유가_wti_diff', 'ecos_월별.구리', 'ecos_월별.구리_천연가스_평균', 'ecos_월별.구리_diff'], 'notes': ['Fama-Schwert(1977): 인플레이션 압력은 자산수익률과 관련, Kilian(2009): 원자재는 비용/수요 성격을 구분'], 'evidence': {'negative_cost_block': {'ecos_월별.유가_wti': {'latest': 72.52999877929688, 'robust_z_level': 0.241716979572152, 'robust_z_momentum': 0.26232440998125445, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.유가_brent': {'latest': 76.76000213623047, 'robust_z_level': 0.12933714567069254, 'robust_z_momentum': 0.39242057418494664, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.천연가스': {'latest': 3.0439999103546143, 'robust_z_level': 0.3161176091261314, 'robust_z_momentum': 0.4636770938227202, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.유가_평균': {'latest': 74.64500045776367, 'robust_z_level': 0.19109120289815704, 'robust_z_momentum': 0.36301323009971875, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.유가_브렌트_wti_스프레드': {'latest': 4.230003356933594, 'robust_z_level': -0.3021417407544682, 'robust_z_momentum': 0.10081445783132534, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.구리_천연가스_평균': {'latest': 3.652999997138977, 'robust_z_level': 0.7223252090097215, 'robust_z_momentum': 0.36605609458856103, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.cpi_전년비': {'latest': 115.71, 'robust_z_level': 1.6319526893326133, 'robust_z_momentum': -0.04287552839664985, 'periods': 20, 'higher_is_good': False}, 'ecos_월별.유가_wti_diff': {'latest': 0.80999755859375, 'robust_z_level': -0.027687604719261082, 'robust_z_momentum': 1.06578491186151, 'periods': 20, 'higher_is_good': False}}, 'copper_demand_proxy': {'ecos_월별.구리': {'latest': 4.26200008392334, 'robust_z_level': 0.6508978302240961, 'robust_z_momentum': 0.41242297891816726, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.구리_천연가스_평균': {'latest': 3.652999997138977, 'robust_z_level': 0.7223252090097215, 'robust_z_momentum': 0.36605609458856103, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.구리_diff': {'latest': 0.27600002288818404, 'robust_z_level': 1.3565229604340174, 'robust_z_momentum': 1.6575375728812471, 'periods': 20, 'higher_is_good': True}}}}, {'name': 'business_cycle', 'signal': -0.16291634465815252, 'weight': 0.11, 'available': True, 'source_columns': ['ecos_월별.bsi_전산업_실적', 'ecos_월별.bsi_전산업_전망', 'ecos_월별.gdp성장률_전기비', 'ecos_월별.gdp성장률_전년비', 'ecos_월별.미국_기업심리_bsi대용', 'ecos_월별.oecd_cli_한국', 'ecos_월별.oecd_cli_미국', 'ecos_월별.g20_cli'], 'notes': ['Long(2022) 및 경기선행지수 문헌: CLI/산업활동 개선은 주식시장 환경 개선 신호'], 'evidence': {'ecos_월별.bsi_전산업_실적': {'latest': 64.0, 'robust_z_level': -1.68625, 'robust_z_momentum': -0.6007786461326282, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.bsi_전산업_전망': {'latest': 62.0, 'robust_z_level': -2.0235, 'robust_z_momentum': -0.4956798412723641, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.gdp성장률_전기비': {'latest': -0.2, 'robust_z_level': -0.8584545454545455, 'robust_z_momentum': -0.4761176470588235, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.gdp성장률_전년비': {'latest': 0.0, 'robust_z_level': -1.4839000000000004, 'robust_z_momentum': -0.2196046511627907, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.미국_기업심리_bsi대용': {'latest': 98.96989, 'robust_z_level': -0.4870537442130345, 'robust_z_momentum': 0.5193856107372645, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.oecd_cli_한국': {'latest': 99.58501, 'robust_z_level': 0.0, 'robust_z_momentum': 0.6274702463616276, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.oecd_cli_미국': {'latest': 99.93491, 'robust_z_level': 0.40275067352437244, 'robust_z_momentum': 0.6931424551942892, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.g20_cli': {'latest': 100.0314, 'robust_z_level': 0.23122541793997317, 'robust_z_momentum': 0.039467681425724904, 'periods': 20, 'higher_is_good': True}}}, {'name': 'market_risk', 'signal': 0.1707209624681265, 'weight': 0.11, 'available': True, 'source_columns': ['ecos_월별.s&p500', 'ecos_월별.kospi_지수_수익률_1일', 'ecos_월별.kospi_지수_수익률_5일', 'ecos_월별.kospi_지수_수익률_20일', 'ecos_월별.kospi_지수_수익률_60일', 'ecos_월별.kospi_지수_변동성_z_252일', 'ecos_월별.kospi_지수_모멘텀_20_60', 'ecos_월별.kosdaq_지수_수익률_1일'], 'notes': ['Chen-Roll-Ross(1986): 시장 공통요인과 개별기업 신호 분리 필요'], 'evidence': {'ecos_월별.s&p500': {'latest': 6040.53, 'robust_z_level': 1.8019124528446893, 'robust_z_momentum': 0.8143594227085243, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.kospi_지수_수익률_1일': {'latest': 0.84715338468766, 'robust_z_level': 0.6935440825129154, 'robust_z_momentum': 0.6014991977015994, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.kospi_지수_수익률_5일': {'latest': -0.765922866076918, 'robust_z_level': -0.2834994694307879, 'robust_z_momentum': -0.3209628727657771, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.kospi_지수_수익률_20일': {'latest': 3.089789908203322, 'robust_z_level': 0.6432856556749689, 'robust_z_momentum': 0.056809284145997674, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.kospi_지수_수익률_60일': {'latest': -1.7998717540542608, 'robust_z_level': -0.1828965442200523, 'robust_z_momentum': -0.48917590492916724, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.kospi_지수_변동성_z_252일': {'latest': -0.7068360061469559, 'robust_z_level': -0.4871154190258629, 'robust_z_momentum': 0.7571826763948436, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.kospi_지수_모멘텀_20_60': {'latest': 4.889661662257582, 'robust_z_level': 0.8537267253367549, 'robust_z_momentum': 0.8727854440771001, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.kosdaq_지수_수익률_1일': {'latest': 0.6533031871038819, 'robust_z_level': 0.12205156353738685, 'robust_z_momentum': -0.04569456818979612, 'periods': 20, 'higher_is_good': True}}}, {'name': 'semiconductor_cycle', 'signal': 0.049974129518033476, 'weight': 0.11, 'available': True, 'source_columns': ['ecos_월별.회사채_bbb-', 'ecos_월별.신용스프레드_bbb-', 'ecos_월별.krx_반도체_프록시_kodex반도체', 'ecos_월별.sox_반도체_지수', 'ecos_월별.krx_반도체_프록시_kodex반도체_수익률_1일', 'ecos_월별.krx_반도체_프록시_kodex반도체_수익률_5일', 'ecos_월별.krx_반도체_프록시_kodex반도체_수익률_20일', 'ecos_월별.krx_반도체_프록시_kodex반도체_수익률_60일', 'ecos_월별.krx_반도체_프록시_kodex반도체_변동성_20일', 'ecos_월별.krx_반도체_프록시_kodex반도체_변동성_z_252일', 'ecos_월별.krx_반도체_프록시_kodex반도체_모멘텀_20_60', 'ecos_월별.sox_반도체_지수_수익률_1일'], 'notes': ['Aubry-Renou-Maissant(2014), Liu-Chung-Chang(2013): 반도체 사이클은 매출/가동률/재고/시장지표의 복합 신호'], 'evidence': {'positive_cycle_block': {'ecos_월별.회사채_bbb-': {'latest': 8.963, 'robust_z_level': 0.19686898839137604, 'robust_z_momentum': -1.2803438076986784, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.신용스프레드_bbb-': {'latest': 6.389999999999999, 'robust_z_level': -0.845545454545457, 'robust_z_momentum': -0.8837044019625171, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.krx_반도체_프록시_kodex반도체': {'latest': 32014.3125, 'robust_z_level': 0.6032489762704284, 'robust_z_momentum': -0.3601525436398205, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.sox_반도체_지수': {'latest': 5015.85009765625, 'robust_z_level': 1.5158706629284944, 'robust_z_momentum': -0.1306645107439554, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.krx_반도체_프록시_kodex반도체_수익률_1일': {'latest': 0.3792886729442557, 'robust_z_level': 0.18299185363330858, 'robust_z_momentum': 0.5445790171063108, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.krx_반도체_프록시_kodex반도체_수익률_5일': {'latest': -5.5515188839594725, 'robust_z_level': -1.5677134842259872, 'robust_z_momentum': -2.4838486435264975, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.krx_반도체_프록시_kodex반도체_수익률_20일': {'latest': 6.540982325769562, 'robust_z_level': 0.7959698885454388, 'robust_z_momentum': -0.4509734062252682, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.krx_반도체_프록시_kodex반도체_수익률_60일': {'latest': 1.041668143539054, 'robust_z_level': 0.06354203304751885, 'robust_z_momentum': -0.6478348513072303, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.krx_반도체_프록시_kodex반도체_변동성_20일': {'latest': 35.52303117978294, 'robust_z_level': 1.4097242148332814, 'robust_z_momentum': 1.898445816651709, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.krx_반도체_프록시_kodex반도체_변동성_z_252일': {'latest': 0.2116499623501054, 'robust_z_level': 0.3983042984146365, 'robust_z_momentum': 1.109588552020106, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.krx_반도체_프록시_kodex반도체_모멘텀_20_60': {'latest': 5.499314182230508, 'robust_z_level': 0.7197906125045503, 'robust_z_momentum': 0.761318008979416, 'periods': 20, 'higher_is_good': True}, 'ecos_월별.sox_반도체_지수_수익률_1일': {'latest': -0.2918119587188572, 'robust_z_level': -0.30620824168251, 'robust_z_momentum': 0.8543181331847836, 'periods': 20, 'higher_is_good': True}}, 'inventory_block': {}, 'semiconductor_cycle_beta': 1.0}}]
- missing_factors: []
- coverage_ratio: 1.0
- source_policy: Only rows with date <= as_of_date are used; future macro rows in refreshed CSVs are excluded.
- methodology: {'policy': 'as_of 이전 행만 사용; 수치형 core factor + 제한된 event overlay; 최종 Buy/Hold/Sell threshold 없음', 'factor_weights_initial_prior': {'interest_rate': 0.2, 'yield_curve': 0.13, 'credit_liquidity': 0.14, 'fx_exposure': 0.1, 'inflation_commodity': 0.1, 'business_cycle': 0.11, 'market_risk': 0.11, 'semiconductor_cycle': 0.11}, 'event_overlay_clip': [-0.2, 0.1], 'citations_in_comments': ['Chen, Roll & Ross 1986', 'Estrella & Hardouvelis 1991', 'Fama & Schwert 1977', 'Jorion 1990', 'Han 2017', 'Aubry & Renou-Maissant 2014', 'Liu, Chung & Chang 2013', 'Baker, Bloom & Davis 2016', 'Glasserman & Lin 2023'], 'event_overlay_evidence': {'available': True, 'rows_used_90d': 4, 'raw': -0.14999999999999994, 'clipped': -0.14999999999999994, 'examples': ['2024-12-01 00:00:00 100.0 fred 7.0 25.0 10.0 30.0 72.0 51000.0 240.0 2026.0 medicare program; contract year 2027 policy and technical changes to the medicare ad', '2025-01-01 00:00:00 100.0 usgs 7.0 25.0 10.0 30.0 72.0 51000.0 240.0 2026.0 medicare program; contract year 2027 policy and technical changes to the medicare ad', '2024-12-01 00:00:00 100.0 fred 7.0 25.0 10.0 30.0 72.0 51000.0 240.0 2026.0 medicare program; contract year 2027 policy and technical changes to the medicare ad', '2025-01-01 00:00:00 100.0 usgs 7.0 25.0 10.0 30.0 72.0 51000.0 240.0 2026.0 medicare program; contract year 2027 policy and technical changes to the medicare ad']}}
- company_sensitivity: {'fx_export_sensitivity': 0.2, 'fx_cost_sensitivity': 0.2, 'fx_debt_sensitivity': 0.1, 'interest_debt_sensitivity': 0.45, 'liquidity_funding_sensitivity': 0.45, 'semiconductor_cycle_beta': 1.0, 'commodity_cost_sensitivity': 0.25, 'source': 'vc_role_prior', 'vc_role': '', 'fx_net_exposure': -0.1}
- source_files: []

### macro_numeric_criteria
- ecos_일별: {'국고채_10년': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 3.4055999999999997, 'low': 1.683, 'high_q': 0.8, 'low_q': 0.2, 'latest': 2.859, 'zone': 'neutral'}, '국고채_3년': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 3.329, 'low': 1.2584, 'high_q': 0.8, 'low_q': 0.2, 'latest': 2.573, 'zone': 'neutral'}, '콜금리': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 3.4646, 'low': 0.74, 'high_q': 0.8, 'low_q': 0.2, 'latest': 3.074, 'zone': 'neutral'}, 'cd금리_91일': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 3.59, 'low': 1.05, 'high_q': 0.8, 'low_q': 0.2, 'latest': 3.03, 'zone': 'neutral'}, '국고채_10년_3년_스프레드': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 0.5090000000000002, 'low': 0.084, 'high_q': 0.8, 'low_q': 0.2, 'latest': 0.286, 'zone': 'neutral'}, '회사채_aa-': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 4.058, 'low': 2.0711999999999997, 'high_q': 0.8, 'low_q': 0.2, 'latest': 3.204, 'zone': 'neutral'}, '회사채_bbb-': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 10.402, 'low': 8.278, 'high_q': 0.8, 'low_q': 0.2, 'latest': 8.963, 'zone': 'neutral'}, '신용스프레드_aa-': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 0.9770000000000004, 'low': 0.499, 'high_q': 0.8, 'low_q': 0.2, 'latest': 0.6310000000000002, 'zone': 'neutral'}, '신용스프레드_bbb-': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 7.2010000000000005, 'low': 6.532, 'high_q': 0.8, 'low_q': 0.2, 'latest': 6.389999999999999, 'zone': 'low'}, '원달러': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 1330.4, 'low': 1125.8, 'high_q': 0.8, 'low_q': 0.2, 'latest': 1433.3, 'zone': 'high'}}
- ext_일별: {'달러인덱스_dxy': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 104.20999908447266, 'low': 93.41800231933594, 'high_q': 0.8, 'low_q': 0.2, 'latest': 108.37000274658205, 'zone': 'high'}, '미국_국채_10년': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 3.9489998817443848, 'low': 1.4893999814987182, 'high_q': 0.8, 'low_q': 0.2, 'latest': 4.568999767303467, 'zone': 'high'}, '미국_국채_13주': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 4.862999916076659, 'low': 0.0900000035762786, 'high_q': 0.8, 'low_q': 0.2, 'latest': 4.188000202178955, 'zone': 'neutral'}, '미국_국채_10년_13주_스프레드': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 1.2469999648630619, 'low': -0.7792001724243165, 'high_q': 0.8, 'low_q': 0.2, 'latest': 0.3809995651245117, 'zone': 'neutral'}, '미국_국채_10년_2년_스프레드': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 0.6159999799728393, 'low': -0.3670000648498535, 'high_q': 0.8, 'low_q': 0.2, 'latest': 0.348999767303467, 'zone': 'neutral'}, '유가_wti': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 80.63599853515625, 'low': 54.79599838256836, 'high_q': 0.8, 'low_q': 0.2, 'latest': 72.52999877929688, 'zone': 'neutral'}, '유가_brent': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 85.02999877929688, 'low': 61.60600051879883, 'high_q': 0.8, 'low_q': 0.2, 'latest': 76.76000213623047, 'zone': 'neutral'}, '유가_평균': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 82.98500061035156, 'low': 57.95400047302246, 'high_q': 0.8, 'low_q': 0.2, 'latest': 74.64500045776367, 'zone': 'neutral'}, '천연가스': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 3.964799976348876, 'low': 2.2647999763488773, 'high_q': 0.8, 'low_q': 0.2, 'latest': 3.0439999103546143, 'zone': 'neutral'}, '구리': {'method': 'empirical_percentile', 'lookback_observations': 2588, 'high': 4.276999950408936, 'low': 2.760499954223633, 'high_q': 0.8, 'low_q': 0.2, 'latest': 4.26200008392334, 'zone': 'neutral'}}

