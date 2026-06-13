"""National Law API client for JB Business/Fit Agent.

This module executes the lookup targets defined in ``law_targets.py`` and saves
normalised search metadata for JB Business/Fit Agent and Auditor Step 3.

Design boundary
---------------
- API keys are read only from the ``LAW_OPEN_API_OC`` environment variable or
  from an explicit runtime argument. They are never written to output files.
- This client does not decide approve/conditional/supplement/reject labels.
- This client does not modify any Specialist Agent schema or prompt.
- Search/detail results are stored as policy/reference metadata for later use
  by jb_business_intake, jb_business_agent, Auditor Step 3, and Chair.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Sequence

from .law_targets import (
    LAW_OPEN_API_OC_ENV,
    LAW_SERVICE_ENDPOINT,
    LAW_TARGET_VERSION,
    LawTarget,
    build_law_api_query_plan,
    get_api_lookup_targets,
    get_law_targets_for_affiliate,
    get_manual_reference_targets,
)

LAW_API_CLIENT_VERSION = "jb_business_law_api_client_v1.4_detail_snippet_completion"
DEFAULT_TIMEOUT_SECONDS = 15
DEFAULT_MAX_ITEMS_PER_TARGET = 5
DEFAULT_MAX_DETAIL_SNIPPETS = 4
AGENT_NAME = "jb_business_law_api_client"
DISPLAY_NAME = "JB Business Law API Client"


@dataclass
class NormalizedLawItem:
    """Normalized metadata for one law search item."""

    law_name: str = ""
    law_serial_no: str = ""
    law_id: str = ""
    law_type: str = ""
    ministry: str = ""
    promulgation_date: str = ""
    enforcement_date: str = ""
    detail_link: str = ""
    api_target: str = ""
    raw_keys: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class LawFetchAttempt:
    """One search attempt for a LawTarget."""

    attempt_index: int
    query: str
    api_target: str
    endpoint: str
    request_params_public: dict[str, Any]
    lookup_status: str
    elapsed_ms: int
    hit_count: int
    normalized_items: list[dict[str, Any]] = field(default_factory=list)
    selected_item: dict[str, Any] | None = None
    source_refs: list[dict[str, Any]] = field(default_factory=list)
    error: str = ""
    raw_response_keys: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class LawDetailResult:
    """Optional lawService.do detail lookup result."""

    lookup_status: str
    endpoint: str
    request_params_public: dict[str, Any]
    elapsed_ms: int
    raw_response_keys: list[str] = field(default_factory=list)
    article_hint: str = ""
    detail_snippets: list[str] = field(default_factory=list)
    snippet_status: str = "not_checked"
    source_text_type: str = ""
    total_text_chars: int = 0
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class LawFetchResult:
    """Fetch result for one LawTarget."""

    target_id: str
    affiliate: str
    role_code: str
    reference_name: str
    article_hint: str
    policy_connection: str
    expected_use: list[str]
    lookup_status: str
    endpoint: str
    request_params_public: dict[str, Any]
    elapsed_ms: int
    hit_count: int
    normalized_items: list[dict[str, Any]]
    selected_item: dict[str, Any] | None
    source_refs: list[dict[str, Any]]
    successful_query: str = ""
    successful_attempt_index: int | None = None
    search_attempts: list[dict[str, Any]] = field(default_factory=list)
    detail_result: dict[str, Any] | None = None
    error: str = ""
    raw_response_keys: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def mask_oc(oc: str | None) -> str:
    """Return a safe display value for the OPEN API OC key."""
    if not oc:
        return ""
    if len(oc) <= 6:
        return "***"
    return f"{oc[:3]}***{oc[-3:]}"


def _split_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return [value]


def _resolve_out_dir(company_dir: str, field: str = "반도체", out_dir: str | None = None) -> Path:
    """Resolve output directory for law_api_results.json.

    New canonical policy writes under data/<field>/<company_name>/jb_business.
    The company_dir slug remains metadata/filename only.
    """
    if out_dir:
        path = Path(out_dir)
    else:
        try:
            from common.data_paths import company_agent_dir  # type: ignore

            path = company_agent_dir(company_dir, "jb_business", create=True)
        except Exception:
            root = Path(os.getenv("ALPHAPROVE_ROOT", Path.cwd()))
            path = root / "data" / field / company_dir / "jb_business"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _public_params(params: dict[str, Any]) -> dict[str, Any]:
    """Remove or mask secrets from request params."""
    public = dict(params)
    if "OC" in public:
        oc_value = str(public.get("OC") or "")
        public["OC"] = oc_value if oc_value.startswith("${") else mask_oc(oc_value)
    return public


def _safe_str(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _first_present(mapping: dict[str, Any], keys: Iterable[str]) -> str:
    for key in keys:
        value = mapping.get(key)
        if value not in (None, ""):
            return _safe_str(value)
    return ""


def _clean_html_anchor(value: str) -> str:
    """Extract href from a simple anchor string when present."""
    text = _safe_str(value)
    if not text:
        return ""
    match = re.search(r'href=["\']([^"\']+)["\']', text, flags=re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return re.sub(r"<[^>]+>", "", text).strip()


def _remove_oc_from_query(url_or_path: str) -> str:
    """Return a public URL/path with OC removed from query parameters."""
    text = _safe_str(url_or_path)
    if not text:
        return ""
    try:
        parsed = urllib.parse.urlsplit(text)
        pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
        safe_pairs = [(key, value) for key, value in pairs if key.upper() != "OC"]
        safe_query = urllib.parse.urlencode(safe_pairs, doseq=True)
        return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, safe_query, parsed.fragment))
    except Exception:
        return re.sub(r"([?&])OC=[^&]*&?", r"\1", text).rstrip("?&")


def _to_public_detail_url(url_or_path: str) -> str:
    """Normalize a law.go.kr detail link for output without leaking OC."""
    text = _remove_oc_from_query(url_or_path)
    if not text:
        return ""
    if text.startswith("/DRF/"):
        return "https://www.law.go.kr" + text
    return text


def _norm_name(value: str) -> str:
    return re.sub(r"\s+", "", _safe_str(value)).lower()


def _expected_law_names(target: Any) -> list[str]:
    """Build preferred law-name candidates for exact selected_item selection."""
    candidates: list[str] = []
    explicit = _safe_str(getattr(target, "expected_law_name", ""))
    if explicit:
        candidates.append(explicit)
    reference = _safe_str(getattr(target, "reference_name", ""))
    if reference:
        stripped = re.sub(r"\s*제\d+조.*$", "", reference).strip()
        if stripped:
            candidates.append(stripped)
        candidates.append(reference)
    # Deduplicate while preserving order.
    out: list[str] = []
    seen: set[str] = set()
    for name in candidates:
        key = _norm_name(name)
        if key and key not in seen:
            out.append(name)
            seen.add(key)
    return out


def _select_best_normalized_item(target: Any, normalized_items: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Select the best item by exact law name before falling back to first result.

    This prevents a broad query like '은행업감독업무시행세칙' from choosing
    '상호저축은행업감독업무시행세칙' when the exact '은행업감독업무시행세칙'
    item is also returned.
    """
    if not normalized_items:
        return None
    expected_names = _expected_law_names(target)
    expected_keys = [_norm_name(name) for name in expected_names]

    def score(item: dict[str, Any]) -> tuple[int, str]:
        law_name = _safe_str(item.get("law_name"))
        law_key = _norm_name(law_name)
        points = 0
        if law_key in expected_keys:
            points += 10000
        for expected_key in expected_keys:
            if expected_key and law_key.startswith(expected_key):
                points += 2000
            elif expected_key and expected_key in law_key:
                points += 500
            elif expected_key and law_key in expected_key:
                points += 300
        # Avoid selecting adjacent but different banking rules when an exact item is present.
        if "상호저축" in law_name and any("은행업감독업무시행세칙" == name for name in expected_names):
            points -= 3000
        for keyword in getattr(target, "keywords", ()) or ():
            if _norm_name(keyword) and _norm_name(keyword) in law_key:
                points += 20
        # Use newer enforcement date as a deterministic tie-breaker.
        tie = _safe_str(item.get("enforcement_date")) or _safe_str(item.get("promulgation_date"))
        return points, tie

    return max(normalized_items, key=score)


