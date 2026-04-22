from __future__ import annotations

from typing import Any

import feedparser
import requests

from .config import (
    COMPANY_RSS_KEYWORDS,
    DEFAULT_RSS_KEYWORDS,
    RSS_SOURCES,
    SETTINGS,
)


def get_company_rss_keywords(company_name: str) -> list[str]:
    custom = COMPANY_RSS_KEYWORDS.get(company_name, [])
    merged = [company_name, *custom, *DEFAULT_RSS_KEYWORDS]

    seen: set[str] = set()
    result: list[str] = []

    for keyword in merged:
        lowered = keyword.lower().strip()
        if lowered and lowered not in seen:
            seen.add(lowered)
            result.append(keyword)

    return result


def fetch_rss_articles(max_entries_per_feed: int = 15) -> list[dict[str, Any]]:
    """여러 RSS를 긁어서 공통 형태로 반환합니다."""
    articles: list[dict[str, Any]] = []

    for source_name, url in RSS_SOURCES.items():
        try:
            feed = feedparser.parse(url)

            for entry in feed.entries[:max_entries_per_feed]:
                articles.append(
                    {
                        "source": source_name,
                        "title": entry.get("title", ""),
                        "summary": entry.get("summary", ""),
                        "link": entry.get("link", ""),
                    }
                )

        except Exception as exc:  # pragma: no cover
            print(f"[RSS 경고] {source_name} 파싱 실패: {exc}")

    return articles


def filter_rss_for_company(
    company_name: str,
    rss_pool: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    keywords = get_company_rss_keywords(company_name)
    filtered: list[dict[str, Any]] = []

    for article in rss_pool:
        haystack = " ".join(
            [
                str(article.get("title", "")),
                str(article.get("summary", "")),
            ]
        ).lower()

        if any(keyword.lower() in haystack for keyword in keywords):
            filtered.append(article)

    return filtered


def fetch_news_for_company(
    company_name: str,
    page_size: int = 10,
) -> list[dict[str, Any]]:
    """NewsAPI를 통해 최신 뉴스 기사 목록을 가져옵니다."""
    if not SETTINGS.news_api_key:
        return [
            {
                "title": "[안내] NEWS_API_KEY가 설정되지 않아 외부 뉴스 API 호출을 생략했습니다.",
                "url": "",
                "source": {"name": "local"},
                "description": "RSS와 엑셀 데이터만으로 분석을 계속 진행합니다.",
            }
        ]

    url = "https://newsapi.org/v2/everything"
    params = {
        "q": company_name,
        "sortBy": "publishedAt",
        "language": "en",
        "pageSize": page_size,
        "apiKey": SETTINGS.news_api_key,
    }

    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()

    data = response.json()
    return data.get("articles", [])