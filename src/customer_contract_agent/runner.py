from __future__ import annotations

import argparse
import json
import os
from datetime import datetime
from typing import Any, Sequence

from common.data_paths import company_agent_dir
from common.output_paths import rel_project_path

AGENT_NAME = "customer_contract"
DISPLAY_NAME = "Customer Contract Agent"
INTAKE_LANE = "고객사·수주·회수"
FRAMEWORK_KEYWORDS = "고객 customer 거래처 레퍼런스 수주 계약 order backlog 회수 매출채권 collection 상업화 사업화 양산 채택"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _build_connection_packet(*, company_dir: str, company: str, field: str = "반도체") -> dict[str, Any]:
    os.environ.setdefault("PARALLEL_LLM_PROVIDER", "gemini")
    provider = os.getenv("PARALLEL_LLM_PROVIDER", "gemini")
    evidence_id = f"{AGENT_NAME}.ev.connection"
    claim_id = f"{AGENT_NAME}.cl.connection"
    summary = (
        f"{DISPLAY_NAME}는 현재 JB Future Deal Screening AI의 11개 전문 에이전트 중 "
        f"'{INTAKE_LANE}' 소유권 lane으로 Chair graph와 First Auditor에 연결된 상태입니다. "
        "이번 패치는 연결 전용이므로 실제 데이터 수집, 프롬프트 고도화, 점수 산식, 투자/여신 판단 로직은 추가하지 않습니다. "
        f"도메인 키워드: {FRAMEWORK_KEYWORDS}."
    )
    return {
        "agent": AGENT_NAME,
        "agent_name": AGENT_NAME,
        "agent_display_name": DISPLAY_NAME,
        "company_dir": company_dir,
        "company": company,
        "company_name": company,
        "field": field,
        "industry_type": "jb_future_deal_screening",
        "status": "CONNECTED_ONLY",
        "summary": summary,
        "key_thesis": [
            f"{DISPLAY_NAME} 연결 완료: Chair graph → First Auditor → Chair 최종 의견 경로에 포함되었습니다.",
            f"Intake 소유권 lane은 {INTAKE_LANE}이며, 11개 agent 병렬 구조의 일부로 동작합니다.",
            f"{DISPLAY_NAME}는 PARALLEL_LLM_PROVIDER={provider} 기본값을 사용하도록 연결되었습니다.",
            f"프레임워크 키워드는 {FRAMEWORK_KEYWORDS} 기준으로 Auditor stage2 최소 인식이 가능하도록 명시했습니다.",
        ],
        "key_risks": [
            "현재는 connection-only stub이므로 실제 원천 데이터, metric, domain_signal은 후속 단계에서 구현해야 합니다.",
            "실데이터가 연결되기 전에는 승인/조건부 승인/유보·보완요청/부결 판단에 직접 사용하면 안 됩니다.",
        ],
        "required_followups": [
            "전용 intake runner 구현",
            "prompts.py 및 structured JSON output schema 구현",
            "domain_signal, label_distribution, metrics 산식 구현",
            "First Auditor 검증 기준을 실제 원천 근거 기반으로 보강",
        ],
        "metrics": {
            "connection_status": "connected_only",
            "parallel_llm_provider": provider,
            "intake_lane": INTAKE_LANE,
            "domain_signal": 0.0,
            "domain_label": "유보·보완요청",
            "domain_components": {
                "connection_ready": 1.0,
                "intake_lane_defined": 1.0,
                "provider_gemini_default": 1.0 if str(provider).lower() == "gemini" else 0.0,
            },
        },
        "domain_signal": 0.0,
        "domain_label": "유보·보완요청",
        "decision_opinion": "유보·보완요청",
        "claims": [
            {
                "claim_id": claim_id,
                "text": f"{DISPLAY_NAME}는 Chair graph와 First Auditor 입력 packet으로 연결되었습니다.",
                "evidence_ids": [evidence_id],
            }
        ],
        "evidences": [
            {
                "evidence_id": evidence_id,
                "source_type": "connection_manifest",
                "source": f"src/{AGENT_NAME}_agent/runner.py",
                "metric": "connection_status",
                "value": "CONNECTED_ONLY",
                "unit": None,
                "period": _now()[:10],
                "snippet": f"{DISPLAY_NAME}는 Chair graph와 First Auditor 입력 packet으로 연결되었습니다. {FRAMEWORK_KEYWORDS}",
            }
        ],
        "output_files": {},
    }


def run_customer_contract_agent(*, company_dir: str, company: str, field: str = "반도체", **_: Any) -> dict[str, Any]:
    packet = _build_connection_packet(company_dir=company_dir, company=company, field=field)
    out_dir = company_agent_dir(company_dir, AGENT_NAME, create=True)
    out_path = out_dir / f"{company_dir}_{AGENT_NAME}_connection_packet.json"
    out_path.write_text(json.dumps(packet, ensure_ascii=False, indent=2), encoding="utf-8")
    packet["output_files"] = {"connection_packet_json": rel_project_path(out_path)}
    out_path.write_text(json.dumps(packet, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{DISPLAY_NAME}] connection-only packet saved: {out_path}")
    return packet


def run(*, company_dir: str, company: str, field: str = "반도체", **kwargs: Any) -> dict[str, Any]:
    return run_customer_contract_agent(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Run {DISPLAY_NAME} connection-only stub.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default="반도체")
    args = parser.parse_args(argv)
    run_customer_contract_agent(company_dir=args.company_dir, company=args.company, field=args.field)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
