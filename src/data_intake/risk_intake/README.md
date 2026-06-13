# Risk Intake

이 문서는 `src/data_intake/risk_intake` 모듈의 최신 동작 기준 README다. 기존 README 내용은 유지하지 않고, 현재 ZIP 안의 실행 산출물과 코드 구조를 기준으로 다시 정리했다. README에는 실행 식별자나 버전 번호를 직접 표기하지 않고, 산출물·전처리·분류 기준·파일 역할·함수 역할을 중심으로 설명한다.

## 1. 목적과 책임 범위

Risk Intake는 JB Future Deal Screening AI에서 **30개 반도체·딥테크 검토대상 기업**의 hard-gate 및 정보품질 리스크 evidence를 수집하는 데이터 수집 단계다. 수집 대상은 심사 대상 기업이며, JB금융지주·전북은행·광주은행·JB우리캐피탈·JB자산운용·JB인베스트먼트 자체의 리스크를 중복 수집하지 않는다. 5개 JB 계열사는 Risk Intake 결과를 은행 여신, 캐피탈 설비금융, 자산운용 편입, 인베스트먼트 전략투자, 지주 그룹 관제 판단의 입력값으로 소비한다.

Risk Intake는 최종 `승인 / 조건부 승인 / 유보·보완요청 / 부결`을 판단하지 않는다. 이 단계의 책임은 공식 공시와 시장조치 자료에서 회사별 리스크 evidence를 구조화하고, Risk Agent·Auditor·Chair가 사용할 수 있도록 `bundle`, `events`, `source_map`, `summary` 형태로 넘기는 것이다.

## 2. 전체 아키텍처

```mermaid
flowchart TD
    A["Universe CSV\n30개 반도체 기업"] --> B["회사 메타 정규화\ncompany_dir / company / stock_code"]
    B --> C["OpenDART corp_code 해석\nstock_code zfill 6자리 / corp_code 8자리"]
    C --> D["DART 공시목록 수집\nlist.json"]
    D --> E["본문 후보 선택\n감사보고서 / 사업보고서 / 주요사항보고서 / 정정공시"]
    E --> F["document.xml 본문 추출\nplain text + keyword window"]

    G["KIND 공식 페이지\n투자주의·거래정지·불성실공시"] --> H["page snippet source_ref"]
    I["KIND 동적 테이블 파일\nExcel / CSV / Selenium 다운로드 결과"] --> J["종목코드·회사명 완전일치 매칭"]
    K["로컬 warning CSV\n투자경고 / 시장조치"] --> J

    F --> L["Risk Event 생성"]
    H --> L
    J --> L

    L --> M["오탐 방지 필터\n표준 문구 / 기술적 거래정지 / 종속회사 scope / 정정 전후 snippet"]
    M --> N["metric_snapshots 계산\nvalue / missing / risk_label / hard_gate / elevated"]
    N --> O["domain_preview 계산\ncritical / caution / neutral / insufficient"]

    O --> P["회사별 산출물\nrisk_intake_bundle.json / md\nrisk_source_events.csv\nrisk_source_map.json"]
    P --> Q["30개 통합 산출물\nrisk_intake_universe_summary.json / md / csv"]
    Q --> R["Risk Agent / Auditor / Chair"]
```

## 3. 최신 실행 요약

| 항목 | 값 |
| --- | --- |
| 상태 | RISK_INTAKE_UNIVERSE_READY |
| 대상 universe | data/반도체/_sector_common/universe/universe_30_semiconductor_20260514.csv |
| 대상 기업 수 | 30 |
| 성공 기업 수 | 30 |
| 오류 기업 수 | 0 |
| domain 분포 | caution: 28, neutral: 1, critical: 1 |
| 전체 event 수 | 2,534 |
| 전체 elevated event 수 | 225 |
| 전체 hard-gate event 수 | 1 |

해석 기준은 다음과 같다.

- `critical`: 확정 hard-gate가 존재한다. 현재 전체 universe에서는 원익머트리얼즈의 `횡령ㆍ배임혐의발생` 1건이 이에 해당한다.
- `caution`: hard-gate는 아니지만 elevated 또는 watch evidence가 많아 조건부·보완 검토가 필요한 상태다.
- `neutral`: source_ref와 watch evidence는 있으나 elevated/hard-gate가 없는 상태다.
- `insufficient`: 핵심 수집 실패 또는 evidence 부족 상태다. 최신 summary에서는 이 상태가 남지 않는다.

## 4. 수집 데이터와 metric 정의

| metric_key | 한국어 의미 | 총 수집값 | 커버 기업 | 미검출 기업 | hard_gate | elevated | metric label 분포 | 목적 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| audit_opinion | 감사의견 | 451 | 30/30 | 0 | 0 | 5 | neutral:27, caution:3 | 감사보고서·사업보고서에서 감사의견과 감사보고서 제출 지연을 확인해 여신·투자 심사의 신뢰성 gate로 사용한다. |
| going_concern | 계속기업 불확실성 | 300 | 30/30 | 0 | 0 | 0 | neutral:30 | 감사보고서·사업보고서에서 계속기업 관련 중요한 불확실성이 실제로 기재됐는지 확인한다. |
| litigation | 소송·분쟁·우발부채·횡령·배임 | 368 | 27/30 | 3 | 1 | 119 | caution:22, neutral:4, insufficient:3, critical:1 | 소송·피소·우발부채·횡령·배임 공시와 본문 snippet을 모아 중대 사건·평판 리스크를 식별한다. |
| sanction | 제재·과징금·벌금·영업정지 | 110 | 27/30 | 3 | 0 | 22 | neutral:20, caution:7, insufficient:3 | 제재·과징금·벌금·영업정지·불성실공시 관련 공시를 수집하되 섹션 제목·단어 내부 오탐은 완화한다. |
| unfaithful_disclosure | 불성실공시 | 9 | 2/30 | 28 | 0 | 6 | insufficient:28, neutral:1, caution:1 | DART/KIND에서 불성실공시 지정·예고를 구분해 공시 신뢰성 리스크를 확인한다. |
| trading_halt_warning | 거래정지·관리종목·투자주의/경고/위험 | 36 | 15/30 | 15 | 0 | 3 | insufficient:15, neutral:14, caution:1 | KIND/KRX 및 로컬 동적 테이블에서 거래정지·관리종목·투자주의/경고/위험 여부를 행 단위로 검증한다. |
| restatement_correction_events | 회계오류·정정공시·재무제표 재작성 | 443 | 30/30 | 0 | 0 | 57 | caution:25, neutral:5 | 정정공시·재무제표 재작성·감사보고서/정기보고서/주요사항보고서 정정을 정보품질 보조 신호로 수집한다. |
| internal_control_weakness_events | 내부회계관리제도 실제 취약점 | 280 | 30/30 | 0 | 0 | 0 | neutral:30 | 내부회계관리제도 비적정·중대한 취약점·유의적 미비점 등 실제 취약점 문구만 별도 정보품질 리스크로 분리한다. |
| financing_overhang_events | CB/BW·유상증자 등 투자조건·희석 이벤트 | 537 | 30/30 | 0 | 0 | 13 | neutral:25, caution:5 | 전환사채·신주인수권부사채·유상증자·주식매수선택권 등 희석·오버행 이벤트 source_ref를 Valuation/Risk에 넘긴다. |

