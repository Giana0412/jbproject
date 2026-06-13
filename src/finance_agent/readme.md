# Finance Agent README

Finance Agent는 `finance_intake`가 만든 회사별 재무 CSV와 주식 CSV를 읽어 **재무 안정성, 상환능력, 차입금 구조, 현금흐름 버퍼, 성장성, 주가 위험**을 해석하는 전문 Agent다. 이 Agent의 핵심 설계는 두 가지다.

첫째, 숫자는 LLM이 만들지 않는다. 모든 수치 claim은 `data/반도체/<회사명>/finance/<회사명>_재무.csv`와 `<회사명>_주식.csv`에서 읽고, `evidence_id`와 연결한다. 둘째, 팀원이 만든 `prompts.py` 기반 LLM 해석은 summary와 key risk 문장에 활용하되, Auditor가 검증하는 claim은 CSV 기반으로 제한한다. 따라서 Finance Agent는 보고서형 해석과 검증 가능한 evidence packet을 동시에 만든다.

현재 저장 구조 기준으로 반도체 30개 기업 모두 Finance Agent packet과 Chair용 finance JSON이 생성되어 있으며, Finance 품질검사 결과는 30개 모두 `OK`다. Finance domain 분포는 positive 19개, critical 7개, caution 2개, neutral 2개로 확인된다. 이 결과는 최종 승인/부결이 아니라 Finance 단독 신호이며, JB Business와 Auditor/Chair가 계열사별 판단으로 다시 변환한다.

---

## 1. 전체 파이프라인 구조

```mermaid
flowchart TD
    A1[data/반도체/<회사명>/finance/<회사명>_재무.csv] --> B[data_loader.py]
    A2[data/반도체/<회사명>/finance/<회사명>_주식.csv] --> B
    A3[data/_global_common/warning_data.csv\noptional] --> B

    B --> C[prompts.py\nFinance Agent JSON prompt]
    C --> D[analyzer.py\nGemini 우선 LLM 해석 + JSON repair]
    D --> E[runner.py\nbuild_auditor_safe_finance_packet]
    B --> E

    E --> F1[data/반도체/<회사명>/finance/<회사명>_finance.json\nChair View]
    E --> F2[data/반도체/<회사명>/finance/<회사명>_finance_agent_packet.json\nAuditor-safe Packet]

    F2 --> G[jb_business_agent/finance_bridge.py]
    G --> H[bank_fit / capital_fit / group_fit]
    G --> I[jb_business_agent/group_risk.py\nFinance + Risk = group_financial_risk]
    I --> J[Auditor Step 3~4 / Chair / Dashboard]
```

---

## 2. 입력 파일 인식 방식

### 2-1. 기본 입력 경로

Finance Agent는 회사명 또는 slug를 받아 아래 후보 경로에서 입력 파일을 찾는다.

```text
data/반도체/<회사명>/finance/<회사명>_재무.csv
data/반도체/<회사명>/finance/<회사명>_재무데이터.csv
data/반도체/<회사명>/finance/<회사명>_finance.csv
data/반도체/<회사명>/finance/<slug>_finance.csv
data/반도체/<회사명>/finance/<slug>_재무.csv

data/반도체/<회사명>/finance/<회사명>_주식.csv
data/반도체/<회사명>/finance/<회사명>_stock.csv
data/반도체/<회사명>/finance/<회사명>_주가.csv
data/반도체/<회사명>/finance/<slug>_stock.csv
data/반도체/<회사명>/finance/<slug>_주식.csv
data/반도체/<회사명>/finance/<slug>_주가.csv
```

실제 기준 산출물은 다음 형태다.

```text
data/반도체/<회사명>/finance/<회사명>_재무.csv
data/반도체/<회사명>/finance/<회사명>_주식.csv
```

예시:

```text
data/반도체/네패스/finance/네패스_재무.csv
data/반도체/네패스/finance/네패스_주식.csv
```

### 2-2. 회사명/slug 처리

