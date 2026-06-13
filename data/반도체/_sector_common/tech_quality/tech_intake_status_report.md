# Tech Intake / Tech Agent 상태 점검 리포트

- 생성시각: `2026-06-09T23:31:59`
- 대상 필드: `반도체`
- 대상 기업 수: **30개**
- 실행 방식: **읽기 전용 점검**. KIPRIS Plus API 호출 없음, 기존 수집 파일 수정 없음.

## 1. 그룹별 요약

| 그룹 | 의미 | 기업 수 |
|---|---|---:|
| A_NORMAL | 기존 산출물 기준 정상 사용 가능 | 0 |
| B_PARTIAL_DATA_RECHECK | KIPRIS/IP 정규화 데이터 결측·0행 또는 핵심 feature 누락 | 0 |
| C_FALLBACK_REVIEW | manifest/feature에 WARN·FAILED·FALLBACK 흔적 존재 | 30 |
| D_SCHEMA_CLEANUP | 데이터는 있으나 JB/Chair 연동 schema 정리 필요 | 0 |

## 2. KIPRIS 재확인 대상

- KIPRIS 소량 재검증 필요 기업 수: **30개**
- Fallback/WARN 감지 기업 수: **30개**
- Schema 정리 필요 기업 수: **0개**
- 잔존 주식추천 라벨 수: **0개**

### 2-1. 컴포넌트별 0행/누락 기업

- **biblio**: 없음
- **claims**: 없음
- **citation**: 네패스, 엘티씨, 제주반도체, 한미반도체
- **family**: 가온칩스, 두산테스나

## 3. 기업별 상세

| 기업 | 그룹 | manifest | biblio | claims | citation | family | fallback | recheck_type | reason |
|---|---|---|---:|---:|---:|---:|---|---|---|
| DB하이텍 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 269 | 2136 | 269 | 290 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| GST | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 30 | 517 | 30 | 220 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| ISC | C_FALLBACK_REVIEW | WARN_STEP_FAILURE_WITH_FALLBACK | 30 | 314 | 30 | 57 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| LX세미콘 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 90 | 1064 | 90 | 1488 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| SFA반도체 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 30 | 169 | 30 | 3 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 가온칩스 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 4 | 47 | 4 | 0 | Y | kipris_sample_recheck | family_rows_zero; fallback_or_warn_detected |
| 네패스 | C_FALLBACK_REVIEW | WARN_STEP_FAILURE_WITH_FALLBACK | 423 | 4823 | 0 | 501 | Y | kipris_sample_recheck | citation_rows_zero; fallback_or_warn_detected |
| 넥스틴 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 30 | 283 | 30 | 25 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 덕산테코피아 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 38 | 365 | 38 | 22 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 동진쎄미켐 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 102 | 1226 | 102 | 263 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 두산테스나 | C_FALLBACK_REVIEW | WARN_STEP_FAILURE_WITH_FALLBACK | 6 | 24 | 6 | 0 | Y | kipris_sample_recheck | family_rows_zero; fallback_or_warn_detected |
| 리노공업 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 30 | 182 | 30 | 47 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 미코 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 115 | 1291 | 115 | 812 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 솔브레인 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 90 | 1080 | 90 | 330 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 어보브반도체 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 30 | 286 | 30 | 23 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 에스티아이 | C_FALLBACK_REVIEW | WARN_STEP_FAILURE_WITH_FALLBACK | 58 | 471 | 58 | 10 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 엘티씨 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 506 | 3914 | 0 | 1177 | Y | kipris_sample_recheck | citation_rows_zero; fallback_or_warn_detected |
| 원익IPS | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 116 | 1514 | 116 | 35 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 원익머트리얼즈 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 30 | 261 | 30 | 7 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 월덱스 | C_FALLBACK_REVIEW | WARN_STEP_FAILURE_WITH_FALLBACK | 30 | 126 | 30 | 14 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 유진테크 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 21 | 193 | 21 | 19 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 이엔에프테크놀로지 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 30 | 335 | 30 | 48 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 제주반도체 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 26 | 174 | 0 | 8 | Y | kipris_sample_recheck | citation_rows_zero; fallback_or_warn_detected |
| 코아시아 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 30 | 245 | 30 | 11 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 테스 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 382 | 4498 | 382 | 2190 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 텔레칩스 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 30 | 290 | 30 | 9 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 티씨케이 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 30 | 342 | 30 | 104 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 피에스케이 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 25 | 350 | 25 | 47 | Y | kipris_sample_recheck | fallback_or_warn_detected |
| 한미반도체 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 901 | 10915 | 0 | 4565 | Y | kipris_sample_recheck | citation_rows_zero; fallback_or_warn_detected |
| 한솔케미칼 | C_FALLBACK_REVIEW | READY_WITHOUT_AGENT | 656 | 5310 | 656 | 528 | Y | kipris_sample_recheck | fallback_or_warn_detected |

## 4. 해석 기준

- `A_NORMAL`: 기존 수집 산출물을 유지하고 바로 Tech Agent/JB 연동 확인으로 넘어갈 수 있는 후보입니다.
- `B_PARTIAL_DATA_RECHECK`: claims/citation/family/biblio 0행 또는 핵심 IP feature 누락이 있어 KIPRIS Plus 소량 재검증 후보입니다.
- `C_FALLBACK_REVIEW`: 산출물은 존재하지만 fallback 또는 실패 복구 흔적이 있으므로, 전체 재수집이 아니라 해당 컴포넌트만 샘플 재검증합니다.
- `D_SCHEMA_CLEANUP`: KIPRIS 재수집보다 JSON schema/Chair 연동 필드 보강이 우선입니다.