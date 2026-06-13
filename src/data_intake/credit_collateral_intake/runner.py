# -*- coding: utf-8 -*-
from __future__ import annotations

"""Credit & Collateral Intake runner for latest JB pipeline.

Collects official disclosure note evidence from OpenDART regular reports:
- pledged/collateral assets, pledge/mortgage/guarantee
- contingent liabilities and commitments
- related-party guarantees / support clues

This module intentionally does not restore legacy company outputs.  It creates
fresh intake artifacts under ``data/<field>/<company>/credit_collateral/intake``.
"""

import argparse
import csv
import json
import os
import re
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any, Iterable, Sequence

try:
    import requests  # type: ignore
except Exception:  # pragma: no cover
    requests = None  # type: ignore

try:
    import pandas as pd  # type: ignore
except Exception:  # pragma: no cover
    pd = None  # type: ignore


def _bootstrap_src_path() -> Path:
    here = Path(__file__).resolve()
    for parent in [here, *here.parents]:
        if (parent / "src" / "common").exists():
            src = parent / "src"
            if str(src) not in sys.path:
                sys.path.insert(0, str(src))
            return parent
        if (parent / "common").exists() and parent.name == "src":
            if str(parent) not in sys.path:
                sys.path.insert(0, str(parent))
            return parent.parent
    cwd = Path.cwd()
    src = cwd / "src"
    if src.exists() and str(src) not in sys.path:
        sys.path.insert(0, str(src))
    return cwd

PROJECT_ROOT = _bootstrap_src_path()

try:
    from common.data_paths import DATA_DIR, field_dir, company_agent_dir, normalize_field_name
    from common.universe_targets import load_universe_targets
except Exception:  # pragma: no cover
    DATA_DIR = PROJECT_ROOT / "data"
    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")
    def field_dir(field: str | None = None, *, create: bool = True) -> Path:
        p = DATA_DIR / normalize_field_name(field or "반도체")
        if create: p.mkdir(parents=True, exist_ok=True)
        return p
    def company_agent_dir(value: Any, agent: str, *, create: bool = True) -> Path:
        p = field_dir("반도체", create=True) / str(value) / agent
        if create: p.mkdir(parents=True, exist_ok=True)
        return p
    def load_universe_targets(field: str = "반도체", **_: Any) -> list[Any]:
        return []

AGENT_NAME = "credit_collateral"
INTAKE_NAME = "credit_collateral_intake"
DISPLAY_NAME = "Credit & Collateral"
DEFAULT_FIELD = "반도체"
DEFAULT_YEARS = [2021, 2022, 2023, 2024, 2025, 2026]
DEFAULT_REPORT_TYPES = ["A001", "A002", "A003"]  # annual, half-year, quarterly
REPORT_TYPE_LABELS = {"A001": "사업보고서", "A002": "반기보고서", "A003": "분기보고서"}
DECISION_SCOPE = "credit_collateral_intake_evidence_only__approval_labels_reserved_for_auditor_and_chair"
DATA_OWNERSHIP = [
    "DART 정기보고서 주석의 담보제공자산/질권/저당 관련 원문",
    "우발채무·약정사항·미사용 여신한도·지급보증 관련 원문",
    "특수관계자 보증·지원 가능성 원문 및 금액 후보",
]

NOTE_KEYWORDS: dict[str, list[str]] = {
    "collateral": ["담보제공자산", "담보제공", "담보권", "담보물", "질권", "저당", "저당권", "담보"],
    "contingent_commitment": ["우발부채 및 약정사항", "우발부채", "우발채무", "우발", "약정사항", "약정", "미사용 여신", "미사용약정", "지급보증", "소송", "계류"],
    "related_party_guarantee": ["특수관계자 거래", "특수관계자거래", "특수관계자", "관계기업", "종속회사", "지배기업", "대주주", "보증제공", "지급보증"],
}
AMOUNT_CONTEXT_TERMS = ["담보", "질권", "저당", "보증", "지급보증", "우발", "약정", "미사용", "여신", "소송", "충당부채"]
ZERO_EXPOSURE_TERMS = [
    "지급보증한 금액은 없습니다", "지급보증한 금액이 없습니다", "지급보증한 내역은 없습니다",
    "우발부채는 없습니다", "우발채무는 없습니다", "담보제공자산은 없습니다", "담보제공 내역은 없습니다",
    "약정사항은 없습니다", "해당사항 없습니다", "해당사항이 없습니다",
]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _today_compact() -> str:
    return datetime.now().strftime("%Y%m%d")