`resolve_company_files()`는 `common.data_paths.company_slug()`, `company_name()`, `decode_escaped_unicode()`를 활용해 `nepes`, `네패스`, ZIP 해제 시 생길 수 있는 `#Uxxxx` 형태의 폴더명까지 최대한 복원한다. main.py는 Finance Agent에 대해서만 `--company-dir`을 제거하고 `--company` 기준으로 실행하는 호환 처리를 한다.

---

## 3. 실행 명령

### 3-1. 단일 회사 실행

```powershell
cd C:\Agent_6.9
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"

python main.py finance --company "네패스"
```

현재 `main.py`는 Finance Agent 실행 시 `--company-dir`을 제거하는 호환 처리를 하므로, 아래처럼 써도 실질적으로는 `--company`만 전달된다.

```powershell
python main.py finance --company-dir 네패스 --company "네패스"
```

### 3-2. Finance Intake부터 다시 돌린 뒤 실행

```powershell
python main.py intake --company-dir 네패스 --company "네패스" --agents finance --finance-mode all
python main.py finance --company "네패스"
```

### 3-3. 품질검사

```powershell
python -X utf8 .\scripts\check_finance_quality_30.py
```

정상 기대:

```text
[Finance Quality] company_count=30
OK: 30
```

---

## 4. 출력 파일

Finance Agent는 같은 분석에서 두 종류의 JSON을 저장한다.

```text
data/반도체/<회사명>/finance/<회사명>_finance.json
data/반도체/<회사명>/finance/<회사명>_finance_agent_packet.json
```

| 파일 | 목적 | 포함 내용 |
|---|---|---|
| `<회사명>_finance.json` | Chair View | summary, domain_label, domain_signal, metric_snapshots, key_findings, key_risks, condition_candidates, required_followups, data_gaps, dma_inputs |
| `<회사명>_finance_agent_packet.json` | Auditor-safe packet | Chair View 내용 + evidence, claims, raw_payload, source_contexts, report_core_points, missing_prompt_metrics |

현재 30개 기업 모두 두 파일이 생성되어 있다.

---

## 5. Finance Agent가 만드는 핵심 구조

### 5-1. `evidence[]`

Finance Agent는 CSV 지표를 evidence로 만든다. 현재 packet 하나는 대표적으로 18개 내외 evidence와 16개 내외 claims를 가진다.

예시 evidence 구조:

```json
{
  "evidence_id": "finance.ev.014",
  "source_type": "financial_csv",
  "source": "네패스_재무.csv",
  "metric": "ocf_coverage",
  "label": "OCF Coverage",
  "value": 0.3010797870967863,
  "unit": "배",
  "period": "2025",
  "snippet": "네패스 2025 기준 OCF Coverage 값은 0.30배입니다."
}
```

### 5-2. `claims[]`

Auditor 검증용 claim은 반드시 evidence와 연결된다.

```json
{
  "claim_id": "finance.claim.014",
  "text": "네패스 2025 기준 OCF Coverage는 0.30배입니다.",
  "evidence_ids": ["finance.ev.014"],
  "audit_safe": true
}
```

### 5-3. `metric_snapshots[]`

Finance Agent는 10개 metric snapshot을 생성한다.

| snapshot name | 사용 metric | 의미 |
|---|---|---|
| `financial_stability` | `debt_ratio` | 부채비율 기준 레버리지 부담 |
| `liquidity_buffer` | `current_ratio_%` | 단기 지급능력 |
| `repayment_capacity` | `ocf_coverage` | 영업현금흐름으로 차입금을 커버하는 정도 |
| `leverage_to_cash_earnings` | `net_debt_to_ebitda` | 순차입금/EBITDA 부담 |
| `interest_coverage` | `ebitda_interest_coverage` | EBITDA 기준 이자비용 감당 능력 |
| `debt_maturity_structure` | `debt_due_within_1y_ratio` | 1년 내 만기도래 부담 |
| `cashflow_buffer` | `fcf` | 투자 후 잔여 자유현금흐름 |
| `growth` | `sales_growth` | 최신 annual 매출 성장성 |
| `profitability` | `operating_margin` | 영업 단계 수익성 |
| `rnd_intensity` | `rnd_intensity` | 딥테크 R&D 투자강도 |

