# AlphaProve 성능 평가 - DMA 모멘텀 백테스트

## 개요

AlphaProve 멀티에이전트 시스템이 생성한 투자 신호(weighted_signal)의 유효성을 검증하기 위해
DMA 모멘텀 전략과 단순 모멘텀 전략의 수익률을 시장 평균(전체 균등 기준선)과 비교하는 백테스트를 수행했다.

---

## 비교 전략

| 전략 | 종목 선택 기준 |
|------|--------------|
| DMA 모멘텀 | AlphaProve weighted_signal 상위 5개 승인 후보 / 하위 5개 부결 후보 |
| 단순 모멘텀 | 전월 실제 주가 수익률 상위 5개 승인 후보 / 하위 5개 부결 후보 |
| 전체 균등 기준선 | 30개 종목 전체 균등 편입 (시장 평균 기준선) |

---

## 수익률 계산 방법

- 승인 후보 사후수익률 = (다음달 말 종가 - 이번달 말 종가) / 이번달 말 종가
- 부결 후보 사후수익률 = -1 x 승인 후보 사후수익률
- 전략 수익률 = (승인 후보군 평균 + 부결 후보군 평균) / 2
- 초과수익률 = 전략 수익률 - 전체 균등 기준선 수익률

---

## DMA weighted_signal 원리

Raftery et al.(2010), Catania & Nonejad(2018) eDMA 논문 기반으로 구현.
6개 에이전트(Finance, Market, Tech, Valuation, Issue, Macro)를 독립적인 예측 모델로 보고
매월 실제 수익률과 예측 일치 여부를 기반으로 가중치를 동적 업데이트.

- 초기 가중치: 균등 (각 1/6)
- Forgetting Factor: alpha = 0.99 (최근 성과에 더 높은 가중치)
- weighted_signal: 6개 에이전트 신호 x 동적 가중치의 합산값 (진단 지표)

현재는 백테스트 초기로 누적 데이터 부족 -> 균등 가중치(1/6) 적용 중

---

## 실험 결과 (2025년 1~10월, 10개월)

| 전략 | 평균 수익률 | 전체 균등 기준선 대비 초과수익률 | 해석 |
|---|---:|---:|---|
| DMA 모멘텀 | +4.01% | -1.56%p | 단순 모멘텀보다 평균 수익률은 높았지만, 2025-08~09 전체 균등 기준선 강세 구간의 영향으로 평균 초과수익률은 음수 |
| 단순 모멘텀 | +2.67% | -2.70%p | DMA 대비 낮은 평균 수익률을 기록해, 단순 과거 수익률 신호보다 AlphaProve weighted_signal 기반 선별의 개선 효과를 확인 |
| 전체 균등 기준선 | +5.57% | 기준 | 30개 반도체 종목 전체 균등 편입 기준선이며, 일부 강세 월의 영향이 평균 수익률을 크게 끌어올림 |

주요 결과
- DMA 모멘텀은 단순 모멘텀 대비 평균 수익률이 높게 나타남 (+4.01% vs +2.67%).
- 2025년 2월 하락장에서는 DMA가 +10.1%, 전체 균등 기준선가 -7.1%를 기록해 약 +17.2%p의 초과수익을 보임.
- 누적 수익률 기준으로도 DMA는 단순 모멘텀보다 높은 흐름을 유지했으며, 시장 하락 구간에서 상대적으로 안정적인 방어력을 보임.

---

## 월별 수익률 비교

| 월 | DMA 모멘텀 | 단순 모멘텀 | 전체 균등 기준선 | DMA - 전체 균등 기준선 |
|---|---:|---:|---:|---:|
| 2025-01 | -2.3% | - | 6.9% | -9.2% |
| 2025-02 | 10.1% | 8.8% | -7.1% | 17.2% |
| 2025-03 | -4.8% | -4.3% | 0.3% | -5.1% |
| 2025-04 | 4.3% | 0.1% | 3.1% | 1.2% |
| 2025-05 | 8.7% | 6.3% | 14.4% | -5.7% |
| 2025-08 | 12.7% | 12.5% | 20.6% | -7.9% |
| 2025-09 | -0.2% | -2.1% | 11.6% | -11.8% |
| 2025-10 | 3.6% | -2.4% | -5.2% | 8.8% |


## 백테스트 실행 방법

cd /Users/gyuhyeongkim/prototype

export PYTHONPATH=$(pwd)/src
export PYTHONUTF8=1
export ALPHAPROVE_GOOGLE_SERVICE_ACCOUNT_FILE=$(pwd)/secrets/service_account.json
export ALPHAPROVE_HISTORY_SPREADSHEET_ID=1oxXGugrQJK_ZPDjQpMjpyZyG4Z6lvRE3DCY9kx7uWjM

python scripts/run_monthly_cutoff_pipeline_30.py \
  --field 반도체 \
  --start 2025-01 \
  --end 2025-07 \
  --universe-csv "data/반도체/_sector_common/universe/universe_30_semiconductor_20260514.csv" \
  --run-id backtest_2025_01_2025_07_all \
  --timeout-sec 1200 \
  --continue-on-error

## 성능 지표 시각화

아래 명령으로 DMA 백테스트 성능 지표 이미지를 생성한다.

```bash
cd /Users/gyuhyeongkim/prototype
python dma_backtest.py
```

결과 이미지는 README에서 바로 보이도록 `docs/assets/dma_backtest_result.png` 경로에 저장한다.

![AlphaProve DMA 모멘텀 백테스트 결과](docs/assets/dma_backtest_result.png)

---

## 한계 및 향후 과제

- DMA 동적 가중치 미작동 (데이터 누적 시 자동 활성화)
- 유보·보완요청 신호 처리 기준 미확정 (0% vs 대체 신호)
- short-side 비용(대차료 등) 미반영
- 반도체 외 섹터(이차전지, 바이오 등)로 확장 예정
