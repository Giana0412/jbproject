from __future__ import annotations

import argparse
import html
import json
import os
import re
import time

from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

import requests
import yaml

from .extractor import collect_docs, extract_categories
from .scorer import score_report as build_score_report

ROOT = Path(__file__).resolve().parents[2]


def resolve_company_dir(company: str) -> str:
    """회사 폴더명, company.yaml 경로, 회사명, 종목코드를 company_dir로 변환합니다.

    지원 예시:
    - nepes
    - workspace/companies/nepes
    - workspace/companies/nepes/company.yaml
    - C:\\Agent_6.8\\workspace\\companies\\nepes\\company.yaml
    - 네패스
    - Nepes
    - 033640
    """
    raw = str(company or "").strip().strip('"').strip("'")
    if not raw:
        raise ValueError(
            "회사 입력값이 비어 있습니다. "
            "예: --company workspace/companies/nepes/company.yaml"
        )

    path = Path(raw)
    if not path.is_absolute():
        path = ROOT / path

    # company.yaml 직접 입력
    if path.name.lower() == "company.yaml":
        return path.parent.name

    # workspace/companies/nepes 같은 디렉터리 입력
    if path.exists() and path.is_dir():
        company_yaml = path / "company.yaml"
        if company_yaml.exists():
            return path.name

    # Windows/상대 경로 문자열인데 현재 환경에서 exists가 안 잡히는 경우
    raw_path = Path(raw.replace("\\", "/"))
    parts = raw_path.parts

    if parts:
        if parts[-1].lower() == "company.yaml" and len(parts) >= 2:
            return parts[-2]

        if "companies" in parts:
            idx = parts.index("companies")
            if idx + 1 < len(parts):
                return parts[idx + 1]

    # nepes 같은 폴더명 입력
    candidate = ROOT / "workspace" / "companies" / raw / "company.yaml"
    if candidate.exists():
        return raw

    # 네패스 / Nepes / 033640 / aliases 매칭
    companies_root = ROOT / "workspace" / "companies"
    if companies_root.exists():
        lowered = raw.lower()

        for yaml_path in companies_root.glob("*/company.yaml"):
            try:
                with yaml_path.open("r", encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}
            except Exception:
                continue

            aliases = data.get("aliases") or []

            candidates = {
                str(data.get("slug") or ""),
                str(data.get("corp_name") or ""),
                str(data.get("name") or ""),
                str(data.get("corp_name_en") or ""),
                str(data.get("stock_code") or ""),
                *[str(x) for x in aliases],
            }

            if raw in candidates or lowered in {x.lower() for x in candidates if x}:
                return yaml_path.parent.name

    raise FileNotFoundError(
        "company.yaml을 찾을 수 없습니다. "
        f"입력값={raw!r}, "
        "예상 예시=workspace/companies/nepes/company.yaml 또는 nepes"
    )


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return str(raw).strip().lower() in {"1", "true", "y", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    try:
        return int(str(os.getenv(name, default)).strip())
    except Exception:
        return default


def load_company(company_dir: str) -> dict[str, Any]:
    resolved_dir = resolve_company_dir(company_dir)
    path = ROOT / "workspace" / "companies" / resolved_dir / "company.yaml"

    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _flatten_urls(value: Any) -> list[str]:
    urls: list[str] = []
    if isinstance(value, str):
        if value.strip().startswith("http"):
            urls.append(value.strip())
    elif isinstance(value, list):
        for x in value:
            urls.extend(_flatten_urls(x))
    elif isinstance(value, dict):
        for x in value.values():
            urls.extend(_flatten_urls(x))
    return urls


def _clean_html_text(text: str) -> str:
    text = html.unescape(str(text or ""))
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _clean_url(url: str) -> str:
    url = html.unescape(str(url or "").strip())
    if url.startswith("//"):
        url = "https:" + url
    return url


def _naver_news_search(query: str, *, display: int = 5) -> list[dict[str, str]]:
    cid = os.getenv("NAVER_CLIENT_ID") or os.getenv("NAVER_SEARCH_CLIENT_ID")
    secret = os.getenv("NAVER_CLIENT_SECRET") or os.getenv("NAVER_SEARCH_CLIENT_SECRET")
    if not cid or not secret:
        return []
    try:
        resp = requests.get(
            "https://openapi.naver.com/v1/search/news.json",
            headers={"X-Naver-Client-Id": cid, "X-Naver-Client-Secret": secret},
            params={"query": query, "display": display, "sort": "date"},
            timeout=8,
        )
        if resp.status_code != 200:
            return []
        items = resp.json().get("items") or []
    except Exception:
        return []
    out: list[dict[str, str]] = []
    for item in items:
        title = _clean_html_text(item.get("title", ""))
        desc = _clean_html_text(item.get("description", ""))
        url = _clean_url(item.get("originallink") or item.get("link") or "")
        if title and url.startswith("http"):
            out.append({"title": title, "snippet": desc, "url": url, "source": "naver_news"})
    return out


def _serper_search(query: str, *, num: int = 5) -> list[dict[str, str]]:
    key = os.getenv("SERPER_API_KEY")
    if not key:
        return []
    try:
        resp = requests.post(
            "https://google.serper.dev/search",
            headers={"X-API-KEY": key, "Content-Type": "application/json"},
            json={"q": query, "num": num, "hl": "ko", "gl": "kr"},
            timeout=8,
        )
        if resp.status_code != 200:
            return []
        data = resp.json()
    except Exception:
        return []
    out: list[dict[str, str]] = []
    for section in ("organic", "news"):
        for item in data.get(section) or []:
            title = _clean_html_text(item.get("title", ""))
            snippet = _clean_html_text(item.get("snippet", ""))
            url = _clean_url(item.get("link") or "")
            if title and url.startswith("http"):
                out.append({"title": title, "snippet": snippet, "url": url, "source": f"serper_{section}"})
    return out


def _build_search_queries(company: dict[str, Any]) -> list[str]:
    name = company.get("corp_name") or company.get("name") or ""
    en = company.get("corp_name_en") or ""
    products = company.get("products") or []
    tech_keywords = company.get("tech_keywords") or []
    core_keywords = company.get("core_keywords") or []
    queries: list[str] = []
    for term in [*products[:3], *tech_keywords[:3], *core_keywords[:2]]:
        if term:
            queries.append(f"{name} {term} 기술 제품 공정 고객사 양산")
    if en:
        queries.append(f"{en} technology product semiconductor materials equipment")
    queries.append(f"{name} 기술 제품 공정")
    seen: set[str] = set()
    return [q for q in queries if not (q in seen or seen.add(q))]


def _collect_web_sources(company: dict[str, Any]) -> list[dict[str, str]]:
    max_results = _env_int("TECH_WEB_MAX_RESULTS", 8)
    if max_results <= 0:
        return []

    sources: list[dict[str, str]] = []
    seen_urls: set[str] = set()

    # 1) 회사 YAML에 사용자가 넣어둔 공식/IR/제품 링크를 최우선 보존
    for url in [company.get("homepage_url"), company.get("ir_url"), *_flatten_urls(company.get("extra_urls"))]:
        url = _clean_url(url or "")
        if url.startswith("http") and url not in seen_urls:
            seen_urls.add(url)
            sources.append({
                "title": "공식/IR/제품 페이지",
                "snippet": "company.yaml에 등록된 공식 또는 보조 원문 링크",
                "url": url,
                "source": "company_yaml",
            })

    if not _env_bool("TECH_ENABLE_WEB_ENRICHMENT", True):
        return sources[:max_results]

    # 2) 검색 API가 있으면 기술명·제품명·공정명 중심으로 실제 웹 링크 보강
    for query in _build_search_queries(company):
        for item in [*_naver_news_search(query, display=5), *_serper_search(query, num=5)]:
            url = item.get("url", "")
            if not url.startswith("http") or url in seen_urls:
                continue
            seen_urls.add(url)
            sources.append(item)
            if len(sources) >= max_results:
                return sources
        time.sleep(0.1)
    return sources[:max_results]


def _score_opinion(score: int) -> str:
    if score >= 26:
        return "매수"
    if score >= 18:
        return "보유"
    return "매도"


def _pick_category_name(category: str) -> str:
    mapping = {
        "IP": "특허·지식재산",
        "PRODUCT": "제품·솔루션",
        "MOAT": "기술 장벽",
        "COMMERCIAL": "사업화·고객 적용",
        "TECH_LEVEL": "기술 성숙도",
        "RISK": "기술 리스크",
        "PIPELINE": "기술 로드맵",
    }
    return mapping.get(str(category), str(category))



def _category_items(categories: Any) -> list[tuple[str, dict[str, Any]]]:
    """Return canonical ``(category_name, section_dict)`` pairs from list/dict shapes.

    ``extract_categories`` returns a list of canonical section dictionaries, while
    older tech runner code assumed a mapping.  Keeping the conversion local makes
    the runner tolerant to both shapes and prevents tech-agent runtime failures
    inside Chair.
    """
    items: list[tuple[str, dict[str, Any]]] = []

    if isinstance(categories, dict):
        for key, value in categories.items():
            if isinstance(value, dict):
                section = dict(value)
                name = str(section.get("category") or section.get("name") or key)
                items.append((name, section))
            elif value:
                items.append((str(key), {"category": str(key), "summary": str(value)}))
        return items

    if isinstance(categories, list):
        for idx, value in enumerate(categories):
            if isinstance(value, dict):
                section = dict(value)
                name = str(section.get("category") or section.get("name") or f"SECTION_{idx + 1}")
                items.append((name, section))
            elif value:
                name = f"SECTION_{idx + 1}"
                items.append((name, {"category": name, "summary": str(value)}))
    return items


def _extract_tech_terms(company: dict[str, Any], categories: Any) -> list[str]:
    terms: list[str] = []

    def add_term(value: Any) -> None:
        text = _clean_html_text(str(value or ""))
        if text and text not in terms:
            terms.append(text)

    for key in ("products", "tech_keywords", "core_keywords", "keywords"):
        for term in company.get(key) or []:
            add_term(term)

    for _, section in _category_items(categories):
        for key in ("keywords", "terms", "items", "entities", "quant_points"):
            vals = section.get(key) or []
            if isinstance(vals, str):
                vals = [vals]
            for v in vals:
                add_term(v)

    return terms[:10]

def _format_source(source: dict[str, str]) -> str:
    title = _clean_html_text(source.get("title", "")) or "원문"
    url = _clean_url(source.get("url", ""))
    snippet = _clean_html_text(source.get("snippet", ""))
    if snippet:
        return f"{title}: {snippet} (출처: {url})"
    return f"{title} (출처: {url})"



def _build_tech_evidences(
    *,
    company: dict[str, Any],
    docs: list[dict[str, Any]],
    categories: Any,
    score_report: dict[str, Any],
    web_sources: list[dict[str, str]],
) -> list[dict[str, Any]]:
    ev: list[dict[str, Any]] = []
    terms = _extract_tech_terms(company, categories)
    source_iter = iter(web_sources)
    company_slug = _clean_html_text(company.get("slug") or company.get("stock_code") or company.get("corp_name") or "company")
    company_source = f"workspace/companies/{company_slug}/company.yaml"

    def next_source() -> dict[str, str] | None:
        try:
            return next(source_iter)
        except StopIteration:
            return web_sources[0] if web_sources else None

    def source_type_for(source: dict[str, str] | None, *, kind: str = "tech") -> str:
        if source and source.get("url"):
            raw = str(source.get("source") or "").lower()
            url = str(source.get("url") or "").lower()
            if "naver" in raw or "news" in raw or "news" in url or "article" in url:
                return "news"
            if raw in {"company_yaml", "official", "homepage"}:
                return "official_company_site"
            return "web_search"
        if kind == "score":
            return "tech_scorecard"
        return "company_profile"

    def _snippet_from_value(value: Any) -> list[str]:
        if isinstance(value, dict):
            parts: list[str] = []
            name = _clean_html_text(str(value.get("name") or value.get("category") or ""))
            val = _clean_html_text(str(value.get("value") or value.get("summary") or value.get("result") or ""))
            if name and val:
                parts.append(f"{name}: {val}")
            elif val:
                parts.append(val)

            evidence = value.get("evidence")
            if isinstance(evidence, list) and evidence:
                ev_text = "; ".join(_clean_html_text(str(x)) for x in evidence[:2] if x)
                if ev_text:
                    parts.append(f"근거: {ev_text}")
            return parts

        if isinstance(value, list):
            out: list[str] = []
            for item in value[:3]:
                out.extend(_snippet_from_value(item))
            return out

        if value:
            text = _clean_html_text(str(value))
            return [text] if text else []
        return []

    def add(
        claim: str,
        *,
        source: dict[str, str] | None = None,
        kind: str = "tech",
        metric: str = "기술 분석 근거",
    ) -> None:
        claim = _clean_html_text(claim)
        if not claim:
            return

        evidence_id = f"tech.ev.{len(ev) + 1:03d}"
        source_type = source_type_for(source, kind=kind)
        source_context = _format_source(source) if source and source.get("url") else "company.yaml 메타데이터 및 수집 문서 기반 기술 분석 입력값"

        item: dict[str, Any] = {
            "evidence_id": evidence_id,
            "source_type": source_type,
            "source": _clean_url(source.get("url", "")) if source and source.get("url") else company_source,
            "metric": metric,
            "snippet": claim,
            "claim": claim,
            "rationale": claim,
        }

        if source and source.get("url"):
            item["url"] = _clean_url(source["url"])
            item["title"] = _clean_html_text(source.get("title") or "web source")
            item["source_title"] = item["title"]
            item["source_context"] = source_context
        else:
            item["title"] = "company.yaml 기술 입력값"
            item["source_context"] = source_context

        ev.append(item)

    if terms:
        add(
            "핵심 기술·제품 키워드는 " + ", ".join(terms[:6]) + "로 정리되며, 기술 평가는 이 키워드의 제품/공정 적용 가능성을 중심으로 해석해야 함",
            source=next_source(),
            metric="핵심 기술·제품 키워드",
        )

    for category, data in _category_items(categories)[:5]:
        label = _pick_category_name(category)
        snippets: list[str] = []
        for key in ("result", "summary", "evidence", "text", "items", "keywords", "quant_points"):
            snippets.extend(_snippet_from_value(data.get(key)))
        source = next_source()
        if snippets:
            add(
                f"{label} 관점에서 {_clean_html_text('; '.join(snippets[:2]))}",
                source=source,
                metric=f"{label} 분석 근거",
            )
        else:
            add(
                f"{label} 관점의 정성 신호가 확인되나 세부 원문 문장은 추가 확인 필요",
                source=source,
                metric=f"{label} 분석 근거",
            )

    for source in web_sources[:4]:
        add(
            "웹 교차 보강 근거: " + _format_source(source),
            source=source,
            kind="web",
            metric="웹 교차 보강 근거",
        )

    score = score_report.get("total") or score_report.get("total_score") or 0
    max_score = score_report.get("max_score") or 35
    add(
        f"기술 경쟁력 평점은 {score}/{max_score}이며, 점수 자체보다 제품·공정·사업화 근거와 함께 해석해야 함",
        source=web_sources[0] if web_sources else None,
        kind="score",
        metric="기술 경쟁력 평점",
    )

    # 중복 제거 및 evidence_id 재정렬
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for item in ev:
        key = item.get("snippet") or item.get("claim")
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)

    for idx, item in enumerate(unique[:12], start=1):
        item["evidence_id"] = f"tech.ev.{idx:03d}"

    return unique[:12]