---

## 6. 주요 함수와 역할

### 6-1. `runner.py`

| 함수 | 역할 |
|---|---|
| `resolve_company_files()` | 회사명/slug/display name을 이용해 재무 CSV와 주식 CSV 경로를 찾는다. |
| `finance_output_paths()` | Chair View JSON과 Auditor packet JSON 저장 경로를 만든다. |
| `_latest_annual_financial_row()` | 최신 annual 행을 핵심 심사용 기준으로 선택한다. |
| `_latest_interim_financial_row()` | 최신 interim 행을 참고용으로 분리한다. |
| `_evidence()` | metric, value, period, source를 evidence 구조로 만든다. |
| `_claim()` | evidence_id와 1:1 연결되는 Auditor-safe claim을 만든다. |
| `_build_report_points_from_metrics()` | 필수 지표의 보고서 문장과 누락 지표를 만든다. |
| `build_auditor_safe_finance_packet()` | Finance Agent의 본체. LLM 해석과 CSV evidence를 결합해 packet을 만든다. |
| `to_chair_view()` | Auditor 전용 필드를 제외하고 Chair용 경량 JSON을 만든다. |
| `run_finance_agent()` | 입력 로딩, prompt 생성, LLM 호출, fallback, packet 저장을 전체 수행한다. |
| `main()` | CLI 진입점. |

### 6-2. `data_loader.py`

| 함수 | 역할 |
|---|---|
| `_read_csv_any()` | `utf-8-sig`, `utf-8`, `cp949` 순서로 CSV를 안전하게 읽는다. |
| `_clean_columns()` | 한글/레거시 컬럼명을 표준 영문 컬럼으로 매핑한다. |
| `_resolve_finance_year()` | cutoff 연도를 환경변수 또는 as-of date 기준으로 정한다. |
| `load_finance_data()` | 재무 CSV를 읽고 cutoff 연도 이하만 유지한다. |
| `load_stock_data()` | 주식 CSV를 읽고 cutoff date/month 이전 데이터만 유지한다. |
| `calculate_annual_stock_metrics()` | 연간 수익률과 연간 MDD를 계산한다. |
| `_summarize_stock_by_year()` | 연도별 종가, 고가, 저가, 평균 거래량, MA20 비율, VKOSPI 평균을 요약한다. |
| `get_stock_data_range()` | LLM이 추가 기간 데이터를 요청했을 때 해당 기간 일별 데이터를 반환한다. |
| `check_warning_stock()` | 투자경고 공통 파일에서 해당 회사 포함 여부를 확인한다. |

### 6-3. `analyzer.py`

| 함수/클래스 | 역할 |
|---|---|
| `_GeminiOnlyFinanceLLM` | 기본 Gemini 전용 LLM wrapper. NVIDIA fallback은 명시 설정 시에만 사용한다. |
| `build_llm()` | `FINANCE_LLM_PROVIDER` 또는 `PARALLEL_LLM_PROVIDER`에 따라 LLM을 구성한다. 기본은 Gemini다. |
| `_candidate_json_text()` | LLM 응답에서 JSON 후보를 추출한다. |
| `_repair_json_text()` | 닫히지 않은 중괄호/대괄호, trailing comma 등을 보정한다. |
| `_json_loads_lenient()` | 일반 JSON 파싱 실패 시 lenient repair를 시도한다. |
| `_build_json_repair_prompt()` | Gemini 응답이 불완전할 때 JSON 문법 복구 재요청 prompt를 만든다. |
| `analyze_finance()` | LLM 호출, JSON 파싱, 추가 데이터 요청 처리, Report schema 정규화를 수행한다. |

### 6-4. `prompts.py`