### metric별 해석 주의사항

1. `audit_opinion`은 감사보고서·사업보고서 본문에서 실제 감사의견과 제출 지연을 확인한다. 단순 회계정책 예시나 표 헤더는 hard-gate로 올리지 않는다.
2. `going_concern`은 ISA 570의 material uncertainty 관점으로 실제 계속기업 관련 중요한 불확실성이 기재될 때만 강한 위험으로 본다. 표 헤더와 `해당사항 없음`, `-`, `미기재`는 watch로 제한한다.
3. `litigation`은 소송·피소·우발부채·횡령·배임을 다루며, 공식 사건 공시 제목 또는 명확한 사건 본문만 elevated/hard-gate로 사용한다.
4. `sanction`은 제재·과징금·벌금·영업정지를 다룬다. `제재 등과 관련된 사항` 같은 섹션 제목은 evidence source로만 보고 watch 처리한다.
5. `unfaithful_disclosure`는 불성실공시 지정예고와 지정 확정을 분리한다. 지정예고는 elevated, 확정 지정은 hard-gate 후보로 둔다.
6. `trading_halt_warning`은 KRX/KIND 시장조치를 본다. 액면분할·무상증자·전자등록 변경 등 기술적 거래정지는 hard-gate가 아니다.
7. `restatement_correction_events`는 재무제표 재작성·정정공시를 정보품질 리스크로 수집한다. 정정공시 자체는 hard-gate가 아니며, 공식 정기보고서·감사보고서·주요사항보고서 핵심 조건 정정만 elevated로 둔다.
8. `internal_control_weakness_events`는 내부회계관리제도 실제 취약점만 분리한다. `중요한 취약점은 발견되지 않았으며`, `효과적으로 설계되어 운영` 같은 정상 확인 문구는 elevated로 보지 않는다.
9. `financing_overhang_events`는 CB/BW·유상증자·주식매수선택권 등 희석·오버행 이벤트를 Valuation Agent와 Risk Agent가 함께 쓰도록 source_ref 중심으로 저장한다.

## 5. 이벤트 분포

### 5-1. risk level 분포

| risk_level | event 수 |
| --- | --- |
| watch | 2,308 |
| elevated | 225 |
| hard_gate | 1 |

- `watch`: 원천 확인 또는 약한 신호다. 단독으로 caution/critical을 만들지 않는다.
- `elevated`: 보완자료 요청, 조건부 검토, 계열사별 심사 강화에 쓰는 위험 신호다.
- `hard_gate`: Auditor와 Chair가 반드시 확인해야 하는 중대 사건이다.

### 5-2. source type 분포

| source_type | event 수 |
| --- | --- |
| dart_api_document | 2,114 |
| dart_api_list | 415 |
| local_warning_csv | 3 |
| kind_dynamic_table | 2 |

### 5-3. event type 분포

| event_type | event 수 |
| --- | --- |
| document_text_snippet | 2,042 |
| disclosure_title_keyword | 413 |
| section_or_no_adverse_evidence_snippet | 72 |
| local_warning_csv_row | 3 |
| audit_report_submission_delay | 2 |
| kind_dynamic_table_row | 2 |

### 5-4. event scope 분포

| event_scope | event 수 |
| --- | --- |
| document_context | 2,042 |
| issuer_direct_or_market_event | 415 |
| subsidiary_material_event | 68 |
| technical_or_procedural_market_action | 7 |
| issuer_or_unknown | 2 |

`issuer_direct_or_market_event`는 기업 본체 또는 시장조치 공시 제목에 직접 연결되는 사건이고, `document_context`는 사업보고서·감사보고서 본문 snippet이다. `subsidiary_material_event`는 종속회사·자회사 주요경영사항으로, 모회사 직접 hard-gate와 구분해 elevated로 제한한다.

## 6. 30개 기업별 최종 결과