def _env_api_key() -> str:
    return (
        os.getenv("DART_API_KEY")
        or os.getenv("OPEN_DART_API_KEY")
        or os.getenv("OPENDART_API_KEY")
        or os.getenv("OPEN_DART_CRTFC_KEY")
        or ""
    ).strip()


def _rel(path: Path | str | None) -> str:
    if not path:
        return ""
    p = Path(path)
    try:
        return str(p.resolve().relative_to(PROJECT_ROOT.resolve())).replace("\\", "/")
    except Exception:
        return str(path).replace("\\", "/")


def _read_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_csv(path: Path, rows: list[dict[str, Any]], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in columns})


def _print_tail_csv(label: str, path: Path, max_rows: int = 5) -> None:
    print(f"[{label}] 저장 완료: {path}")
    if pd is None:
        return
    try:
        df = pd.read_csv(path, encoding="utf-8-sig")
        print(df.tail(max_rows))
        print(f"[{min(len(df), max_rows)} rows x {len(df.columns)} columns]")
    except Exception as exc:
        print(f"[{label}] preview 생략: {exc}")


def _load_dotenv_if_exists() -> None:
    try:
        from dotenv import load_dotenv  # type: ignore
        load_dotenv(PROJECT_ROOT / ".env")
    except Exception:
        pass


def _corp_codes_csv_candidates() -> list[Path]:
    return [
        DATA_DIR / "_global_common" / "corp_codes.csv",
        PROJECT_ROOT / "data" / "_global_common" / "corp_codes.csv",
    ]


def _lookup_corp_code(stock_code: str = "", company: str = "") -> str:
    code = str(stock_code or "").strip().zfill(6) if str(stock_code or "").strip() else ""
    name = str(company or "").strip()
    for path in _corp_codes_csv_candidates():
        if not path.exists():
            continue
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    row_stock = str(row.get("stock_code") or "").strip().zfill(6)
                    row_name = str(row.get("corp_name") or "").strip()
                    if code and row_stock == code:
                        return str(row.get("corp_code") or "").strip()
                    if name and row_name == name:
                        return str(row.get("corp_code") or "").strip()
        except Exception:
            continue
    return ""


def _resolve_stock_code(company_dir: str, company: str, stock_code: str | None = None) -> str:
    raw = str(stock_code or "").strip()
    if raw:
        return raw.zfill(6) if raw.isdigit() else raw
    try:
        targets = load_universe_targets(DEFAULT_FIELD, strict_count=None)
        keys = {str(company_dir).lower(), str(company), str(company_dir), str(company).lower()}
        for t in targets:
            if str(getattr(t, "company_dir", "")).lower() in keys or str(getattr(t, "company", "")) in keys:
                ticker = str(getattr(t, "ticker", "") or "").strip()
                return ticker.zfill(6) if ticker.isdigit() else ticker
    except Exception:
        pass
    return ""


def _find_router_context(field: str, company_dir: str, company: str = "") -> tuple[str, dict[str, Any]]:
    fd = field_dir(field, create=True)
    candidate_roots = []
    for key in [company_dir, company]:
        if key and key not in candidate_roots:
            candidate_roots.append(key)
    candidates: list[Path] = []
    for root in candidate_roots:
        candidates.extend([
            fd / root / "jb_affiliate_router" / "jb_affiliate_routing_context.json",
            fd / root / "jb_business" / "jb_affiliate_routing_context.json",
        ])
    # Also follow latest path helper behavior, which may map slugs to Korean output folders.
    try:
        for root in candidate_roots:
            base = company_agent_dir(root, "jb_affiliate_router", create=False)
            candidates.append(base / "jb_affiliate_routing_context.json")
            candidates.append(base.parent / "jb_business" / "jb_affiliate_routing_context.json")
    except Exception:
        pass
    for p in candidates:
        if p.exists():
            return _rel(p), _read_json(p)
    return "", {}


