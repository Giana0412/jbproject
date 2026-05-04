# Tech Agent 실제 원천 기반 정량화 패치

## 반영 파일
- `src/tech_agent/source_planner.py` 신규: `tech_template.xlsx`, `tech_template_base.xlsx`의 베이스/수식 시트를 추출 설계로만 사용합니다.
- `src/tech_agent/evidence_harvester.py` 수정: DART 사업보고서, 공식 홈페이지/IR, 특허/공시, 회사 식별 URL에서 직접 근거를 가져옵니다. 기업별 예시 시트 값은 근거로 복사하지 않습니다.
- `src/tech_agent/high_quality_report.py` 수정: 대분류별 항목명, 직접 근거 수, 공식 근거 수, 정량화 결과, 결과 문장틀, Tech-to-Value Bridge Score를 생성합니다.
- `src/tech_agent/runner.py` 수정: Tech Agent v10 흐름으로 실행합니다.
- `src/tech_agent/prompts.py` 수정: LLM 사용 시 템플릿 예시값 복사 금지와 실제 원천 기반 정량화 원칙을 추가합니다.
- `scripts/tech_extract_all_sources.py` 수정: 엑셀 프레임워크/수식/실제 근거 수집 결과를 한 번에 출력합니다.

## 실행 전 권장 환경변수
DART와 공식 URL 수집을 켜야 실제 근거가 풍부하게 나옵니다.

```powershell
$env:PYTHONUTF8="1"
$env:TECH_ENABLE_DART_FETCH="1"
$env:TECH_FETCH_URL_TEXT="1"
$env:TECH_ENABLE_WEB_SEARCH="1"
$env:TECH_CRAWL_OFFICIAL_LINKS="1"
```

`.env`에 `DART_API_KEY`가 있으면 DART 사업보고서가 자동 수집됩니다. `SERPER_API_KEY`나 `NAVER_CLIENT_ID/NAVER_CLIENT_SECRET`이 있으면 검색 보강도 됩니다.

## 실행
```powershell
python .\scripts\tech_extract_all_sources.py --company nepes
python main.py tech --company workspace\companies\nepes\company.yaml
```

## 산출물
- `workspace/outputs/nepes_tech_template_framework.json/.md`
- `workspace/outputs/nepes_tech_formula_rules.json/.md`
- `workspace/outputs/nepes_tech_evidence_harvest.json/.md`
- `workspace/outputs/nepes_tech_high_quality_report.md`
- `workspace/outputs/nepes_tech_agent_packet.json`
- `workspace/outputs/nepes_tech_to_value_inputs.json`
- `workspace/packets/nepes/tech.json`

## 핵심 변경 원칙
- 엑셀 기업별 시트 예시값은 절대 근거로 복사하지 않습니다.
- 베이스/수식 시트는 `대 출처 → 중 출처 → 항목명 → 정량화 가능 부분`의 추출 설계로만 사용합니다.
- 주식/재무 CSV는 Tech 직접 근거에서 제외했습니다. Tech는 사업보고서·공식/IR·특허·제품/기술 원천 중심입니다.
- `Tech-to-Value Bridge Score`는 기술 우위가 고객 채택, 양산, 매출 전환, FCF 개선 근거와 연결되는지 0~100점으로 표시합니다.
