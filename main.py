from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


AGENT_ENTRY_MAP = {
    "tech": ("tech_agent.runner", "main"),
    "issue": ("issue_agent.runner", "main"),
    "market": ("market_agent.runner", "main"),
    "macro": ("macro_agent.cli", "main"),
    "finance": ("finance_agent.runner", "main"),
    "chair": ("chair_agent.runner", "main"),
}


def print_usage() -> None:
    print("사용법:")
    print("  python main.py <agent> [agent options]")
    print("")
    print("agent:")
    print("  tech    기술 경쟁력 분석")
    print("  issue   이슈 리포트")
    print("  market  시장/재무 리포트")
    print("  macro   거시경제 리포트")
    print("  finance 재무 분석 에이전트")
    print("  chair   종합 투자 보고서")
    print("")
    print("예시:")
    print("  python main.py finance --company-dir nepes --company 네패스")
    print("  python main.py market  --company-dir nepes --company 네패스")
    print("  python main.py issue   --company-dir nepes --company 네패스")
    print("  python main.py macro   --company-dir nepes --company 네패스")
    print("  python main.py tech    --company-dir nepes --company-name 네패스")
    print("  python main.py chair   --company-dir nepes --company 네패스")


def run_agent(agent_name: str, agent_argv: list[str]) -> int:
    entry = AGENT_ENTRY_MAP.get(agent_name)
    if not entry:
        print(f"[오류] 지원하지 않는 agent입니다: {agent_name}")
        print("")
        print_usage()
        return 1

    module_name, func_name = entry
    module = importlib.import_module(module_name)
    func = getattr(module, func_name)

    # 모든 에이전트는 동일하게 `main.py <agent> --company-dir ... --company ...`
    # 형태의 인자를 받을 수 있도록 argv를 그대로 전달한다.
    result = func(agent_argv)

    if isinstance(result, int):
        return result

    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print_usage()
        return 1

    agent_name = sys.argv[1].lower()
    agent_argv = sys.argv[2:]

    return run_agent(agent_name, agent_argv)


if __name__ == "__main__":
    raise SystemExit(main())