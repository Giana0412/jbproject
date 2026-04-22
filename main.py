from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


AGENT_MAIN_MAP = {
    "tech": "tech_agent.main",
    "issue": "issue_agent.main",
    "market": "market_agent.main",
    "macro": "macro_agent.main",
    # "finance": "finance_agent.main",  # 나중에 추가
}


def print_usage():
    print("사용법:")
    print("  python main.py <agent> [agent options]")
    print("")
    print("agent:")
    print("  tech    기술 경쟁력 분석")
    print("  issue   이슈 리포트")
    print("  market  시장/재무 리포트")
    print("  macro   거시경제 리포트")
    print("")
    print("예시:")
    print("  python main.py tech --company workspace/companies/nepes/company.yaml")
    print("  python main.py issue --company 삼성전자 --save")
    print("  python main.py market")
    print("  python main.py macro --task fred")


def run_agent(agent_name: str, agent_argv: list[str]) -> int:
    module_name = AGENT_MAIN_MAP.get(agent_name)
    if not module_name:
        print(f"[오류] 지원하지 않는 agent입니다: {agent_name}")
        print("")
        print_usage()
        return 1

    module = importlib.import_module(module_name)

    if not hasattr(module, "main"):
        print(f"[오류] {module_name} 안에 main() 함수가 없습니다.")
        return 1

    result = module.main(agent_argv)
    return 0 if result is None else result


def main():
    if len(sys.argv) < 2:
        print_usage()
        return 1

    agent_name = sys.argv[1].lower()
    agent_argv = sys.argv[2:]
    return run_agent(agent_name, agent_argv)


if __name__ == "__main__":
    raise SystemExit(main())