def _router_bridge(field: str, company_dir: str, company: str = "") -> dict[str, Any]:
    path, ctx = _find_router_context(field, company_dir, company)
    if not ctx:
        return {
            "bridge_version": "credit_collateral_router_bridge_v1.0",
            "upstream_router_status": "MISSING",
            "upstream_router_path": "",
            "required_credit_collateral_evidence_focus": [
                "담보제공자산/질권/저당/보증",
                "우발채무/약정사항/미사용 여신한도",
                "특수관계자 보증/지원 가능성",
            ],
        }
    role = ctx.get("primary_role") or ctx.get("upstream_deal_role_dma", {}).get("primary_role") or ""
    return {
        "bridge_version": "credit_collateral_router_bridge_v1.0",
        "upstream_router_status": "FOUND",
        "upstream_router_path": path,
        "primary_role": role,
        "primary_affiliates": ctx.get("primary_affiliates") or ctx.get("primary_affiliate_candidates") or [],
        "secondary_affiliates": ctx.get("secondary_affiliates") or [],
        "group_coordinators": ctx.get("group_coordinators") or ["JB금융지주"],
        "credit_collateral_relevance": {
            "R1_BANK_CREDIT_SCREENING": "bank_credit_core_evidence",
            "R2_FACILITY_LEASING_FINANCE": "facility_leasing_collateral_recovery_evidence",
            "R5_CUSTOMER_CONTRACT_SCF": "scf_supporting_credit_enhancement_evidence",
        }.get(str(role), "supporting_credit_risk_evidence"),
        "required_credit_collateral_evidence_focus": [
            "담보제공자산/질권/저당/보증",
            "우발채무/약정사항/미사용 여신한도",
            "특수관계자 보증/지원 가능성",
        ],
        "auditor_handoff": "Credit & Collateral Intake는 증거 수집 단계이며 승인/부결 판단은 Auditor/Chair에서 수행한다.",
    }


