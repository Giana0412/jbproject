# 네패스 KIPRIS Bibliographic Normalized Summary

- source: `data\반도체\네패스\tech\source\kipris_nepes_patents.csv`
- normalized csv: `data\반도체\네패스\tech\nepes_kipris_bibliographic_normalized.csv`
- total_patents: 420

## Coverage
- application_date: 1.0
- open_number: 0.9048
- open_date: 0.9048
- publication_number: 0.0
- publication_date: 0.7381
- register_number: 0.7381
- register_date: 0.7381
- register_status: 1.0
- final_disposal: 1.0
- right_holder: 1.0
- right_transfer_history: 0.0
- fee_payment_status: 0.0
- abstract: 1.0
- drawing: 0.9643
- big_drawing: 0.9643

## Notes
- final_disposal 원천 컬럼이 없으면 register_status/register_number/register_date 기준으로 보수 추정했습니다.
- right_holder 원천 컬럼이 없으면 applicant_name을 대체값으로 사용했습니다.
- right_transfer_history와 fee_payment_status는 원천 CSV에 없으면 빈 값으로 유지하고 KIPRIS Plus 추가 수집 대상으로 남겼습니다.
- 날짜 컬럼은 YYYY-MM-DD 형식으로 정규화했습니다.
- 번호 컬럼은 pandas 숫자형 artifact인 .0을 제거했습니다.