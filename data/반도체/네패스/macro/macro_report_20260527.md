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

- 생성 시각: 2026-05-27 09:14:12
- 신호: **SELL**
- 점수: -3
- 위험도: MEDIUM_HIGH
- 신뢰도: 0.5
- 커버리지: 100% (penalty: 0.0)

---

## 📌 한 줄 요약

매크로 환경 점수는 -3점으로, 위험자산에 비우호적인 환경입니다. 위험도는 MEDIUM_HIGH입니다.

---

## 📡 데이터 커버리지

- 사용 가능: ecos_일별, ext_일별, 시장벤치마크, ecos_월별, ecos_분기별, ext_월별, 뉴스, 규제
- 누락: 없음
- 커버리지 비율: 100%

---

## 🔍 판단 근거

- 미국 하이일드 스프레드 축소 → 글로벌 신용 리스크 완화
- 전체 시장 20일 수익률 음수 → 시장/섹터 방향성 약화
- 한국 시장 20일 수익률 음수 → 시장/섹터 방향성 약화
- 미국 시장 20일 수익률 음수 → 시장/섹터 방향성 약화
- 반도체 섹터 20일 수익률 음수 → 시장/섹터 방향성 약화
- 전체 시장 20/60일 모멘텀 음수 → 추세 약화
- 반도체 섹터 20/60일 모멘텀 음수 → 추세 약화
- 시장 risk-off 비율 50% 이상 → 벤치마크 과반이 약세
- CPI 전년비 117.2% — 고물가 구간 → 금리 인하 기대 약화
- BSI 전망 71.0 — 기업 경기 비관 우위
- 실업률 2.5% — 고용 양호
- GDP 전년비 1.6% — 완만한 성장 → 중립적
- GDP 전기비 -0.2% — 전분기 대비 역성장 → 모멘텀 약화
- 미국 기준금리 인하 → 글로벌 유동성 완화
- oecd_cli_한국 101.06 상승 (기준선 위) → 경기 회복 모멘텀 강화
- oecd_cli_미국 100.21 상승 → 경기 개선 신호
- g20_cli 100.23 상승 → 경기 개선 신호
- 뉴스 긍정/부정 신호 중립
- 규제 리스크 신호 약함
- ecos_일별/회사채_aa-: rolling z-score 상단 3σ 이상 (변화율 0.00%, z=3.35)
- ecos_일별/회사채_bbb-: rolling z-score 상단 3σ 이상 (변화율 0.00%, z=3.22)
- ecos_일별/국고채_10년: rolling z-score 상단 2σ 이상 (변화율 0.00%, z=2.85)
- ecos_일별/국고채_3년: rolling z-score 상단 2σ 이상 (변화율 0.00%, z=3.00)
- ext_일별/회사채_aa-: rolling z-score 상단 3σ 이상 (변화율 0.00%, z=3.35)
- ext_일별/회사채_bbb-: rolling z-score 상단 3σ 이상 (변화율 0.00%, z=3.22)
- ext_일별/국고채_10년: rolling z-score 상단 2σ 이상 (변화율 0.00%, z=2.85)
- ext_일별/국고채_3년: rolling z-score 상단 2σ 이상 (변화율 0.00%, z=3.00)
- 후공정/HBM·메모리 연계 기업 + 메모리/반도체 수요 proxy 개선 → 수요 민감도 우호
- 딥테크/장기 성장·적자 기업 + 금리 상승 압력 → 할인율·자금조달 민감도 부담
- 부채비율 상위 20% 기업 + 신용스프레드 확대 압력 → 차입/신용 민감도 부담

---

## 📊 항목별 핵심 수치 (Score Breakdown)

### ecos_일별
- 국고채_10년_level: 3.344
- 국고채_10년_diff: 0.0
- 국고채_10년_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 3.36, 'low': 1.734, 'high_q': 0.8, 'low_q': 0.2}
- 국고채_3년_level: 2.991
- 국고채_3년_diff: 0.0
- 국고채_3년_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 3.285, 'low': 1.313, 'high_q': 0.8, 'low_q': 0.2}
- 콜금리_level: 2.514
- 콜금리_diff: 0.0
- 콜금리_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 3.427, 'low': 0.76, 'high_q': 0.8, 'low_q': 0.2}
- cd금리_91일_level: 2.8
- cd금리_91일_diff: 0.0
- cd금리_91일_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 3.56, 'low': 1.1, 'high_q': 0.8, 'low_q': 0.2}
- 국고채_10년_3년_스프레드: 0.353
- 국고채_10년_3년_스프레드_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 0.4990000000000001, 'low': 0.092, 'high_q': 0.8, 'low_q': 0.2}
- 원달러_level: 1464.8
- 원달러_diff: 0.0
- 원달러_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 1363.1, 'low': 1129.3, 'high_q': 0.8, 'low_q': 0.2}
- 신용스프레드_bbb-_level: 6.287
- 신용스프레드_bbb-_diff: 0.0
- 신용스프레드_aa-_level: 0.437
- 신용스프레드_aa-_diff: 0.0
- 국고채_10년_zone: `neutral`
- 국고채_3년_zone: `neutral`
- 콜금리_zone: `neutral`
- cd금리_91일_zone: `neutral`
- 원달러_zone: `high`
- 신용스프레드_bbb-_zone: `low`
- 신용스프레드_aa-_zone: `low`

