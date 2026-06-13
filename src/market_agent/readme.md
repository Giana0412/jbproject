# Market Agent README

Market Agent는 Market Intake가 생성한 `market_normalized.json`을 읽어 **시장가격 반응 전용 domain signal**을 만든다. 이 Agent는 매수·보유·매도, 목표주가, 적정가, 포트폴리오 편입 결정, 여신·투자 의사결정을 생성하지 않는다. 출력은 다른 Specialist Agent와 동일하게 `domain_label = positive / neutral / caution / critical / insufficient`, `domain_signal = -1.0 ~ +1.0` 구조로 통일한다.

---

## 1. 전체 구조

```mermaid
flowchart TD
    I1["Market Intake<br/>market_normalized.json"] --> M["src/market_agent/runner.py"]
    I2["market_source_map.json"] --> M

    M --> C1["price_momentum_signal"]
    M --> C2["relative_sector_momentum_signal"]
    M --> C3["market_sensitivity_signal"]
    M --> C4["lead_lag_signal"]
    M --> C5["sentiment_overheating_signal"]

    C1 --> S["domain_signal"]
    C2 --> S
    C3 --> S
    C4 --> S
    C5 --> S

    S --> L["domain_label"]
    M --> O1["market_agent_packet.json"]
    M --> O2["market_agent_summary.json"]
    M --> O3["market_agent_packet.md"]
    M --> O4["<company_dir>_market_agent_packet.json"]

    O2 --> B["JB Business Market Bridge"]
    O1 --> B
```

---

## 2. 입력 파일

```text
data/반도체/<기업명>/market/intake/market_normalized.json
data/반도체/<기업명>/market/intake/market_source_map.json
```

`market_normalized.json`에는 다음 블록이 들어온다.

| 블록 | Agent에서 쓰는 의미 |
|---|---|
| `legacy_market_xlsx_context` | legacy workbook 보존 여부와 `legacy_score_used_for_domain_signal=false` 확인 |
| `price_momentum` | 개별 주가 모멘텀과 MA gap 기반 가격 반응 판단 |
| `relative_sector_momentum` | peer, KOSPI/KOSDAQ proxy, SOX 대비 상대성과 판단 |
| `market_sensitivity` | peer/SOX beta와 correlation으로 시장·섹터 동조화 판단 |
| `industry_information_diffusion` | lead-lag, peer comovement 기반 산업 정보 확산 proxy 판단 |
| `investor_attention` | 뉴스·검색 attention source 상태와 spike 후보 확인 |
| `sentiment_overheating_proxy` | 과열·소외, price-attention divergence 후보 확인 |
| `price_quality_diagnostics` | 가격조정·권리락·극단 일별 수익률 확인 후보 |
| `quality_flags` | Agent 해석 시 보수적으로 볼 사유 |

---

## 3. 출력 파일

단일 기업 실행 시 다음 파일을 생성한다.

```text
data/반도체/<기업명>/market/market_agent_packet.json
data/반도체/<기업명>/market/market_agent_summary.json
data/반도체/<기업명>/market/market_agent_packet.md
data/반도체/<기업명>/market/<company_dir>_market_agent_packet.json
```

30개 전체 실행 시 다음 파일을 생성한다.

```text
data/반도체/_sector_common/market/market_agent_universe_summary.json
data/반도체/_sector_common/market/market_agent_universe_summary.csv
data/반도체/_sector_common/market/market_agent_universe_summary.md
```

---

## 4. 판단 component

| component | 입력 block | 목적 | 대표 해석 |
|---|---|---|---|
| `price_momentum_signal` | `price_momentum`, `price_quality_diagnostics` | 개별 종목의 1m/3m/6m/12m 가격 반응 확인 | 최근 가격 재평가가 강한지, 단기 반전 후보가 있는지 |
| `relative_sector_momentum_signal` | `relative_sector_momentum` | 반도체 peer/SOX 대비 초과·열위 확인 | 개별 상승이 섹터 전체 상승보다 강한지 |
| `market_sensitivity_signal` | `market_sensitivity` | peer/SOX 동조화와 시장 민감도 확인 | 시장 factor에 과도하게 끌리는지, 섹터 연동이 안정적인지 |
| `lead_lag_signal` | `industry_information_diffusion` | 산업 내 정보 확산·후행 반응 후보 확인 | sector lead 대비 기업 반응이 늦거나 과도한지 |
| `sentiment_overheating_signal` | `investor_attention`, `sentiment_overheating_proxy` | price-attention 괴리, 과열·소외 후보 확인 | 가격은 급등했지만 attention source가 빈약한지, neglected 후보인지 |