| 함수/상수 | 역할 |
|---|---|
| `FINANCE_SYSTEM_PROMPT_KO` | Finance Agent의 역할, 금지사항, annual/interim 분리, evidence 원칙을 정의한다. |
| `FINANCE_USER_PROMPT_TEMPLATE_KO` | 입력 bundle과 JSON schema를 포함한 사용자 prompt template이다. |
| `FINANCE_JSON_OUTPUT_GUARD` | JSON 외 텍스트, 마크다운, code fence, `<think>` 출력 방지 가드다. |
| `FINANCE_REPORT_FEW_SHOTS` | 출력 밀도와 문장 형태 예시다. 실제 수치는 입력 데이터로 새로 작성한다. |
| `build_prompt()` | 재무/주식/투자경고 입력 bundle을 prompt로 만든다. |
| `build_extended_prompt()` | 추가 일별 데이터 요청 시 2차 prompt를 만든다. |
| `build_llm_prompt()` | JSON guard, schema guide, few-shot guide를 결합한다. |

### 6-5. `schemas.py`

| 구조 | 역할 |
|---|---|
| `FINANCE_SUMMARY_JSON_SCHEMA` | Finance Agent summary JSON의 기준 schema다. |
| `REPORT_SCHEMA_GUIDE` | LLM이 지켜야 할 top-level 필드와 evidence 규칙을 설명한다. |
| `Report` | Pydantic 모델. compact Chair-style report와 full Finance schema를 모두 수용한다. |

---

## 7. Domain label과 signal 해석

Finance Agent의 `domain_label`과 `domain_signal`은 **Finance 단독 신호**다. 최종 승인/조건부 승인/유보/부결이 아니다.

현재 rulebook은 `build_auditor_safe_finance_packet()` 안에서 보수적으로 계산된다. 기본 점수에서 아래 신호를 더하거나 뺀다.

| 감점/가점 축 | 예시 조건 |
|---|---|
| 레버리지 | `debt_ratio_ge_200`, `debt_ratio_ge_150`, `debt_ratio_lt_100` |
| 유동성 | `current_ratio_lt_80`, `current_ratio_lt_100`, `current_ratio_ge_120` |
| 현금흐름 상환능력 | `ocf_coverage_lt_0_2`, `ocf_coverage_lt_0_4`, `ocf_coverage_ge_1` |
| 만기구조 | `debt_due_within_1y_ge_60`, `debt_due_within_1y_ge_40`, `debt_due_within_1y_missing` |
| 이자보상 | `ebitda_interest_coverage_lt_1_5`, `ebitda_interest_coverage_lt_3`, `ebitda_interest_coverage_ge_8` |
| 순차입금 부담 | `net_debt_to_ebitda_gt_4`, `net_debt_to_ebitda_gt_3`, `net_debt_to_ebitda_le_2` |
| 수익성/현금흐름 | `operating_margin_negative`, `operating_margin_ge_5`, `fcf_positive`, `fcf_negative` |
| 데이터 품질 | critical metric missing count |

현재 30개 기업 Finance domain 분포:

| label | 기업 수 |
|---|---:|
| positive | 19 |
| critical | 7 |
| caution | 2 |
| neutral | 2 |

이 분포는 Finance 단독 재무 신호다. JB Business에서는 신용보강, 설비금융, 유동성, Risk, Customer, Market, Tech, Valuation 등을 함께 결합한다.

---

## 8. Annual / Interim 분리 정책

Finance Agent는 `latest_financial_row`, `latest_annual_financial_row`, `latest_interim_financial_row`를 분리한다.

| 필드 | 의미 |
|---|---|
| `latest_financial_row` | 파일상 최신 연도/보고서 행 |
| `latest_annual_financial_row` | 핵심 심사용 최신 사업보고서 행 |
| `latest_interim_financial_row` | 최신 분기/반기 참고 행 |
| `annual_screening_period` | summary와 핵심 evidence의 기준 기간 |
| `interim_reference_period` | 최신 분기 참고 기간 |
| `finance_metric_policy` | `core_finance_metrics_use_latest_annual_report; interim_report_is_reference_only` |

중요 규칙:

