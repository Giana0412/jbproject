# 📊 매크로 분석 리포트 (반도체 딥테크 섹터)

## 📘 지표 설명

### 🔢 점수 Score
- 매크로 환경을 종합한 점수입니다.
- 양수는 위험자산에 우호적, 음수는 위험자산에 비우호적입니다.

| 점수 구간 | 의미 |
|---|---|
| +4 이상 | 강한 승인 우호 환경 |
| +2 ~ +3 | 승인 우호 |
| -1 ~ +1 | 중립 |
| -2 ~ -3 | 부결 우려 |
| -4 이하 | 강한 부결 우려 환경 |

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

- 생성 시각: 2026-06-11 12:33:02
- 신호: **REVIEW_REQUEST**
- 점수: 2
- 위험도: NEUTRAL
- 신뢰도: 0.33
- 커버리지: 100% (penalty: 0.0)

---

## 📌 한 줄 요약

매크로 환경 점수는 2점으로, 뚜렷한 우호/비우호 우위가 없어 보완확인이 필요합니다. 위험도는 NEUTRAL입니다.

---

## 📡 데이터 커버리지

- 사용 가능: ecos_일별, ext_일별, 시장벤치마크, ecos_월별, ecos_분기별, ext_월별, 뉴스, 규제
- 누락: 없음
- 커버리지 비율: 100%

---

## 🔍 판단 근거

- 미국 하이일드 스프레드 확대 → 글로벌 신용 리스크 증가
- 전체 시장 20일 수익률 양수 → 시장/섹터 방향성 우호
- 한국 시장 20일 수익률 양수 → 시장/섹터 방향성 우호
- 미국 시장 20일 수익률 양수 → 시장/섹터 방향성 우호
- 반도체 섹터 20일 수익률 양수 → 시장/섹터 방향성 우호
- 전체 시장 20/60일 모멘텀 양수 → 추세 우호
- 반도체 섹터 20/60일 모멘텀 양수 → 추세 우호
- 시장 risk-off 비율 25% 이하 → 벤치마크 약세 비중 낮음
- 한국 기준금리 인하 → 국내 유동성 완화
- CPI 전년비 116.3% — 고물가 구간 → 금리 인하 기대 약화
- BSI 전망 65.0 — 기업 경기 비관 우위
- 실업률 2.8% — 고용 양호
- GDP 전년비 0.7% — 저성장 구간 → 경기 부담
- oecd_cli_한국 99.69 상승 → 경기 개선 신호
- oecd_cli_미국 99.60 하락 → 경기 둔화 신호
- g20_cli 99.94 하락 → 경기 둔화 신호
- 뉴스 긍정/부정 신호 중립
- 규제 리스크 신호 약함
- ecos_일별/미국_회사채_aaa: 1기간 변화율 급등 주의 구간 (변화율 1.88%, z=0.75)
- ecos_일별/국고채_10년_3년_스프레드: rolling z-score 상단 2σ 이상 (변화율 0.00%, z=2.95)
- ecos_일별/kospi_지수: rolling z-score 상단 2σ 이상 (변화율 0.00%, z=2.14)
- ecos_일별/코스피200: rolling z-score 상단 2σ 이상 (변화율 0.00%, z=2.16)
- ext_일별/미국_회사채_aaa: 1기간 변화율 급등 주의 구간 (변화율 1.88%, z=0.75)
- ext_일별/국고채_10년_3년_스프레드: rolling z-score 상단 2σ 이상 (변화율 0.00%, z=2.95)
- ext_일별/kospi_지수: rolling z-score 상단 2σ 이상 (변화율 0.00%, z=2.14)
- ext_일별/코스피200: rolling z-score 상단 2σ 이상 (변화율 0.00%, z=2.16)
- 후공정/HBM·메모리 연계 기업 + 메모리/반도체 수요 proxy 개선 → 수요 민감도 우호
- 딥테크/장기 성장 기업 + 금리 상승 압력 → 할인율·자금조달 민감도 부담
- 부채비율 상위 20% 기업 + 신용스프레드 축소 압력 → 차입/신용 부담 완화
- 반도체 업황 직접 지표 개선(엔비디아·TSMC·SK하이닉스 추세, 반도체 생산지수·수출금액지수) → 반도체 연계 기업 수요 환경 우호

---

## 📊 항목별 핵심 수치 (Score Breakdown)

### ECOS 일별
- 국고채_10년_level: 2.786
- 국고채_10년_diff: 0.0
- 국고채_10년_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 3.385, 'low': 1.706, 'high_q': 0.8, 'low_q': 0.2}
- 국고채_3년_level: 2.347
- 국고채_3년_diff: 0.0
- 국고채_3년_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 3.307, 'low': 1.281, 'high_q': 0.8, 'low_q': 0.2}
- 콜금리_level: 2.582
- 콜금리_diff: 0.0
- 콜금리_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 3.4512, 'low': 0.75, 'high_q': 0.8, 'low_q': 0.2}
- cd금리_91일_level: 2.59
- cd금리_91일_diff: 0.0
- cd금리_91일_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 3.58, 'low': 1.09, 'high_q': 0.8, 'low_q': 0.2}
- 국고채_10년_3년_스프레드: 0.439
- 국고채_10년_3년_스프레드_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 0.5059999999999999, 'low': 0.0889999999999999, 'high_q': 0.8, 'low_q': 0.2}
- 원달러_level: 1381.4
- 원달러_diff: 0.0
- 원달러_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 1338.7, 'low': 1127.6399999999999, 'high_q': 0.8, 'low_q': 0.2}
- 신용스프레드_bbb-_level: 6.322
- 신용스프레드_bbb-_diff: 0.0
- 신용스프레드_aa-_level: 0.57
- 신용스프레드_aa-_diff: 0.0
- 국고채_10년_zone: `neutral`
- 국고채_3년_zone: `neutral`
- 콜금리_zone: `neutral`
- cd금리_91일_zone: `neutral`
- 원달러_zone: `high`
- 신용스프레드_bbb-_zone: `low`
- 신용스프레드_aa-_zone: `neutral`