def _find_candidate_lists(obj: Any) -> list[list[dict[str, Any]]]:
    """Find list-of-dict structures in a decoded JSON object."""
    found: list[list[dict[str, Any]]] = []
    if isinstance(obj, list):
        if obj and all(isinstance(item, dict) for item in obj):
            found.append(obj)  # type: ignore[arg-type]
        for item in obj:
            found.extend(_find_candidate_lists(item))
    elif isinstance(obj, dict):
        for value in obj.values():
            found.extend(_find_candidate_lists(value))
    return found


def _extract_items(decoded: Any, *, api_target: str = "law") -> list[dict[str, Any]]:
    """Extract probable law search result items from decoded JSON."""
    if not isinstance(decoded, (dict, list)):
        return []

    if isinstance(decoded, dict):
        preferred_containers = (
            "LawSearch",
            "lawSearch",
            "법령검색",
            "AdmRulSearch",
            "admRulSearch",
            "행정규칙검색",
            "result",
            "Result",
        )
        preferred_item_keys = (
            "law",
            "Law",
            "laws",
            "items",
            "item",
            "법령",
            "admrul",
            "AdmRul",
            "admRul",
            "행정규칙",
        )
        for container_key in preferred_containers:
            container = decoded.get(container_key)
            if isinstance(container, dict):
                for item_key in preferred_item_keys:
                    value = container.get(item_key)
                    if isinstance(value, list):
                        return [item for item in value if isinstance(item, dict)]
                    if isinstance(value, dict):
                        return [value]

    candidates = _find_candidate_lists(decoded)
    if not candidates:
        return []
    candidates.sort(key=len, reverse=True)
    return candidates[0]


