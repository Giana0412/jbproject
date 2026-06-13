# Macro Agent Prompt + JB Bridge Patch Report (2026-06-10)

## 목적

Macro Agent의 canonical prompt를 `prompts.py`로 분리하고, CLI/LLM/Runner가 같은 프롬프트를 사용하도록 연결했다. 이어서 JB Business Agent가 Macro Agent packet을 읽어 계열사별 후보 판단 보조 근거로 사용할 수 있도록 `macro_bridge.py`를 추가했다.

## Macro Agent 변경

- `src/macro_agent/prompts.py` 신규 추가
  - Macro Agent system prompt, summary schema, user prompt, LLM prompt builder 정의
  - 금리·환율·유동성·신용스프레드·정책/규제·반도체 경기 사이클·TAM/SAM/SOM 시장성 기준 포함
  - 최종 승인/부결 및 BUY/HOLD/SELL 투자추천형 표현 금지
- `src/macro_agent/llm_analyzer.py` 수정
  - 하드코딩 prompt를 제거하고 `prompts.build_macro_llm_user_prompt()` 사용
- `src/macro_agent/cli.py` 수정
  - `--show-prompt`, `--show-schema` 추가
- `src/macro_agent/runner.py` 수정
  - `prompt_version`, `domain_label`, `domain_signal`, `is_final_decision=false` 추가
  - `macro_chair_summary`에 prompt metadata와 final decision owner 명시
- `src/macro_agent/decision.py` 수정
  - APPROVE/REJECT를 최종 여신·투자 결정이 아닌 macro environment signal로 문서화

## JB Business 연계 변경

- `src/jb_business_agent/macro_bridge.py` 신규 추가
  - 회사별 Macro Agent packet 탐색
  - `macro_bridge`, `group_macro_bridge`, metric_snapshot 추가
  - 전북은행/광주은행/JB우리캐피탈/JB자산운용/JB인베스트먼트/JB금융지주별 macro implication 연결
  - 단독 최종 판단 금지: `not_final_decision=true`
- `src/jb_business_agent/runner.py` 수정
  - Macro Bridge import 및 실행 연결
  - JB Business markdown에 Macro Bridge 섹션 추가
- `src/jb_business_agent/README.md` 수정
  - Macro Bridge 연계 설명 추가

## 검증 명령

```bash
PYTHONPATH=src python -m py_compile src/macro_agent/*.py src/jb_business_agent/*.py
PYTHONPATH=src python main.py macro --show-schema
PYTHONPATH=src python main.py macro --show-prompt --company-dir nepes --company 네패스
PYTHONPATH=src python - <<'PY'
from jb_business_agent.macro_bridge import build_macro_bridge
b = build_macro_bridge(company_dir='nepes', company='네패스', field='반도체')
assert b['status'] == 'ready'
assert b['not_final_decision'] is True
print(b['domain_label'], b['packet_path'])
PY
```

검증 결과: 통과

## 다음 단계

패치 적용 후 `python main.py jb-business --company-dir nepes --company 네패스 --field 반도체` 또는 `python main.py jb-business-all --field 반도체 --allow-failures`로 JB Business를 재실행하면 packet에 Macro Bridge가 포함된다.
