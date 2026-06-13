from __future__ import annotations

import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from .group_strategy_targets import GroupStrategyTarget

PUBLIC_DISCLOSURE_EXTRACTOR_VERSION = "jb_public_disclosure_extractor_v1.0_internal_control_text_extraction"
DEFAULT_TIMEOUT_SECONDS = 20
DEFAULT_MAX_SNIPPETS = 6
DEFAULT_MAX_DOCUMENT_LINKS = 20
DEFAULT_MAX_DOCUMENT_BYTES = 12 * 1024 * 1024

INTERNAL_CONTROL_KEYWORDS: tuple[str, ...] = (
    "내부통제",
    "위험관리",
    "리스크관리",
    "책무구조",
    "지배구조",
    "이사회",
    "위원회",
    "준법",
    "컴플라이언스",
    "경영공시",
    "사업보고서",
    "ESG",
    "환경",
    "사회",
    "리스크",
)

DOCUMENT_EXTENSIONS = (".pdf", ".hwp", ".hwpx", ".doc", ".docx", ".xls", ".xlsx")


@dataclass
class PublicDisclosureExtractionResult:
    """Extraction result for one official public disclosure target."""

    target_id: str
    affiliate: str
    reference_name: str
    reference_type: str
    official_url: str
    strategy_axis: str
    fetch_status: str
    extraction_level: str
    page_title: str = ""
    final_url: str = ""
    elapsed_ms: int = 0
    text_char_count: int = 0
    matched_keywords: list[str] = field(default_factory=list)
    page_snippets: list[str] = field(default_factory=list)
    document_links: list[dict[str, Any]] = field(default_factory=list)
    document_extraction_results: list[dict[str, Any]] = field(default_factory=list)
    source_refs: list[dict[str, Any]] = field(default_factory=list)
    error: str = ""
    required_followups: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _safe_str(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return [value]


def _dedupe_preserve(values: Iterable[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = re.sub(r"\s+", " ", _safe_str(value)).strip()
        if text and text not in seen:
            out.append(text)
            seen.add(text)
    return out


def _decode_bytes(body: bytes, headers: Mapping[str, Any] | None = None) -> str:
    """Decode bytes using header charset first, then common Korean encodings."""
    content_type = _safe_str((headers or {}).get("Content-Type") or (headers or {}).get("content-type"))
    match = re.search(r"charset=([^;\s]+)", content_type, flags=re.IGNORECASE)
    encodings = []
    if match:
        encodings.append(match.group(1).strip().strip('"'))
    encodings.extend(["utf-8", "utf-8-sig", "cp949", "euc-kr", "latin-1"])
    tried: set[str] = set()
    for encoding in encodings:
        if not encoding or encoding.lower() in tried:
            continue
        tried.add(encoding.lower())
        try:
            return body.decode(encoding, errors="replace")
        except Exception:
            continue
    return body.decode("utf-8", errors="replace")


def _request_bytes(url: str, *, timeout: int) -> tuple[bytes, dict[str, str], str, int]:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "JB-Future-Deal-Screening-AI/1.2",
            "Accept": "text/html,application/xhtml+xml,application/pdf,application/json,text/plain,*/*",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read()
        headers = {str(k): str(v) for k, v in response.headers.items()}
        final_url = response.geturl()
        status_code = int(getattr(response, "status", 200) or 200)
    return body, headers, final_url, status_code


def html_to_text(markup: str) -> str:
    """Convert HTML to compact plain text without external dependencies."""
    text = re.sub(r"<script\b[^>]*>.*?</script>", " ", markup, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<style\b[^>]*>.*?</style>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</(p|div|li|tr|td|th|h\d|section|article)>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"[\t\r\f\v]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    text = re.sub(r"[ ]{2,}", " ", text)
    return text.strip()


def _page_title(markup: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", markup, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        return ""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", match.group(1)))).strip()


def _window(text: str, start: int, end: int, *, radius: int = 380) -> str:
    left = max(0, start - radius)
    right = min(len(text), end + radius)
    snippet = text[left:right]
    return re.sub(r"\s+", " ", snippet).strip()[:1000]


def find_snippets(text: str, keywords: Iterable[str], *, max_snippets: int = DEFAULT_MAX_SNIPPETS) -> list[str]:
    """Find short snippets around keywords in plain text."""
    cleaned = re.sub(r"\s+", " ", _safe_str(text))
    if not cleaned:
        return []
    snippets: list[str] = []
    for keyword in _dedupe_preserve(keywords):
        pattern = re.escape(keyword)
        for match in re.finditer(pattern, cleaned, flags=re.IGNORECASE):
            snippet = _window(cleaned, match.start(), match.end())
            if snippet and snippet not in snippets:
                snippets.append(snippet)
            if len(snippets) >= max_snippets:
                return snippets
    return snippets


def matched_keywords(text: str, keywords: Iterable[str]) -> list[str]:
    cleaned = re.sub(r"\s+", " ", _safe_str(text)).lower()
    out: list[str] = []
    for keyword in _dedupe_preserve(keywords):
        if keyword.lower() in cleaned and keyword not in out:
            out.append(keyword)
    return out


def extract_links(markup: str, base_url: str, *, max_links: int = DEFAULT_MAX_DOCUMENT_LINKS) -> list[dict[str, Any]]:
    """Extract candidate document links from an HTML page."""
    links: list[dict[str, Any]] = []
    seen: set[str] = set()
    for match in re.finditer(r"<a\b([^>]*?)href=[\"']([^\"']+)[\"']([^>]*)>(.*?)</a>", markup, flags=re.IGNORECASE | re.DOTALL):
        href = html.unescape(match.group(2).strip())
        if not href or href.startswith("javascript:") or href.startswith("#"):
            continue
        absolute = urllib.parse.urljoin(base_url, href)
        label = html_to_text(match.group(4))[:200]
        parsed_path = urllib.parse.urlsplit(absolute).path.lower()
        is_document = parsed_path.endswith(DOCUMENT_EXTENSIONS) or any(ext in parsed_path for ext in DOCUMENT_EXTENSIONS)
        if not is_document and not any(keyword in label for keyword in INTERNAL_CONTROL_KEYWORDS):
            continue
        if absolute in seen:
            continue
        seen.add(absolute)
        links.append(
            {
                "url": absolute,
                "label": label,
                "is_document_candidate": is_document,
                "extension_hint": Path(parsed_path).suffix,
            }
        )
        if len(links) >= max_links:
            break
    return links


def _extract_pdf_text(body: bytes) -> tuple[str, str]:
    """Extract PDF text if a parser is installed."""
    try:
        from pypdf import PdfReader  # type: ignore
        import io

        reader = PdfReader(io.BytesIO(body))
        pages = []
        for page in reader.pages[:80]:
            pages.append(page.extract_text() or "")
        return "\n".join(pages), "pypdf"
    except Exception:
        pass
    try:
        from PyPDF2 import PdfReader  # type: ignore
        import io

        reader = PdfReader(io.BytesIO(body))
        pages = []
        for page in reader.pages[:80]:
            pages.append(page.extract_text() or "")
        return "\n".join(pages), "PyPDF2"
    except Exception as exc:
        return "", f"parser_unavailable_or_failed:{type(exc).__name__}"


def fetch_document_snippets(
    link: Mapping[str, Any],
    *,
    keywords: Sequence[str],
    timeout: int,
    max_snippets: int,
    max_bytes: int = DEFAULT_MAX_DOCUMENT_BYTES,
) -> dict[str, Any]:
    url = _safe_str(link.get("url"))
    if not url:
        return {"url": "", "fetch_status": "skipped", "error": "empty_url"}
    try:
        body, headers, final_url, status_code = _request_bytes(url, timeout=timeout)
        truncated = False
        if len(body) > max_bytes:
            body = body[:max_bytes]
            truncated = True
        content_type = _safe_str(headers.get("Content-Type") or headers.get("content-type"))
        path = urllib.parse.urlsplit(final_url or url).path.lower()
        parser = "plain_or_html"
        if "pdf" in content_type.lower() or path.endswith(".pdf"):
            text, parser = _extract_pdf_text(body)
        else:
            decoded = _decode_bytes(body, headers)
            text = html_to_text(decoded) if "<html" in decoded.lower() or "<body" in decoded.lower() else decoded
        snippets = find_snippets(text, keywords, max_snippets=max_snippets)
        return {
            "url": url,
            "final_url": final_url,
            "fetch_status": "success",
            "http_status": status_code,
            "content_type": content_type,
            "parser": parser,
            "text_char_count": len(text or ""),
            "truncated": truncated,
            "matched_keywords": matched_keywords(text, keywords),
            "snippets": snippets,
            "snippet_status": "snippet_found" if snippets else "no_matching_snippet_found",
            "error": "" if snippets or text else "document fetched but text extraction was empty",
        }
    except Exception as exc:
        return {
            "url": url,
            "fetch_status": "error",
            "parser": "",
            "snippets": [],
            "snippet_status": "error",
            "error": f"{type(exc).__name__}: {exc}",
        }


def _source_ref_for_detail(target: GroupStrategyTarget, result: PublicDisclosureExtractionResult) -> dict[str, Any]:
    return {
        "source_type": "jb_group_public_disclosure_detail",
        "target_id": target.target_id,
        "affiliate": target.affiliate,
        "reference_name": target.reference_name,
        "reference_type": target.reference_type,
        "official_source_type": target.official_source_type,
        "official_url": target.official_url,
        "final_url": result.final_url,
        "strategy_axis": target.strategy_axis,
        "extraction_level": result.extraction_level,
        "fetch_status": result.fetch_status,
        "snippet_count": len(result.page_snippets),
        "document_link_count": len(result.document_links),
        "document_snippet_count": sum(len(_as_list(item.get("snippets"))) for item in result.document_extraction_results),
        "matched_keywords": result.matched_keywords,
    }


def fetch_public_disclosure_target(
    target: GroupStrategyTarget,
    *,
    fetch_pages: bool = True,
    fetch_documents: bool = False,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    max_snippets: int = DEFAULT_MAX_SNIPPETS,
    max_document_links: int = DEFAULT_MAX_DOCUMENT_LINKS,
) -> PublicDisclosureExtractionResult:
    """Fetch one official public page and optionally linked public documents."""
    keywords = _dedupe_preserve([*target.evidence_keywords, *INTERNAL_CONTROL_KEYWORDS])
    if not fetch_pages:
        result = PublicDisclosureExtractionResult(
            target_id=target.target_id,
            affiliate=target.affiliate,
            reference_name=target.reference_name,
            reference_type=target.reference_type,
            official_url=target.official_url,
            strategy_axis=target.strategy_axis,
            fetch_status="skipped",
            extraction_level="source_ref_only",
            required_followups=["fetch_pages=False이므로 공식 페이지 본문 추출은 수행하지 않았다."],
        )
        result.source_refs = [_source_ref_for_detail(target, result)]
        return result

    import time

    start = time.monotonic()
    try:
        body, headers, final_url, status_code = _request_bytes(target.official_url, timeout=timeout)
        decoded = _decode_bytes(body, headers)
        plain = html_to_text(decoded) if "<" in decoded and ">" in decoded else decoded
        snippets = find_snippets(plain, keywords, max_snippets=max_snippets)
        links = extract_links(decoded, final_url or target.official_url, max_links=max_document_links)
        doc_results: list[dict[str, Any]] = []
        if fetch_documents:
            for link in links:
                doc_results.append(
                    fetch_document_snippets(
                        link,
                        keywords=keywords,
                        timeout=timeout,
                        max_snippets=max(2, max_snippets // 2),
                    )
                )
        doc_snippet_count = sum(len(_as_list(item.get("snippets"))) for item in doc_results)
        extraction_level = "page_and_document_text_snippets" if doc_snippet_count else "page_text_snippets" if snippets else "page_fetched_no_matching_snippet"
        required_followups = []
        if not snippets and not doc_snippet_count:
            required_followups.append("공식 페이지는 조회됐지만 내부통제/위험관리 관련 문장 단위 snippet이 충분하지 않아 공개 PDF 또는 공시 원문 직접 확인이 필요하다.")
        if links and not fetch_documents:
            required_followups.append("공식 페이지의 문서 후보 링크는 확인했으나 fetch_documents=False라서 PDF/문서 본문 추출은 수행하지 않았다.")
        result = PublicDisclosureExtractionResult(
            target_id=target.target_id,
            affiliate=target.affiliate,
            reference_name=target.reference_name,
            reference_type=target.reference_type,
            official_url=target.official_url,
            strategy_axis=target.strategy_axis,
            fetch_status="success",
            extraction_level=extraction_level,
            page_title=_page_title(decoded),
            final_url=final_url,
            elapsed_ms=int((time.monotonic() - start) * 1000),
            text_char_count=len(plain),
            matched_keywords=matched_keywords(plain, keywords),
            page_snippets=snippets,
            document_links=links,
            document_extraction_results=doc_results,
            error="" if status_code < 400 else f"HTTP status {status_code}",
            required_followups=required_followups,
        )
        result.source_refs = [_source_ref_for_detail(target, result)]
        return result
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError, UnicodeError) as exc:
        result = PublicDisclosureExtractionResult(
            target_id=target.target_id,
            affiliate=target.affiliate,
            reference_name=target.reference_name,
            reference_type=target.reference_type,
            official_url=target.official_url,
            strategy_axis=target.strategy_axis,
            fetch_status="error",
            extraction_level="source_ref_only_fetch_failed",
            elapsed_ms=int((time.monotonic() - start) * 1000),
            error=f"{type(exc).__name__}: {exc}",
            required_followups=["공식 URL 본문 조회에 실패했다. 네트워크, 사이트 차단, URL 변경 여부를 확인해야 한다."],
        )
        result.source_refs = [_source_ref_for_detail(target, result)]
        return result


def build_public_disclosure_extraction_payload(
    targets: Sequence[GroupStrategyTarget],
    *,
    company_dir: str,
    company: str,
    field: str,
    fetch_pages: bool = True,
    fetch_documents: bool = False,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    max_snippets: int = DEFAULT_MAX_SNIPPETS,
    max_document_links: int = DEFAULT_MAX_DOCUMENT_LINKS,
) -> dict[str, Any]:
    """Build extraction payload for official JB public-disclosure targets."""
    results = [
        fetch_public_disclosure_target(
            target,
            fetch_pages=fetch_pages,
            fetch_documents=fetch_documents,
            timeout=timeout,
            max_snippets=max_snippets,
            max_document_links=max_document_links,
        ).to_dict()
        for target in targets
    ]
    detail_source_refs: list[dict[str, Any]] = []
    for result in results:
        for ref in _as_list(result.get("source_refs")):
            if isinstance(ref, dict) and ref not in detail_source_refs:
                detail_source_refs.append(ref)

    snippet_target_count = sum(1 for result in results if result.get("page_snippets") or any(_as_list(item.get("snippets")) for item in _as_list(result.get("document_extraction_results"))))
    error_count = sum(1 for result in results if result.get("fetch_status") == "error")
    followups = _dedupe_preserve(
        str(item)
        for result in results
        for item in _as_list(result.get("required_followups"))
    )
    return {
        "payload_type": "jb_group_public_disclosure_text_extraction",
        "extractor_version": PUBLIC_DISCLOSURE_EXTRACTOR_VERSION,
        "generated_at": _now(),
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "fetch_pages": fetch_pages,
        "fetch_documents": fetch_documents,
        "target_count": len(results),
        "success_count": sum(1 for result in results if result.get("fetch_status") == "success"),
        "snippet_target_count": snippet_target_count,
        "error_count": error_count,
        "status": "TEXT_SNIPPETS_AVAILABLE" if snippet_target_count else "SOURCE_REF_ONLY_OR_NO_MATCHING_SNIPPETS",
        "results": results,
        "detail_source_refs": detail_source_refs,
        "required_followups": followups,
        "notes": [
            "이 payload는 JB금융그룹 공식 공개문서의 페이지/문서 본문 추출 상태를 기록한다.",
            "내부 사규 원문이 비공개인 경우에는 공개 지배구조·사업보고서·ESG·IR 문서에서 확인 가능한 문장만 남기고, 비공개 내부규정은 required_followups로 처리한다.",
            "최종 승인/조건부 승인/유보·보완요청/부결 판단은 수행하지 않는다.",
        ],
    }


def write_public_disclosure_extraction_markdown(path: Path, payload: Mapping[str, Any]) -> None:
    """Write a compact markdown report for human review."""
    lines = [
        "# JB Group Public Disclosure Text Extraction",
        "",
        f"- status: {payload.get('status', '')}",
        f"- generated_at: {payload.get('generated_at', '')}",
        f"- fetch_pages: {payload.get('fetch_pages', False)}",
        f"- fetch_documents: {payload.get('fetch_documents', False)}",
        f"- target_count: {payload.get('target_count', 0)}",
        f"- snippet_target_count: {payload.get('snippet_target_count', 0)}",
        f"- error_count: {payload.get('error_count', 0)}",
        "",
        "## Target Results",
    ]
    for item in _as_list(payload.get("results")):
        if not isinstance(item, dict):
            continue
        lines.extend(
            [
                f"### {item.get('reference_name', '')}",
                f"- target_id: {item.get('target_id', '')}",
                f"- official_url: {item.get('official_url', '')}",
                f"- fetch_status: {item.get('fetch_status', '')}",
                f"- extraction_level: {item.get('extraction_level', '')}",
                f"- matched_keywords: {', '.join(_dedupe_preserve(item.get('matched_keywords') or []))}",
                f"- document_links: {len(_as_list(item.get('document_links')))}",
            ]
        )
        if item.get("error"):
            lines.append(f"- error: {item.get('error')}")
        snippets = _as_list(item.get("page_snippets"))
        if snippets:
            lines.append("#### Page snippets")
            for snippet in snippets[:3]:
                lines.append(f"- {snippet}")
        doc_results = _as_list(item.get("document_extraction_results"))
        doc_snippets = [snippet for doc in doc_results if isinstance(doc, dict) for snippet in _as_list(doc.get("snippets"))]
        if doc_snippets:
            lines.append("#### Document snippets")
            for snippet in doc_snippets[:3]:
                lines.append(f"- {snippet}")
        followups = _as_list(item.get("required_followups"))
        if followups:
            lines.append("#### Required followups")
            for followup in followups:
                lines.append(f"- {followup}")
        lines.append("")

    global_followups = _as_list(payload.get("required_followups"))
    if global_followups:
        lines.extend(["## Global Required Followups"])
        for followup in global_followups:
            lines.append(f"- {followup}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


__all__ = [
    "DEFAULT_MAX_DOCUMENT_LINKS",
    "DEFAULT_MAX_SNIPPETS",
    "DEFAULT_TIMEOUT_SECONDS",
    "INTERNAL_CONTROL_KEYWORDS",
    "PUBLIC_DISCLOSURE_EXTRACTOR_VERSION",
    "PublicDisclosureExtractionResult",
    "build_public_disclosure_extraction_payload",
    "fetch_document_snippets",
    "fetch_public_disclosure_target",
    "find_snippets",
    "html_to_text",
    "matched_keywords",
    "write_public_disclosure_extraction_markdown",
]
