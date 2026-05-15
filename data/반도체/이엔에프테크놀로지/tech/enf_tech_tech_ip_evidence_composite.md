# 이엔에프테크놀로지 IP Evidence Composite Score

## 1. Summary
- status: PARTIAL_OK
- ip_evidence_composite_score: 20.0
- ip_evidence_data_coverage_rate: 0.25
- bridge_adjustment_points: 0.0
- bridge_signal: IP_EVIDENCE_PARTIAL_DATA_NEEDS_REVIEW

## 2. Component Scores

| Component | Korean Label | Weight | Score | Contribution | Source Status | Bridge Signal |
|---|---:|---:|---:|---:|---|---|
| legal_stability | 등록·존속 안정성 | 0.25 | 20.0 | 5.0 | OK | IP_LEGAL_STABILITY_WEAK |
| claim_defense | 청구항 방어 범위 | 0.3 | N/A | 0.0 | MISSING_FILE |  |
| citation_influence | 인용 기반 기술 영향력 | 0.25 | N/A | 0.0 | MISSING_FILE |  |
| global_extension | 해외 패밀리 기반 글로벌 확장성 | 0.2 | N/A | 0.0 | MISSING_FILE |  |

## 3. Formula

IP Evidence Composite Score = legal_stability*0.25 + claim_defense*0.30 + citation_influence*0.25 + global_extension*0.20. If a component score is missing, the score is normalized by available weight.

## 4. Tech-to-Value Bridge

- bridge_adjustment_points: 0.0
- bridge_signal: IP_EVIDENCE_PARTIAL_DATA_NEEDS_REVIEW
- usage_rule: Use this composite IP evidence score as the integrated IP-quality layer in Tech-to-Value Bridge. It summarizes legal stability, claim scope defense, citation influence, and global family expansion. It is not direct revenue evidence and should be combined with finance, market, and commercialization signals.

## 5. Strengths
- 별도 강점 문구 없음

## 6. Cautions
- IP 증거 강도가 낮아 Tech-to-Value Bridge에서 보수적 해석이 필요합니다.
- 일부 컴포넌트가 누락되었거나 점수 필드가 없습니다: claim_defense, citation_influence, global_extension