def normalize_law_item(item: dict[str, Any], *, api_target: str = "") -> NormalizedLawItem:
    """Normalize a law or administrative-rule search-result item."""
    detail = _first_present(
        item,
        (
            "법령상세링크",
            "행정규칙상세링크",
            "detailLink",
            "detail_link",
            "상세링크",
            "법령상세URL",
            "url",
        ),
    )
    return NormalizedLawItem(
        law_name=_first_present(
            item,
            (
                "법령명한글",
                "법령명",
                "법령명_한글",
                "한글법령명",
                "행정규칙명",
                "행정규칙명칭",
                "lawName",
                "law_name",
                "admRulName",
                "adminRuleName",
            ),
        ),
        law_serial_no=_first_present(
            item,
            (
                "법령일련번호",
                "행정규칙일련번호",
                "MST",
                "mst",
                "lawSerialNo",
                "law_serial_no",
                "admRulSeq",
            ),
        ),
        law_id=_first_present(
            item,
            (
                "법령ID",
                "행정규칙ID",
                "ID",
                "id",
                "lawId",
                "law_id",
                "admRulId",
            ),
        ),
        law_type=_first_present(
            item,
            (
                "법령구분명",
                "행정규칙종류",
                "행정규칙구분",
                "lawType",
                "law_type",
                "법령구분",
                "제개정구분명",
            ),
        ),
        ministry=_first_present(
            item,
            (
                "소관부처명",
                "소관부처",
                "소관부처코드명",
                "부처명",
                "ministry",
            ),
        ),
        promulgation_date=_first_present(
            item,
            (
                "공포일자",
                "발령일자",
                "promulgationDate",
                "promulgation_date",
            ),
        ),
        enforcement_date=_first_present(
            item,
            (
                "시행일자",
                "시행일",
                "enforcementDate",
                "enforcement_date",
            ),
        ),
        detail_link=_remove_oc_from_query(_clean_html_anchor(detail)),
        api_target=api_target,
        raw_keys=sorted(str(key) for key in item.keys()),
    )


def _build_detail_url(target: LawTarget, item: NormalizedLawItem, *, oc: str) -> tuple[str, dict[str, Any]]:
    """Build lawService.do detail URL.

    National Law API detail parameters differ by target category.  Legal acts
    usually accept ``MST`` (법령일련번호), whereas administrative rules often
    expose their detail link as ``target=admrul&ID=<행정규칙일련번호>``.  Earlier
    versions always used ``MST`` first, which could make 행정규칙 detail lookup
    appear successful at the search-metadata level while returning no useful
    article/body snippets.  This function follows the selected detail-link
    convention first and falls back safely.
    """
    params: dict[str, Any] = {
        "OC": oc,
        "target": target.api_target,
        "type": "JSON",
    }
    detail_link = item.detail_link or ""
    parsed_query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(detail_link).query)) if detail_link else {}

    if target.api_target == "admrul":
        # The Law Search detail link for administrative rules normally uses ID.
        params["ID"] = parsed_query.get("ID") or item.law_serial_no or item.law_id
    elif parsed_query.get("MST"):
        params["MST"] = parsed_query.get("MST")
    elif parsed_query.get("ID"):
        params["ID"] = parsed_query.get("ID")
    elif item.law_serial_no:
        params["MST"] = item.law_serial_no
    elif item.law_id:
        params["ID"] = item.law_id
    return LAW_SERVICE_ENDPOINT + "?" + urllib.parse.urlencode(params), params


def _build_source_ref(target: LawTarget, item: NormalizedLawItem) -> dict[str, Any]:
    public_detail_url = _to_public_detail_url(item.detail_link)
    return {
        "source_type": "law_api",
        "target_id": target.target_id,
        "affiliate": target.affiliate,
        "role_code": target.role_code,
        "reference_name": target.reference_name,
        "api_target": target.api_target,
        "law_name": item.law_name,
        "law_serial_no": item.law_serial_no,
        "law_id": item.law_id,
        "law_type": item.law_type,
        "ministry": item.ministry,
        "promulgation_date": item.promulgation_date,
        "enforcement_date": item.enforcement_date,
        "detail_url": public_detail_url,
        "detail_url_public": public_detail_url,
        "article_hint": target.article_hint,
    }


def _decode_text(body: bytes, headers: Mapping[str, Any] | None = None) -> str:
    content_type = _safe_str((headers or {}).get("Content-Type") or (headers or {}).get("content-type"))
    encodings: list[str] = []
    match = re.search(r"charset=([^;\s]+)", content_type, flags=re.IGNORECASE)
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


