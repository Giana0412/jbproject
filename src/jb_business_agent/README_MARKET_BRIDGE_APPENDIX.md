<!-- JB_BUSINESS_MARKET_BRIDGE_PORTFOLIO_APPENDIX_START -->

## Market Bridge와 Portfolio Fit 보강

이 섹션은 JB Business Agent가 Market Agent 결과를 어떻게 받아 `JB자산운용`, `JB인베스트먼트`, `JB금융지주`, 은행·캐피탈 보조 risk note, 그리고 `portfolio_fit`에 반영하는지 설명한다. 기존 JB Business 정책 precheck, 법령·FISIS·그룹전략 정합성, Liquidity/Risk/Customer Contract bridge 설명은 삭제하지 않고 유지한다.

### 1. 전체 연결 구조

```mermaid
flowchart TD
    MI["Market Intake<br/>market_normalized.json"] --> MA["Market Agent<br/>market_agent_summary.json / packet.json"]
    MA --> MB["market_bridge.py"]

    LIQ["Liquidity Bridge"] --> PF["portfolio_fit.py"]
    RISK["Risk Bridge"] --> PF
    MB --> PF

    CC["Customer Contract Bridge"] --> JB["JB Business Agent payload"]
    MB --> JB
    PF --> JB

    JB --> AM["affiliate_category_fit.asset_management_fit"]
    JB --> INV["affiliate_category_fit.investment_fit"]
    JB --> GH["affiliate_category_fit.group_holding_fit"]
    JB --> BANK["bank/capital risk note"]

    AM --> OUT["jb_business_agent_packet.json"]
    INV --> OUT
    GH --> OUT
    BANK --> OUT
    PF --> OUT

    OUT --> SUM["jb_business_liquidity_bridge_universe_summary.json/csv/md"]
```

### 2. Market Bridge 입력과 fallback

Market Bridge는 Market Agent summary를 우선 읽되, summary에 세부 metric이 없을 수 있으므로 다음 순서로 fallback한다.

```text
market_agent_summary.json
→ market_agent_packet.json
→ market/intake/market_normalized.json
```

이 보정 때문에 JB Business packet의 `market_bridge.key_metrics`에는 아래 항목이 채워진다.

```text
return_3m
return_3m_pct_display
relative_return_vs_peer_3m
relative_return_vs_sox_3m
peer_rank_return_3m
beta_semiconductor_peer_252d
correlation_semiconductor_peer_252d
beta_sox_252d
correlation_sox_252d
attention_source_status
search_interest_status
overheating_warning_flag
neglected_stock_flag
data_coverage
```

정상 packet에는 다음과 같은 필드가 있어야 한다.

```text
market_bridge.status = ready
market_bridge.domain_label
market_bridge.domain_signal
market_bridge.key_metrics.relative_return_vs_sox_3m
market_bridge.key_metrics.beta_sox_252d
market_bridge.metric_resolution.strategy = market_agent_summary -> market_agent_packet -> market_normalized fallback
group_market_bridge
metric_snapshots[name=market_bridge]
```

### 3. 계열사별 반영 위치

| 계열사/영역 | 연결 필드 | 해석 |
|---|---|---|
| JB자산운용 | `affiliate_category_fit.asset_management_fit.market_bridge` | 시장 반응, peer/SOX 상대모멘텀, beta/correlation, 과열·소외 후보를 포트폴리오 검토 보조 신호로 사용 |
| JB인베스트먼트 | `affiliate_category_fit.investment_fit.market_bridge` | 시장성, exit 환경, 섹터 동조화, 가격 반응을 벤처·전략투자 보조 신호로 사용 |
| JB금융지주 | `affiliate_category_fit.group_holding_fit.market_bridge`, `group_market_bridge` | 반도체 시장국면, 업종 exposure, 계열사 배분 보조 신호로 사용 |
| 전북은행·광주은행 | bank/capital risk note | 상환능력 판단의 직접 근거가 아니라 업황·시장반응 보조 note로만 사용 |
| JB우리캐피탈 | capital risk note | 설비금융 회수 가능성의 직접 근거가 아니라 시장 반응 보조 note로만 사용 |