### ext_일별
- 미국_국채_10년_2년_스프레드: 0.547
- 미국_국채_10년_2년_스프레드_diff: 0.0
- 미국_국채_10년_2년_스프레드_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 0.5770000839233398, 'low': -0.3409999465942386, 'high_q': 0.8, 'low_q': 0.2}
- 미국_국채_10년_level: 4.017
- 미국_국채_10년_diff: 0.0
- 미국_국채_10년_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 4.182000160217285, 'low': 1.5490000247955322, 'high_q': 0.8, 'low_q': 0.2}
- 미국_국채_13주_level: 3.697
- 미국_국채_13주_diff: 0.0
- 미국_국채_13주_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 4.572999954223633, 'low': 0.1030000001192092, 'high_q': 0.8, 'low_q': 0.2}
- 달러인덱스_dxy_level: 99.46
- 달러인덱스_dxy_diff: 0.0
- 달러인덱스_dxy_criteria: {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 104.1500015258789, 'low': 93.88999938964844, 'high_q': 0.8, 'low_q': 0.2}
- 유가_평균_diff: 0.0
- 유가_wti_diff: 0.0
- 유가_brent_diff: 0.0
- 구리_diff: 0.0
- 미국_하이일드_스프레드_level: 2.92
- 미국_하이일드_스프레드_diff: -0.03
- 미국_국채_10년_zone: `neutral`
- 미국_국채_13주_zone: `neutral`
- 달러인덱스_dxy_zone: `neutral`

### ecos_월별
- 한국_기준금리_level: 2.5
- 한국_기준금리_diff: 0.0
- 한국_기준금리_criteria: {'method': 'empirical_percentile', 'lookback_observations': 95, 'high': 3.5, 'low': 0.75, 'high_q': 0.8, 'low_q': 0.2}
- cpi_전년비_level: 117.2
- bsi_전산업_전망_level: 71.0
- 실업률_level: 2.5
- 한국_기준금리_zone: `neutral`
- cpi_전년비_zone: `high`
- bsi_전산업_전망_zone: `low`

### ecos_분기별
- gdp성장률_전년비_level: 1.6
- gdp성장률_전기비_level: -0.2

### ext_월별
- 미국_기준금리_ffr_level: 3.88
- 미국_기준금리_ffr_diff: -0.21
- 미국_기준금리_ffr_criteria: {'method': 'empirical_percentile', 'lookback_observations': 95, 'high': 4.686000000000001, 'low': 0.09, 'high_q': 0.8, 'low_q': 0.2}
- 미국_실업률_level: 4.5
- oecd_cli_한국_level: 101.0616
- oecd_cli_한국_diff: 0.2924
- oecd_cli_미국_level: 100.2093
- oecd_cli_미국_diff: 0.1482
- g20_cli_level: 100.2265
- g20_cli_diff: 0.0817
- 미국_기준금리_ffr_zone: `neutral`
- 미국_실업률_zone: `neutral`
- oecd_cli_한국_zone: `high`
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
현재 매크로 환경은 중립적인 수준으로 평가되며, 리스크 레벨은 'medium'으로 판단됩니다. 전반적인 유동성 및 신용 환경은 안정적인 흐름을 보이고 있으나, 높은 원달러 환율 수준은 수출 비중이 높은 반도체 기업에 단기적인 실적 개선 요인이 될 수 있습니다. 다만, 고금리 장기화 가능성과 글로벌 경기 둔화 우려는 투자 심리에 부담으로 작용할 수 있습니다.

### 매크로 해석
유동성 측면에서 국고채 금리(10년물 3.344%, 3년물 2.991%), 콜금리(2.514%), CD금리(2.8%) 등 전반적인 금리 수준이 과거 평균 대비 높은 편에 속하나, 최근 변동성이 크지 않아 유동성 환경은 중립적으로 판단됩니다. 신용 리스크는 미국 하이일드 스프레드(2.92%)가 소폭 하락하며 안정적인 흐름을 보이고 있어 우려할 만한 수준은 아닙니다. 환율 측면에서 원달러 환율(1464.8)이 과거 평균 대비 높은 수준을 유지하고 있으며, 이는 수출 기업의 원화 환산 실적에 긍정적인 영향을 줄 수 있습니다. 인플레이션 관련 지표는 CPI 레벨(117.2)이 과거 평균 대비 높은 편이나, 최근 변동성이 크지 않아 인플레이션 압력은 중립적으로 평가됩니다. 투자심리 측면에서 BSI 전망치(71.0)와 OECD CLI(한국 101.0616, 미국 100.2093) 등 경기 전망 지표들이 개선세를 보이고 있으나, 고금리 장기화 우려는 투자 심리에 부담으로 작용할 수 있습니다. 규제 리스크는 관련 키워드 카운트가 없어 현재로서는 부각되지 않고 있습니다. 반도체 섹터는 높은 원달러 환율로 인해 단기 실적 개선 기대감이 있으나, 고금리 환경과 글로벌 수요 둔화 우려는 투자 심리 위축 요인으로 작용할 수 있습니다.

