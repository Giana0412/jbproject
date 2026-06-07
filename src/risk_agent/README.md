# Risk Agent

Risk Agent는 `Risk Intake`가 수집한 회사별 공시·감사·시장조치 evidence를 Auditor/Chair가 바로 읽을 수 있는 Agent packet으로 변환한다. 이 Agent는 원천 수집을 다시 수행하지 않고, `risk_intake_bundle.json`의 `metric_snapshots`, `events`, `quality_checks`, `source_map`을 해석한다.

## 역할 경계

- 담당: 감사의견, 계속기업 불확실성, 소송·분쟁, 제재, 불성실공시, 거래정지·관리종목, 정정공시·재작성, 내부회계관리제도 실제 취약점, CB/BW·유상증자 등 투자조건 이벤트의 리스크 해석
- 미담당: 재무제표 재계산, 희석률 산식 계산, 유동성/변동성 계산, 기술/IP 평가, JB 계열사 자체 리스크 수집
- 최종 판단: 승인/조건부 승인/유보·보완요청/부결은 하지 않으며, Auditor Step 3~4와 Chair가 최종 판단한다.

## 입력 파일

단일 기업 실행 시 기본 입력은 다음이다.

```text
 data/반도체/<기업명>/risk/intake/risk_intake_bundle.json
```

전체 universe 실행 시 기본 입력은 다음이다.

```text
 data/반도체/_sector_common/risk/risk_intake_universe_summary.json
```

## 출력 파일

단일 기업 실행 후 아래 파일을 생성한다.

```text
 data/반도체/<기업명>/risk/risk_agent_packet.json
 data/반도체/<기업명>/risk/risk_agent_packet.md
 data/반도체/<기업명>/risk/risk_agent_summary.json
 data/반도체/<기업명>/risk/<company_dir>_risk_agent_packet.json
```

전체 universe 실행 후 아래 파일을 생성한다.

```text
 data/반도체/_sector_common/risk/risk_agent_universe_summary.json
 data/반도체/_sector_common/risk/risk_agent_universe_summary.md
 data/반도체/_sector_common/risk/risk_agent_universe_summary.csv
```

## 실행 명령어

단일 기업:

```powershell
python main.py risk --company-dir sti --company "에스티아이" --field "반도체"
```

명시적 bundle 지정:

```powershell
python main.py risk `
  --company-dir sti `
  --company "에스티아이" `
  --field "반도체" `
  --input-bundle "data\반도체\에스티아이\risk\intake\risk_intake_bundle.json"
```

전체 30개 기업:

```powershell
python main.py risk `
  --run-universe `
  --field "반도체" `
  --summary-json "data\반도체\_sector_common\risk\risk_intake_universe_summary.json"
```

3개 기업만 smoke test:

```powershell
python main.py risk `
  --run-universe `
  --field "반도체" `
  --summary-json "data\반도체\_sector_common\risk\risk_intake_universe_summary.json" `
  --limit 3
```

## Packet 구조

`risk_agent_packet.json`은 다음 축을 포함한다.

- `domain_label`, `domain_signal`: Risk Intake의 domain preview를 유지하되, packet 수준으로 전달
- `metric_snapshots`: metric별 value, missing, risk_label, hard_gate/elevated count, source count
- `hard_gate_events`: 공식 사건 공시, KIND/KRX 행 단위 매칭, 구조화 값으로 확인된 강한 위험 사건
- `elevated_events`: 조건부 승인·유보 검토에 필요한 보조 위험 사건
- `watch_events_summary`: watch 이벤트를 metric/source type별로 집계
- `affiliate_implications`: 은행, 캐피탈, 자산운용, 인베스트먼트, 금융지주 관점의 사용 방식
- `claims`, `evidences`: Auditor가 claim-evidence 구조로 검증할 수 있는 최소 계약
- `dma_inputs`: 동적 가중치 계산에 필요한 coverage, source authority, recency, missing count

## 참고논문 반영

Risk Agent는 논문을 직접 호출하지 않는다. 다만 Risk Intake의 rulebook과 metric 해석을 그대로 전달한다.

- `Material Weaknesses in Internal Control and Financial Reporting Fraud`: 내부통제 중대한 취약점을 재무보고 부정 위험 보조 신호로 분리한다.
- `Material Weakness in Internal Control and Stock Price Crash Risk`: 내부통제 취약점을 정보품질 저하 및 주가 급락 위험과 연결되는 신호로 본다.
- `Long-Run Stock Returns Following Internal Control Disclosures` 및 `Internal Control Weaknesses and Information Uncertainty`: 내부통제 취약점 공시는 reporting credibility와 information uncertainty 관련 사건으로 해석한다.
- `Investor reactions to restatements conditional on disclosure of internal control weaknesses`: 정정공시·재작성은 내부통제 취약성과 결합될 때 정보품질 리스크가 커질 수 있으므로 별도 metric으로 유지한다.

## 전처리·오탐 방지 원칙

- DART document snippet은 hard-gate를 만들지 않는다.
- 정정공시는 hard-gate가 아니라 정보품질 보조 신호다.
- `document_text_snippet`의 `/ 재작성`, `/ 정정 전`, `/ 정정 후`는 본문 조각으로 보고 watch 처리한다.
- 내부회계관리제도의 `중요한 취약점은 발견되지 않았으며`, `효과적으로 설계되어 운영`, `효과적으로 가동`, `해당사항 없음`, `-`는 elevated가 아니다.
- `중요한 취약점`이라는 단어만으로 elevated를 만들지 않는다. 반드시 발견·존재·식별·비적정·운영되고 있지 않음·시정조치 필요 같은 부정 문맥이 있어야 한다.
- KIND/KRX 동적 테이블은 종목코드 또는 회사명 완전일치만 인정한다. 부분문자열 매칭은 금지한다.