| company | company_dir | stock_code | domain_label | domain_signal | events | hard_gate | elevated | KIND dynamic | matched rows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 네패스 | nepes | 033640 | caution | -0.65 | 58 | 0 | 3 | verified_no_match | 0 |
| 한미반도체 | hanmi | 042700 | caution | -0.65 | 119 | 0 | 13 | verified_no_match | 0 |
| 한솔케미칼 | hansol | 014680 | caution | -0.65 | 70 | 0 | 4 | verified_no_match | 0 |
| 덕산테코피아 | duksan | 317330 | caution | -0.65 | 109 | 0 | 10 | matched | 1 |
| 엘티씨 | ltc | 170920 | caution | -0.65 | 86 | 0 | 7 | verified_no_match | 0 |
| DB하이텍 | dbhitek | 000990 | caution | -0.65 | 66 | 0 | 9 | verified_no_match | 0 |
| 미코 | mico | 059090 | caution | -0.65 | 43 | 0 | 2 | verified_no_match | 0 |
| LX세미콘 | lxsemicon | 108320 | caution | -0.65 | 88 | 0 | 1 | verified_no_match | 0 |
| 제주반도체 | jeju_semicon | 080220 | caution | -0.65 | 123 | 0 | 27 | verified_no_match | 0 |
| 어보브반도체 | abov | 102120 | caution | -0.65 | 61 | 0 | 4 | verified_no_match | 0 |
| 텔레칩스 | telechips | 054450 | caution | -0.65 | 90 | 0 | 13 | verified_no_match | 0 |
| 코아시아 | coasia | 045970 | caution | -0.65 | 100 | 0 | 9 | verified_no_match | 0 |
| 가온칩스 | gaochips | 399720 | caution | -0.65 | 107 | 0 | 6 | verified_no_match | 0 |
| 원익IPS | wonik_ips | 240810 | caution | -0.65 | 82 | 0 | 4 | verified_no_match | 0 |
| 유진테크 | eugene_tech | 084370 | caution | -0.65 | 78 | 0 | 6 | verified_no_match | 0 |
| 피에스케이 | psk | 319660 | caution | -0.65 | 82 | 0 | 7 | verified_no_match | 0 |
| 테스 | tes | 095610 | caution | -0.65 | 87 | 0 | 7 | verified_no_match | 0 |
| GST | gst | 083450 | caution | -0.65 | 47 | 0 | 4 | verified_no_match | 0 |
| 에스티아이 | sti | 039440 | caution | -0.65 | 103 | 0 | 9 | verified_no_match | 0 |
| 넥스틴 | nextin | 348210 | caution | -0.65 | 62 | 0 | 11 | verified_no_match | 0 |
| 솔브레인 | soulbrain | 357780 | neutral | -0.25 | 87 | 0 | 0 | verified_no_match | 0 |
| 동진쎄미켐 | dongjin_semichem | 005290 | caution | -0.65 | 81 | 0 | 7 | verified_no_match | 0 |
| 원익머트리얼즈 | wonik_materials | 104830 | critical | -1.0 | 100 | 1 | 6 | verified_no_match | 0 |
| 이엔에프테크놀로지 | enf_tech | 102710 | caution | -0.65 | 82 | 0 | 3 | verified_no_match | 0 |
| 티씨케이 | tck | 064760 | caution | -0.65 | 79 | 0 | 15 | verified_no_match | 0 |
| 월덱스 | woldex | 101160 | caution | -0.65 | 98 | 0 | 10 | verified_no_match | 0 |
| ISC | isc | 095340 | caution | -0.65 | 84 | 0 | 9 | verified_no_match | 0 |
| SFA반도체 | sfa_semicon | 036540 | caution | -0.65 | 99 | 0 | 9 | verified_no_match | 0 |
| 두산테스나 | doosan_tesna | 131970 | caution | -0.65 | 84 | 0 | 9 | matched | 1 |
| 리노공업 | leeno | 058470 | caution | -0.65 | 79 | 0 | 1 | verified_no_match | 0 |

## 7. 파일 구조와 산출물 인벤토리

### 7-1. 공통 summary 파일

`data/반도체/_sector_common/risk`에는 30개 universe 실행 결과가 3개 파일로 저장된다.

| 파일 | 역할 |
| --- | --- |
| risk_intake_universe_summary.json | 30개 기업 전체 실행 결과 원본 JSON. summary_counts, rows, source_map, output_files, 계열사 scope 판단 포함. |
| risk_intake_universe_summary.md | 30개 기업 전체 요약을 사람이 읽기 쉬운 Markdown으로 렌더링한 보고서. |
| risk_intake_universe_summary.csv | 회사별 결과를 spreadsheet/dashboard에서 읽기 쉬운 표 형식으로 저장한 파일. |

### 7-2. 회사별 intake 파일

각 회사의 `data/반도체/<회사명>/risk/intake` 폴더에는 다음 파일이 저장된다.

- `risk_intake_bundle.json`: 회사별 Risk Intake 원본 bundle. source_map, collection_status, quality_checks, events, metric_snapshots, domain_preview를 모두 포함한다.
- `risk_intake_bundle.md`: 사람이 읽기 쉬운 회사별 Risk Intake 요약 보고서.
- `risk_source_events.csv`: 이벤트 단위 CSV. metric_key, event_type, title, date, source_type, risk_level 등을 행 단위로 확인할 수 있다.
- `risk_source_map.json`: 해당 실행에서 사용한 수집 target, source family, keyword, rulebook을 저장한다.
- 일부 회사에는 `risk_intake_manifest.json`이 추가될 수 있다. 이는 실행 manifest 또는 과거 호환용 메타 파일이다.

| company | company_dir | stock_code | 파일 수 | 파일 목록 |
| --- | --- | --- | --- | --- |
| 네패스 | nepes | 033640 | 5 | risk_intake_bundle.json, risk_intake_bundle.md, risk_intake_manifest.json, risk_source_events.csv, risk_source_map.json |
| 한미반도체 | hanmi | 042700 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 한솔케미칼 | hansol | 014680 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 덕산테코피아 | duksan | 317330 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 엘티씨 | ltc | 170920 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| DB하이텍 | dbhitek | 000990 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 미코 | mico | 059090 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| LX세미콘 | lxsemicon | 108320 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 제주반도체 | jeju_semicon | 080220 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 어보브반도체 | abov | 102120 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 텔레칩스 | telechips | 054450 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 코아시아 | coasia | 045970 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 가온칩스 | gaochips | 399720 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 원익IPS | wonik_ips | 240810 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 유진테크 | eugene_tech | 084370 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 피에스케이 | psk | 319660 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 테스 | tes | 095610 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| GST | gst | 083450 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 에스티아이 | sti | 039440 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 넥스틴 | nextin | 348210 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 솔브레인 | soulbrain | 357780 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 동진쎄미켐 | dongjin_semichem | 005290 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 원익머트리얼즈 | wonik_materials | 104830 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 이엔에프테크놀로지 | enf_tech | 102710 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 티씨케이 | tck | 064760 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 월덱스 | woldex | 101160 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| ISC | isc | 095340 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| SFA반도체 | sfa_semicon | 036540 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 두산테스나 | doosan_tesna | 131970 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |
| 리노공업 | leeno | 058470 | 4 | risk_intake_bundle.json, risk_intake_bundle.md, risk_source_events.csv, risk_source_map.json |

## 8. 전처리와 수집 절차

### 8-1. 회사 메타 정규화

1. universe CSV에서 `company`, `company_dir`, `stock_code`, `ticker`, `market`을 읽는다.
2. 종목코드는 문자열로 변환한 뒤 6자리로 `zfill`한다.
3. OpenDART 공시 조회에는 종목코드가 아니라 8자리 `corp_code`가 필요하므로 corp_code cache 또는 OpenDART corpCode.xml을 이용해 종목코드 완전일치로 해석한다.
4. corp_code가 해석되지 않으면 해당 기업의 DART 공시·본문 수집은 수행할 수 없으므로 품질 점검에서 확인 필요로 표시한다.