### 🔬 반도체 섹터 종합 영향
현재 매크로 환경은 국내 반도체 딥테크 기업에 혼합적인 영향을 미치고 있습니다. 높은 원달러 환율은 수출 기업의 수익성 개선에 긍정적으로 작용할 수 있으나, 고금리 장기화와 글로벌 경기 둔화 우려는 성장주 밸류에이션에 부담을 줄 수 있습니다. 따라서 투자 결정 시 개별 기업의 펀더멘털과 함께 거시 경제 변수를 종합적으로 고려할 필요가 있습니다.

### 주요 리스크
- 높은 원달러 환율 수준 (1464.8) 지속
- 고금리 장기화 가능성
- 글로벌 경기 둔화 우려

### 📌 확인 포인트 (Watch Points)

| 지표 | 현재 상태 | 주의 기준 | 반도체 관련성 |
|---|---|---|---|
| 원달러 환율 | 1464.8 수준으로 높은 편 | 추가적인 상승 또는 급격한 하락 시 실적 및 환차손익에 영향 | 수출 비중 높은 반도체 기업의 실적에 직접적인 영향 |
| 미국 기준금리 (FFR) | 3.88% 수준, 최근 하락세 | 금리 인하 시그널 강화 여부 및 속도 | 글로벌 유동성 및 투자 심리에 영향, 성장주 밸류에이션에 중요 |
| OECD CLI (한국) | 101.0616, 소폭 상승세 | 경기 회복세 지속 여부 및 강도 | 반도체 수요 회복과 직결되는 지표 |

### 🔗 근거 연결 (Evidence Links)

- **[macro_ev_1]** 원달러 환율이 과거 평균 대비 높은 수준을 유지하고 있어 수출 기업의 실적에 긍정적인 영향을 줄 수 있습니다. _(출처: ecos_일별)_
- **[macro_ev_2]** 미국 기준금리(FFR)가 최근 하락세를 보이고 있으나, 여전히 높은 수준을 유지하고 있어 고금리 장기화 가능성을 시사합니다. _(출처: ext_월별)_
- **[macro_ev_3]** 한국의 BSI 전망치와 OECD CLI가 개선세를 보이고 있으나, 글로벌 경기 둔화 우려는 여전히 존재합니다. _(출처: ecos_월별)_
- **[macro_ev_4]** 미국 하이일드 스프레드가 소폭 하락하며 신용 리스크는 안정적인 흐름을 보이고 있습니다. _(출처: ext_일별)_
- **[macro_ev_5]** 국고채 금리, 콜금리 등 전반적인 금리 수준이 과거 평균 대비 높은 편이나, 최근 변동성이 크지 않아 유동성 환경은 중립적으로 판단됩니다. _(출처: ecos_일별)_

---

## 📂 상세 데이터

### 시장벤치마크
- market_benchmark_available: True
- kospi_지수: 3926.59
- kosdaq_지수: 912.67
- krx_반도체_지수: 5805.84
- 코스피200: 554.0
- 나스닥: 23365.69
- sox_반도체_지수: 7025.1499
- s&p500: 6849.09
- 시장수익률_20일: -1.1071
- 시장수익률_60일: 12.0841
- 시장변동성_20일: 26.3636
- 시장변동성_z_252일: 0.9732
- 시장모멘텀_20_60: -13.1911
- 시장_risk_off_비율: 0.8571
- 한국시장수익률_20일: -2.4792
- 미국시장수익률_20일: -0.6922
- 반도체섹터수익률_20일: -4.0647
- 반도체섹터변동성_20일: 46.5375
- 반도체섹터모멘텀_20_60: -38.992
- available_market_benchmark_columns: ['kospi_지수', 'kosdaq_지수', 'krx_반도체_지수', '코스피200', '나스닥', 'sox_반도체_지수', 's&p500', '시장수익률_20일', '시장수익률_60일', '시장변동성_20일', '시장변동성_z_252일', '시장모멘텀_20_60', '시장_risk_off_비율', '한국시장수익률_20일', '미국시장수익률_20일', '반도체섹터수익률_20일', '반도체섹터변동성_20일', '반도체섹터모멘텀_20_60']