### 외부 일별 (FRED·yfinance)
- 미국_국채_10년_2년_스프레드: 0.526
- 미국_국채_10년_2년_스프레드_diff: 0.0
- 미국_국채_10년_2년_스프레드_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 0.5901999926567075, 'low': -0.3580001831054691, 'high_q': 0.8, 'low_q': 0.2}
- 미국_국채_10년_level: 4.416
- 미국_국채_10년_diff: 0.0
- 미국_국채_10년_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 4.097200107574463, 'low': 1.5194000244140624, 'high_q': 0.8, 'low_q': 0.2}
- 미국_국채_13주_level: 4.232
- 미국_국채_13주_diff: 0.0
- 미국_국채_13주_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 4.710000038146973, 'low': 0.0949999988079071, 'high_q': 0.8, 'low_q': 0.2}
- 달러인덱스_dxy_level: 99.33
- 달러인덱스_dxy_diff: 0.0
- 달러인덱스_dxy_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 104.26000213623048, 'low': 93.5740005493164, 'high_q': 0.8, 'low_q': 0.2}
- 유가_평균_diff: 0.0
- 유가_wti_diff: 0.0
- 유가_brent_diff: 0.0
- 구리_diff: 0.0
- 미국_하이일드_스프레드_level: 3.32
- 미국_하이일드_스프레드_diff: 0.01
- 미국_국채_10년_zone: `high`
- 미국_국채_13주_zone: `neutral`
- 달러인덱스_dxy_zone: `neutral`

### ECOS 월별
- 한국_기준금리_level: 2.5
- 한국_기준금리_diff: -0.25
- 한국_기준금리_criteria: {'method': 'empirical_percentile', 'lookback_observations': 89, 'high': 3.5, 'low': 0.75, 'high_q': 0.8, 'low_q': 0.2}
- cpi_전년비_level: 116.27
- bsi_전산업_전망_level: 65.0
- 실업률_level: 2.75
- 한국_기준금리_zone: `neutral`
- cpi_전년비_zone: `high`
- bsi_전산업_전망_zone: `low`

### ECOS 분기별
- gdp성장률_전년비_level: 0.7
- gdp성장률_전기비_level: 0.6

### 외부 월별 (FRED·OECD)
- 미국_기준금리_ffr_level: 4.33
- 미국_기준금리_ffr_diff: 0.0
- 미국_기준금리_ffr_criteria: {'method': 'empirical_percentile', 'lookback_observations': 89, 'high': 4.83, 'low': 0.09, 'high_q': 0.8, 'low_q': 0.2}
- 미국_실업률_level: 4.3
- oecd_cli_한국_level: 99.6851
- oecd_cli_한국_diff: 0.0894
- oecd_cli_미국_level: 99.5989
- oecd_cli_미국_diff: -0.0269
- g20_cli_level: 99.9388
- g20_cli_diff: -0.0135
- 미국_기준금리_ffr_zone: `neutral`
- 미국_실업률_zone: `neutral`
- oecd_cli_한국_zone: `neutral`
- oecd_cli_미국_zone: `neutral`
- g20_cli_zone: `neutral`

### 뉴스/이슈
- positive_keyword_count: 0
- negative_keyword_count: 0

### 규제/정책
- regulation_risk_keyword_count: 0

---

## 📂 상세 데이터

### 시장벤치마크
- market_benchmark_available: True
- kospi_지수: 2697.67
- kosdaq_지수: 734.35
- krx_반도체_지수: 3218.54
- 코스피200: 359.62
- 나스닥: 19113.77
- sox_반도체_지수: 4758.0601
- s&p500: 5911.69
- 시장수익률_20일: 4.3482
- 시장수익률_60일: 3.4108
- 시장변동성_20일: 16.4531
- 시장변동성_z_252일: -0.4657
- 시장모멘텀_20_60: 0.9374
- 시장_risk_off_비율: 0.0714
- 한국시장수익률_20일: 4.4217
- 미국시장수익률_20일: 5.1381
- 반도체섹터수익률_20일: 6.2191
- 반도체섹터변동성_20일: 32.5753
- 반도체섹터모멘텀_20_60: 5.2687
- available_market_benchmark_columns: ['kospi_지수', 'kosdaq_지수', 'krx_반도체_지수', '코스피200', '나스닥', 'sox_반도체_지수', 's&p500', '시장수익률_20일', '시장수익률_60일', '시장변동성_20일', '시장변동성_z_252일', '시장모멘텀_20_60', '시장_risk_off_비율', '한국시장수익률_20일', '미국시장수익률_20일', '반도체섹터수익률_20일', '반도체섹터변동성_20일', '반도체섹터모멘텀_20_60']