### 8-2. DART 공시목록 수집

1. `list.json`으로 수집 기간 내 전체 공시목록을 가져온다.
2. 전체 공시 중 최근성과 문서 중요도를 고려해 사용 공시목록을 제한한다.
3. 감사보고서, 연결감사보고서, 사업보고서, 분기·반기보고서, 주요사항보고서, 정정공시, 사건 공시 제목을 metric별 keyword로 스캔한다.
4. 공시 제목 기반 사건은 `disclosure_title_keyword`로 저장한다.

### 8-3. document.xml 본문 후보 선택

1. 감사보고서·사업보고서는 감사의견, 계속기업, 내부회계관리제도, 소송, 제재, 우발부채를 확인하기 위한 핵심 문서다.
2. 주요사항보고서와 정정공시는 제목만으로 부족할 때 본문을 확인한다.
3. document.xml을 ZIP으로 받아 XML/HTML 태그를 제거한 평문으로 변환한다.
4. metric별 keyword 주변 window를 잘라 `document_text_snippet` 이벤트로 만든다.

### 8-4. KIND/KRX와 로컬 동적 테이블

1. KIND 투자주의·투자경고·투자위험종목, 상장공시 검색, 불성실공시·거래정지·관리종목 메뉴를 공식 source_ref로 연결한다.
2. 동적 테이블 Excel/CSV 또는 Selenium 다운로드 결과가 있으면 종목코드 완전일치 또는 회사명 완전일치만 인정한다.
3. 부분문자열 매칭은 금지한다. 예를 들어 `테스`가 `두산테스나` 안에 들어간다는 이유로 matched 처리하지 않는다.
4. 매칭 행이 없으면 오류가 아니라 `verified_no_match`로 기록한다.

### 8-5. 최종 post-filter

수집된 events는 저장 직전 한 번 더 정리된다. 이 단계가 중요한 이유는 DART 본문에는 실제 사건이 아닌 표 헤더, 정례 문구, 회계정책 예시, 정정 전/후 조각이 많이 포함되기 때문이다.

최종 필터는 다음을 수행한다.

- 내부회계 `취약점 없음`, `효과적으로 설계되어 운영`, `중요한취약점 -` 문구를 watch로 강제한다.
- 정정공시의 `사업보고서 / 재작성`, `정정 전`, `정정 후` document snippet을 watch로 강제한다.
- 기술적 거래정지와 부정적 시장조치를 분리한다.
- 종속회사·자회사 주요경영사항을 모회사 직접 hard-gate와 분리한다.
- 불성실공시 지정예고와 확정 지정을 분리한다.
- 정기 하도급 지급·분쟁조정 공시, 단어 내부 `기소` 오탐을 watch로 제한한다.

## 9. 논문·공식 기준 반영 방식

이 Intake는 단순 키워드 매칭이 아니라, 공식 감사기준·시장공시 기준·회계/재무보고 연구를 rulebook으로 연결한다.

| 참고 기준/논문 | Risk Intake에 반영한 점 | 적용 metric |
| --- | --- | --- |
| ISA 705 Revised, Modifications to the Opinion in the Independent Auditor's Report | 한정의견, 부적정의견, 의견거절처럼 실제 변형의견 값이 확인될 때만 감사의견 hard-gate 후보로 인정한다. 회계정책 예시 문구는 제외한다. | audit_opinion |
| ISA 570 Revised, Going Concern | 계속기업 관련 중요한 불확실성은 실제 material uncertainty가 감사보고서에 기재될 때 리스크로 본다. 표 헤더와 해당사항 없음은 watch로 둔다. | going_concern |
| KRX/KIND 투자유의사항·공시 검색 | 관리종목, 매매거래정지, 불성실공시, 투자주의/경고/위험은 공식 테이블의 행 단위 종목코드·회사명 완전일치만 인정한다. | trading_halt_warning, unfaithful_disclosure |
| Investor reactions to restatements conditional on disclosure of internal control weaknesses | 재무제표 재작성과 내부통제 취약점의 결합이 투자자 반응 및 재무보고 신뢰성 판단에 영향을 줄 수 있다는 관점에서 정정공시·재작성 metric을 추가했다. | restatement_correction_events |
| Internal Control Weaknesses and Information Uncertainty | 내부통제 취약점 공시가 reporting credibility와 information uncertainty를 높이는 정보품질 사건이라는 관점에서 정정공시와 내부회계 취약점을 별도 보조 신호로 분리했다. | restatement_correction_events, internal_control_weakness_events |
| Material Weaknesses in Internal Control and Financial Reporting Fraud | 내부통제 중대한 취약점이 재무보고 부정 위험과 연결될 수 있다는 근거로 내부회계 실제 취약점 metric을 추가했다. | internal_control_weakness_events |
| Material Weakness in Internal Control and Stock Price Crash Risk | 내부통제 취약점이 bad news hoarding 및 주가 급락 위험과 연결될 수 있다는 관점에서 내부회계 취약점을 정보위험 신호로 해석한다. | internal_control_weakness_events |
| Long-Run Stock Returns Following Internal Control Disclosures | 내부통제 관련 공시가 장기 시장 반응 및 정보품질 판단에 영향을 줄 수 있다는 관점에서 내부회계 취약점 이벤트를 elevated 후보로 분리했다. | internal_control_weakness_events |

## 10. 공식 rulebook 요약