def _html_to_text(markup: str) -> str:
    text = re.sub(r"<script\b[^>]*>.*?</script>", " ", markup, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<style\b[^>]*>.*?</style>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</(p|div|li|tr|td|th|h\d|section|article)>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = urllib.parse.unquote(text)
    try:
        import html as _html
        text = _html.unescape(text)
    except Exception:
        pass
    text = re.sub(r"[\t\r\f\v]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    text = re.sub(r"[ ]{2,}", " ", text)
    return text.strip()


def _decode_response(body: bytes) -> Any:
    text = _decode_text(body)
    return json.loads(text)


def _request_bytes(url: str, *, timeout: int, accept: str = "application/json,text/plain,*/*") -> tuple[bytes, dict[str, str]]:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "JB-Future-Deal-Screening-AI/1.2",
            "Accept": accept,
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read()
        headers = {str(k): str(v) for k, v in response.headers.items()}
    return body, headers


def _request_json(url: str, *, timeout: int) -> tuple[Any, list[str]]:
    body, headers = _request_bytes(url, timeout=timeout)
    text = _decode_text(body, headers)
    decoded = json.loads(text)
    raw_keys = sorted(str(key) for key in decoded.keys()) if isinstance(decoded, dict) else []
    return decoded, raw_keys


def _collect_strings(obj: Any, *, limit_chars: int = 120000) -> list[str]:
    """Collect human-readable strings from a nested decoded JSON structure."""
    out: list[str] = []
    total = 0

    def visit(value: Any) -> None:
        nonlocal total
        if total >= limit_chars:
            return
        if isinstance(value, str):
            cleaned = re.sub(r"\s+", " ", value).strip()
            if cleaned:
                out.append(cleaned)
                total += len(cleaned)
        elif isinstance(value, list):
            for item in value:
                visit(item)
        elif isinstance(value, dict):
            for item in value.values():
                visit(item)

    visit(obj)
    return out


def _snippet_window(text: str, start: int, end: int, *, radius: int = 450) -> str:
    left = max(0, start - radius)
    right = min(len(text), end + radius)
    snippet = re.sub(r"\s+", " ", text[left:right]).strip()
    return snippet[:1100]


def _find_snippets_in_text(
    text: str,
    *,
    article_hint: str,
    keywords: Iterable[str],
    max_snippets: int = DEFAULT_MAX_DETAIL_SNIPPETS,
) -> list[str]:
    cleaned = re.sub(r"\s+", " ", _safe_str(text))
    if not cleaned:
        return []
    needles = []
    for needle in [article_hint, *keywords]:
        text_needle = _safe_str(needle)
        if text_needle and text_needle not in needles:
            needles.append(text_needle)
    snippets: list[str] = []
    for needle in needles:
        for match in re.finditer(re.escape(needle), cleaned, flags=re.IGNORECASE):
            snippet = _snippet_window(cleaned, match.start(), match.end())
            if snippet and snippet not in snippets:
                snippets.append(snippet)
            if len(snippets) >= max_snippets:
                return snippets
    return snippets


def _find_detail_snippets(
    decoded: Any,
    *,
    article_hint: str,
    keywords: Iterable[str],
    max_snippets: int = DEFAULT_MAX_DETAIL_SNIPPETS,
) -> list[str]:
    """Find compact detail snippets around article hints or keywords."""
    strings = _collect_strings(decoded)
    snippets: list[str] = []
    for text in strings:
        for snippet in _find_snippets_in_text(
            text,
            article_hint=article_hint,
            keywords=keywords,
            max_snippets=max_snippets,
        ):
            if snippet not in snippets:
                snippets.append(snippet)
            if len(snippets) >= max_snippets:
                return snippets
    return snippets


def fetch_law_detail(
    target: LawTarget,
    item_dict: dict[str, Any],
    *,
    oc: str,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    max_detail_snippets: int = DEFAULT_MAX_DETAIL_SNIPPETS,
) -> LawDetailResult:
    """Optionally fetch lawService.do detail for a selected item.

    The function supports both JSON and HTML/plain fallback responses.  This is
    especially important for administrative rules because a search success only
    proves that metadata exists; Auditor needs to know whether the article/body
    snippet was also extracted.
    """
    item = NormalizedLawItem(**{field_name: item_dict.get(field_name, "") for field_name in NormalizedLawItem.__dataclass_fields__})
    url, params = _build_detail_url(target, item, oc=oc)
    start = time.monotonic()
    try:
        if not (params.get("MST") or params.get("ID")):
            return LawDetailResult(
                lookup_status="skipped",
                endpoint=LAW_SERVICE_ENDPOINT,
                request_params_public=_public_params(params),
                elapsed_ms=0,
                article_hint=target.article_hint,
                detail_snippets=[],
                snippet_status="skipped_no_identifier",
                source_text_type="none",
                total_text_chars=0,
                error="Selected item has no MST/ID for detail lookup.",
            )

        body, headers = _request_bytes(url, timeout=timeout, accept="application/json,text/html,text/plain,*/*")
        elapsed_ms = int((time.monotonic() - start) * 1000)
        raw_keys: list[str] = []
        source_text_type = "json"
        total_text_chars = 0
        snippets: list[str] = []
        text = _decode_text(body, headers)
        try:
            decoded = json.loads(text)
            raw_keys = sorted(str(key) for key in decoded.keys()) if isinstance(decoded, dict) else []
            snippets = _find_detail_snippets(
                decoded,
                article_hint=target.article_hint,
                keywords=target.keywords,
                max_snippets=max_detail_snippets,
            )
            total_text_chars = sum(len(x) for x in _collect_strings(decoded, limit_chars=250000))
        except json.JSONDecodeError:
            source_text_type = "html_or_plain_text"
            plain = _html_to_text(text) if "<" in text and ">" in text else text
            total_text_chars = len(plain)
            snippets = _find_snippets_in_text(
                plain,
                article_hint=target.article_hint,
                keywords=target.keywords,
                max_snippets=max_detail_snippets,
            )
            raw_keys = []

        return LawDetailResult(
            lookup_status="success",
            endpoint=LAW_SERVICE_ENDPOINT,
            request_params_public=_public_params(params),
            elapsed_ms=elapsed_ms,
            raw_response_keys=raw_keys,
            article_hint=target.article_hint,
            detail_snippets=snippets,
            snippet_status="snippet_found" if snippets else "detail_fetched_but_no_matching_snippet",
            source_text_type=source_text_type,
            total_text_chars=total_text_chars,
            error="" if snippets else "Detail lookup succeeded but no matching article/keyword snippet was extracted.",
        )
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        elapsed_ms = int((time.monotonic() - start) * 1000)
        return LawDetailResult(
            lookup_status="error",
            endpoint=LAW_SERVICE_ENDPOINT,
            request_params_public=_public_params(params),
            elapsed_ms=elapsed_ms,
            article_hint=target.article_hint,
            detail_snippets=[],
            snippet_status="error",
            source_text_type="",
            total_text_chars=0,
            error=f"{type(exc).__name__}: {exc}",
        )


def _build_attempt_from_plan(target: LawTarget, request_plan: dict[str, Any], attempt: dict[str, Any]) -> dict[str, Any]:
    params = dict(attempt.get("search_params") or {})
    if not params:
        params = {
            "OC": (request_plan.get("search_params") or {}).get("OC", ""),
            "target": target.api_target,
            "type": "JSON",
            "query": attempt.get("query", target.query),
        }
    return {
        "attempt_index": int(attempt.get("attempt_index", 0)),
        "query": str(attempt.get("query") or params.get("query") or target.query),
        "endpoint": str(attempt.get("search_endpoint") or request_plan.get("search_endpoint") or ""),
        "params": params,
    }


def fetch_one_law_target(
    target: LawTarget,
    *,
    oc: str,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    max_items: int = DEFAULT_MAX_ITEMS_PER_TARGET,
    fetch_detail: bool = False,
    max_detail_snippets: int = DEFAULT_MAX_DETAIL_SNIPPETS,
) -> LawFetchResult:
    """Fetch and normalize one law API target through lawSearch.do.

    The client tries the primary query first and then fallback queries. It keeps
    the first attempt whose hit_count is greater than zero.
    """
    plan = build_law_api_query_plan(oc)
    plan_by_id = {item["target_id"]: item for item in plan}
    request_plan = plan_by_id.get(target.target_id)
    if not request_plan:
        return LawFetchResult(
            target_id=target.target_id,
            affiliate=target.affiliate,
            role_code=target.role_code,
            reference_name=target.reference_name,
            article_hint=target.article_hint,
            policy_connection=target.policy_connection,
            expected_use=list(target.expected_use),
            lookup_status="skipped",
            endpoint="",
            request_params_public={},
            elapsed_ms=0,
            hit_count=0,
            normalized_items=[],
            selected_item=None,
            source_refs=[],
            error="No API query plan found for this target.",
        )

    attempt_plans = [
        _build_attempt_from_plan(target, request_plan, attempt)
        for attempt in request_plan.get("search_attempts", [])
    ]
    if not attempt_plans:
        attempt_plans = [_build_attempt_from_plan(target, request_plan, {"attempt_index": 0, "query": target.query})]

    start_all = time.monotonic()
    attempts: list[LawFetchAttempt] = []
    error_messages: list[str] = []
    chosen_attempt: LawFetchAttempt | None = None

    for attempt_plan in attempt_plans:
        endpoint = attempt_plan["endpoint"]
        params = dict(attempt_plan["params"])
        url = endpoint + "?" + urllib.parse.urlencode(params)
        start = time.monotonic()
        try:
            decoded, raw_keys = _request_json(url, timeout=timeout)
            raw_items = _extract_items(decoded, api_target=target.api_target)
            normalized = [normalize_law_item(item, api_target=target.api_target).to_dict() for item in raw_items[:max_items]]
            selected = _select_best_normalized_item(target, normalized)
            source_refs = []
            if selected:
                item = NormalizedLawItem(**{field_name: selected.get(field_name, "") for field_name in NormalizedLawItem.__dataclass_fields__})
                source_refs.append(_build_source_ref(target, item))
            elapsed_ms = int((time.monotonic() - start) * 1000)
            attempt_result = LawFetchAttempt(
                attempt_index=int(attempt_plan["attempt_index"]),
                query=str(attempt_plan["query"]),
                api_target=target.api_target,
                endpoint=endpoint,
                request_params_public=_public_params(params),
                lookup_status="success",
                elapsed_ms=elapsed_ms,
                hit_count=len(raw_items),
                normalized_items=normalized,
                selected_item=selected,
                source_refs=source_refs,
                raw_response_keys=raw_keys,
            )
            attempts.append(attempt_result)
            if attempt_result.hit_count > 0:
                chosen_attempt = attempt_result
                break
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            elapsed_ms = int((time.monotonic() - start) * 1000)
            error_message = f"{type(exc).__name__}: {exc}"
            error_messages.append(error_message)
            attempts.append(
                LawFetchAttempt(
                    attempt_index=int(attempt_plan["attempt_index"]),
                    query=str(attempt_plan["query"]),
                    api_target=target.api_target,
                    endpoint=endpoint,
                    request_params_public=_public_params(params),
                    lookup_status="error",
                    elapsed_ms=elapsed_ms,
                    hit_count=0,
                    error=error_message,
                )
            )
            continue

    if chosen_attempt is None:
        # Prefer the last successful no-hit attempt for transparent reporting.
        successful_attempts = [attempt for attempt in attempts if attempt.lookup_status == "success"]
        chosen_attempt = successful_attempts[-1] if successful_attempts else attempts[-1]

    detail_result: dict[str, Any] | None = None
    if fetch_detail and chosen_attempt.selected_item:
        detail_result = fetch_law_detail(
            target,
            chosen_attempt.selected_item,
            oc=oc,
            timeout=timeout,
            max_detail_snippets=max_detail_snippets,
        ).to_dict()

    elapsed_all_ms = int((time.monotonic() - start_all) * 1000)
    final_status = "success" if chosen_attempt.lookup_status == "success" and chosen_attempt.hit_count > 0 else "no_hit"
    if chosen_attempt.lookup_status == "error" and not any(attempt.lookup_status == "success" for attempt in attempts):
        final_status = "error"

    return LawFetchResult(
        target_id=target.target_id,
        affiliate=target.affiliate,
        role_code=target.role_code,
        reference_name=target.reference_name,
        article_hint=target.article_hint,
        policy_connection=target.policy_connection,
        expected_use=list(target.expected_use),
        lookup_status=final_status,
        endpoint=chosen_attempt.endpoint,
        request_params_public=chosen_attempt.request_params_public,
        elapsed_ms=elapsed_all_ms,
        hit_count=chosen_attempt.hit_count,
        normalized_items=chosen_attempt.normalized_items,
        selected_item=chosen_attempt.selected_item,
        source_refs=chosen_attempt.source_refs,
        successful_query=chosen_attempt.query if chosen_attempt.hit_count > 0 else "",
        successful_attempt_index=chosen_attempt.attempt_index if chosen_attempt.hit_count > 0 else None,
        search_attempts=[attempt.to_dict() for attempt in attempts],
        detail_result=detail_result,
        error="; ".join(error_messages),
        raw_response_keys=chosen_attempt.raw_response_keys,
    )


def select_api_targets(affiliates: list[str] | None = None) -> list[LawTarget]:
    """Select API lookup targets by affiliate list."""
    if not affiliates:
        return get_api_lookup_targets()
    selected: list[LawTarget] = []
    for affiliate in affiliates:
        selected.extend(target for target in get_law_targets_for_affiliate(affiliate) if target.api_lookup)
    seen: set[str] = set()
    out: list[LawTarget] = []
    for target in selected:
        if target.target_id not in seen:
            out.append(target)
            seen.add(target.target_id)
    return out


def build_manual_reference_payload(affiliates: list[str] | None = None) -> list[dict[str, Any]]:
    """Return non-law-API reference targets to keep with law results."""
    if affiliates:
        targets: list[LawTarget] = []
        for affiliate in affiliates:
            targets.extend(target for target in get_law_targets_for_affiliate(affiliate) if not target.api_lookup)
    else:
        targets = get_manual_reference_targets()
    return [target.to_dict() for target in targets]


def _mask_plan(plan: list[dict[str, Any]]) -> list[dict[str, Any]]:
    masked = json.loads(json.dumps(plan, ensure_ascii=False))
    for item in masked:
        params = item.get("search_params")
        if isinstance(params, dict):
            item["search_params"] = _public_params(params)
        for attempt in item.get("search_attempts", []) or []:
            params = attempt.get("search_params")
            if isinstance(params, dict):
                attempt["search_params"] = _public_params(params)
    return masked


def build_dry_run_result(
    *,
    company_dir: str,
    company: str,
    field: str,
    oc: str | None,
    affiliates: list[str] | None,
) -> dict[str, Any]:
    """Build a dry-run result without network requests."""
    targets = select_api_targets(affiliates)
    query_plan = build_law_api_query_plan(oc)
    allowed_ids = {target.target_id for target in targets}
    filtered_plan = [item for item in query_plan if item.get("target_id") in allowed_ids]
    return {
        "agent": AGENT_NAME,
        "agent_display_name": DISPLAY_NAME,
        "law_api_client_version": LAW_API_CLIENT_VERSION,
        "law_target_version": LAW_TARGET_VERSION,
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "generated_at": _now(),
        "api_key_env": LAW_OPEN_API_OC_ENV,
        "api_key_present": bool(oc),
        "oc_masked": mask_oc(oc),
        "network_mode": "dry_run",
        "law_api_results": {
            "query_plan": _mask_plan(filtered_plan),
            "fetched_targets": [],
            "manual_reference_targets": build_manual_reference_payload(affiliates),
            "note": "dry_run=True이므로 실제 법률 API 호출은 수행하지 않았다.",
        },
        "auditor_handoff": {
            "auditor_stage": "Step 3. Policy/Affiliate Fit",
            "final_decision_allowed": False,
            "usage": "법령/API 조회 계획 또는 결과를 정책 정합성 확인 근거로만 사용한다.",
        },
        "output_files": {},
    }


def _build_detail_completion_summary(fetched: Sequence[Mapping[str, Any]], *, fetch_detail: bool) -> dict[str, Any]:
    detail_results = [_as_dict(item.get("detail_result")) for item in fetched if _as_dict(item.get("detail_result"))]
    with_snippets = [item for item in detail_results if item.get("detail_snippets")]
    empty = [item for item in detail_results if item.get("lookup_status") == "success" and not item.get("detail_snippets")]
    errors = [item for item in detail_results if item.get("lookup_status") == "error"]
    skipped = [item for item in detail_results if item.get("lookup_status") == "skipped"]
    target_status = []
    for fetched_item in fetched:
        detail = _as_dict(fetched_item.get("detail_result"))
        target_status.append(
            {
                "target_id": fetched_item.get("target_id"),
                "affiliate": fetched_item.get("affiliate"),
                "reference_name": fetched_item.get("reference_name"),
                "lookup_status": fetched_item.get("lookup_status"),
                "detail_lookup_status": detail.get("lookup_status", "not_requested" if not fetch_detail else "missing"),
                "snippet_status": detail.get("snippet_status", "not_requested" if not fetch_detail else "missing"),
                "snippet_count": len(_as_list(detail.get("detail_snippets"))),
                "source_text_type": detail.get("source_text_type", ""),
                "error": detail.get("error", ""),
            }
        )
    return {
        "detail_lookup_enabled": fetch_detail,
        "target_count": len(fetched),
        "detail_result_count": len(detail_results),
        "detail_with_snippets_count": len(with_snippets),
        "detail_empty_snippet_count": len(empty),
        "detail_error_count": len(errors),
        "detail_skipped_count": len(skipped),
        "completion_status": "detail_snippets_available" if with_snippets else ("detail_lookup_not_requested" if not fetch_detail else "detail_lookup_completed_without_matching_snippets"),
        "target_status": target_status,
        "note": "검색 성공과 조문/본문 snippet 추출 성공을 분리하여 기록한다.",
    }


def fetch_law_api_results(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    oc: str | None = None,
    affiliates: list[str] | None = None,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    max_items: int = DEFAULT_MAX_ITEMS_PER_TARGET,
    dry_run: bool = False,
    no_network: bool = False,
    fetch_detail: bool = False,
    max_detail_snippets: int = DEFAULT_MAX_DETAIL_SNIPPETS,
) -> dict[str, Any]:
    """Fetch configured law API targets and build a pipeline payload."""
    oc_value = oc or os.getenv(LAW_OPEN_API_OC_ENV)

    if dry_run or no_network:
        result = build_dry_run_result(
            company_dir=company_dir,
            company=company,
            field=field,
            oc=oc_value,
            affiliates=affiliates,
        )
        result["network_mode"] = "no_network" if no_network else "dry_run"
        return result

    if not oc_value:
        raise RuntimeError(
            f"{LAW_OPEN_API_OC_ENV} is required for law API lookup. "
            "Set it as an environment variable or run with dry_run=True."
        )

    targets = select_api_targets(affiliates)
    fetched = [
        fetch_one_law_target(
            target,
            oc=oc_value,
            timeout=timeout,
            max_items=max_items,
            fetch_detail=fetch_detail,
            max_detail_snippets=max_detail_snippets,
        ).to_dict()
        for target in targets
    ]

    return {
        "agent": AGENT_NAME,
        "agent_display_name": DISPLAY_NAME,
        "law_api_client_version": LAW_API_CLIENT_VERSION,
        "law_target_version": LAW_TARGET_VERSION,
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "generated_at": _now(),
        "api_key_env": LAW_OPEN_API_OC_ENV,
        "api_key_present": True,
        "oc_masked": mask_oc(oc_value),
        "network_mode": "live",
        "law_api_results": {
            "fetched_targets": fetched,
            "manual_reference_targets": build_manual_reference_payload(affiliates),
            "success_count": sum(1 for item in fetched if item.get("lookup_status") == "success"),
            "no_hit_count": sum(1 for item in fetched if item.get("lookup_status") == "no_hit"),
            "error_count": sum(1 for item in fetched if item.get("lookup_status") == "error"),
            "detail_lookup_enabled": fetch_detail,
            "detail_completion_summary": _build_detail_completion_summary(fetched, fetch_detail=fetch_detail),
            "note": "이 결과는 법령 검색 metadata와 선택 조문/본문 snippet 추출 상태이며, 최종 승인/조건부/유보/부결 판단을 직접 수행하지 않는다.",
        },
        "auditor_handoff": {
            "auditor_stage": "Step 3. Policy/Affiliate Fit",
            "final_decision_allowed": False,
            "usage": "JB Business/Fit Agent와 Auditor가 계열사별 정책 정합성 후보 근거로 사용한다.",
        },
        "output_files": {},
    }


def save_law_api_results(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    oc: str | None = None,
    affiliates: list[str] | None = None,
    out_dir: str | None = None,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    max_items: int = DEFAULT_MAX_ITEMS_PER_TARGET,
    dry_run: bool = False,
    no_network: bool = False,
    fetch_detail: bool = False,
    max_detail_snippets: int = DEFAULT_MAX_DETAIL_SNIPPETS,
    write_files: bool = True,
) -> dict[str, Any]:
    """Fetch law API results and save them to jb_business/law_api_results.json."""
    payload = fetch_law_api_results(
        company_dir=company_dir,
        company=company,
        field=field,
        oc=oc,
        affiliates=affiliates,
        timeout=timeout,
        max_items=max_items,
        dry_run=dry_run,
        no_network=no_network,
        fetch_detail=fetch_detail,
        max_detail_snippets=max_detail_snippets,
    )

    if write_files:
        target_dir = _resolve_out_dir(company_dir, field=field, out_dir=out_dir)
        json_path = target_dir / "law_api_results.json"
        json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        payload["output_files"] = {"law_api_results_json": str(json_path)}
        json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return payload


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch law API targets for JB Business/Fit Agent.")
    parser.add_argument("--company-dir", required=True, help="Company directory key, e.g. nepes")
    parser.add_argument("--company", required=True, help="Display company name, e.g. 네패스")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--affiliates", default="", help="Comma-separated affiliate filter")
    parser.add_argument("--out-dir", help="Optional output directory")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_SECONDS)
    parser.add_argument("--max-items", type=int, default=DEFAULT_MAX_ITEMS_PER_TARGET)
    parser.add_argument("--dry-run", action="store_true", help="Build query plan without network calls")
    parser.add_argument("--no-network", action="store_true", help="Skip network and save query plan only")
    parser.add_argument("--fetch-detail", action="store_true", help="After a successful search, call lawService.do for compact detail snippets")
    parser.add_argument("--max-detail-snippets", type=int, default=DEFAULT_MAX_DETAIL_SNIPPETS)
    parser.add_argument("--no-write", action="store_true", help="Do not write law_api_results.json")
    parser.add_argument("--oc", help="Optional OC value. Prefer LAW_OPEN_API_OC environment variable.")
    args = parser.parse_args(argv)

    affiliates = _split_csv(args.affiliates)
    result = save_law_api_results(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        oc=args.oc,
        affiliates=affiliates or None,
        out_dir=args.out_dir,
        timeout=args.timeout,
        max_items=args.max_items,
        dry_run=args.dry_run,
        no_network=args.no_network,
        fetch_detail=args.fetch_detail,
        max_detail_snippets=args.max_detail_snippets,
        write_files=not args.no_write,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "AGENT_NAME",
    "DEFAULT_MAX_DETAIL_SNIPPETS",
    "DEFAULT_MAX_ITEMS_PER_TARGET",
    "DEFAULT_TIMEOUT_SECONDS",
    "DISPLAY_NAME",
    "LAW_API_CLIENT_VERSION",
    "LawDetailResult",
    "LawFetchAttempt",
    "LawFetchResult",
    "NormalizedLawItem",
    "fetch_law_api_results",
    "fetch_law_detail",
    "fetch_one_law_target",
    "main",
    "mask_oc",
    "normalize_law_item",
    "save_law_api_results",
    "select_api_targets",
]