### 변화율_rolling_기준
- score_raw: -2
- score_capped: -2
- details: {'ecos_일별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': -1, 'dataset_score_capped': -1, 'triggered_count': 5, 'triggered_items': [{'indicator': '미국_회사채_aaa', 'direction_rule': 'risk_up', 'z_alert': 0, 'shock_flag': 1, 'latest_1_period_change_pct': 1.875, 'latest_zscore': 0.7478, 'score_impact': -1}, {'indicator': '국고채_10년_3년_스프레드', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.9487, 'score_impact': -1}, {'indicator': 'kospi_지수', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.1416, 'score_impact': 1}, {'indicator': '코스피200', 'direction_rule': 'neutral', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.1639, 'score_impact': 0}, {'indicator': 'oecd_cli_한국', 'direction_rule': 'neutral', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.0243, 'score_impact': 0}]}, 'ext_일별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': -1, 'dataset_score_capped': -1, 'triggered_count': 5, 'triggered_items': [{'indicator': '미국_회사채_aaa', 'direction_rule': 'risk_up', 'z_alert': 0, 'shock_flag': 1, 'latest_1_period_change_pct': 1.875, 'latest_zscore': 0.7478, 'score_impact': -1}, {'indicator': '국고채_10년_3년_스프레드', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.9487, 'score_impact': -1}, {'indicator': 'kospi_지수', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.1416, 'score_impact': 1}, {'indicator': '코스피200', 'direction_rule': 'neutral', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.1639, 'score_impact': 0}, {'indicator': 'oecd_cli_한국', 'direction_rule': 'neutral', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.0243, 'score_impact': 0}]}, 'ecos_월별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': 0, 'dataset_score_capped': 0, 'triggered_count': 25, 'triggered_items': [{'indicator': '미국_국채_10년_13주_스프레드', 'direction_rule': 'risk_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -1515.3835, 'latest_zscore': -0.0157, 'score_impact': 2}, {'indicator': 'kospi_지수_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -54.3752, 'latest_zscore': -0.2655, 'score_impact': -2}, {'indicator': '나스닥_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -68.3561, 'latest_zscore': -0.1741, 'score_impact': -2}, {'indicator': 'sox_반도체_지수_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -66.1203, 'latest_zscore': -0.0355, 'score_impact': -2}, {'indicator': 's&p500_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -70.032, 'latest_zscore': -0.078, 'score_impact': -2}, {'indicator': '미국_하이일드_스프레드', 'direction_rule': 'risk_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -15.736, 'latest_zscore': -1.1139, 'score_impact': 2}, {'indicator': '미국_ig_스프레드', 'direction_rule': 'risk_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -15.5963, 'latest_zscore': -1.5973, 'score_impact': 2}, {'indicator': '원달러', 'direction_rule': 'risk_up', 'z_alert': 0, 'shock_flag': -1, 'latest_1_period_change_pct': -3.9694, 'latest_zscore': 1.0053, 'score_impact': 1}, {'indicator': '한국은행_기준금리', 'direction_rule': 'risk_up', 'z_alert': 0, 'shock_flag': -1, 'latest_1_period_change_pct': -9.0909, 'latest_zscore': 0.2438, 'score_impact': 1}, {'indicator': 'kosdaq_지수_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -1, 'latest_1_period_change_pct': -58.9637, 'latest_zscore': -0.9308, 'score_impact': -1}, {'indicator': '나스닥_수익률_20일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -1, 'latest_1_period_change_pct': -818.9173, 'latest_zscore': 0.9171, 'score_impact': -1}, {'indicator': '한국_기준금리', 'direction_rule': 'risk_up', 'z_alert': 0, 'shock_flag': -1, 'latest_1_period_change_pct': -9.0909, 'latest_zscore': 0.2438, 'score_impact': 1}]}, 'ext_월별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': 0, 'dataset_score_capped': 0, 'triggered_count': 25, 'triggered_items': [{'indicator': '미국_국채_10년_13주_스프레드', 'direction_rule': 'risk_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -1515.3835, 'latest_zscore': -0.0157, 'score_impact': 2}, {'indicator': 'kospi_지수_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -54.3752, 'latest_zscore': -0.2655, 'score_impact': -2}, {'indicator': '나스닥_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -68.3561, 'latest_zscore': -0.1741, 'score_impact': -2}, {'indicator': 'sox_반도체_지수_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -66.1203, 'latest_zscore': -0.0355, 'score_impact': -2}, {'indicator': 's&p500_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -70.032, 'latest_zscore': -0.078, 'score_impact': -2}, {'indicator': '미국_하이일드_스프레드', 'direction_rule': 'risk_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -15.736, 'latest_zscore': -1.1139, 'score_impact': 2}, {'indicator': '미국_ig_스프레드', 'direction_rule': 'risk_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -15.5963, 'latest_zscore': -1.5973, 'score_impact': 2}, {'indicator': '원달러', 'direction_rule': 'risk_up', 'z_alert': 0, 'shock_flag': -1, 'latest_1_period_change_pct': -3.9694, 'latest_zscore': 1.0053, 'score_impact': 1}, {'indicator': '한국은행_기준금리', 'direction_rule': 'risk_up', 'z_alert': 0, 'shock_flag': -1, 'latest_1_period_change_pct': -9.0909, 'latest_zscore': 0.2438, 'score_impact': 1}, {'indicator': 'kosdaq_지수_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -1, 'latest_1_period_change_pct': -58.9637, 'latest_zscore': -0.9308, 'score_impact': -1}, {'indicator': '나스닥_수익률_20일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -1, 'latest_1_period_change_pct': -818.9173, 'latest_zscore': 0.9171, 'score_impact': -1}, {'indicator': '한국_기준금리', 'direction_rule': 'risk_up', 'z_alert': 0, 'shock_flag': -1, 'latest_1_period_change_pct': -9.0909, 'latest_zscore': 0.2438, 'score_impact': 1}]}}