| rule | 핵심 적용 방식 |
| --- | --- |
| 금융감독원 OpenDART 고유번호/공시정보 API | stock_code는 zfill(6)으로 정규화하고, corp_code는 8자리 고유번호 완전일치 결과만 사용한다. |
| ISA 705 Revised, Modifications to the Opinion in the Independent Auditor's Report | DART 본문 snippet의 회계정책 예시·대손충당금 기준 문구는 hard_gate에서 제외하고, 구조화된 실제 감사의견 값 또는 명시적 사건 공시가 있을 때만 hard_gate 후보로 둔다. |
| ISA 570 Revised, Going Concern | 계속기업 표 헤더와 해당사항 없음/미해당/-/미기재 문맥은 watch로 제한하고, 구조화된 실제 기재/존재 값만 hard_gate 후보로 둔다. |
| KRX KIND 투자유의사항·공시 검색 | 부분문자열 매칭은 금지하고, row-level exact match가 없으면 verified_no_match로 기록한다. verified_no_match는 오류가 아니라 행 단위 검증 완료 후 미매칭 상태다. 액면분할·무상증자·주식분할/병합·전자등록 변경·단일판매공급계약 관련 거래정지와 종속회사 해외시장 상장폐지는 hard_gate가 아니라 watch/elevated로 처리한다. |
| 종속회사/자회사 주요경영사항과 모회사 직접 hard-gate 분리 원칙 | 영업정지/상장폐지/시장조치 제목에 종속회사·자회사·해외시장 marker가 있으면 issuer_direct_hard_gate가 아니라 subsidiary_material_event로 기록하고 elevated로 제한한다. 모회사 본체 직접 영업정지, 국내 상장폐지, 관리종목 지정, 상장적격성 실질심사는 hard_gate를 유지한다. |
| 정기공시·단어 내부 키워드 오탐 제거 원칙 | 지급수단별ㆍ지급기간별 지급금액 및 분쟁조정기구에 관한 사항은 실제 소송·분쟁 event가 아니라 정기 공시로 보아 watch로 둔다. 유무기소재·무기소재·소재 LAB장 등의 단어 내부 '기소'는 검찰·공소·고소/고발·혐의·수사 등 실제 형사기소 문맥이 없으면 watch로 처리한다. |
| Investor reactions to restatements conditional on disclosure of internal control weaknesses / Internal Control Weaknesses and Information Uncertainty | 정정공시는 hard_gate가 아니라 정보품질 보조 신호로 수집한다. 재무제표·감사보고서·정기보고서·내부회계·감사의견·CB/BW·유상증자·합병 등 핵심 조건 정정은 elevated로 두되, 주주총회·의결권대리·대량보유·주식매수선택권·단순 첨부/표기/일정 정정과 DART document_text_snippet의 재렌더링성 '재작성'·'정정 전'·'정정 후' 조각은 최종 events 저장 직전 post-filter에서도 watch로 강제 분류한다. 공식 disclosure_title_keyword의 [첨부정정]감사보고서제출은 elevated로 유지하지만, document_text_snippet의 감사보고서제출 / 정정 전·후는 watch로 강제한다. |
| Material Weaknesses in Internal Control and Financial Reporting Fraud / Material Weakness in Internal Control and Stock Price Crash Risk / Internal Control Weaknesses and Information Uncertainty | 내부회계관리제도 비적정, 검토의견 비적정, 감사의견 비적정, 중대한/중요한 취약점이 발견·존재·식별·보고된 문맥, 유의적 미비점이 발견된 문맥, 효과적으로 설계·운영되고 있지 않음, 시정조치 필요 문맥만 elevated로 분류한다. '중요한 취약점'이라는 컬럼명·키워드만으로 elevated를 만들지 않으며, 발견되지 않았음/효과적으로 설계되어 운영/효과적으로 가동/중요한취약점 '-' / 시정조치계획 '-' / 해당사항 없음/미해당/미기재는 watch로 기록한다. 운영실태보고서 제목 자체는 source_ref로만 취급하고 실제 취약점 문구가 없으면 elevated로 승격하지 않는다. 이 metric 자체는 hard_gate를 만들지 않는다. |
| KRX/DART 거래정지 사유 정밀 분리 원칙 | 거래정지 제목에 기술적 사유가 함께 있으면 hard_gate에서 제외하고 watch로 둔다. 국내 상장폐지·상장적격성 실질심사·관리종목 지정·투자위험종목처럼 부정적 시장조치가 명시된 경우에만 hard_gate로 둔다. |
| 불성실공시법인 지정예고와 지정 확정 분리 원칙 | 제목에 지정예고/예고가 포함되면 elevated로 두고, 예고가 없는 불성실공시법인지정 확정 공시만 hard_gate로 둔다. |
| 공식 공시 제목/구조화 값 우선 원칙 | DART document_text_snippet은 hard_gate를 만들지 않고 watch/elevated로 제한한다. hard_gate는 실제 사건 공시 제목, KIND/KRX 시장조치 행, 구조화된 실제 값에 한정한다. |

## 11. 코드 구조와 함수 역할

### 11-1. `source_map.py`

`source_map.py`는 수집 대상 metric과 공식 rulebook을 정의한다. 이 파일은 실제 API를 호출하지 않고, 어떤 source family에서 어떤 키워드를 어떤 방식으로 해석할지를 선언한다.

| line | 함수/클래스 | 역할 |
| --- | --- | --- |
| 19 | `class RiskSourceTarget` | 데이터 구조 또는 클라이언트 클래스를 정의한다. |
| 31 | `RiskSourceTarget.to_dict` | source map target dataclass를 JSON 저장용 dict로 변환 |
| 351 | `get_source_map` | Risk Source Map 전체 dict 반환 |

### 11-2. `runner.py`

`runner.py`는 실제 실행 파일이다. 단일 기업 실행, 30개 universe 실행, DART 수집, KIND 수집, 로컬 CSV 매칭, event 분류, 오탐 제거, 품질 점검, Markdown/JSON/CSV 저장을 모두 담당한다.

<details>
<summary>runner.py 함수/클래스 전체 목록 보기</summary>

