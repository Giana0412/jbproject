# 0단계 통합 가이드

## 권장 위치

기존 프로젝트에 다음 폴더를 추가합니다.

```text
team-a-v2-main/src/deal_role_lens/
```

## 파이프라인 개념

기존 구조:

```text
Data Intake -> 11 Specialist Agents -> Auditor -> Chair
```

권장 구조:

```text
Deal Role & Business Opportunity Lens
-> JB Affiliate Router
-> Data Intake 11개
-> Specialist Agent 11개
-> Auditor 4-step
-> Chair
-> Next-Best-Action / Post-Monitoring
```

## 최소 통합 방식

`pipeline_runner.py`에서 `data_intake` 실행 전에 아래처럼 호출합니다.

```python
from deal_role_lens.runner import run_deal_role_lens

role_context = run_deal_role_lens(
    company_dir=args.company_dir,
    company=args.company,
    field=args.field,
    input_payload={
        "deal_summary": "사용자가 입력한 딜 요약 또는 공모전 시연용 딜 메모",
        "evidence_flags": ["설비투자", "CAPEX", "장비", "공동검토"],
    },
)
```

이 모듈은 결과를 파일로 저장합니다.

```text
data/<field>/<company_dir>/deal_role_lens/deal_role_policy_context.json
```

따라서 기존 `run_data_intake()`나 11개 Agent의 함수 인자를 바로 바꾸지 않아도 됩니다.
후속 Agent 또는 `JB Affiliate Router`가 위 JSON 파일을 읽어 policy_context로 사용하면 됩니다.

## 후속 JB Affiliate Router에 넘길 핵심 값

```text
primary_role
secondary_roles
business_opportunity_tags
affiliate_mapping_hint
required_evidence
missing_evidence
hard_gate_risks
commercial_evidence
post_monitoring_flags
next_router_instruction
```

## 주의사항

- 이 모듈의 결과는 승인 판단이 아닙니다.
- `hard_gate_risks`는 확정 리스크가 아니라 후속 Agent/Auditor가 확인할 체크리스트입니다.
- trigger keyword 기반의 deterministic router이므로, 실제 심사 판단은 후속 Agent와 Auditor에서 수행해야 합니다.
