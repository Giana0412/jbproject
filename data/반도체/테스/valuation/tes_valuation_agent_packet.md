# Valuation Agent Packet - 테스

- status: PASS
- domain_label: critical
- domain_signal: -0.35
- decision_candidate: 부결 후보
- final_decision_owner: Auditor Step 4 and Chair

## Summary
테스 Valuation Agent는 독립 DART·주가·발행주식 수 intake 기반으로 WACC 13.24%, DCF 내재주가 9,473원, 현재가 대비 괴리율 -57.71%, P/S None배, 보조 가치평가 스코어 52.05/100, 가치범위 중앙값 88439.40082163223원을 산출했습니다.

## Agent Input Manifest Context
- input_manifest_count: 23
- valuation_intake_manifest_found: True
- valuation_intake_output_file_count: 40

## Claims
- VAL_RUNNER_DCF: 테스의 DCF 내재주가는 9,473원이고 현재가 대비 괴리율은 -57.71%입니다.
- VAL_RUNNER_PRICE: 테스의 valuation 전용 주가 데이터는 1080행이며 시가총액은 433,664,000,000원입니다.
- VAL_RUNNER_PSR_UNIVERSE: 테스의 P/S는 None배이고, 비교 피어 P/S 중앙값은 None배입니다. 208개 reference universe 행 수는 208개입니다.
- VAL_RUNNER_ADVANCED: 테스의 다중 가치평가 교차검증은 가치범위표, 역산 DCF, 오너 이익/EPV를 포함하며 종합 가치평가 점수는 83.5/100입니다.
- VAL_RUNNER_SCORECARD: 테스의 Valuation 보조 스코어는 52.05/100이며 라벨은 중립입니다.