---

## 5. 논문·방법론 기준

| component | 근거 | Agent 적용 방식 |
|---|---|---|
| `price_momentum_signal` | Jegadeesh & Titman price momentum | 3~12개월 과거 수익률과 최근 1개월 제외 12개월 momentum을 가격 반응 proxy로 사용 |
| `relative_sector_momentum_signal` | Moskowitz & Grinblatt industry momentum | 개별 momentum을 30개 반도체 peer basket 및 SOX와 비교 |
| `market_sensitivity_signal` | Fama & French common risk factor / market model | peer/SOX/KOSPI/KOSDAQ proxy에 대한 beta/correlation을 공통요인 민감도 proxy로 사용 |
| `lead_lag_signal` | Hou industry information diffusion | 산업 내 lead source와 기업 후행 반응 간 gap 확인 |
| `sentiment_overheating_signal` | Tetlock, Da/Engelberg/Gao, Hirshleifer/Teoh, Baker/Wurgler | 뉴스·검색 attention source와 가격 괴리를 과열·소외 후보로 저장 |

---

## 6. 점수화 원칙

Market Agent는 정량값을 그대로 최종 의사결정으로 쓰지 않고 component signal로 변환한다. component signal은 -1.0부터 +1.0 사이에서 보수적으로 clamp한다.

```text
domain_signal = weighted_sum(component_signal)
domain_label = positive / neutral / caution / critical / insufficient
```

라벨 의미:

| label | 의미 |
|---|---|
| `positive` | 시장 반응·상대모멘텀·sector sensitivity가 우호적임 |
| `neutral` | 방향성이 강하지 않거나 우호/주의 신호가 혼재함 |
| `caution` | peer/SOX 대비 열위, 민감도, lead-lag, attention 품질 이슈 등 주의 신호가 있음 |
| `critical` | 가격 반응과 상대성과가 뚜렷하게 약하거나 여러 component가 부정적임 |
| `insufficient` | Market Intake 핵심 데이터가 부족해 판단 보류가 필요함 |

금지 표현:

```text
매수 / 보유 / 매도 / 투자의견 / 목표주가 / 적정가 / 승인 / 부결
```

legacy workbook에 `보유` 같은 표현이 남아 있더라도 `legacy_score_used_for_domain_signal=false`이면 source 보존용 문구로만 취급한다. Market Agent packet/summary에는 새 판단 문구로 재사용하지 않는다.

---

## 7. 주요 코드 파일과 함수 의미

### 7.1 `src/market_agent/runner.py`

| 함수 | 역할 |
|---|---|
| `_safe_float()` | JSON 값이 문자열·None이어도 float으로 안전 변환 |
| `_clamp()` | component/domain signal을 -1.0~+1.0 범위로 제한 |
| `_signal_label()` | domain_signal을 `positive/neutral/caution/critical/insufficient`로 변환 |
| `_find_company_path()` | `data/반도체/<기업명>` 또는 slug 기반 기업 경로 탐색 |
| `_load_json()` | intake normalized/source_map 로드 |
| `_component()` | component signal/status/basis/findings/risks 묶음 생성 |
| `_score_price_momentum()` | 개별 주가 momentum signal 생성 |
| `_score_relative_sector()` | peer/KOSPI/KOSDAQ/SOX 상대성과 signal 생성 |
| `_score_market_sensitivity()` | peer/SOX beta/correlation 기반 sensitivity signal 생성 |
| `_score_lead_lag()` | industry lead-lag signal 생성 |
| `_score_sentiment()` | attention·sentiment·overheating signal 생성 |
| `_metric_snapshot()` | bridge와 Auditor가 읽기 쉬운 metric snapshot 생성 |
| `_remove_forbidden_terms()` | 금지 표현이 요약문에 직접 노출되지 않도록 정리 |
| `build_market_packet()` | Market Agent packet 본문 생성 |
| `write_market_outputs()` | JSON/MD output 저장 |
| `_render_markdown()` | 사람이 읽는 `market_agent_packet.md` 생성 |
| `run_market_agent()` | 단일 기업 Market Agent 실행 |
| `main_cli()` | CLI 진입점 |

