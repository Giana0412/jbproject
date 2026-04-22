from __future__ import annotations
from typing import Any
from typing_extensions import TypedDict
class IssueAgentState(TypedDict, total=False):
    company_name: str
    keyword_data: list[dict[str, Any]]
    news_data: list[dict[str, Any]]
    rss_pool: list[dict[str, Any]]
    rss_data: list[dict[str, Any]]
    analysis: dict[str, Any]