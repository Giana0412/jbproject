from __future__ import annotations

from typing import Any

import feedparser
import requests
import pandas as pd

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
    articles: list[dict[str, Any]] = []
    headers = {"User-Agent": "Mozilla/5.0"}

    for source_name, url in RSS_SOURCES.items():
        try:
            r = requests.get(url, headers=headers, timeout=10)
            feed = feedparser.parse(r.text)

            for entry in feed.entries[:max_entries_per_feed]:
                articles.append({
                    "source": source_name,
                    "title": entry.get("title", ""),
                    "summary": entry.get("summary", ""),
                    "link": entry.get("link", ""),
                })
        except Exception as exc:
            print(f"[RSS 경고] {source_name} 파싱 실패: {exc}")

    return articles


def filter_rss_for_company(company_name, news_data):
    company = str(company_name).strip().lower()
    keywords = [k.lower() for k in get_company_rss_keywords(company_name)]

    if news_data is None:
        return []

    # DataFrame이면 dict 리스트로 변환
    if isinstance(news_data, pd.DataFrame):
        articles = news_data.to_dict(orient="records")
    elif isinstance(news_data, dict):
        articles = [news_data]
    elif isinstance(news_data, list):
        articles = news_data
    else:
        articles = [news_data]

    filtered = []

    for article in articles:
        # 문자열이면 기사 제목/본문 대신 문자열 자체를 사용
        if isinstance(article, str):
            article = {
                "title": article,
                "content": article,
            }
        elif not isinstance(article, dict):
            article = {
                "title": str(article),
                "content": str(article),
            }

        title = str(
            article.get("title")
            or article.get("headline")
            or article.get("news_title")
            or article.get("제목")
            or ""
        )

        content = str(
            article.get("content")
            or article.get("summary")
            or article.get("description")
            or article.get("본문")
            or ""
        )

        company_field = str(
            article.get("company")
            or article.get("corp_name")
            or article.get("기업명")
            or ""
        )

        haystack = f"{title} {content} {company_field}".lower()

        if company in haystack or any(k in haystack for k in keywords):
            filtered.append(
                {
                    "title": title,
                    "content": content,
                    "url": str(article.get("url") or article.get("link") or ""),
                    "source": str(article.get("source") or article.get("publisher") or ""),
                    "date": str(
                        article.get("date")
                        or article.get("pubDate")
                        or article.get("published_at")
                        or ""
                    ),
                }
            )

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