### 7.2 `src/market_agent/universe_runner.py`

| 함수 | 역할 |
|---|---|
| `_get_universe()` | 30개 반도체 universe 목록 로드 |
| `_flatten_row()` | packet을 universe summary row로 평탄화 |
| `run_market_agent_universe()` | 30개 기업 Market Agent 일괄 실행 |
| `_render_universe_md()` | `market_agent_universe_summary.md` 생성 |
| `main_cli()` | CLI 진입점 |

### 7.3 `src/market_agent/prompts.py`

Market Agent의 역할, 금지 문구, 출력 schema, component별 해석 원칙을 문서화한다. 현재 구현은 deterministic rule-based packet 생성 중심이므로 LLM 호출이 없어도 동일 구조의 packet을 만든다.

---

## 8. 실행 명령

### 8.1 공통 환경

```powershell
cd C:\Agent_6.9
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
$field = ([char]0xBC18).ToString() + ([char]0xB3C4).ToString() + ([char]0xCCB4).ToString()
```

### 8.2 단일 기업 실행

```powershell
python main.py market --company-dir nepes --company "네패스" --field $field --stock 033640
```

fallback:

```powershell
$env:PYTHONPATH="C:\Agent_6.9\src;$env:PYTHONPATH"
python -m market_agent.runner --company-dir nepes --company "네패스" --field $field --stock 033640
```

### 8.3 30개 전체 실행

```powershell
python main.py market-all --field $field --allow-failures
```

fallback:

```powershell
$env:PYTHONPATH="C:\Agent_6.9\src;$env:PYTHONPATH"
python -m market_agent.universe_runner --field $field --allow-failures
```

---

## 9. 검증 명령

단일 기업 packet 확인:

```powershell
Get-Content "data\반도체\네패스\market\market_agent_packet.md" -Encoding UTF8
Get-Content "data\반도체\네패스\market\market_agent_summary.json" -Encoding UTF8
```

30개 summary 확인:

```powershell
Get-Content "data\반도체\_sector_common\market\market_agent_universe_summary.md" -Encoding UTF8
Get-Content "data\반도체\_sector_common\market\market_agent_universe_summary.json" -Encoding UTF8
```

금지 표현 검사:

```powershell
Select-String -Path "data\반도체\*\market\market_agent_packet.json" -Pattern "매수|보유|매도|투자의견|목표주가|적정가|승인|부결"
```

검사 결과가 비어 있으면 Market Agent 출력 규칙이 정상이다. 단, legacy source 보존 필드 자체에 과거 문구가 있는 경우에는 Agent 요약/판단 문구로 사용됐는지까지 구분해야 한다.

---

## 10. 최근 실행 기준 확인 포인트

| 항목 | 정상 기준 |
|---|---|
| 단일 실행 | `[Market Agent] 네패스 status=READY_WITH_MARKET_INTAKE` |
| 30개 전체 | `MARKET_AGENT_UNIVERSE_READY`, `success_count=30`, `error_count=0` |
| 네패스 예시 | `label=positive`, `signal=0.52` |
| SOX 반영 | `relative_return_vs_sox_3m`, `beta_sox_252d`, `correlation_sox_252d`가 null이 아니어야 함 |
| attention source | GDELT 실패 시 `no_local_attention_source_or_only_error_cache`여도 정상. 단, 실측 attention으로 해석하면 안 됨 |
| overheating flag | 투자판단이 아니라 Market Agent가 추가 해석해야 하는 가격·attention 품질 후보 |

---

## 11. JB Business 연결

Market Agent의 후속 연결은 다음과 같다.

```text
market_agent_summary.json / market_agent_packet.json
→ src/jb_business_agent/market_bridge.py
→ affiliate_category_fit.asset_management_fit.market_bridge
→ affiliate_category_fit.investment_fit.market_bridge
→ affiliate_category_fit.group_holding_fit.market_bridge
→ metric_snapshots[name=market_bridge]
→ portfolio_fit = Liquidity + Risk + Market
```

Market Agent는 JB자산운용에는 시장 반응·상대모멘텀·SOX 민감도·과열/소외 후보를, JB인베스트먼트에는 시장성·exit 환경 보조 신호를, JB금융지주에는 그룹 차원의 반도체 시장국면·업종 exposure 보조 신호를 넘긴다.