| line | 함수/클래스 | 역할 |
| --- | --- | --- |
| 472 | `class SourceEvent` | 데이터 구조 또는 클라이언트 클래스를 정의한다. |
| 488 | `SourceEvent.to_dict` | 수집 event dataclass를 JSON/CSV 저장용 dict로 변환 |
| 497 | `_now` | 현재 실행 시각 문자열 생성 |
| 501 | `_mask_key` | API key 로그 노출 방지 마스킹 |
| 510 | `_env_first` | 여러 환경변수 후보 중 먼저 발견되는 값을 반환 |
| 518 | `_safe_read_json` | JSON 파일 안전 로드 |
| 529 | `_safe_read_yaml_like_company_config` | 회사 설정 파일 안전 로드 |
| 543 | `_normalize_stock_code` | 종목코드를 6자리 문자열로 정규화 |
| 549 | `_plain_text_from_xml` | DART document.xml을 평문으로 변환 |
| 569 | `_keyword_hits` | 텍스트에서 metric별 키워드 적중 목록 추출 |
| 580 | `_contains_any` | 문자열 포함 여부 공통 판정 |
| 584 | `_compact_text` | 긴 본문 snippet을 보고서용 길이로 압축 |
| 588 | `_has_no_adverse_evidence` | 해당사항 없음·미해당·없음 등 부정 사실 부재 문맥 판정 |
| 593 | `_is_internal_control_standard_watch` | 내부회계 표준 확인 문구를 watch로 제한 |
| 617 | `_has_internal_control_adverse_evidence` | 내부회계 부정 문구 존재 여부 판정 |
| 624 | `_has_internal_control_no_weakness_evidence` | 취약점 미발견·효과적 운영 문구 판정 |
| 653 | `_has_actual_internal_control_weakness_evidence` | 실제 내부회계 취약점 문맥 판정 |
| 670 | `_is_internal_control_weakness_watch_context` | 내부회계 metric의 watch 문맥 판정 |
| 680 | `_is_sanction_section_only` | 제재 섹션 제목만 있는 경우를 watch로 제한 |
| 698 | `_window_contains_no_adverse` | 키워드 주변 window에 부정 사실 부재 문구가 있는지 확인 |
| 711 | `_is_audit_policy_example_context` | 감사의견 단어가 회계정책 예시로 쓰인 경우 제외 |
| 723 | `_has_actual_adverse_audit_opinion` | 실제 한정·부적정·의견거절 여부 판정 |
| 737 | `_has_actual_going_concern_uncertainty` | 실제 계속기업 중요한 불확실성 여부 판정 |
| 758 | `_has_actual_litigation_hard_gate` | 실제 횡령·배임·중대 소송 hard-gate 여부 판정 |
| 778 | `_is_trading_accounting_risk_context` | 거래정지와 무관한 회계 위험관리 문맥 제거 |
| 788 | `_is_technical_trading_halt_context` | 액면분할·무상증자 등 기술적 거래정지 분리 |
| 810 | `_is_subsidiary_or_overseas_market_event` | 종속회사·해외시장 사건을 모회사 직접 hard-gate와 분리 |
| 817 | `_infer_event_scope` | 사건 scope 추론 |
| 835 | `_is_unfaithful_disclosure_notice_only` | 불성실공시 지정예고와 확정 지정 분리 |
| 842 | `_is_confirmed_unfaithful_disclosure` | 불성실공시 확정 공시 여부 판정 |
| 850 | `_is_confirmed_market_action_hard_gate` | 관리종목·상장폐지 등 확정 시장조치 판정 |
| 873 | `_is_company_exact_match` | KIND/CSV 행에서 종목코드 또는 회사명 완전일치 확인 |
| 881 | `_is_regular_payment_dispute_disclosure` | 정기 하도급 지급·분쟁조정 공시 오탐 제거 |
| 887 | `_has_actual_prosecution_context` | 기소 단어가 실제 형사기소 문맥인지 확인 |
| 897 | `_is_sanction_keyword_noise_context` | 제재·기소 키워드 오탐 문맥 제거 |
| 907 | `_has_correction_marker` | 정정공시 marker 확인 |
| 912 | `_is_low_severity_correction_context` | 주총·대량보유 등 절차성 정정을 watch로 제한 |
| 943 | `_is_restatement_document_snippet_noise` | 사업보고서 / 재작성 등 document snippet 오탐 제거 |
| 981 | `_is_core_restatement_correction_context` | 정기보고서·감사보고서·핵심 투자조건 정정 여부 판정 |
| 1016 | `_should_force_restatement_document_snippet_watch` | 정정 전/후·재작성 document snippet 최종 watch 강제 |
| 1067 | `_should_force_internal_control_weakness_watch` | 취약점 없음·효과적 운영 내부회계 snippet watch 강제 |
| 1085 | `_apply_final_event_post_filters` | events 저장 직전 최종 오탐 방지 필터 적용 |
| 1103 | `_classify_event_risk` | metric별 watch/elevated/hard_gate 분류 핵심 함수 |
| 1239 | `_snippets` | 키워드 주변 본문 window 추출 |
| 1264 | `_write_json` | JSON 저장 |
| 1269 | `_write_md` | Markdown 저장 |
| 1274 | `_to_rel` | 프로젝트 기준 상대경로 변환 |
| 1286 | `_find_universe_csv` | universe CSV 위치 탐색 |
| 1299 | `_read_universe_csv` | 30개 기업 universe CSV 로드 |
| 1320 | `_resolve_company_meta` | company_dir·회사명·종목코드 메타 해석 |
| 1337 | `_normalize_corp_name` | DART corp name 정규화 |
| 1350 | `_corp_row_from_mapping` | corp_code mapping row 구성 |
| 1359 | `_read_corp_code_csv` | corp_code CSV 로드 |
| 1376 | `_read_corp_code_json` | corp_code cache JSON 로드 |
| 1398 | `_corp_code_cache_candidates` | corp_code cache 후보 경로 탐색 |
| 1419 | `_write_corp_code_cache` | corp_code cache 저장 |
| 1438 | `class RiskDartClient` | 데이터 구조 또는 클라이언트 클래스를 정의한다. |
| 1439 | `RiskDartClient.__init__` | OpenDART 클라이언트 초기화 |
| 1457 | `RiskDartClient._get_json` | OpenDART JSON API 호출 |
| 1467 | `RiskDartClient._get_zip` | OpenDART ZIP API 호출 |
| 1476 | `RiskDartClient._load_cached_corp_codes` | corp_code cache 로드 |
| 1487 | `RiskDartClient._download_corp_codes` | OpenDART corpCode.xml 다운로드 |
| 1518 | `RiskDartClient.corp_codes` | corp_code 테이블 제공 |
| 1549 | `RiskDartClient.find_corp_code` | stock_code/회사명으로 corp_code 해석 |
| 1625 | `RiskDartClient.disclosure_list` | 공시목록 list.json 수집 |
| 1649 | `RiskDartClient.document_text` | document.xml 본문 추출 |
| 1666 | `_build_dart_source_ref` | DART source_ref 생성 |
| 1682 | `_date_key` | 날짜 정렬 key 생성 |
| 1686 | `_dedupe_items` | 이벤트 중복 제거 |
| 1698 | `_select_document_candidates` | 감사보고서·사업보고서·주요사항보고서 본문 후보 선택 |
| 1751 | `_collect_dart_events` | DART 공시목록/본문 기반 Risk event 수집 |
| 1891 | `_warning_csv_candidates` | 로컬 warning CSV 후보 탐색 |
| 1911 | `_collect_local_warning_events` | 로컬 투자경고/시장조치 CSV 행 단위 매칭 |
| 1973 | `_fetch_kind_source_refs` | KIND 공식 페이지 source_ref 및 page snippet 수집 |
| 2008 | `_coerce_path_list` | 경로 인자 list 변환 |
| 2020 | `_discover_kind_dynamic_files` | KIND 동적 다운로드/CSV 후보 파일 탐색 |
| 2052 | `_read_kind_table_file` | KIND Excel/CSV 테이블 로드 |
| 2090 | `_normalize_col_name` | 테이블 컬럼명 정규화 |
| 2094 | `_row_text` | 테이블 row 전체 텍스트 병합 |
| 2106 | `_kind_row_matches_company` | KIND 행과 회사/종목 완전일치 매칭 |
| 2143 | `_infer_kind_metric_from_text` | KIND 행 텍스트에서 metric 추론 |
| 2155 | `_kind_event_date` | KIND 행의 이벤트 날짜 추출 |
| 2168 | `_kind_event_title` | KIND 행 제목 추출 |
| 2182 | `_collect_kind_dynamic_from_files` | KIND 동적 테이블 파일에서 event 수집 |
| 2243 | `_latest_downloaded_files` | Selenium 다운로드 최신 파일 목록 확인 |
| 2260 | `_try_kind_selenium_downloads` | Selenium/Edge/Chrome로 KIND Excel 다운로드 시도 |
| 2445 | `_collect_kind_dynamic_events` | KIND 동적 테이블 수집 총괄 |
| 2505 | `_build_quality_checks` | 수집 품질 점검 블록 생성 |
| 2611 | `_metric_summary` | metric별 value/missing/risk_label 요약 생성 |
| 2650 | `_summarize_domain` | 회사 단위 domain_label/domain_signal 산출 |
| 2681 | `_write_events_csv` | events CSV 저장 |
| 2701 | `_render_company_md` | 회사별 intake Markdown 렌더링 |
| 2743 | `run_risk_intake` | 단일 기업 Risk Intake 실행 |
| 2984 | `_render_universe_md` | 30개 universe summary Markdown 렌더링 |
| 3011 | `run_risk_intake_universe` | 30개 universe 일괄 실행 |
| 3144 | `diagnose_corp_code` | corp_code 진단 CLI |
| 3176 | `main` | argparse CLI entry point |