### 변화율_rolling_기준
- score_raw: 2
- score_capped: 2
- details: {'ecos_일별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': -1, 'dataset_score_capped': -1, 'triggered_count': 21, 'triggered_items': [{'indicator': '회사채_aa-', 'direction_rule': 'risk_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 3.346, 'score_impact': -2}, {'indicator': '회사채_bbb-', 'direction_rule': 'risk_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 3.2216, 'score_impact': -2}, {'indicator': '국고채_10년', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.8528, 'score_impact': -1}, {'indicator': '국고채_3년', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.9976, 'score_impact': -1}, {'indicator': '미국_연방기금금리_dff', 'direction_rule': 'risk_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.164, 'score_impact': 1}, {'indicator': '미국_정책금리_상단', 'direction_rule': 'risk_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.2713, 'score_impact': 1}, {'indicator': '미국_정책금리_하단', 'direction_rule': 'risk_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.2713, 'score_impact': 1}, {'indicator': '천연가스', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.8355, 'score_impact': -1}, {'indicator': '구리_천연가스_평균', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.5623, 'score_impact': -1}, {'indicator': 'kosdaq_지수_수익률_1일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.5858, 'score_impact': 1}, {'indicator': 'kosdaq_지수_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.4786, 'score_impact': 1}, {'indicator': 'krx_반도체_지수_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.3108, 'score_impact': 1}]}, 'ext_일별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': -1, 'dataset_score_capped': -1, 'triggered_count': 21, 'triggered_items': [{'indicator': '회사채_aa-', 'direction_rule': 'risk_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 3.346, 'score_impact': -2}, {'indicator': '회사채_bbb-', 'direction_rule': 'risk_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 3.2216, 'score_impact': -2}, {'indicator': '국고채_10년', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.8528, 'score_impact': -1}, {'indicator': '국고채_3년', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.9976, 'score_impact': -1}, {'indicator': '미국_연방기금금리_dff', 'direction_rule': 'risk_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.164, 'score_impact': 1}, {'indicator': '미국_정책금리_상단', 'direction_rule': 'risk_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.2713, 'score_impact': 1}, {'indicator': '미국_정책금리_하단', 'direction_rule': 'risk_up', 'z_alert': -1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': -2.2713, 'score_impact': 1}, {'indicator': '천연가스', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.8355, 'score_impact': -1}, {'indicator': '구리_천연가스_평균', 'direction_rule': 'risk_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.5623, 'score_impact': -1}, {'indicator': 'kosdaq_지수_수익률_1일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.5858, 'score_impact': 1}, {'indicator': 'kosdaq_지수_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.4786, 'score_impact': 1}, {'indicator': 'krx_반도체_지수_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 0, 'latest_1_period_change_pct': 0.0, 'latest_zscore': 2.3108, 'score_impact': 1}]}, 'ecos_월별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': 13, 'dataset_score_capped': 2, 'triggered_count': 32, 'triggered_items': [{'indicator': '나스닥_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -1266.3552, 'latest_zscore': 0.1723, 'score_impact': -2}, {'indicator': 'sox_반도체_지수_수익률_1일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': 2, 'latest_1_period_change_pct': 1472.8688, 'latest_zscore': 1.2328, 'score_impact': 2}, {'indicator': 'kospi_지수', 'direction_rule': 'market_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': -4.4044, 'latest_zscore': 3.5025, 'score_impact': 2}, {'indicator': 'krx_반도체_지수', 'direction_rule': 'market_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': -5.314, 'latest_zscore': 3.6186, 'score_impact': 2}, {'indicator': 'kospi_지수_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 61.4256, 'latest_zscore': 3.2612, 'score_impact': 2}, {'indicator': 'kospi_지수_모멘텀_20_60', 'direction_rule': 'market_up', 'z_alert': -2, 'shock_flag': 0, 'latest_1_period_change_pct': 134.634, 'latest_zscore': -3.4956, 'score_impact': -2}, {'indicator': 'krx_반도체_지수_모멘텀_20_60', 'direction_rule': 'market_up', 'z_alert': -2, 'shock_flag': 0, 'latest_1_period_change_pct': 31.9171, 'latest_zscore': -3.9402, 'score_impact': -2}, {'indicator': 'kospi_지수_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 1, 'latest_1_period_change_pct': 348.1357, 'latest_zscore': 2.5827, 'score_impact': 1}, {'indicator': 'krx_반도체_지수_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 1, 'latest_1_period_change_pct': 59.6334, 'latest_zscore': 2.6556, 'score_impact': 1}, {'indicator': 'krx_반도체_지수_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': -1, 'latest_1_period_change_pct': -645.8157, 'latest_zscore': 2.1353, 'score_impact': -1}, {'indicator': 's&p500_수익률_1일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': 1, 'latest_1_period_change_pct': 163.8295, 'latest_zscore': 0.6421, 'score_impact': 1}, {'indicator': 's&p500_수익률_5일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': 1, 'latest_1_period_change_pct': 421.8162, 'latest_zscore': 1.7969, 'score_impact': 1}]}, 'ext_월별': {'rolling_available': True, 'method': 'backward_looking_pct_change + rolling_zscore + empirical_quantile_cutoff', 'basis': {'daily_horizons': ['1영업일', '5영업일', '20영업일', '60영업일'], 'monthly_horizons': ['1개월', '3개월', '6개월', '12개월'], 'zscore_watch': '|z| >= 2.0', 'zscore_extreme': '|z| >= 3.0', 'shock_watch_quantile': '5% / 95%', 'shock_extreme_quantile': '1% / 99%', 'no_lookahead': '현재값은 rolling 평균/표준편차/cutoff 산정에서 제외'}, 'dataset_score_raw': 13, 'dataset_score_capped': 2, 'triggered_count': 32, 'triggered_items': [{'indicator': '나스닥_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': -2, 'latest_1_period_change_pct': -1266.3552, 'latest_zscore': 0.1723, 'score_impact': -2}, {'indicator': 'sox_반도체_지수_수익률_1일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': 2, 'latest_1_period_change_pct': 1472.8688, 'latest_zscore': 1.2328, 'score_impact': 2}, {'indicator': 'kospi_지수', 'direction_rule': 'market_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': -4.4044, 'latest_zscore': 3.5025, 'score_impact': 2}, {'indicator': 'krx_반도체_지수', 'direction_rule': 'market_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': -5.314, 'latest_zscore': 3.6186, 'score_impact': 2}, {'indicator': 'kospi_지수_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 2, 'shock_flag': 0, 'latest_1_period_change_pct': 61.4256, 'latest_zscore': 3.2612, 'score_impact': 2}, {'indicator': 'kospi_지수_모멘텀_20_60', 'direction_rule': 'market_up', 'z_alert': -2, 'shock_flag': 0, 'latest_1_period_change_pct': 134.634, 'latest_zscore': -3.4956, 'score_impact': -2}, {'indicator': 'krx_반도체_지수_모멘텀_20_60', 'direction_rule': 'market_up', 'z_alert': -2, 'shock_flag': 0, 'latest_1_period_change_pct': 31.9171, 'latest_zscore': -3.9402, 'score_impact': -2}, {'indicator': 'kospi_지수_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 1, 'latest_1_period_change_pct': 348.1357, 'latest_zscore': 2.5827, 'score_impact': 1}, {'indicator': 'krx_반도체_지수_변동성_20일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': 1, 'latest_1_period_change_pct': 59.6334, 'latest_zscore': 2.6556, 'score_impact': 1}, {'indicator': 'krx_반도체_지수_변동성_z_252일', 'direction_rule': 'market_up', 'z_alert': 1, 'shock_flag': -1, 'latest_1_period_change_pct': -645.8157, 'latest_zscore': 2.1353, 'score_impact': -1}, {'indicator': 's&p500_수익률_1일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': 1, 'latest_1_period_change_pct': 163.8295, 'latest_zscore': 0.6421, 'score_impact': 1}, {'indicator': 's&p500_수익률_5일', 'direction_rule': 'market_up', 'z_alert': 0, 'shock_flag': 1, 'latest_1_period_change_pct': 421.8162, 'latest_zscore': 1.7969, 'score_impact': 1}]}}

### 기업별_macro_민감도
- score: -3
- reasons: ['후공정/HBM·메모리 연계 기업 + 메모리/반도체 수요 proxy 개선 → 수요 민감도 우호', '딥테크/장기 성장·적자 기업 + 금리 상승 압력 → 할인율·자금조달 민감도 부담', '부채비율 상위 20% 기업 + 신용스프레드 확대 압력 → 차입/신용 민감도 부담']
- details: {'company': '네패스', 'company_dir': 'nepes', 'field': '반도체', 'method': 'company_exposure_from_local_disclosures_and_yaml + macro_shock_from_official_timeseries_rolling_criteria', 'score_raw': -3, 'score_capped': -3, 'basis': {'macro_level': '한국은행 ECOS/FRED 등 공식 시계열의 과거분포 20/80 분위 기준', 'macro_rolling': 'rolling z-score ±2σ watch, ±3σ extreme 및 과거분포 5/95·1/99 분위 급등/급락 cutoff', 'export_fx': 'DART 사업보고서의 내수/수출·지역별 매출 또는 사용자가 입력한 외부 CSV export_ratio를 우선 사용', 'raw_material': 'DART 사업보고서 원재료/생산설비·원재료 가격 추이 또는 company.yaml의 명시 제품/소재 키워드 사용', 'equipment_regulation': 'BIS/수출통제 등 규제 뉴스 텍스트와 company.yaml의 반도체 장비 키워드 매칭', 'memory_hbm_demand': 'WSTS/SIA 등 반도체·메모리 수요 proxy 또는 로컬 시장/월별 데이터의 메모리/HBM/반도체 지표 변화율 사용', 'rate_sensitivity': 'DCF/현재가치 원리에 따라 미래 현금흐름 비중이 큰 딥테크·적자·FCF 음수 기업은 금리 충격에 민감하게 표시', 'credit_spread': '회사채/신용스프레드 확대와 기업별 부채비율 cross-section 분위수 결합'}, 'context': {'slug': 'nepes', 'company_name': '네패스', 'field': '반도체', 'config_path': 'C:\\Agent_6.9\\data\\반도체\\네패스\\_company_common\\company.yaml', 'finance_csv_path': 'C:\\Agent_6.9\\data\\반도체\\네패스\\finance\\네패스_재무.csv', 'external_sensitivity_path': None, 'role_flags': {'material_company': False, 'equipment_company': False, 'backend_packaging_company': True, 'hbm_memory_linked': True, 'deeptech_company': True, 'export_keyword_hint': False}, 'role_evidence': {'material_company': [], 'equipment_company': [], 'backend_packaging_company': ['후공정', '패키징', 'packaging', 'wlp', 'plp', 'fan-out'], 'hbm_memory_linked': ['첨단 패키징', '후공정', '패키징', 'wlp', 'fan-out', 'plp'], 'deeptech_company': ['기술', '패키징'], 'export_keyword_hint': []}, 'metrics': {'sales': 464331506206.0, 'operating_income': 3401796348.0, 'net_income': -79400160862.0, 'fcf': 76982789976.0, 'debt_ratio_pct': 242.6581127836809, 'current_ratio_pct': 49.56987412092565, 'loss_making': True, 'fcf_negative': False}, 'metric_percentiles': {'debt_ratio_pct': {'available': True, 'observations': 50, 'current': 242.6581127836809, 'pctl_rank': 1.0, 'q20': 20.01956806717066, 'q50': 30.79001553161623, 'q80': 85.6362461752803, 'method': 'same_field_cross_section_percentile_latest_finance_csv'}, 'fcf': {'available': True, 'observations': 50, 'current': 76982789976.0, 'pctl_rank': 0.84, 'q20': -5390844101.999999, 'q50': 26599404995.0, 'q80': 51547862446.4, 'method': 'same_field_cross_section_percentile_latest_finance_csv'}}}, 'axes': {'export_fx_sensitivity': {'score': 0, 'exposure_level': 'unknown', 'exposure_metric': None, 'role_keyword_hint': False, 'macro_pressure': {'available': True, 'pressure': 0, 'events': [{'dataset': 'ecos_월별', 'indicator': '원달러', 'latest': 1464.8, 'diff': 41.59999999999991, 'chg1_pct': 2.922990444069695, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.6012816439807755, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '원달러', 'latest': 1464.8, 'diff': 41.59999999999991, 'chg1_pct': 2.922990444069695, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.6012816439807755, 'pressure_component': 1}, {'dataset': 'ecos_분기별', 'indicator': '원달러', 'latest': 1423.2, 'diff': 40.299999999999955, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '달러인덱스_dxy', 'latest': 99.45999908447266, 'diff': -0.34000396728514204, 'chg1_pct': -0.340685327543333, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.24313680941296767, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '달러인덱스_dxy', 'latest': 99.45999908447266, 'diff': -0.34000396728514204, 'chg1_pct': -0.340685327543333, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.24313680941296767, 'pressure_component': -1}, {'dataset': 'ecos_분기별', 'indicator': '달러인덱스_dxy', 'latest': 99.8000030517578, 'diff': -0.2299957275390767, 'chg1_pct': None, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': None, 'pressure_component': -1}, {'dataset': 'ecos_일별', 'indicator': '원달러', 'latest': 1464.8, 'diff': 0.0, 'chg1_pct': 0.0, 'chg20_pct': 0.7427785419532373, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.7063131696179823, 'pressure_component': 0}, {'dataset': 'ext_일별', 'indicator': '원달러', 'latest': 1464.8, 'diff': 0.0, 'chg1_pct': 0.0, 'chg20_pct': 0.7427785419532373, 'z_alert': 0, 'shock_flag': 0, 'zscore': 1.7063131696179823, 'pressure_component': 0}]}, 'basis': 'DART 사업보고서의 내수/수출·지역별 매출 또는 사용자가 입력한 외부 CSV export_ratio를 우선 사용'}, 'raw_material_sensitivity': {'score': 0, 'material_role': False, 'role_evidence': [], 'raw_material_ratio_pct': None, 'raw_material_ratio_level': 'unknown', 'macro_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': '구리', 'latest': 5.185500144958496, 'diff': 0.12000036239624023, 'chg1_pct': 2.3689737942411027, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 0, 'zscore': 2.469386911886059, 'pressure_component': 2}, {'dataset': 'ext_월별', 'indicator': '구리', 'latest': 5.185500144958496, 'diff': 0.12000036239624023, 'chg1_pct': 2.3689737942411027, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 0, 'zscore': 2.469386911886059, 'pressure_component': 2}, {'dataset': 'ecos_월별', 'indicator': '유가_wti', 'latest': 58.54999923706055, 'diff': -2.4300003051757812, 'chg1_pct': -3.9849136166239196, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.2799384992586242, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '유가_brent', 'latest': 63.20000076293945, 'diff': -1.8699989318847656, 'chg1_pct': -2.8738265570231847, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.179318713913081, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '유가_평균', 'latest': 60.875, 'diff': -2.1499996185302734, 'chg1_pct': -3.4113441198627803, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.2294595020719266, 'pressure_component': -1}, {'dataset': 'ecos_월별', 'indicator': '유가_브렌트_wti_스프레드', 'latest': 4.650001525878906, 'diff': 0.5600013732910156, 'chg1_pct': 13.691964606326046, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.002725681015680131, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '유가_wti', 'latest': 58.54999923706055, 'diff': -2.4300003051757812, 'chg1_pct': -3.9849136166239196, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.2799384992586242, 'pressure_component': -1}, {'dataset': 'ext_월별', 'indicator': '유가_brent', 'latest': 63.20000076293945, 'diff': -1.8699989318847656, 'chg1_pct': -2.8738265570231847, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.179318713913081, 'pressure_component': -1}]}, 'basis': 'DART 사업보고서 원재료/생산설비·원재료 가격 추이 또는 company.yaml의 명시 제품/소재 키워드 사용'}, 'equipment_regulation_sensitivity': {'score': 0, 'equipment_role': False, 'role_evidence': [], 'macro_pressure': {'available': True, 'pressure': 0, 'keyword_count': 0, 'method': 'recent_regulation_keyword_count_tail30'}, 'basis': 'BIS/수출통제 등 규제 뉴스 텍스트와 company.yaml의 반도체 장비 키워드 매칭'}, 'backend_hbm_memory_demand_sensitivity': {'score': 1, 'backend_role': True, 'hbm_memory_linked': True, 'role_evidence': ['fan-out', 'packaging', 'plp', 'wlp', '첨단 패키징', '패키징', '후공정'], 'macro_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': 'krx_반도체_지수_변동성_20일', 'latest': 49.82878060827816, 'diff': 18.614279937195462, 'chg1_pct': 59.633438104104755, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 1, 'zscore': 2.655638222881656, 'pressure_component': 2}, {'dataset': 'ecos_월별', 'indicator': 'krx_반도체_지수_변동성_z_252일', 'latest': 2.0870639445581447, 'diff': 2.469439180309001, 'chg1_pct': -645.8156672881428, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': -1, 'zscore': 2.135322557942288, 'pressure_component': 2}, {'dataset': 'ecos_월별', 'indicator': 'krx_반도체_지수_모멘텀_20_60', 'latest': -53.23390848808095, 'diff': -12.879856575653477, 'chg1_pct': 31.917133386268425, 'chg20_pct': None, 'z_alert': -2, 'shock_flag': 0, 'zscore': -3.940221448888254, 'pressure_component': -2}, {'dataset': 'ecos_월별', 'indicator': 'sox_반도체_지수_수익률_1일', 'latest': 2.7595295375684614, 'diff': 2.58408391326137, 'chg1_pct': 1472.8688295687098, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 2, 'zscore': 1.23279339100592, 'pressure_component': 2}, {'dataset': 'ecos_월별', 'indicator': 'sox_반도체_지수_수익률_5일', 'latest': 9.657792398979016, 'diff': 6.049903883988962, 'chg1_pct': 167.68544423844648, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 0, 'zscore': 2.347756248420419, 'pressure_component': 2}, {'dataset': 'ecos_월별', 'indicator': '반도체섹터모멘텀_20_60', 'latest': -38.99200317249483, 'diff': -21.478127521678463, 'chg1_pct': 122.63492073313485, 'chg20_pct': None, 'z_alert': -2, 'shock_flag': 0, 'zscore': -3.185610827938108, 'pressure_component': -2}, {'dataset': 'ext_월별', 'indicator': 'krx_반도체_지수_변동성_20일', 'latest': 49.82878060827816, 'diff': 18.614279937195462, 'chg1_pct': 59.633438104104755, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': 1, 'zscore': 2.655638222881656, 'pressure_component': 2}, {'dataset': 'ext_월별', 'indicator': 'krx_반도체_지수_변동성_z_252일', 'latest': 2.0870639445581447, 'diff': 2.469439180309001, 'chg1_pct': -645.8156672881428, 'chg20_pct': None, 'z_alert': 1, 'shock_flag': -1, 'zscore': 2.135322557942288, 'pressure_component': 2}]}, 'basis': 'WSTS/SIA 등 반도체·메모리 수요 proxy 또는 로컬 시장/월별 데이터의 메모리/HBM/반도체 지표 변화율 사용'}, 'deeptech_loss_rate_sensitivity': {'score': -2, 'deeptech_role': True, 'loss_making': True, 'fcf_negative': False, 'operating_margin_pct': None, 'net_margin_pct': None, 'fcf': 76982789976.0, 'macro_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': '국고채_10년', 'latest': 3.344, 'diff': 0.2829999999999999, 'chg1_pct': 9.245344658608289, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.5113023422876944, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '국고채_3년', 'latest': 2.991, 'diff': 0.2749999999999999, 'chg1_pct': 10.125184094256245, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.3024816396719332, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '콜금리', 'latest': 2.514, 'diff': 0.0029999999999996696, 'chg1_pct': 0.11947431302268274, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.02000482814452483, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': 'cd금리_91일', 'latest': 2.8, 'diff': 0.25, 'chg1_pct': 9.80392156862746, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.1602752560857114, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '회사채_aa-', 'latest': 3.428, 'diff': 0.30600000000000005, 'chg1_pct': 9.801409352978862, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.02350503611761302, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '회사채_bbb-', 'latest': 9.278, 'diff': 0.30600000000000094, 'chg1_pct': 3.4106107891217263, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.25545422513557536, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '국고채_10년_3년_스프레드', 'latest': 0.3529999999999997, 'diff': 0.008000000000000007, 'chg1_pct': 2.3188405797101463, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.2532529795024466, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '미국_콜금리_effr', 'latest': 3.89, 'diff': 0.03000000000000025, 'chg1_pct': 0.7772020725388629, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': 0.350781720357057, 'pressure_component': 1}]}, 'basis': 'DCF/현재가치 원리에 따라 미래 현금흐름 비중이 큰 딥테크·적자·FCF 음수 기업은 금리 충격에 민감하게 표시'}, 'high_debt_credit_spread_sensitivity': {'score': -2, 'debt_ratio_pct': 242.6581127836809, 'debt_ratio_percentile': {'available': True, 'observations': 50, 'current': 242.6581127836809, 'pctl_rank': 1.0, 'q20': 20.01956806717066, 'q50': 30.79001553161623, 'q80': 85.6362461752803, 'method': 'same_field_cross_section_percentile_latest_finance_csv'}, 'high_debt_by_same_field_p80': True, 'macro_pressure': {'available': True, 'pressure': 3, 'events': [{'dataset': 'ecos_월별', 'indicator': '회사채_aa-', 'latest': 3.428, 'diff': 0.30600000000000005, 'chg1_pct': 9.801409352978862, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.02350503611761302, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '회사채_bbb-', 'latest': 9.278, 'diff': 0.30600000000000094, 'chg1_pct': 3.4106107891217263, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.25545422513557536, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '신용스프레드_aa-', 'latest': 0.4369999999999998, 'diff': 0.031000000000000083, 'chg1_pct': 7.635467980295596, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.072506056639626, 'pressure_component': 1}, {'dataset': 'ecos_월별', 'indicator': '신용스프레드_bbb-', 'latest': 6.287000000000001, 'diff': 0.03100000000000147, 'chg1_pct': 0.49552429667520936, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.3085658749681688, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '회사채_aa-', 'latest': 3.428, 'diff': 0.30600000000000005, 'chg1_pct': 9.801409352978862, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.02350503611761302, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '회사채_bbb-', 'latest': 9.278, 'diff': 0.30600000000000094, 'chg1_pct': 3.4106107891217263, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -0.25545422513557536, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '신용스프레드_aa-', 'latest': 0.4369999999999998, 'diff': 0.031000000000000083, 'chg1_pct': 7.635467980295596, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.072506056639626, 'pressure_component': 1}, {'dataset': 'ext_월별', 'indicator': '신용스프레드_bbb-', 'latest': 6.287000000000001, 'diff': 0.03100000000000147, 'chg1_pct': 0.49552429667520936, 'chg20_pct': None, 'z_alert': 0, 'shock_flag': 0, 'zscore': -1.3085658749681688, 'pressure_component': 1}]}, 'basis': '회사채/신용스프레드 확대와 기업별 부채비율 cross-section 분위수 결합'}}, 'note': '숫자 노출도가 없으면 임의 수치를 만들지 않고 company.yaml 명시 키워드와 로컬 산출물만 사용합니다.'}

### macro_numeric_criteria
- ecos_일별: {'국고채_10년': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 3.36, 'low': 1.734, 'high_q': 0.8, 'low_q': 0.2, 'latest': 3.344, 'zone': 'neutral'}, '국고채_3년': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 3.285, 'low': 1.313, 'high_q': 0.8, 'low_q': 0.2, 'latest': 2.991, 'zone': 'neutral'}, '콜금리': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 3.427, 'low': 0.76, 'high_q': 0.8, 'low_q': 0.2, 'latest': 2.514, 'zone': 'neutral'}, 'cd금리_91일': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 3.56, 'low': 1.1, 'high_q': 0.8, 'low_q': 0.2, 'latest': 2.8, 'zone': 'neutral'}, '국고채_10년_3년_스프레드': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 0.4990000000000001, 'low': 0.092, 'high_q': 0.8, 'low_q': 0.2, 'latest': 0.3529999999999997, 'zone': 'neutral'}, '회사채_aa-': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 4.019, 'low': 2.126, 'high_q': 0.8, 'low_q': 0.2, 'latest': 3.428, 'zone': 'neutral'}, '회사채_bbb-': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 10.22, 'low': 8.312, 'high_q': 0.8, 'low_q': 0.2, 'latest': 9.278, 'zone': 'neutral'}, '신용스프레드_aa-': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 0.9010000000000002, 'low': 0.4820000000000002, 'high_q': 0.8, 'low_q': 0.2, 'latest': 0.4369999999999998, 'zone': 'low'}, '신용스프레드_bbb-': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 7.196, 'low': 6.474, 'high_q': 0.8, 'low_q': 0.2, 'latest': 6.287000000000001, 'zone': 'low'}, '원달러': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 1363.1, 'low': 1129.3, 'high_q': 0.8, 'low_q': 0.2, 'latest': 1464.8, 'zone': 'high'}}
- ext_일별: {'달러인덱스_dxy': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 104.1500015258789, 'low': 93.88999938964844, 'high_q': 0.8, 'low_q': 0.2, 'latest': 99.45999908447266, 'zone': 'neutral'}, '미국_국채_10년': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 4.182000160217285, 'low': 1.5490000247955322, 'high_q': 0.8, 'low_q': 0.2, 'latest': 4.017000198364258, 'zone': 'neutral'}, '미국_국채_13주': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 4.572999954223633, 'low': 0.1030000001192092, 'high_q': 0.8, 'low_q': 0.2, 'latest': 3.697000026702881, 'zone': 'neutral'}, '미국_국채_10년_13주_스프레드': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 1.1660001277923584, 'low': -0.7019996643066406, 'high_q': 0.8, 'low_q': 0.2, 'latest': 0.3200001716613769, 'zone': 'neutral'}, '미국_국채_10년_2년_스프레드': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 0.5770000839233398, 'low': -0.3409999465942386, 'high_q': 0.8, 'low_q': 0.2, 'latest': 0.5470001983642576, 'zone': 'neutral'}, '유가_wti': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 79.72000122070312, 'low': 56.20000076293945, 'high_q': 0.8, 'low_q': 0.2, 'latest': 58.54999923706055, 'zone': 'neutral'}, '유가_brent': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 84.16000366210938, 'low': 62.150001525878906, 'high_q': 0.8, 'low_q': 0.2, 'latest': 63.20000076293945, 'zone': 'neutral'}, '유가_평균': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 81.95999908447266, 'low': 59.19999885559082, 'high_q': 0.8, 'low_q': 0.2, 'latest': 60.875, 'zone': 'neutral'}, '천연가스': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 3.98799991607666, 'low': 2.305999994277954, 'high_q': 0.8, 'low_q': 0.2, 'latest': 4.849999904632568, 'zone': 'high'}, '구리': {'method': 'empirical_percentile', 'lookback_observations': 2891, 'high': 4.41349983215332, 'low': 2.7929999828338623, 'high_q': 0.8, 'low_q': 0.2, 'latest': 5.185500144958496, 'zone': 'high'}}