### 4. Universe summary에 추가된 Market 컬럼

`jb-business-all` 실행 후 공통 summary에는 다음 컬럼이 들어간다.

```text
market_bridge_status
market_label
market_signal
market_return_3m_pct
market_relative_vs_peer_3m
market_relative_vs_sox_3m
market_beta_sox_252d
market_attention_status
market_overheating_warning
market_bridge_metric_resolution
asset_management_market_label
asset_management_market_signal
asset_management_market_score
```

최근 실행 기준으로 30개 기업 모두 `market_bridge_status=ready`이며, `relative_return_vs_sox_3m`, `beta_sox_252d`, `market_bridge_metric_resolution`이 summary에 노출된다. `market_attention_status=no_local_attention_source_or_only_error_cache`는 GDELT/search attention 실측 source가 없어서 보수적으로 not-found 처리했다는 뜻이며, 뉴스가 실제로 없다는 의미가 아니다.

### 5. Portfolio Fit 산식 확장

기존 `portfolio_fit`은 Liquidity와 Risk 중심이었다. Market Bridge가 안정적으로 연결된 뒤에는 다음 산식으로 확장한다.

```text
portfolio_fit = 0.45 * liquidity_score + 0.35 * risk_score + 0.20 * market_score
```

정상 packet에는 다음이 들어간다.

```text
portfolio_fit_formula = explicit risk hard-gate override -> extreme liquidity blocker override -> market-reaction overlay -> 0.45*liquidity_score + 0.35*risk_score + 0.20*market_score
portfolio_fit_liquidity_weight = 0.45
portfolio_fit_risk_weight = 0.35
portfolio_fit_market_weight = 0.20
portfolio_fit_market_label
portfolio_fit_market_signal
portfolio_fit_market_score
```

단, Market은 portfolio fit을 단독으로 결정하지 않는다. Risk hard-gate와 시장무결성 리스크, 거래정지·관리종목 같은 제한 조건은 계속 우선 적용된다.

### 6. `portfolio_fit.py` 주요 함수

| 함수 | 역할 |
|---|---|
| `_is_ready()` | bridge status가 ready인지 확인 |
| `_risk_market_integrity_flags()` | Risk Bridge에서 시장무결성·거래정지·관리종목 hard issue를 확인 |
| `_risk_blocker_reason()` | Risk hard-gate 또는 elevated risk가 portfolio fit을 제한하는지 확인 |
| `_liquidity_blocker_reason()` | 극단적 유동성 부족 또는 편입 곤란 신호가 있는지 확인 |
| `_candidate_from_fit()` | score와 제한조건을 `portfolio_fit_conditional`, `portfolio_fit_defer`, `portfolio_fit_reject` 등으로 변환 |
| `_score_to_signal()` | 0~100 fit score를 -1~+1 signal로 변환 |
| `build_asset_management_portfolio_fit()` | Liquidity + Risk + Market score를 결합해 JB자산운용용 portfolio fit packet 생성 |
| `_metric_snapshot()` | `metric_snapshots`에 들어갈 portfolio fit 요약 생성 |
| `apply_portfolio_fit_to_jb_payload()` | JB Business payload에 portfolio fit 결과 삽입 |

### 7. `market_bridge.py` 주요 함수

