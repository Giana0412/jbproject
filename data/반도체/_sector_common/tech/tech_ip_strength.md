# Tech/IP Strength Index + NMF Topic Modeling

- 생성 시각: 2026-05-06T01:34:44
- 방법론: Tech/IP Strength Index + TF-IDF NMF Topic Modeling
- 해석 원칙: 미래 수익률 예측이 아니라 딥테크 특허/IP 포트폴리오의 상대 강도와 기술 주제 집중도를 설명하는 ML 신호입니다.

## 1. 회사별 Tech/IP Strength Index

| 기업 | Tech/IP Strength | Percentile | Grade | Patent Momentum | Dominant NMF Topic |
|---|---:|---:|---|---:|---|
| 한솔케미칼 | 66.0 | 90.0 | ABOVE_AVERAGE_IP_POSITION | 55.92 | 있게 / 자동차용 / 조성물 / 양자점 |
| 엘티씨 | 56.0 | 70.0 | MID_IP_POSITION | 43.81 | 윤활유 / dc / 전력을 / 보호창 |
| 네패스 | 52.0 | 50.0 | MID_IP_POSITION | 36.05 | 패키지 / 재배선 / 전기적으로 / 도전성 |
| 한미반도체 | 39.6 | 30.0 | WEAK_OR_INSUFFICIENT_IP_EVIDENCE | 35.49 | 패키지 / 자재 / 패키지를 / 패키지의 |
| 덕산테코피아 | 36.4 | 10.0 | WEAK_OR_INSUFFICIENT_IP_EVIDENCE | 35.86 | 조성물 / 솔더 / 도전성 / 박리액 |

## 2. NMF Topic Dictionary

| Topic | Label | Top terms |
|---:|---|---|
| 0 | 윤활유 / dc / 전력을 / 보호창 | 윤활유, dc, 전력을, 보호창, 수용, 디지털, 조성물, 레이저, 데이터를, dc dc |
| 1 | 패키지 / 자재 / 패키지를 / 패키지의 | 패키지, 자재, 패키지를, 패키지의, 웨이퍼, 자재의, 픽커, 스트립, 패키지가, 절단 |
| 2 | 조성물 / 솔더 / 도전성 / 박리액 | 조성물, 솔더, 도전성, 박리액, 액체, 박막, 플럭스, 솔더볼, 화학, 포토레지스트 박리액 |
| 3 | 있게 / 자동차용 / 조성물 / 양자점 | 있게, 자동차용, 조성물, 양자점, 단량체, 음극, 구성함으로써, 단량체 단위, 리튬, 자동차 |
| 4 | 패키지 / 재배선 / 전기적으로 / 도전성 | 패키지, 재배선, 전기적으로, 도전성, 칩의, 절연층, 패키지를 제공한다, 패키지 재배선, 리드, 제1 재배선 |

## 3. 해석상 주의

- 특허 수, topic weight, IP strength는 기술/IP 포트폴리오의 상대 신호입니다.
- 고객 채택, 양산, 매출 전환, FCF 개선 근거가 확인되지 않으면 가치평가 가산 요인으로 과대해석하지 않습니다.