```text
2026년 1분기보고서가 있어도 sales_growth evidence는 2025 사업보고서 annual 행에서 가져온다.
```

이 규칙 때문에 `missing_prompt_metrics`에 매출성장률이 남지 않고, 분기와 연간을 섞은 왜곡을 방지한다.

---

## 9. Risk/JB Business 연결 파일

Finance Agent 단독 실행 이후, 다음 파일들이 Finance 결과를 JB 그룹 리스크 구조로 연결한다.

| 파일 | 역할 |
|---|---|
| `src/jb_business_agent/finance_bridge.py` | Finance Agent packet을 읽어 `finance_credit_bridge`를 만들고 bank/capital/group fit에 주입한다. |
| `src/jb_business_agent/group_risk.py` | Finance bridge와 Risk Agent packet을 결합해 `group_financial_risk`를 만든다. |
| `src/jb_business_agent/risk_bridge.py` | Risk Agent의 감사의견, 소송/제재, 불성실공시, 거래정지 등 hard constraint를 JB Business에 연결한다. |
| `src/risk_agent/runner.py` | Risk Agent packet을 생성한다. |
| `data/반도체/<회사명>/risk/risk_agent_packet.json` | 그룹 리스크 결합에 쓰이는 Risk Agent evidence packet이다. |
| `data/반도체/<회사명>/jb_business/jb_business_agent_packet.json` | Finance bridge, Risk bridge, group_risk_assessment가 통합된 JB Business 산출물이다. |
| `scripts/check_jb_group_financial_risk_30.py` | 30개 기업의 Finance+Risk 기반 `group_financial_risk` 품질을 검사한다. |
| `scripts/check_jb_group_risk_final_ready_30.py` | 30개 × 8개 그룹 리스크 KRI 240개 readiness를 검사한다. |

현재 Group Financial Risk 분포:

| risk level | 기업 수 |
|---|---:|
| critical | 17 |
| caution | 12 |
| watch | 1 |

이 값은 `group_financial_risk`가 Finance 단독 점수보다 더 보수적으로 작동함을 보여준다. 예를 들어 Finance가 `caution`이어도 부채비율, 유동비율, OCF Coverage, 1년 내 만기도래 비중, Risk event가 결합되면 Group Financial Risk는 `critical`이 될 수 있다.

---

## 10. JB Business bridge에서 Finance가 쓰이는 방식

`finance_bridge.py`는 Finance Agent packet을 읽어 다음 위치에 값을 주입한다.

```text
finance_bridge
metric_snapshots[].name = finance_credit_bridge
affiliate_category_fit.bank_fit.finance_agent_bridge_status
affiliate_category_fit.capital_fit.finance_agent_bridge_status
group_finance_bridge
dma_inputs.specialist_bridge_inputs.finance
```

은행 관점 사용:

```text
부채비율, 유동비율, OCF Coverage, Net Debt/EBITDA, EBITDA 이자보상배율, 1년 내 만기도래 비중, FCF
```

캐피탈 관점 사용:

```text
CAPEX Total, FCF, 차입금 만기구조, 상환능력, 레버리지
```

지주 관점 사용:

```text
Finance domain_label/domain_signal, group_financial_risk, 공동검토/보완요청 조건
```

`group_financial_risk_effect`는 바로 부결을 만들지 않고 다음처럼 후보조건 효과만 남긴다.

```json
{
  "candidate_label_effect": "group_risk_committee_review_candidate",
  "bank_fit_effect": "supplement_request_candidate",
  "capital_fit_effect": "conditional_or_supplement_request_candidate",
  "group_fit_effect": "group_risk_committee_review_required",
  "decision_boundary": {
    "final_decision_allowed": false,
    "effect_type": "candidate_label_effect_only"
  }
}
```

---

## 11. 품질검사 파일