| 함수 | 역할 |
|---|---|
| `infer_market_packet_path()` | 기업명/slug 기준 Market Agent packet 경로 탐색 |
| `infer_market_artifact_paths()` | summary, packet, normalized 파일 경로를 함께 탐색 |
| `_lookup_metric()` | summary/packet/normalized에서 metric을 fallback 조회 |
| `_extract_market_key_metrics()` | return, peer/SOX relative, beta, attention, overheating 등 key metrics 추출 |
| `_market_strength_hint()` | market label/signal을 계열사 bridge hint로 변환 |
| `_build_conditions_and_risks()` | Market Bridge가 남길 condition, risk note, follow-up 생성 |
| `build_market_bridge()` | Market Agent 결과를 JB Business용 bridge packet으로 변환 |
| `_update_category_fit()` | asset_management_fit, investment_fit, group_holding_fit에 market_bridge 삽입 |
| `_update_precheck()` | JB Business precheck와 dma_inputs에 Market summary 반영 |
| `_cleanup_ready_market_gap_state()` | ready 상태일 때 data_gaps/missing checks의 market 누락 문구 정리 |
| `apply_market_bridge_to_jb_payload()` | JB Business payload에 Market Bridge 전체 적용 |

### 8. 실행 명령

```powershell
cd C:\Agent_6.9
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
$field = ([char]0xBC18).ToString() + ([char]0xB3C4).ToString() + ([char]0xCCB4).ToString()

python main.py jb-business --company-dir nepes --company "네패스" --field $field
python main.py jb-business-all --field $field --allow-failures
```

### 9. 검증 명령

Market Bridge metric fallback 확인:

```powershell
Select-String -Path "data\반도체\네패스\jb_business\nepes_jb_business_agent_packet.json" -Pattern "market_bridge|group_market_bridge|relative_return_vs_sox_3m|beta_sox_252d|metric_resolution|3M return=None|peer-relative=None|SOX-relative=None"
```

정상 기준:

```text
market_bridge_status = ready
relative_return_vs_sox_3m 값 존재
beta_sox_252d 값 존재
metric_resolution 존재
3M return=None / peer-relative=None / SOX-relative=None 검색 결과 없음
```

Portfolio Fit Market 반영 확인:

```powershell
Select-String -Path "data\반도체\네패스\jb_business\nepes_jb_business_agent_packet.json" -Pattern "score_weights|market_score|market_agent_domain_label|portfolio_fit_market"
```

정상 기준:

```text
market_agent_domain_label = positive/neutral/caution/critical
market_score 값 존재
score_weights = liquidity 0.45 / risk 0.35 / market 0.20
portfolio_fit_market_label / signal / score 존재
```

Universe summary 확인:

```powershell
Get-Content "data\반도체\_sector_common\jb_business\jb_business_liquidity_bridge_universe_summary.json" -Encoding UTF8
Get-Content "data\반도체\_sector_common\jb_business\jb_business_liquidity_bridge_universe_summary.md" -Encoding UTF8
```

정상 기준:

```text
success_count = 30
error_count = 0
market_bridge_status 컬럼 존재
market_label / market_signal 컬럼 존재
market_relative_vs_sox_3m / market_beta_sox_252d 컬럼 존재
portfolio_fit_formula / portfolio_fit_market_weight 컬럼 존재
```

### 10. 최근 실행 기준 예시

네패스 예시:

```text
market_bridge_status = ready
market_label = positive
market_signal = 0.52
market_return_3m_pct = 135.8555
market_relative_vs_peer_3m = 0.976374
market_relative_vs_sox_3m = 0.730971
market_beta_sox_252d = 0.479992
market_attention_status = no_local_attention_source_or_only_error_cache
market_overheating_warning = true
portfolio_fit_liquidity_weight = 0.45
portfolio_fit_risk_weight = 0.35
portfolio_fit_market_weight = 0.20
portfolio_fit_score = 38.51
portfolio_fit_hint = portfolio_fit_defer
```

이 값은 JB자산운용 편입 결정을 확정하는 것이 아니라, Liquidity·Risk·Market을 결합한 **preliminary portfolio fit 보조 신호**다.

<!-- JB_BUSINESS_MARKET_BRIDGE_PORTFOLIO_APPENDIX_END -->