### 기업별_macro_민감도
- score: 1
- reasons: ['후공정/HBM·메모리 연계 기업 + 메모리/반도체 수요 proxy 개선 → 수요 민감도 우호', '딥테크/장기 성장 기업 + 금리 상승 압력 → 할인율·자금조달 민감도 부담', '부채비율 상위 20% 기업 + 신용스프레드 축소 압력 → 차입/신용 부담 완화', '반도체 업황 직접 지표 개선(엔비디아·TSMC·SK하이닉스 추세, 반도체 생산지수·수출금액지수) → 반도체 연계 기업 수요 환경 우호']
- details: {'company': '네패스', 'company_dir': 'nepes', 'field': '반도체', 'method': 'company_exposure_from_local_disclosures_and_yaml + macro_shock_from_official_timeseries_rolling_criteria', 'score_raw': 1, 'score_capped': 1, 'basis': {'macro_level': '한국은행 ECOS/FRED 등 공식 시계열의 과거분포 20/80 분위 기준', 'macro_rolling': 'rolling z-score ±2σ watch, ±3σ extreme 및 과거분포 5/95·1/99 분위 급등/급락 cutoff', 'export_fx': 'DART 사업보고서의 내수/수출·지역별 매출 또는 사용자가 입력한 외부 CSV export_ratio를 우선 사용', 'raw_material': 'DART 사업보고서 원재료/생산설비·원재료 가격 추이 또는 company.yaml의 명시 제품/소재 키워드 사용', 'equipment_regulation': 'BIS/수출통제 등 규제 뉴스 텍스트와 company.yaml의 반도체 장비 키워드 매칭', 'memory_hbm_demand': 'WSTS/SIA 등 반도체·메모리 수요 proxy 또는 로컬 시장/월별 데이터의 메모리/HBM/반도체 지표 변화율 사용', 'rate_sensitivity': 'DCF/현재가치 원리에 따라 미래 현금흐름 비중이 큰 딥테크·적자·FCF 음수 기업은 금리 충격에 민감하게 표시', 'credit_spread': '회사채/신용스프레드 확대와 기업별 부채비율 cross-section 분위수 결합', 'semicon_cycle_direct': '엔비디아·TSMC·SK하이닉스 주가 추세(ma5-ma20)를 수요 선행 지표로 활용; AMAT·ASML 주가 추세를 장비 투자 사이클 지표로 활용; semicon_cycle_signal(0~1)은 demand 60% + equipment 40% 가중 종합', 'market_size_position': 'WSTS/DART 기반 TAM·SAM·SOM 데이터로 기업의 시장 내 상대적 위치 측정; som_share_of_tam_pct 전년 대비 하락 + competitiveness_flag=1이면 경쟁력 약화 신호; market_position_score(0~1)는 som_share_momentum의 min-max 정규화', 'som_revenue_momentum': 'DART API 기반 분기 매출 QoQ/YoY 성장률 및 영업이익률 추이; Q4는 연간 누적에서 분기 차분 처리됨'}, 'context': {'slug': 'nepes', 'company_name': '네패스', 'field': '반도체', 'config_path': 'C:\\Agent_6.9\\data\\반도체\\네패스\\_company_common\\company.yaml', 'finance_csv_path': 'C:\\Agent_6.9\\data\\반도체\\네패스\\finance\\네패스_재무.csv', 'external_sensitivity_path': 'C:\\Agent_6.9\\data\\반도체\\_sector_common\\macro\\company_sensitivity_external.csv', 'role_flags': {'material_company': False, 'equipment_company': False, 'backend_packaging_company': True, 'hbm_memory_linked': True, 'deeptech_company': True, 'export_keyword_hint': False}, 'role_evidence': {'material_company': [], 'equipment_company': [], 'backend_packaging_company': ['후공정', '패키징', 'packaging', 'wlp', 'plp', 'fan-out'], 'hbm_memory_linked': ['첨단 패키징', '후공정', '패키징', 'wlp', 'fan-out', 'plp'], 'deeptech_company': ['기술', '패키징'], 'export_keyword_hint': []}, 'metrics': {'sales': 133961950906.0, 'operating_income': 10869559082.0, 'net_income': 1161415872.0, 'fcf': 6742423559.0, 'debt_ratio_pct': 185.1982551218409, 'current_ratio_pct': 87.25874012065363, 'loss_making': False, 'fcf_negative': False, 'interest_bearing_debt_ratio_pct': 47.5614}, 'metric_percentiles': {'debt_ratio_pct': {'available': True, 'observations': 30, 'current': 185.1982551218409, 'pctl_rank': 0.8667, 'q20': 23.28519253188054, 'q50': 33.72796846763402, 'q80': 102.71399631260755, 'method': 'same_field_cross_section_percentile_latest_finance_csv'}, 'fcf': {'available': True, 'observations': 30, 'current': 6742423559.0, 'pctl_rank': 0.5333, 'q20': -11902426206.599998, 'q50': 6213067850.0, 'q80': 23369649199.400013, 'method': 'same_field_cross_section_percentile_latest_finance_csv'}}}, 'axes': {'export_fx_sensitivity': {'score': 0, 'exposure_level': 'unknown', 'exposure_metric': None, 'role_keyword_hint': False, 'macro_pressure': {'available': True, 'pressure': -3, 'events': [{'dataset': 'ecos_월별', 'indicator': '원달러', 'latest': 1381.4, 'diff': -57.09999999999991, 'chg1_pct': -3.969412582551257, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': -1, 'zscore': 1.0052660837813618, 'pressure_component': -2}, {'dataset': 'ext_월별', 'indicator': '원달러', 'latest': 1381.4, 'diff': -57.09999999999991, 'chg1_pct': -3.969412582551257, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': -1, 'zscore': 1.0052660837813618, 'pressure_component': -2}, {'dataset': 'ecos_분기별', 'indicator': '원달러', 'latest': 1438.5, 'diff': 5.2000000000000455, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '달러인덱스_dxy', 'latest': 99.33000183105467, 'diff': -0.1399993896484517, 'chg1_pct': -0.14074533822294732, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.19094849248010687, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '달러인덱스_dxy', 'latest': 99.33000183105467, 'diff': -0.1399993896484517, 'chg1_pct': -0.14074533822294732, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.19094849248010687, 'pressure_component': -1}, {'dataset': 'ecos_분기별', 'indicator': '달러인덱스_dxy', 'latest': 99.47000122070312, 'diff': -8.90000152587892, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': -1}, {'dataset': 'ecos_일별', 'indicator': '원달러', 'latest': 1381.4, 'diff': 0.0, 'chg1_pct': 0.0, 'chg20_pct': -1.0458452722063027, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.9125230212320103, 'pressure_component': 0}, {'dataset': 'ext_일별', 'indicator': '원달러', 'latest': 1381.4, 'diff': 0.0, 'chg1_pct': 0.0, 'chg20_pct': -1.0458452722063027, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.9125230212320103, 'pressure_component': 0}]}, 'basis': 'DART 사업보고서의 내수/수출·지역별 매출 또는 사용자가 입력한 외부 CSV export_ratio를 우선 사용'}, 'raw_material_sensitivity': {'score': 0, 'material_role': False, 'role_evidence': [], 'raw_material_ratio_pct': None, 'raw_material_ratio_level': 'unknown', 'macro_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': '유가_wti', 'latest': 60.790000915527344, 'diff': 2.5800018310546875, 'chg1_pct': 4.432231354806704, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.7193229099197688, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '유가_brent', 'latest': 63.900001525878906, 'diff': 0.7800025939941406, 'chg1_pct': 1.235745575401337, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.7356486082598602, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '유가_평균', 'latest': 62.345001220703125, 'diff': 1.680002212524414, 'chg1_pct': 2.769310541483594, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.7285001583336856, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '유가_브렌트_wti_스프레드', 'latest': 3.1100006103515625, 'diff': -1.7999992370605469, 'chg1_pct': -36.65986340120283, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.6354461046678568, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '유가_wti', 'latest': 60.790000915527344, 'diff': 2.5800018310546875, 'chg1_pct': 4.432231354806704, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.7193229099197688, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '유가_brent', 'latest': 63.900001525878906, 'diff': 0.7800025939941406, 'chg1_pct': 1.235745575401337, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.7356486082598602, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '유가_평균', 'latest': 62.345001220703125, 'diff': 1.680002212524414, 'chg1_pct': 2.769310541483594, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.7285001583336856, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '유가_브렌트_wti_스프레드', 'latest': 3.1100006103515625, 'diff': -1.7999992370605469, 'chg1_pct': -36.65986340120283, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.6354461046678568, 'pressure_component': -1}]}, 'basis': 'DART 사업보고서 원재료/생산설비·원재료 가격 추이 또는 company.yaml의 명시 제품/소재 키워드 사용'}, 'equipment_regulation_sensitivity': {'score': 0, 'equipment_role': False, 'role_evidence': [], 'macro_pressure': {'available': True, 'pressure': 0, 'keyword_count': 0, 'method': 'recent_regulation_keyword_count_tail30'}, 'basis': 'BIS/수출통제 등 규제 뉴스 텍스트와 company.yaml의 반도체 장비 키워드 매칭'}, 'backend_hbm_memory_demand_sensitivity': {'score': 1, 'backend_role': True, 'hbm_memory_linked': True, 'role_evidence': ['fan-out', 'packaging', 'plp', 'wlp', '첨단 패키징', '패키징', '후공정'], 'macro_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': 'sox_반도체_지수_변동성_20일', 'latest': 33.71160835282642, 'diff': -65.79215558049638, 'chg1_pct': -66.12026819868193, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': -2, 'zscore': -0.03548281323105865, 'pressure_component': -2}, {'dataset': 'ecos_월별', 'indicator': '반도체섹터변동성_20일', 'latest': 32.57525401706052, 'diff': -42.790312295301085, 'chg1_pct': -56.77700624971291, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': -2, 'zscore': 0.08353512693601556, 'pressure_component': -2}, {'dataset': 'ecos_월별', 'indicator': '미국_반도체생산지수', 'latest': 164.3526, 'diff': 2.125499999999988, 'chg1_pct': 1.3102003302777332, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 0, 'zscore': 2.539510125416175, 'pressure_component': 2}, {'dataset': 'ext_월별', 'indicator': 'sox_반도체_지수_변동성_20일', 'latest': 33.71160835282642, 'diff': -65.79215558049638, 'chg1_pct': -66.12026819868193, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': -2, 'zscore': -0.03548281323105865, 'pressure_component': -2}, {'dataset': 'ext_월별', 'indicator': '반도체섹터변동성_20일', 'latest': 32.57525401706052, 'diff': -42.790312295301085, 'chg1_pct': -56.77700624971291, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': -2, 'zscore': 0.08353512693601556, 'pressure_component': -2}, {'dataset': 'ext_월별', 'indicator': '미국_반도체생산지수', 'latest': 164.3526, 'diff': 2.125499999999988, 'chg1_pct': 1.3102003302777332, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 0, 'zscore': 2.539510125416175, 'pressure_component': 2}, {'dataset': 'ecos_월별', 'indicator': 'soxx_etf', 'latest': 203.6388702392578, 'diff': 20.966049194335938, 'chg1_pct': 11.477377463383064, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.112208031714259, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '반도체장비주_평균', 'latest': 443.3248672485352, 'diff': 37.288078308105526, 'chg1_pct': 9.183423601937735, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.5694105667228062, 'pressure_component': 1}]}, 'basis': 'WSTS/SIA 등 반도체·메모리 수요 proxy 또는 로컬 시장/월별 데이터의 메모리/HBM/반도체 지표 변화율 사용'}, 'deeptech_loss_rate_sensitivity': {'score': -2, 'deeptech_role': True, 'loss_making': False, 'fcf_negative': False, 'operating_margin_pct': None, 'net_margin_pct': None, 'fcf': 6742423559.0, 'macro_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': '국고채_10년', 'latest': 2.786, 'diff': 0.22299999999999986, 'chg1_pct': 8.700741318767058, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.08657092241921194, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '국고채_3년', 'latest': 2.347, 'diff': 0.08000000000000007, 'chg1_pct': 3.5288928098809125, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.19408192999406407, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '콜금리', 'latest': 2.582, 'diff': -0.20100000000000007, 'chg1_pct': -7.222421846927773, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.22619541048015662, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': 'cd금리_91일', 'latest': 2.59, 'diff': -0.1200000000000001, 'chg1_pct': -4.428044280442811, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.12370992042409401, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '회사채_aa-', 'latest': 2.917, 'diff': 0.04899999999999993, 'chg1_pct': 1.7085076708507563, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.43556867373266195, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '회사채_bbb-', 'latest': 8.669, 'diff': 0.049000000000001265, 'chg1_pct': 0.5684454756380575, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.813874096802265, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '국고채_10년_3년_스프레드', 'latest': 0.439, 'diff': 0.1429999999999998, 'chg1_pct': 48.3108108108107, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.48175320989729226, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '국고채_10년', 'latest': 2.786, 'diff': 0.22299999999999986, 'chg1_pct': 8.700741318767058, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.08657092241921194, 'pressure_component': 1}]}, 'basis': 'DCF/현재가치 원리에 따라 미래 현금흐름 비중이 큰 딥테크·적자·FCF 음수 기업은 금리 충격에 민감하게 표시'}, 'high_debt_credit_spread_sensitivity': {'score': 1, 'debt_ratio_pct': 185.1982551218409, 'debt_ratio_percentile': {'available': True, 'observations': 30, 'current': 185.1982551218409, 'pctl_rank': 0.8667, 'q20': 23.28519253188054, 'q50': 33.72796846763402, 'q80': 102.71399631260755, 'method': 'same_field_cross_section_percentile_latest_finance_csv'}, 'high_debt_by_same_field_p80': True, 'macro_pressure': {'available': True, 'pressure': -3, 'events': [{'dataset': 'ecos_월별', 'indicator': '회사채_aa-', 'latest': 2.917, 'diff': 0.04899999999999993, 'chg1_pct': 1.7085076708507563, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.43556867373266195, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '회사채_bbb-', 'latest': 8.669, 'diff': 0.049000000000001265, 'chg1_pct': 0.5684454756380575, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.813874096802265, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '신용스프레드_aa-', 'latest': 0.5699999999999998, 'diff': -0.03100000000000014, 'chg1_pct': -5.158069883527483, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.7908406566877426, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '신용스프레드_bbb-', 'latest': 6.322000000000001, 'diff': -0.030999999999998806, 'chg1_pct': -0.48795844482919515, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.4400893826897296, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '회사채_aa-', 'latest': 2.917, 'diff': 0.04899999999999993, 'chg1_pct': 1.7085076708507563, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.43556867373266195, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '회사채_bbb-', 'latest': 8.669, 'diff': 0.049000000000001265, 'chg1_pct': 0.5684454756380575, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.813874096802265, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '신용스프레드_aa-', 'latest': 0.5699999999999998, 'diff': -0.03100000000000014, 'chg1_pct': -5.158069883527483, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.7908406566877426, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '신용스프레드_bbb-', 'latest': 6.322000000000001, 'diff': -0.030999999999998806, 'chg1_pct': -0.48795844482919515, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.4400893826897296, 'pressure_component': -1}]}, 'basis': '회사채/신용스프레드 확대와 기업별 부채비율 cross-section 분위수 결합'}, 'semicon_cycle_direct_sensitivity': {'score': 1, 'semicon_exposed': True, 'hbm_memory_linked': True, 'backend_packaging': True, 'equipment_company': False, 'cycle_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': '엔비디아', 'latest': 134.94090270996094, 'diff': 26.17333984375, 'chg1_pct': 24.063552730278982, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 0, 'zscore': 2.132100729522107, 'pressure_component': 2}, {'dataset': 'ecos_월별', 'indicator': 'tsmc', 'latest': 190.95492553710935, 'diff': 26.304214477539034, 'chg1_pct': 15.975767312673316, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 0, 'zscore': 2.1836086519537754, 'pressure_component': 2}, {'dataset': 'ecos_월별', 'indicator': 'sk하이닉스', 'latest': 203649.015625, 'diff': 27206.3125, 'chg1_pct': 15.419346914406429, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 0, 'zscore': 2.0829444862913364, 'pressure_component': 2}, {'dataset': 'ext_월별', 'indicator': '엔비디아', 'latest': 134.94090270996094, 'diff': 26.17333984375, 'chg1_pct': 24.063552730278982, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 0, 'zscore': 2.132100729522107, 'pressure_component': 2}, {'dataset': 'ext_월별', 'indicator': 'tsmc', 'latest': 190.95492553710935, 'diff': 26.304214477539034, 'chg1_pct': 15.975767312673316, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 0, 'zscore': 2.1836086519537754, 'pressure_component': 2}, {'dataset': 'ext_월별', 'indicator': 'sk하이닉스', 'latest': 203649.015625, 'diff': 27206.3125, 'chg1_pct': 15.419346914406429, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 0, 'zscore': 2.0829444862913364, 'pressure_component': 2}, {'dataset': 'ext_일별', 'indicator': 'semicon_demand_score', 'latest': 0.5, 'diff': -0.16666666666666663, 'chg1_pct': -25.0, 'chg20_pct': -40.0, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.0980393581927981, 'pressure_component': -1}, {'dataset': 'ext_일별', 'indicator': 'semicon_cycle_signal', 'latest': 0.3, 'diff': -0.09999999999999998, 'chg1_pct': -25.0, 'chg20_pct': -66.66666666666667, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.6758040482166202, 'pressure_component': -1}]}, 'equipment_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': 'appliedmaterials', 'latest': 155.6084747314453, 'diff': 6.4202117919921875, 'chg1_pct': 4.303429549680993, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.586457604306191, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': 'asml', 'latest': 731.041259765625, 'diff': 68.15594482421875, 'chg1_pct': 10.281709865641409, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.5580175591589821, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '반도체장비주_평균', 'latest': 443.3248672485352, 'diff': 37.288078308105526, 'chg1_pct': 9.183423601937735, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.5694105667228062, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': 'appliedmaterials', 'latest': 155.6084747314453, 'diff': 6.4202117919921875, 'chg1_pct': 4.303429549680993, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.586457604306191, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': 'asml', 'latest': 731.041259765625, 'diff': 68.15594482421875, 'chg1_pct': 10.281709865641409, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.5580175591589821, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '반도체장비주_평균', 'latest': 443.3248672485352, 'diff': 37.288078308105526, 'chg1_pct': 9.183423601937735, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.5694105667228062, 'pressure_component': 1}, {'dataset': 'ecos_분기별', 'indicator': 'appliedmaterials', 'latest': 149.18826293945312, 'diff': -28.930450439453125, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': -1}, {'dataset': 'ecos_분기별', 'indicator': 'asml', 'latest': 662.8853149414062, 'diff': -66.868408203125, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': -1}]}, 'macro_monthly_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': '미국_반도체생산지수', 'latest': 164.3526, 'diff': 2.125499999999988, 'chg1_pct': 1.3102003302777332, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 0, 'zscore': 2.539510125416175, 'pressure_component': 2}, {'dataset': 'ext_월별', 'indicator': '미국_반도체생산지수', 'latest': 164.3526, 'diff': 2.125499999999988, 'chg1_pct': 1.3102003302777332, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 0, 'zscore': 2.539510125416175, 'pressure_component': 2}, {'dataset': 'ecos_월별', 'indicator': '반도체_수출금액지수', 'latest': 165.1, 'diff': 26.599999999999994, 'chg1_pct': 19.205776173285205, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.895572653546693, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '미국_반도체ppi', 'latest': 29.982, 'diff': -0.2530000000000001, 'chg1_pct': -0.8367785678848993, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.305818049351678, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': 'oecd_cli_중국', 'latest': 100.2155, 'diff': -0.1834999999999951, 'chg1_pct': -0.18277074472853316, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.11812039609824608, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '반도체_수출금액지수', 'latest': 165.1, 'diff': 26.599999999999994, 'chg1_pct': 19.205776173285205, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.895572653546693, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '미국_반도체ppi', 'latest': 29.982, 'diff': -0.2530000000000001, 'chg1_pct': -0.8367785678848993, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.305818049351678, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': 'oecd_cli_중국', 'latest': 100.2155, 'diff': -0.1834999999999951, 'chg1_pct': -0.18277074472853316, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.11812039609824608, 'pressure_component': -1}]}, 'combined_pressure': 9, 'basis': '엔비디아·TSMC·SK하이닉스 주가 추세(ma5-ma20)를 수요 선행 지표로 활용; AMAT·ASML 주가 추세를 장비 투자 사이클 지표로 활용; semicon_cycle_signal(0~1)은 demand 60% + equipment 40% 가중 종합'}, 'market_size_position_sensitivity': {'score': 0, 'market_size_pressure': {'available': True, 'pressure': 0, 'events': [{'dataset': 'market_size_summary', 'indicator': 'som_share_of_tam_pct', 'latest': 0.0809090564607806, 'diff': None, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': 0}, {'dataset': 'market_size_summary', 'indicator': 'competitiveness_flag', 'latest': 0.0, 'diff': None, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': 0}, {'dataset': 'market_size_summary', 'indicator': 'som_share_momentum', 'latest': 0.03831960759546969, 'diff': None, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': 0}, {'dataset': 'market_size_summary', 'indicator': 'market_position_score', 'latest': 0.5647999391317805, 'diff': None, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': 0}]}, 'som_revenue_pressure': {'available': True, 'pressure': 0, 'events': [{'dataset': 'som_intake', 'indicator': 'revenue_qoq_pct', 'latest': -74.30919267973164, 'diff': None, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': 0}, {'dataset': 'som_intake', 'indicator': 'revenue_momentum', 'latest': -140.39050000000003, 'diff': None, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': 0}, {'dataset': 'som_intake', 'indicator': 'op_margin_pct', 'latest': 8.113915122063279, 'diff': None, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': 0}]}, 'combined_pressure': 0, 'basis': 'WSTS/DART 기반 TAM·SAM·SOM 데이터로 기업의 시장 내 상대적 위치 측정; som_share_of_tam_pct 전년 대비 하락 + competitiveness_flag=1이면 경쟁력 약화 신호; market_position_score(0~1)는 som_share_momentum의 min-max 정규화'}}, 'note': '숫자 노출도가 없으면 임의 수치를 만들지 않고 company.yaml 명시 키워드와 로컬 산출물만 사용합니다.'}

