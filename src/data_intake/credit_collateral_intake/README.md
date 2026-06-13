# Credit & Collateral Intake

최신 JB 구조용 Credit & Collateral Intake입니다.

수집 대상은 DART 정기보고서 본문/주석에서 확인 가능한 담보제공자산, 질권/저당, 우발채무, 약정사항, 지급보증, 특수관계자 보증 관련 원문 스니펫과 금액 후보입니다.

기존 기업별 산출물은 복원하지 않고, `run_credit_collateral_intake_30.py` 실행 시 `data/반도체/<기업명>/credit_collateral/intake/` 아래에 새로 생성합니다.

승인/조건부/유보/부결 판단은 하지 않으며, Auditor/Chair가 활용할 evidence-only manifest만 생성합니다.