</details>

## 12. 단일 기업 실행 예시

```powershell
cd C:\Agent_6.9
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
$env:PYTHONPATH=(Resolve-Path .\src).Path
$env:DART_API_KEY="여기에_OpenDART_API_KEY"

python -m data_intake.risk_intake.runner `
  --company-dir sti `
  --company "에스티아이" `
  --stock-code 039440 `
  --field "반도체" `
  --start-date 20210101 `
  --end-date 20260606 `
  --fetch-dart `
  --fetch-kind-pages `
  --fetch-kind-dynamic `
  --kind-dynamic-mode selenium `
  --kind-selenium-browser edge `
  --kind-download-dir "data\_global_common\kind_dynamic\downloads" `
  --max-documents 10 `
  --max-snippets 8
```

## 13. 30개 universe 실행 예시

```powershell
python -m data_intake.risk_intake.runner `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" `
  --field "반도체" `
  --start-date 20210101 `
  --end-date 20260606 `
  --fetch-dart `
  --fetch-kind-pages `
  --fetch-kind-dynamic `
  --kind-dynamic-mode selenium `
  --kind-selenium-browser edge `
  --kind-download-dir "data\_global_common\kind_dynamic\downloads" `
  --run-universe `
  --max-documents 10 `
  --max-snippets 8
```

## 14. 결과 검증 명령어

### 14-1. 전체 summary 확인

```powershell
$summaryPath = "data\반도체\_sector_common\risk\risk_intake_universe_summary.json"
$summary = [System.IO.File]::ReadAllText((Resolve-Path $summaryPath), [System.Text.Encoding]::UTF8) | ConvertFrom-Json

$summary.status
$summary.company_count
$summary.success_count
$summary.error_count
$summary.summary_counts
```

### 14-2. hard-gate 확인

```powershell
$summary.rows |
  Sort-Object hard_gate_count -Descending |
  Select-Object -First 10 company, stock_code, domain_label, event_count, hard_gate_count, elevated_count |
  Format-Table -AutoSize
```

### 14-3. 내부회계 실제 취약점 오탐 확인

아래 결과가 비어 있으면 `취약점 없음`, `효과적 운영` 문구가 elevated로 올라가지 않는 상태다.

```powershell
$events = @()

foreach ($row in $summary.rows) {
    $risk = [System.IO.File]::ReadAllText((Resolve-Path $row.bundle_json), [System.Text.Encoding]::UTF8) | ConvertFrom-Json

    $risk.events |
      Where-Object { $_.metric_key -eq "internal_control_weakness_events" -and $_.risk_level -eq "elevated" } |
      ForEach-Object {
          $events += [PSCustomObject]@{
              company = $row.company
              stock_code = $row.stock_code
              date = $_.date
              event_type = $_.event_type
              title = $_.title
              matched_keywords = ($_.matched_keywords -join ", ")
              snippet = $_.snippet
          }
      }
}

$events | Sort-Object company, date | Format-List
```

### 14-4. 정정공시 document snippet 오탐 확인

아래 결과에서 `event_type = document_text_snippet`이 나오지 않아야 한다.

```powershell
$results = @()

foreach ($row in $summary.rows) {
    $risk = [System.IO.File]::ReadAllText((Resolve-Path $row.bundle_json), [System.Text.Encoding]::UTF8) | ConvertFrom-Json

    $risk.events |
      Where-Object { $_.metric_key -eq "restatement_correction_events" -and $_.risk_level -eq "elevated" } |
      ForEach-Object {
          $results += [PSCustomObject]@{
              company = $row.company
              stock_code = $row.stock_code
              date = $_.date
              event_type = $_.event_type
              title = $_.title
              risk_level = $_.risk_level
          }
      }
}

$results | Sort-Object company, date | Format-Table company, stock_code, date, event_type, title, risk_level -AutoSize
```

## 15. Risk Agent·Auditor·Chair 연계 방식