### macro_numeric_criteria
- ecos_일별: {'국고채_10년': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 3.385, 'low': 1.706, 'high_q': 0.8, 'low_q': 0.2, 'latest': 2.786, 'zone': 'neutral'}, '국고채_3년': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 3.307, 'low': 1.281, 'high_q': 0.8, 'low_q': 0.2, 'latest': 2.347, 'zone': 'neutral'}, '콜금리': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 3.4512, 'low': 0.75, 'high_q': 0.8, 'low_q': 0.2, 'latest': 2.582, 'zone': 'neutral'}, 'cd금리_91일': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 3.58, 'low': 1.09, 'high_q': 0.8, 'low_q': 0.2, 'latest': 2.59, 'zone': 'neutral'}, '국고채_10년_3년_스프레드': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 0.5059999999999999, 'low': 0.0889999999999999, 'high_q': 0.8, 'low_q': 0.2, 'latest': 0.439, 'zone': 'neutral'}, '회사채_aa-': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 4.037, 'low': 2.092, 'high_q': 0.8, 'low_q': 0.2, 'latest': 2.917, 'zone': 'neutral'}, '회사채_bbb-': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 10.3698, 'low': 8.285, 'high_q': 0.8, 'low_q': 0.2, 'latest': 8.669, 'zone': 'neutral'}, '신용스프레드_aa-': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 0.9536, 'low': 0.5010000000000001, 'high_q': 0.8, 'low_q': 0.2, 'latest': 0.5699999999999998, 'zone': 'neutral'}, '신용스프레드_bbb-': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 7.1986, 'low': 6.515000000000001, 'high_q': 0.8, 'low_q': 0.2, 'latest': 6.322000000000001, 'zone': 'low'}, '원달러': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 1338.7, 'low': 1127.6399999999999, 'high_q': 0.8, 'low_q': 0.2, 'latest': 1381.4, 'zone': 'high'}}
- ext_일별: {'달러인덱스_dxy': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 104.26000213623048, 'low': 93.5740005493164, 'high_q': 0.8, 'low_q': 0.2, 'latest': 99.33000183105467, 'zone': 'neutral'}, '미국_국채_10년': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 4.097200107574463, 'low': 1.5194000244140624, 'high_q': 0.8, 'low_q': 0.2, 'latest': 4.415999889373779, 'zone': 'high'}, '미국_국채_13주': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 4.710000038146973, 'low': 0.0949999988079071, 'high_q': 0.8, 'low_q': 0.2, 'latest': 4.23199987411499, 'zone': 'neutral'}, '미국_국채_10년_13주_스프레드': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 1.2203999914228916, 'low': -0.7462002754211426, 'high_q': 0.8, 'low_q': 0.2, 'latest': 0.184000015258789, 'zone': 'neutral'}, '미국_국채_10년_2년_스프레드': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 0.5901999926567075, 'low': -0.3580001831054691, 'high_q': 0.8, 'low_q': 0.2, 'latest': 0.5259998893737792, 'zone': 'neutral'}, '유가_wti': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 80.22800140380859, 'low': 55.40199890136718, 'high_q': 0.8, 'low_q': 0.2, 'latest': 60.790000915527344, 'zone': 'neutral'}, '유가_brent': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 84.80000305175781, 'low': 61.869998931884766, 'high_q': 0.8, 'low_q': 0.2, 'latest': 63.900001525878906, 'zone': 'neutral'}, '유가_평균': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 82.6779998779297, 'low': 58.567000198364255, 'high_q': 0.8, 'low_q': 0.2, 'latest': 62.345001220703125, 'zone': 'neutral'}, '천연가스': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 3.992000007629394, 'low': 2.2754000663757328, 'high_q': 0.8, 'low_q': 0.2, 'latest': 3.447000026702881, 'zone': 'neutral'}, '구리': {'method': 'empirical_percentile', 'lookback_observations': 2708, 'high': 4.320400047302246, 'low': 2.7739999294281006, 'high_q': 0.8, 'low_q': 0.2, 'latest': 4.652500152587891, 'zone': 'high'}}

