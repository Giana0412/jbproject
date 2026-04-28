from __future__ import annotations


def run_finance_for_chair(company_dir: str, company: str) -> dict:
    """finance_agent의 대표 실행 함수를 호출하고 JSON 결과를 반환합니다."""
    from finance_agent.runner import run_finance_agent
    return run_finance_agent(company_dir, company)


def run_market_for_chair(company: str) -> dict:
    """market_agent의 대표 실행 함수를 호출하고 JSON 결과를 반환합니다."""
    from market_agent.runner import run_market_report
    return run_market_report(company)


def run_tech_for_chair(company_dir: str, company: str) -> dict:
    """tech_agent의 대표 실행 함수를 호출하고 JSON 결과를 반환합니다."""
    from tech_agent.runner import run_tech_agent
    return run_tech_agent(company_dir, company)


def run_issue_for_chair(company: str) -> dict:
    """issue_agent의 대표 실행 함수를 호출하고 JSON 결과를 반환합니다."""
    from issue_agent.runner import run_company
    return run_company(company)


def run_macro_for_chair(company: str) -> dict:
    """macro_agent의 대표 실행 함수를 호출하고 JSON 결과를 반환합니다."""
    from macro_agent.cli import run_all_macro_tasks
    return run_all_macro_tasks(company)
