from __future__ import annotations

import argparse
import json

from .prompts import (
    MACRO_PROMPT_VERSION,
    MACRO_SUMMARY_JSON_SCHEMA,
    MACRO_SYSTEM_PROMPT_KO,
    build_summary_prompt,
)
from .runner import run


def _print_prompt(company: str | None, company_dir: str | None) -> None:
    sample_bundle = {
        "macro_common": "data/_global_common/macro/*.csv",
        "sector_common_macro": "data/반도체/_sector_common/macro/*.csv",
        "company_macro_intake": f"data/반도체/{company_dir or '<company>'}/macro/intake/*.csv",
        "schema": MACRO_SUMMARY_JSON_SCHEMA,
        "prompt_version": MACRO_PROMPT_VERSION,
    }
    print(build_summary_prompt(company_name=company or company_dir or "<company>", input_bundle=sample_bundle))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Macro Agent CLI")
    parser.add_argument("--company-dir", default=None, help="회사 slug 예: nepes")
    parser.add_argument("--company", default=None, help="표시 회사명 예: 네패스")
    parser.add_argument("--date", default="latest", help="latest 또는 YYYYMMDD")
    parser.add_argument("--no-llm", action="store_true", help="LLM 보조 분석 없이 rule-based macro만 실행")
    parser.add_argument(
        "--show-prompt",
        action="store_true",
        help="실행하지 않고 Macro Agent canonical prompt/prompts.py 연동 상태를 출력",
    )
    parser.add_argument(
        "--show-schema",
        action="store_true",
        help="실행하지 않고 Macro Agent summary JSON schema를 출력",
    )
    args = parser.parse_args(argv)

    if args.show_schema:
        print(json.dumps(MACRO_SUMMARY_JSON_SCHEMA, ensure_ascii=False, indent=2))
        return 0

    if args.show_prompt:
        print(f"[macro] prompt_version={MACRO_PROMPT_VERSION}")
        print(MACRO_SYSTEM_PROMPT_KO)
        print("\n" + "=" * 80 + "\n")
        _print_prompt(args.company, args.company_dir)
        return 0

    run(
        date=args.date,
        company_dir=args.company_dir,
        company=args.company,
        use_llm=not args.no_llm,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