def _clean_text(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("&cr;", " ").replace("&nbsp;", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _extract_context(clean: str, keywords: Iterable[str], *, before: int = 400, after: int = 2400) -> tuple[str, str]:
    for kw in keywords:
        idx = clean.find(kw)
        if idx >= 0:
            s = max(0, idx - before)
            e = min(len(clean), idx + after)
            return clean[s:e].strip(), kw
    return "", ""


def _amount_candidates(text: str, note_type: str, company: str, year: int, report_type: str, rcept_no: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not text:
        return rows
    for m in re.finditer(r"(?P<num>\d{1,3}(?:,\d{3})+|\d{4,})(?:\s*)(?P<unit>백만원|천원|억원|원)?", text):
        start = max(0, m.start() - 80)
        end = min(len(text), m.end() + 80)
        context = text[start:end]
        if not any(term in context for term in AMOUNT_CONTEXT_TERMS):
            continue
        raw_num = m.group("num")
        try:
            value = int(raw_num.replace(",", ""))
        except Exception:
            continue
        unit = m.group("unit") or "원문단위미확인"
        rows.append({
            "company": company,
            "year": year,
            "report_type": report_type,
            "rcept_no": rcept_no,
            "note_type": note_type,
            "raw_amount": raw_num,
            "unit": unit,
            "numeric_value_raw_unit": value,
            "context_excerpt": context.strip()[:260],
            "source": "opendart_document_xml_note_text",
        })
        if len(rows) >= 20:
            break
    return rows


def _download_document_text(api_key: str, rcept_no: str) -> str:
    if requests is None:
        raise RuntimeError("requests 패키지를 사용할 수 없습니다")
    r = requests.get(
        "https://opendart.fss.or.kr/api/document.xml",
        params={"crtfc_key": api_key, "rcept_no": rcept_no},
        timeout=35,
    )
    if r.status_code != 200:
        raise RuntimeError(f"document.xml HTTP {r.status_code}")
    content = r.content
    # DART returns zip for normal success. If error XML is returned, decode it.
    if not zipfile.is_zipfile(BytesIO(content)):
        for enc in ("utf-8", "cp949", "euc-kr"):
            try:
                txt = content.decode(enc)
                break
            except Exception:
                txt = ""
        raise RuntimeError(f"document.xml non-zip response: {txt[:160]}")
    with zipfile.ZipFile(BytesIO(content)) as zf:
        xml_files = sorted(
            [n for n in zf.namelist() if n.lower().endswith(".xml")],
            key=lambda n: zf.getinfo(n).file_size,
            reverse=True,
        )
        if not xml_files:
            raise RuntimeError("document.xml zip 안에 XML 없음")
        raw = zf.read(xml_files[0])
        for enc in ("utf-8", "cp949", "euc-kr"):
            try:
                return raw.decode(enc)
            except UnicodeDecodeError:
                continue
    raise RuntimeError("XML decode 실패")


def _list_reports(api_key: str, corp_code: str, year: int, report_type: str) -> list[dict[str, Any]]:
    if requests is None:
        raise RuntimeError("requests 패키지를 사용할 수 없습니다")
    r = requests.get(
        "https://opendart.fss.or.kr/api/list.json",
        params={
            "crtfc_key": api_key,
            "corp_code": corp_code,
            "bgn_de": f"{year}0101",
            "end_de": f"{year}1231",
            "pblntf_ty": "A",
            "pblntf_detail_ty": report_type,
            "page_count": 100,
        },
        timeout=15,
    )
    data = r.json()
    if data.get("status") != "000":
        return []
    items = data.get("list") or []
    if not isinstance(items, list):
        return []
    return items


def _collect_one_report(api_key: str, company: str, corp_code: str, stock_code: str, year: int, report_type: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    event_rows: list[dict[str, Any]] = []
    amount_rows: list[dict[str, Any]] = []
    warnings: list[str] = []
    reports = _list_reports(api_key, corp_code, year, report_type)
    if not reports:
        warnings.append(f"{year} {report_type}: report not found")
        return event_rows, amount_rows, warnings
    # Use the latest receipt for the report type/year.
    reports = sorted(reports, key=lambda x: str(x.get("rcept_dt") or ""))
    item = reports[-1]
    rcept_no = str(item.get("rcept_no") or "")
    report_nm = str(item.get("report_nm") or REPORT_TYPE_LABELS.get(report_type, report_type))
    try:
        raw_text = _download_document_text(api_key, rcept_no)
        clean = _clean_text(raw_text)
    except Exception as exc:
        warnings.append(f"{year} {report_type} {rcept_no}: document download failed: {exc}")
        return event_rows, amount_rows, warnings

    for note_type, keywords in NOTE_KEYWORDS.items():
        snippet, matched_keyword = _extract_context(clean, keywords)
        zero_flag = any(term in snippet for term in ZERO_EXPOSURE_TERMS) if snippet else False
        found = bool(snippet)
        event_rows.append({
            "company": company,
            "stock_code": stock_code,
            "corp_code": corp_code,
            "year": year,
            "report_type": report_type,
            "report_label": REPORT_TYPE_LABELS.get(report_type, report_type),
            "report_name": report_nm,
            "rcept_no": rcept_no,
            "note_type": note_type,
            "matched_keyword": matched_keyword,
            "note_found": "Y" if found else "N",
            "zero_exposure_sentence_found": "Y" if zero_flag else "N",
            "excerpt": snippet[:3000] if snippet else "NOTE_NOT_FOUND",
            "source": "opendart_document_xml_note_text",
            "collected_at": _now(),
        })
        amount_rows.extend(_amount_candidates(snippet, note_type, company, year, report_type, rcept_no))
    return event_rows, amount_rows, warnings


def _placeholder_rows(company: str, stock_code: str, corp_code: str, years: list[int], report_types: list[str], reason: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    events: list[dict[str, Any]] = []
    for year in years:
        for rt in report_types:
            for nt in NOTE_KEYWORDS:
                events.append({
                    "company": company,
                    "stock_code": stock_code,
                    "corp_code": corp_code,
                    "year": year,
                    "report_type": rt,
                    "report_label": REPORT_TYPE_LABELS.get(rt, rt),
                    "report_name": "NETWORK_SKIPPED",
                    "rcept_no": "",
                    "note_type": nt,
                    "matched_keyword": "",
                    "note_found": "N",
                    "zero_exposure_sentence_found": "N",
                    "excerpt": reason,
                    "source": "network_disabled_placeholder",
                    "collected_at": _now(),
                })
    return events, []


def _summarize_events(events: list[dict[str, Any]], amount_rows: list[dict[str, Any]], warnings: list[str]) -> dict[str, Any]:
    total = len(events)
    found = sum(1 for r in events if r.get("note_found") == "Y")
    by_note: dict[str, dict[str, int]] = {}
    for r in events:
        nt = str(r.get("note_type") or "unknown")
        by_note.setdefault(nt, {"attempted": 0, "found": 0})
        by_note[nt]["attempted"] += 1
        if r.get("note_found") == "Y":
            by_note[nt]["found"] += 1
    return {
        "event_rows": total,
        "note_found_rows": found,
        "coverage_ratio": round(found / total, 4) if total else 0.0,
        "amount_candidate_rows": len(amount_rows),
        "warning_count": len(warnings),
        "by_note_type": by_note,
        "warnings": warnings[:100],
    }


def run_credit_collateral_intake(
    *,
    company_dir: str,
    company: str,
    field: str = DEFAULT_FIELD,
    stock_code: str | None = None,
    years: list[int] | None = None,
    report_types: list[str] | None = None,
    skip_network: bool = False,
    **_: Any,
) -> dict[str, Any]:
    _load_dotenv_if_exists()
    field = normalize_field_name(field, DEFAULT_FIELD)
    years = years or list(DEFAULT_YEARS)
    report_types = report_types or list(DEFAULT_REPORT_TYPES)
    stock_code = _resolve_stock_code(company_dir, company, stock_code)
    corp_code = _lookup_corp_code(stock_code, company)
    api_key = _env_api_key()
    out_dir = company_agent_dir(company_dir, AGENT_NAME, create=True) / "intake"
    out_dir.mkdir(parents=True, exist_ok=True)

    router_bridge = _router_bridge(field, company_dir, company)
    print(f"[Credit & Collateral Intake] 시작: {company} ({stock_code or 'NO_STOCK_CODE'}) / {company_dir}")
    print(f"[Credit & Collateral Intake] upstream router: {router_bridge.get('upstream_router_status')} / {router_bridge.get('upstream_router_path', '')}")
    print(f"[Credit & Collateral Intake] output_dir={out_dir.parent}")
    print(f"[Credit & Collateral Intake] years={years}, report_types={report_types}, skip_network={skip_network}")

    warnings: list[str] = []
    if not stock_code:
        warnings.append("stock_code unresolved")
    if not corp_code:
        warnings.append(f"corp_code unresolved: stock_code={stock_code}")

    if skip_network or not api_key or not corp_code:
        reason = "SKIP_NETWORK" if skip_network else ("DART_API_KEY_NOT_FOUND" if not api_key else "CORP_CODE_NOT_FOUND")
        events, amount_rows = _placeholder_rows(company, stock_code or "", corp_code or "", years, report_types, reason)
        status = "SKIPPED_NETWORK_DISABLED" if reason == "SKIP_NETWORK" else "WARN_NO_DART_COLLECTION"
    else:
        print(f"[credit-collateral] DART 수집 시작: corp_code={corp_code}")
        events = []
        amount_rows = []
        for year in years:
            for rt in report_types:
                ev, am, ww = _collect_one_report(api_key, company, corp_code, stock_code or "", year, rt)
                events.extend(ev)
                amount_rows.extend(am)
                warnings.extend(ww)
        status = "OK" if events and any(r.get("note_found") == "Y" for r in events) else "PARTIAL"

    event_cols = [
        "company", "stock_code", "corp_code", "year", "report_type", "report_label", "report_name", "rcept_no",
        "note_type", "matched_keyword", "note_found", "zero_exposure_sentence_found", "excerpt", "source", "collected_at",
    ]
    amount_cols = [
        "company", "year", "report_type", "rcept_no", "note_type", "raw_amount", "unit", "numeric_value_raw_unit", "context_excerpt", "source",
    ]
    source_map = {
        "source_policy_version": "credit_collateral_intake_official_sources_v1.0",
        "official_sources": [
            {"name": "OpenDART", "usage": "정기보고서 목록 및 본문 XML 수집", "api": ["list.json", "document.xml"]},
            {"name": "DART corp code reference", "usage": "종목코드-고유번호 매핑", "path": "data/_global_common/corp_codes.csv"},
        ],
        "report_types": {rt: REPORT_TYPE_LABELS.get(rt, rt) for rt in report_types},
        "note_types": NOTE_KEYWORDS,
        "decision_scope": DECISION_SCOPE,
    }
    summary = _summarize_events(events, amount_rows, warnings)
    raw = {
        "company": company,
        "company_dir": company_dir,
        "field": field,
        "stock_code": stock_code,
        "corp_code": corp_code,
        "status": status,
        "years": years,
        "report_types": report_types,
        "summary": summary,
        "events": events,
        "amount_candidates": amount_rows,
        "warnings": warnings,
    }

    events_path = out_dir / "credit_collateral_source_events.csv"
    amounts_path = out_dir / "credit_collateral_amount_candidates.csv"
    source_map_path = out_dir / "credit_collateral_source_map.json"
    raw_path = out_dir / "credit_collateral_raw.json"
    manifest_path = out_dir / "credit_collateral_intake_manifest.json"

    _write_csv(events_path, events, event_cols)
    _print_tail_csv("credit-collateral-events", events_path)
    _write_csv(amounts_path, amount_rows, amount_cols)
    _print_tail_csv("credit-collateral-amounts", amounts_path)
    _write_json(source_map_path, source_map)
    _write_json(raw_path, raw)

    manifest = {
        "agent": AGENT_NAME,
        "intake": INTAKE_NAME,
        "display_name": DISPLAY_NAME,
        "status": status,
        "created_at": _now(),
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "stock_code": stock_code,
        "corp_code": corp_code,
        "years": years,
        "report_types": report_types,
        "data_ownership": DATA_OWNERSHIP,
        "collection_mode": "opendart_document_xml" if not skip_network else "skip_network_placeholder",
        "upstream_jb_affiliate_router": router_bridge,
        "credit_collateral_router_bridge": router_bridge,
        "decision_label_scope": DECISION_SCOPE,
        "source_policy": source_map,
        "counts": {
            "source_event_rows": len(events),
            "note_found_rows": summary.get("note_found_rows", 0),
            "amount_candidate_rows": len(amount_rows),
            "warning_count": len(warnings),
        },
        "normalized": {
            "coverage_ratio": summary.get("coverage_ratio", 0.0),
            "by_note_type": summary.get("by_note_type", {}),
            "warnings": warnings[:50],
        },
        "validation_issues": warnings[:50],
        "output_files": {
            "manifest_json": _rel(manifest_path),
            "raw_json": _rel(raw_path),
            "source_events_csv": _rel(events_path),
            "amount_candidates_csv": _rel(amounts_path),
            "source_map_json": _rel(source_map_path),
        },
    }
    _write_json(manifest_path, manifest)
    print(f"[Credit & Collateral Intake] manifest 저장: {manifest_path}")
    print(f"[Credit & Collateral Intake] status: {status}")
    return manifest


def run_intake(*, company_dir: str, company: str, field: str = DEFAULT_FIELD, **kwargs: Any) -> dict[str, Any]:
    return run_credit_collateral_intake(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Credit & Collateral Intake for one company.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default=DEFAULT_FIELD)
    parser.add_argument("--stock", dest="stock_code", default=None)
    parser.add_argument("--years", type=int, nargs="+", default=list(DEFAULT_YEARS))
    parser.add_argument("--report-types", nargs="+", default=list(DEFAULT_REPORT_TYPES))
    parser.add_argument("--skip-network", action="store_true")
    args = parser.parse_args(argv)
    run_credit_collateral_intake(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        stock_code=args.stock_code,
        years=args.years,
        report_types=args.report_types,
        skip_network=args.skip_network,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