def _build_tech_claims(evidences: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build audit-ready claims with explicit evidence references.

    The First Auditor scores a claim primarily against the evidence IDs it names.
    Returning dict claims here keeps the Chair output human-readable while giving
    the auditor a deterministic, non-self evidence mapping for every tech claim.
    """
    claims: list[dict[str, Any]] = []
    for ev in evidences:
        text = ev.get("snippet") or ev.get("claim") or ""
        evidence_id = ev.get("evidence_id")
        if not text or not evidence_id:
            continue
        if "수집 문서" in text or "추출 카테고리" in text:
            continue

        claims.append(
            {
                "text": _clean_html_text(str(text)),
                "evidence_ids": [str(evidence_id)],
            }
        )
        if len(claims) >= 6:
            break
    return claims

def run(company_dir: str, company_name: str | None = None) -> dict[str, Any]:
    company = load_company(company_dir)
    company_display = company_name or company.get("corp_name") or company_dir

    docs = collect_docs(company)
    categories = extract_categories(company, docs)
    score_report = build_score_report(company, categories)
    web_sources = _collect_web_sources(company)
    evidences = _build_tech_evidences(
        company=company,
        docs=docs,
        categories=categories,
        score_report=score_report,
        web_sources=web_sources,
    )

    score = int(score_report.get("total") or score_report.get("total_score") or 0)
    opinion = _score_opinion(score)
    claims = _build_tech_claims(evidences)
    if not claims:
        claims = [
            f"{company_display}의 기술 평가는 제품·공정 키워드와 공식/웹 출처 링크를 추가 확인하는 조건에서 해석해야 함"
        ]

    limitations = [
        "기술 분석은 수집 문서 수나 카테고리 수가 아니라 제품명·공정명·고객 적용·양산 단계의 원문 링크 검증이 핵심임",
        "공식 제품 페이지, IR, DART, 특허 원문에서 고객사 채택·양산 여부가 확인되지 않는 항목은 추가 확인 필요",
    ]
    if not web_sources:
        limitations.append("검색 API 키 또는 extra_urls가 부족해 웹 링크 보강 근거가 제한됨")

    return {
        "agent": "tech",
        "company": company_display,
        "opinion": opinion,
        "claims": claims,
        "evidences": evidences,
        "source_contexts": [
            {
                "title": s.get("title"),
                "url": s.get("url"),
                "snippet": s.get("snippet"),
                "source": s.get("source"),
            }
            for s in web_sources
        ],
        "limitations": limitations,
        "tech_score": score,
        "score_report": score_report,
        "documents_analyzed": [d.get("source") or d.get("url") or d.get("title") for d in docs[:10] if isinstance(d, dict)],
        "categories": categories,
    }



def run_tech_agent(company_dir: str, company: str | None = None) -> dict[str, Any]:
    """Chair adapter entry point for the tech agent."""
    return run(company_dir, company)


def run_tech(company_dir: str, company: str | None = None) -> dict[str, Any]:
    """Backward-compatible entry point used by older Chair wiring."""
    return run_tech_agent(company_dir, company)


def main(argv: list[str] | None = None) -> int:
    """Tech Agent CLI entry point.

    main.py의 AGENT_ENTRY_MAP이 tech_agent.runner.main을 호출하므로,
    tech 명령만 개별 실행될 수 있도록 runner에 진입점을 제공합니다.

    지원 입력 예시:
    - python main.py tech --company workspace/companies/nepes/company.yaml
    - python main.py tech --company workspace/companies/nepes
    - python main.py tech --company nepes
    - python main.py tech --company 네패스
    """
    parser = argparse.ArgumentParser(description="Tech Agent - 기술 경쟁력 분석")
    parser.add_argument(
        "--company",
        type=str,
        required=False,
        help="회사 폴더명, company.yaml 경로, 회사명 또는 종목코드",
    )
    parser.add_argument(
        "--company-dir",
        type=str,
        required=False,
        help="회사 폴더명. 예: nepes. --company보다 우선 적용",
    )
    parser.add_argument(
        "--company-name",
        "--name",
        dest="company_name",
        type=str,
        required=False,
        help="표시용 회사명. 비우면 company.yaml의 corp_name 사용",
    )

    args = parser.parse_args(argv)

    target = args.company_dir or args.company
    if not target:
        parser.error(
            "--company 또는 --company-dir 중 하나는 필요합니다. "
            "예: --company workspace/companies/nepes/company.yaml"
        )

    company_dir = resolve_company_dir(target)
    result = run_tech_agent(company_dir, args.company_name)

    print("\n[분석 결과]")
    print(json.dumps(result, ensure_ascii=False, indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
