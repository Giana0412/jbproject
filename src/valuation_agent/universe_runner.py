from __future__ import annotations

import argparse
from typing import Sequence

from common.data_paths import KNOWN_COMPANY_DIR_TO_NAME, KNOWN_COMPANY_DIRS
from .runner import run_valuation


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Valuation Agent for the 30-company semiconductor universe")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--years", type=int, default=5)
    parser.add_argument("--as-of-date", default=None)
    parser.add_argument("--skip-network", action="store_true")
    parser.add_argument("--no-auto-intake", action="store_true")
    parser.add_argument("--allow-failures", action="store_true")
    args = parser.parse_args(argv)

    print(f"[Valuation Agent Universe] field={args.field}")
    print(f"[Valuation Agent Universe] target_count={len(KNOWN_COMPANY_DIRS)}")
    success = 0
    errors: list[dict[str, str]] = []
    for idx, company_dir in enumerate(KNOWN_COMPANY_DIRS, start=1):
        company = KNOWN_COMPANY_DIR_TO_NAME.get(company_dir, company_dir)
        print("=" * 100)
        print(f"[{idx}/{len(KNOWN_COMPANY_DIRS)}] {company} / company_dir={company_dir}")
        try:
            result = run_valuation(
                company_dir=company_dir,
                company=company,
                field=args.field,
                years=args.years,
                as_of_date=args.as_of_date,
                skip_network=args.skip_network,
                auto_intake=not args.no_auto_intake,
            )
            print(
                f"[OK] {company}: status={result.get('status')} "
                f"domain_label={result.get('domain_label')} decision_candidate={result.get('decision_candidate')}"
            )
            success += 1
        except Exception as exc:
            err = {"company_dir": company_dir, "company": company, "error": str(exc)}
            errors.append(err)
            print(f"[ERROR] {company}: {exc}")
            if not args.allow_failures:
                raise
    print("=" * 100)
    print("[Valuation Agent Universe] status=VALUATION_AGENT_UNIVERSE_READY" if not errors else "[Valuation Agent Universe] status=VALUATION_AGENT_UNIVERSE_WITH_ERRORS")
    print(f"[Valuation Agent Universe] success_count={success} error_count={len(errors)}")
    if errors:
        for err in errors:
            print(f"[ERROR_SUMMARY] {err['company']}({err['company_dir']}): {err['error']}")
    return 0 if (not errors or args.allow_failures) else 1


if __name__ == "__main__":
    raise SystemExit(main())
