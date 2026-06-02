from __future__ import annotations

import argparse
import json
from datetime import datetime
from typing import Any, Sequence

from common.data_paths import company_agent_dir

AGENT_NAME = "jb_business"
INTAKE_NAME = "jb_business_intake"
DISPLAY_NAME = "JB Business Intake"
DATA_OWNERSHIP = [
    "JB금융지주·전북은행·광주은행·JB우리캐피탈·JB자산운용·JB인베스트먼트의 계열사별 판단 기준",
    "금융통계정보시스템 FISIS/DIVA 기반 업권 여력",
    "국가법령정보센터 법령·감독규정·내부통제 기준",
    "계열사별 승인/조건부 승인/유보·보완요청/부결 판단 렌즈",
]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def run_jb_business_intake(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    **_: Any,
) -> dict[str, Any]:
    """Create a connection-only JB Business intake manifest.

    현재 단계에서는 데이터 수집을 수행하지 않고, 전체 파이프라인에서
    JB Business Agent가 사용할 intake lane만 명시한다.
    """

    out_dir = company_agent_dir(company_dir, AGENT_NAME, create=True) / "intake"
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "jb_business_intake_manifest.json"

    manifest: dict[str, Any] = {
        "agent": AGENT_NAME,
        "intake": INTAKE_NAME,
        "display_name": DISPLAY_NAME,
        "status": "CONNECTED_ONLY",
        "created_at": _now(),
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "data_ownership": DATA_OWNERSHIP,
        "collection_mode": "connection_only",
        "notes": [
            "현재 단계에서는 11개 Intake/Agent 연결만 수행합니다.",
            "외부 API 호출, 프롬프트 고도화, 도메인 산식 추가는 하지 않았습니다.",
            "최종 의견 체계는 승인/조건부 승인/유보·보완요청/부결입니다.",
        ],
        "output_files": {
            "manifest_json": str(manifest_path),
        },
    }

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Data Intake] {DISPLAY_NAME} connection manifest saved: {manifest_path}")
    return manifest


def run_intake(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    **kwargs: Any,
) -> dict[str, Any]:
    return run_jb_business_intake(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Run {DISPLAY_NAME} connection-only intake.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default="반도체")
    args = parser.parse_args(argv)

    run_jb_business_intake(company_dir=args.company_dir, company=args.company, field=args.field)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