| 검사 파일 | 확인 내용 | 현재 결과 |
|---|---|---|
| `scripts/check_finance_quality_30.py` | Finance packet, finance JSON, 재무 CSV, 주식 CSV, 필수 evidence, 필수 컬럼 | 30개 OK |
| `scripts/check_jb_group_financial_risk_30.py` | Finance+Risk 기반 `group_financial_risk` | 30개 OK |
| `scripts/check_jb_group_risk_final_ready_30.py` | 8개 그룹 리스크 KRI × 30개 | 240개 OK |
| `scripts/check_jb_group_risk_30.py` | final cleanup 기준 통합 KRI 검사 | 240개 OK 기준으로 맞춤 |
| `scripts/check_jb_group_risk_output_safety_30.py` | 절대경로 및 group financial risk effect 표현 안전성 | 제출 전 확인용 |

Finance 품질검사에서 확인하는 핵심 evidence metric:

```text
sales_growth
operating_margin
roe
fcf
debt_ratio
current_ratio_%
ocf_coverage
net_debt_to_ebitda
ebitda_interest_coverage
debt_due_within_1y_ratio
```

---

## 12. 오류와 방지 장치

| 문제 | 방지 장치 |
|---|---|
| LLM이 JSON 밖에 설명문을 출력 | `FINANCE_JSON_OUTPUT_GUARD`, `_strip_code_fence()`, `_strip_think_blocks()` |
| JSON 중괄호/대괄호 불균형 | `_repair_json_text()`, `_json_loads_lenient()`, JSON repair prompt |
| Gemini 장애 | local CSV 기반 fallback packet 생성. NVIDIA 자동 fallback은 기본 비활성 |
| 분기 매출을 annual growth로 오해 | `_latest_annual_financial_row()`, `sales_growth_basis=ANNUAL_TO_PRIOR_ANNUAL` |
| 주가 미래 데이터 누수 | `FINANCE_STOCK_CUTOFF_DATE`, `FINANCE_AS_OF_DATE`, `load_stock_data()` cutoff |
| 수치 claim 환각 | `claims[]`를 `evidence_id`와 1:1 연결 |
| 회사명/slug 혼선 | `resolve_company_files()`, `company_slug()`, `company_name()` 후보 경로 탐색 |
| 절대경로가 packet에 남음 | JB Business output sanitizer와 final cleanup script로 `data/...` 상대경로 정리 |

---

## 13. Finance Agent와 다른 Agent의 경계

| 담당 | Finance Agent가 하는 일 | Finance Agent가 하지 않는 일 |
|---|---|---|
| 전북/광주은행 여신 | 상환능력, 레버리지, 유동성, 만기구조 신호 제공 | 최종 승인/부결 결정 |
| JB우리캐피탈 | CAPEX, FCF, 차입금 구조 보조 신호 제공 | 장비 목록, 잔존가치, 리스 회수가능성 직접 판단 |
| JB자산운용 | 주가 변동성, Beta, MDD 보조 제공 | 편입 한도, 거래대금 소화 가능성 최종 판단 |
| JB인베스트먼트 | 성장성, R&D 집중도, 현금흐름 보조 제공 | 특허/IP, 고객사 채택, exit multiple 최종 판단 |
| JB금융지주 | 그룹 재무 리스크 원천 제공 | 그룹 전략성, 규제/평판 리스크 단독 판단 |

---

## 14. 발표/README용 요약 문장

Finance Agent는 DART와 주가 기반 Finance Intake 산출물을 읽어 재무 안정성, 상환능력, 차입금 구조, 현금흐름 버퍼, 성장성, 주가 위험을 evidence 기반으로 정리한다. LLM은 해석 문장 생성에만 사용하고, Auditor가 검증하는 claims는 CSV의 evidence_id와 1:1로 연결한다. 그 결과 30개 반도체 기업 전체에 대해 Finance packet과 Chair용 JSON을 생성했고, Finance 품질검사는 30개 모두 통과했다. 또한 Finance 결과는 JB Business의 `finance_bridge`와 `group_financial_risk`로 연결되어, Risk Agent의 감사·공시·내부통제 이벤트와 함께 JB금융지주 그룹 리스크 관제에 활용된다.
