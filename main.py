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
    "issue": ("issue_agent.runner", "run_issue_agent"),
    "market": ("market_agent.runner", "run_market_reports"),
    "macro": ("macro_agent.cli", "main"),
    "finance": ("finance_agent.runner", "main"),
    "chair": ("chair_agent.runner", "main"),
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
    print("  finance 재무 분석 에이전트")
    print("  chair   종합 투자 보고서 (5개 에이전트 병렬 실행)")
    print("")
    print("예시:")
    print("  python main.py tech --company workspace/companies/nepes/company.yaml")
    print("  python main.py issue")
    print("  python main.py market")
    print("  python main.py macro --task fred")
    print("  python main.py finance --company-dir hanmi --company 한미반도체")
    print("  python main.py chair --company-dir hanmi --company 한미반도체")
    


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

    # tech, macro, finance, chair는 argv를 받는 형태
    if agent_name in {"tech", "macro", "finance", "chair"}:
        result = func(agent_argv)
    else:
        # issue, market는 현재 예시 코드 기준 no-arg 실행
        if agent_argv:
            print(f"[경고] 현재 {agent_name} agent는 추가 인자를 아직 사용하지 않습니다: {' '.join(agent_argv)}")
        result = func()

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