Risk Agent는 `risk_intake_bundle.json`의 다음 필드를 우선 읽는다.

- `events`: 모든 source event의 원천 단위 목록.
- `hard_gate_events`: Auditor가 반드시 확인해야 하는 확정 중대 사건.
- `elevated_events`: 조건부·유보·보완요청 판단에 쓰는 강화 검토 신호.
- `metric_snapshots`: metric별 집계값과 risk_label.
- `domain_preview`: 회사 단위 preliminary risk label.
- `quality_checks`: DART/KIND/정정공시/내부회계관리제도 필터가 정상 작동했는지 확인하는 품질 gate.
- `source_map`: 어떤 논리와 source family로 수집·분류했는지에 대한 감사 trail.

Auditor는 이 값을 이용해 다음을 검증한다.

1. source_ref가 공식 DART/KIND/로컬 검증 파일과 연결되어 있는가.
2. hard-gate가 공식 사건 공시 제목 또는 확정 시장조치에 한정되어 있는가.
3. `해당사항 없음`, `발견되지 않았음`, `효과적으로 운영` 같은 정상 문구가 elevated로 오탐되지 않았는가.
4. 종속회사·자회사 주요경영사항이 모회사 직접 hard-gate로 과대분류되지 않았는가.
5. 정정공시와 내부회계관리제도 취약점이 정보품질 보조 신호로만 쓰이고 최종 hard-gate를 오염시키지 않는가.

## 16. 운영상 주의사항

- `--fetch-dart`를 사용할 때는 OpenDART API key가 필요하다. key가 없는 상태에서 기존 산출물을 덮어쓰면 evidence가 사라질 수 있으므로, 실행 전 환경변수 확인이 필요하다.
- KIND Selenium은 브라우저/driver 환경에 따라 실패할 수 있다. 이 경우 로컬 Excel/CSV 파일 기반 검증으로도 행 단위 no-match/matched 확인이 가능하다.
- `verified_no_match`는 오류가 아니다. 공식 테이블을 읽었지만 해당 종목 행이 없다는 뜻이다.
- `document_text_snippet`은 hard-gate를 만들지 않는다. hard-gate는 공식 공시 제목, KIND/KRX 확정 시장조치 행, 구조화된 실제 값에 한정한다.
- 내부회계관리제도 metric은 실제 취약점 문구만 elevated로 올린다. 정상 확인 문구는 watch 또는 neutral로 둔다.
- 정정공시 metric은 정보품질 리스크 보조 신호다. 정정공시 자체만으로 critical을 만들지 않는다.

## 17. 현재 상태 결론

현재 Risk Intake는 30개 universe 기준으로 수집 파이프라인이 정상 작동했고, DART/KIND/로컬 테이블·정정공시·내부회계관리제도 실제 취약점 보강까지 반영되어 있다. 최신 summary 기준으로 `caution 28`, `neutral 1`, `critical 1`이며, 원익머트리얼즈의 `횡령ㆍ배임혐의발생` 1건만 hard-gate로 남아 있다. 내부회계관리제도 실제 취약점 metric은 모든 기업에서 hard-gate를 만들지 않고, 실제 취약점 문구가 없으면 elevated도 만들지 않도록 정리되어 있다.

<!-- JB_TAB_OPERATION_UPDATE -->
---

# 보강 운영 기준: Risk Intake와 JB자산운용 hard-gate 연결

Risk Intake는 JB자산운용 편입 검토에서 유동성이 좋아도 반드시 제한해야 하는 시장무결성·공시·감사의견·법적 리스크를 수집한다. 이 Intake는 단순 키워드 수집이 아니라 hard gate와 elevated risk를 분리해 Risk Agent와 JB Business Risk Bridge가 과도하게 reject를 만들지 않도록 한다.

## 수집 범위

| 범주 | 대표 키워드/원천 | 처리 방식 |
|---|---|---|
| 감사의견 | 의견거절, 부적정, 한정, 감사보고서 제출 지연 | hard/elevated 구분 |
| 계속기업 | 계속기업 관련 중요한 불확실성, 존속능력 | hard/elevated 구분 |
| 거래정지·관리종목 | 거래정지, 관리종목, 상장폐지, 투자위험 | hard gate 후보 |
| 불성실공시 | 불성실공시법인 지정, 공시불이행, 공시번복 | elevated 또는 hard event |
| 소송·제재 | 소송, 제재, 과징금, 영업정지, 횡령, 배임 | event_type과 severity 저장 |
| 정정공시 | 기재정정, 첨부정정, 재무제표 정정 | 정보품질 리스크 |
| 내부통제 | 내부회계관리제도 비적정, 중대한 취약점 | 실제 adverse 문구와 일반 안내문구 분리 |
| financing overhang | CB, BW, 유상증자, 전환가액, 행사가액 | JB인베스트먼트/Valuation과 연결 가능 |

## 산출물

```text
data/반도체/<기업명>/risk/intake/risk_intake_bundle.json
data/반도체/<기업명>/risk/intake/risk_intake_bundle.md
data/반도체/<기업명>/risk/intake/risk_source_events.csv
data/반도체/<기업명>/risk/intake/risk_source_map.json
data/반도체/_sector_common/risk/risk_intake_universe_summary.csv
```

## 중요 전처리 원칙

1. `감사보고서`, `사업보고서`라는 제목 자체는 감사의견 리스크가 아니다. 실제 본문 snippet에서 의견거절·부적정·한정·계속기업 불확실성 문맥이 확인될 때만 리스크 evidence로 본다.
2. 내부회계관리제도 관련 문구는 “비적정 등 여부 미해당” 같은 표준 문구와 실제 취약점 문구를 분리한다.
3. `hard_gate_count`는 명시적 hard event가 있을 때만 증가시킨다.
4. `elevated_count`는 추가 확인이 필요한 주의 이벤트를 의미하며, 단독으로 최종 부적합 확정 근거가 아니다.

## 실행 명령

```powershell
$field = ([char]0xBC18).ToString() + ([char]0xB3C4).ToString() + ([char]0xCCB4).ToString()
python main.py risk --company-dir nepes --company "네패스" --field $field
```

Risk Intake 전체 실행 명령이 별도로 등록되어 있으면 공식 30개 universe를 기준으로 실행한다. 없을 경우에는 universe CSV를 순회하는 배치 스크립트로 `risk` 단일 명령을 반복한다.
