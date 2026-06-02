from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

from common.data_paths import company_agent_dir

AGENT_NAME = "facility_leasing"
INTAKE_NAME = "facility_leasing_intake"
DISPLAY_NAME = "Facility & Leasing"
DATA_OWNERSHIP = ['CAPEX 계획 및 유형자산 취득', '설비 목록, 장비 도입 일정, G2B 가격·입찰 참고자료', '리스 회수 가능성, 잔존가치, 담보성 proxy']


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _write_manifest(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    status: str = "CONNECTED_ONLY",
) -> dict[str, Any]:
    """Create a connection-only intake manifest for the matching JB Agent.

    This runner intentionally does not collect new external data yet. It only
    makes the 11-intake architecture explicit so the unified data_intake runner,
    pipeline runner, auditor, and chair graph can address this intake lane.
    """

    out_dir = company_agent_dir(company_dir, AGENT_NAME, create=True) / "intake"
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / f"{AGENT_NAME}_intake_manifest.json"

    manifest: dict[str, Any] = {
        "agent": AGENT_NAME,
        "intake": INTAKE_NAME,
        "display_name": DISPLAY_NAME,
        "status": status,
        "created_at": _now(),
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "data_ownership": DATA_OWNERSHIP,
        "collection_mode": "connection_only",
        "llm_provider": None,
        "notes": [
            "현재 단계에서는 11개 Intake/Agent 연결만 수행합니다.",
            "외부 API 호출, 프롬프트 고도화, 도메인 산식 추가는 하지 않았습니다.",
            "후속 개발 시 이 manifest를 실제 수집 결과 JSON으로 확장하면 됩니다.",
        ],
        "output_files": {
            "manifest_json": str(manifest_path),
        },
    }

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Data Intake] {DISPLAY_NAME} intake scaffold saved: {manifest_path}")
    return manifest


def run_facility_leasing_intake(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    **_: Any,
) -> dict[str, Any]:
    return _write_manifest(company_dir=company_dir, company=company, field=field)


def run_intake(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    **kwargs: Any,
) -> dict[str, Any]:
    return run_facility_leasing_intake(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Run {DISPLAY_NAME} intake scaffold.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default="반도체")
    args = parser.parse_args(argv)

    run_facility_leasing_intake(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
