# -*- coding: utf-8 -*-
from __future__ import annotations

"""Bridge Risk Agent packet into JB Business asset-management fit.

This module is a deterministic post-processing bridge. It does not recollect
Risk data and does not make final approval/rejection decisions. It reads the
already-created Risk Agent packet and injects a compact, Auditor-readable
``asset_management_risk_bridge`` into the JB Business packet so that JB자산운용
portfolio-fit can consider market integrity and disclosure/compliance risk
alongside Liquidity and Valuation.
"""

import csv
import json
import math
import re
from pathlib import Path
from typing import Any, Mapping

try:
    from common.data_paths import (
        DATA_DIR,
        KNOWN_COMPANY_DIR_TO_NAME,
        company_name,
        company_slug,
        normalize_field_name,
        safe_name,
    )
    from common.output_paths import rel_project_path
except Exception:  # pragma: no cover
    DATA_DIR = Path.cwd() / "data"
    KNOWN_COMPANY_DIR_TO_NAME: dict[str, str] = {}

    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")

    def safe_name(value: Any, default: str = "output") -> str:
        text = str(value or default or "output").replace("/", "_").replace("\\", "_")
        return text or default

    def company_slug(value: Any, default: str | None = None) -> str:
        return safe_name(value or default or "company")

    def company_name(value: Any) -> str:
        return safe_name(value or "company")

    def rel_project_path(path: Path) -> str:
        try:
            return str(path.resolve().relative_to(Path.cwd().resolve()))
        except Exception:
            return str(path)

try:
    from .schemas import CONDITIONAL_CANDIDATE, REJECT_CANDIDATE, SUPPLEMENT_REQUEST_CANDIDATE, candidate_label_ko
except Exception:  # pragma: no cover
    CONDITIONAL_CANDIDATE = "conditional_candidate"
    SUPPLEMENT_REQUEST_CANDIDATE = "supplement_request_candidate"
    REJECT_CANDIDATE = "reject_candidate"

    def candidate_label_ko(value: str) -> str:
        return {
            CONDITIONAL_CANDIDATE: "조건부 승인 후보",
            SUPPLEMENT_REQUEST_CANDIDATE: "유보·보완요청 후보",
            REJECT_CANDIDATE: "부결 후보",
        }.get(value, value)

BRIDGE_METRIC_NAME = "asset_management_risk_bridge"

ASSET_MANAGEMENT_RISK_METRICS: tuple[str, ...] = (
    "trading_halt_warning",
    "unfaithful_disclosure",
    "audit_opinion",
    "going_concern",
    "litigation",
    "sanction",
    "restatement_correction_events",
    "internal_control_weakness_events",
)

METRIC_INTERPRETATION: dict[str, str] = {
    "trading_halt_warning": "거래정지·관리종목·투자주의/경고/위험은 포트폴리오 편입 가능성의 직접 제약 신호다.",
    "unfaithful_disclosure": "불성실공시는 공시 신뢰성과 시장무결성 측면에서 자산운용 편입 제약 또는 보완검토 사유다.",
    "audit_opinion": "감사의견은 재무보고 신뢰성의 hard-gate 성격을 가지며, 비적정·의견거절 등은 편입 부적합 신호다.",
    "going_concern": "계속기업 불확실성은 투자대상 존속가능성과 환매·회수 리스크 관점의 핵심 위험 신호다.",
    "litigation": "소송·분쟁·횡령·배임은 평판·법적 손실·거래정지 가능성과 연결되는 포트폴리오 리스크다.",
    "sanction": "제재·과징금·영업정지는 규제·준법 리스크 및 포트폴리오 편입 제한 검토 대상이다.",
    "restatement_correction_events": "정정공시·재작성은 정보품질과 reporting credibility 저하 가능성을 나타내는 보조 리스크다.",
    "internal_control_weakness_events": "내부회계관리제도 실제 취약점은 내부통제·정보품질·재무보고 신뢰성 점검 대상이다.",
}


def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    return data if isinstance(data, dict) else {}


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


def _str_list(value: Any) -> list[str]:
    result: list[str] = []
    for item in _as_list(value):
        text = str(item or "").strip()
        if text and text not in result:
            result.append(text)
    return result


def _to_float(value: Any, default: float | None = None) -> float | None:
    if value is None or value == "":
        return default
    try:
        number = float(value)
    except Exception:
        return default
    if math.isnan(number) or math.isinf(number):
        return default
    return number


def _to_int(value: Any, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(float(value))
    except Exception:
        return default


def _decode_escaped_name(value: str) -> str:
    return re.sub(r"#U([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), str(value or ""))


def _encode_escaped_name(value: str) -> str:
    out = []
    for ch in str(value or ""):
        if "\uac00" <= ch <= "\ud7a3" or ord(ch) > 127:
            out.append(f"#U{ord(ch):04x}")
        else:
            out.append(ch)
    return "".join(out)


RISK_COMPANY_ALIASES: dict[str, tuple[str, ...]] = {
    "DB하이텍": ("dbhitek", "db_hitek", "000990"),
    "LX세미콘": ("lxsemicon", "lx_semicon", "108320"),
    "SFA반도체": ("sfa_semicon", "036540"),
    "가온칩스": ("gaochips", "gaonchips", "399720"),
    "네패스": ("nepes", "033640"),
    "넥스틴": ("nextin", "348210"),
    "덕산네오룩스": ("duksan_neolux", "duksan_neoluxes", "213420"),
    "덕산테코피아": ("duksan", "duksan_tekopia", "317330"),
    "동진쎄미켐": ("dongjin_semichem", "005290"),
    "두산테스나": ("doosan_tesna", "131970"),
    "디티앤씨": ("dtnc", "dtc", "187220"),
    "리노공업": ("leeno", "058470"),
    "미코": ("mico", "059090"),
    "솔브레인": ("soulbrain", "357780"),
    "앤씨앤": ("ncn", "ncand", "092600"),
    "어보브반도체": ("abov", "102120"),
    "에스티아이": ("sti", "039440"),
    "엘티씨": ("ltc", "170920"),
    "원익IPS": ("wonik_ips", "240810"),
    "원익머트리얼즈": ("wonik_materials", "104830"),
    "월덱스": ("woldex", "101160"),
    "ISC": ("isc", "095340"),
    "유진테크": ("eugene_tech", "084370"),
    "이엔에프테크놀로지": ("enf_tech", "102710"),
    "제주반도체": ("jeju_semicon", "080220"),
    "코아시아": ("coasia", "045970"),
    "테스": ("tes", "095610"),
    "GST": ("gst", "083450"),
    "텔레칩스": ("telechips", "054450"),
    "티씨케이": ("tck", "064760"),
    "피에스케이": ("psk", "319660"),
    "한미반도체": ("hanmi", "042700"),
    "한솔케미칼": ("hansol", "014680"),
}


def _read_corp_code_tokens(company_dir: str, company: str, field: str = "반도체") -> set[str]:
    names = {str(company_dir or "").strip(), str(company or "").strip()}
    tokens: set[str] = set()
    csv_candidates: list[Path] = [
        DATA_DIR / "_global_common" / "corp_codes.csv",
    ]
    for root in _field_dir_candidates(field):
        csv_candidates.extend([
            root / "_sector_common" / "corp_codes.csv",
            root / "_sector_common" / "universe" / "semiconductor_universe.csv",
        ])
    for path in csv_candidates:
        if not path.exists():
            continue
        for row in _read_csv_rows(path):
            row_values = {str(v or "").strip() for v in row.values()}
            if names & row_values:
                for key in ("stock_code", "ticker", "종목코드", "corp_code", "corp_name", "company", "company_dir", "slug"):
                    value = str(row.get(key) or "").strip()
                    if value:
                        tokens.add(value)
    return tokens


def _matching_tokens(company_dir: str, company: str, field: str = "반도체") -> set[str]:
    base = {
        str(company_dir or "").strip(),
        str(company or "").strip(),
        company_slug(company_dir),
        company_slug(company),
        company_name(company_dir),
        company_name(company),
    }
    for name in list(base):
        base.add(_decode_escaped_name(name))
        base.add(_encode_escaped_name(name))
        for alias in RISK_COMPANY_ALIASES.get(_decode_escaped_name(name), ()):  # Korean display-name aliases
            base.add(str(alias))
    base.update(_read_corp_code_tokens(company_dir, company, field))
    return {t for t in base if t}


def _payload_match_keys(payload: Mapping[str, Any], path: Path) -> set[str]:
    keys = {
        str(payload.get("company_dir") or "").strip(),
        str(payload.get("company") or payload.get("company_name") or "").strip(),
        str(payload.get("ticker") or payload.get("stock_code") or "").strip(),
        _decode_escaped_name(path.parent.parent.name),
        path.parent.parent.name,
        path.stem.replace("_risk_agent_packet", ""),
        path.stem.replace("_risk_packet", ""),
    }
    c = _as_dict(payload.get("company"))
    keys.update({
        str(c.get("name") or "").strip(),
        str(c.get("company_dir") or "").strip(),
        str(c.get("stock_code") or c.get("ticker") or "").strip(),
    })
    return {k for k in keys if k}




def _flatten_payload_strings(value: Any, limit: int = 300) -> set[str]:
    """Collect string-like identifiers from a nested Risk payload for fuzzy matching.

    Risk Agent packets have changed shape across patches. Some packets store
    company/ticker under nested metadata, source_map, rows, or manifest blocks.
    This helper intentionally scans broadly but only returns short scalar values
    so it can match Korean company names, English slugs, tickers, and corp codes
    without treating long prose as identifiers.
    """
    out: set[str] = set()

    def walk(x: Any) -> None:
        if len(out) >= limit:
            return
        if isinstance(x, Mapping):
            for k, v in x.items():
                key = str(k or "").lower()
                if key in {
                    "company", "company_name", "corp_name", "name", "display_name",
                    "company_dir", "slug", "company_slug", "ticker", "stock_code",
                    "corp_code", "종목명", "기업명", "종목코드",
                }:
                    text = str(v or "").strip()
                    if text and len(text) <= 80:
                        out.add(text)
                walk(v)
        elif isinstance(x, list):
            for item in x[:200]:
                walk(item)
        else:
            text = str(x or "").strip()
            # Keep only likely identifiers: Korean names, 6-digit tickers, compact slugs.
            if text and len(text) <= 80:
                if re.fullmatch(r"\d{6}", text) or re.fullmatch(r"[A-Za-z0-9_\-]+", text) or any("\uac00" <= ch <= "\ud7a3" for ch in text):
                    out.add(text)

    walk(value)
    return {x for x in out if x}


def _path_identifier_tokens(path: Path) -> set[str]:
    tokens: set[str] = set()
    for part in path.parts:
        text = str(part or "").strip()
        if not text:
            continue
        tokens.add(text)
        tokens.add(_decode_escaped_name(text))
        stem = Path(text).stem
        if stem:
            tokens.add(stem)
            tokens.add(stem.replace("_risk_agent_packet", ""))
            tokens.add(stem.replace("_risk_packet", ""))
    return {x for x in tokens if x}


def _field_dir_candidates(field: str) -> list[Path]:
    norm = normalize_field_name(field or "반도체", "반도체")
    values = [
        str(norm),
        safe_name(norm, "반도체"),
        _encode_escaped_name(str(norm)),
        _decode_escaped_name(str(norm)),
    ]
    out: list[Path] = []
    for value in values:
        if not value:
            continue
        path = DATA_DIR / value
        if path not in out:
            out.append(path)
    # Include existing field-like folders whose escaped-decoded name matches.
    try:
        for child in DATA_DIR.iterdir():
            if child.is_dir() and _decode_escaped_name(child.name) == str(norm) and child not in out:
                out.append(child)
    except Exception:
        pass
    return out


def _field_dir(field: str) -> Path:
    for path in _field_dir_candidates(field):
        if path.exists():
            return path
    return _field_dir_candidates(field)[0]


def _folder_candidates(company_dir: str, company: str) -> list[str]:
    values = [
        company,
        company_dir,
        company_name(company),
        company_name(company_dir),
        company_slug(company),
        company_slug(company_dir),
        KNOWN_COMPANY_DIR_TO_NAME.get(company_dir, ""),
    ]
    out: list[str] = []
    for value in values:
        text = str(value or "").strip()
        if text and text not in out:
            out.append(text)
        safe = safe_name(text, text or "company")
        if safe and safe not in out:
            out.append(safe)
    return out


def infer_risk_packet_path(*, company_dir: str, company: str, field: str = "반도체") -> Path | None:
    roots = _field_dir_candidates(field)
    candidates: list[Path] = []
    for root in roots:
        for folder in _folder_candidates(company_dir, company):
            folder_values = [folder, _encode_escaped_name(folder), _decode_escaped_name(folder)]
            for folder_value in folder_values:
                base = root / folder_value / "risk"
                candidates.extend(
                    [
                        base / "risk_agent_packet.json",
                        base / f"{safe_name(company_dir, company_dir)}_risk_agent_packet.json",
                        base / f"{safe_name(company_dir, company_dir)}_risk_packet.json",
                        base / f"{safe_name(company, company)}_risk_agent_packet.json",
                        base / "risk_agent_summary.json",
                    ]
                )
    for candidate in candidates:
        if candidate.exists():
            return candidate

    # Last-resort metadata scan for moved folders, escaped zip folders,
    # company-name/slug mismatch, or prefix-named packets such as
    # dtnc_risk_agent_packet.json.
    tokens = _matching_tokens(company_dir, company, field)
    for root in roots:
        if not root.exists():
            continue
        patterns = (
            "risk/risk_agent_packet.json",
            "risk/risk_agent_summary.json",
            "risk/*risk_agent_packet.json",
            "risk/*risk_packet.json",
            "risk/**/*risk_agent_packet.json",
            "risk/**/*risk_packet.json",
            "**/risk_agent_packet.json",
            "**/*risk_agent_packet.json",
            "**/*risk_packet.json",
        )
        seen_paths: set[Path] = set()
        for pattern in patterns:
            for path in root.rglob(pattern):
                if path in seen_paths or not path.is_file():
                    continue
                seen_paths.add(path)
                try:
                    payload = _read_json(path)
                except Exception:
                    payload = {}
                keys = _payload_match_keys(payload, path)
                if tokens & keys:
                    return path

        # Final safety net: scan JSON files located in any risk folder.
        # This catches packets renamed by a teammate or saved under nested
        # folders such as risk/packet/latest.json.
        for path in root.rglob("*.json"):
            if path in seen_paths or not path.is_file():
                continue
            lower_parts = {str(part).lower() for part in path.parts}
            if "risk" not in lower_parts and "risk" not in path.name.lower():
                continue
            try:
                payload = _read_json(path)
            except Exception:
                continue
            agent = str(payload.get("agent") or payload.get("source_agent") or "").lower()
            if agent and "risk" not in agent and "risk" not in path.name.lower():
                continue
            keys = _payload_match_keys(payload, path)
            if tokens & keys:
                return path
    return None


def _read_csv_rows(path: Path) -> list[dict[str, Any]]:
    text = ""
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            text = path.read_text(encoding=enc)
            break
        except UnicodeDecodeError:
            continue
        except Exception:
            return []
    if not text:
        return []
    try:
        return [dict(row) for row in csv.DictReader(text.splitlines())]
    except Exception:
        return []


def _find_risk_universe_row(*, company_dir: str, company: str, field: str = "반도체") -> tuple[dict[str, Any] | None, Path | None]:
    tokens = _matching_tokens(company_dir, company, field)
    for root in _field_dir_candidates(field):
        for csv_path in [root / "_sector_common" / "risk" / "risk_agent_universe_summary.csv"] + list(root.rglob("risk_agent_universe_summary.csv")):
            if not csv_path.exists():
                continue
            for row in _read_csv_rows(csv_path):
                keys = {str(v or "").strip() for v in row.values()}
                keys.update({
                    str(row.get("company_dir") or "").strip(),
                    str(row.get("company") or "").strip(),
                    str(row.get("ticker") or row.get("stock_code") or "").strip(),
                    str(row.get("packet_json") or "").strip(),
                })
                packet_json = str(row.get("packet_json") or "")
                for token in list(tokens):
                    if token and (token in packet_json or token in keys):
                        return row, csv_path
                if tokens & {k for k in keys if k}:
                    return row, csv_path
    return None, None


def _metric_by_name(packet: Mapping[str, Any], name: str) -> dict[str, Any]:
    for item in _as_list(packet.get("metric_snapshots")):
        data = _as_dict(item)
        if data.get("name") == name:
            return data
    return {}


def _events(packet: Mapping[str, Any], key: str) -> list[dict[str, Any]]:
    return [_as_dict(item) for item in _as_list(packet.get(key)) if isinstance(item, dict)]


def _metric_key(event: Mapping[str, Any]) -> str:
    return str(event.get("metric_key") or event.get("metric") or event.get("name") or "").strip()


def _filter_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    filtered: list[dict[str, Any]] = []
    for event in events:
        metric_key = _metric_key(event)
        if not metric_key or metric_key in ASSET_MANAGEMENT_RISK_METRICS:
            filtered.append(event)
    return filtered


def _representative_events(events: list[dict[str, Any]], limit: int = 12) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for event in events[:limit]:
        out.append(
            {
                "metric_key": _metric_key(event),
                "metric_name": event.get("metric_name") or event.get("display_name") or _metric_key(event),
                "risk_level": event.get("risk_level"),
                "event_type": event.get("event_type"),
                "event_scope": event.get("event_scope"),
                "title": event.get("title") or event.get("report_nm") or "",
                "date": event.get("date") or event.get("rcept_dt") or "",
                "rcept_no": event.get("rcept_no") or "",
                "official_url": event.get("official_url") or event.get("detail_url_public") or "",
            }
        )
    return out


def _source_ref_for_event(event: Mapping[str, Any], *, risk_packet_path: str) -> dict[str, Any]:
    return {
        "source_type": str(event.get("source_type") or event.get("event_type") or "risk_event"),
        "source_agent": "risk",
        "source_packet": risk_packet_path,
        "metric_key": _metric_key(event),
        "risk_level": event.get("risk_level", ""),
        "title": event.get("title") or event.get("report_nm") or "",
        "date": event.get("date") or event.get("rcept_dt") or "",
        "rcept_no": event.get("rcept_no") or "",
        "official_url": event.get("official_url") or event.get("detail_url_public") or "",
    }


def _source_ref_for_metric(snapshot: Mapping[str, Any], *, risk_packet_path: str) -> dict[str, Any]:
    return {
        "source_type": "risk_metric_snapshot",
        "source_agent": "risk",
        "source_packet": risk_packet_path,
        "metric_key": snapshot.get("name", ""),
        "display_name": snapshot.get("display_name", ""),
        "period": snapshot.get("period", ""),
        "risk_label": snapshot.get("risk_label", ""),
        "risk_signal": snapshot.get("risk_signal", ""),
        "value": snapshot.get("value", ""),
        "hard_gate_count": snapshot.get("hard_gate_count", 0),
        "elevated_count": snapshot.get("elevated_count", 0),
    }


def _metric_overview(packet: Mapping[str, Any]) -> dict[str, Any]:
    overview: dict[str, Any] = {}
    for key in ASSET_MANAGEMENT_RISK_METRICS:
        metric = _metric_by_name(packet, key)
        if not metric:
            continue
        overview[key] = {
            "display_name": metric.get("display_name") or metric.get("name"),
            "value": metric.get("value"),
            "risk_label": metric.get("risk_label"),
            "risk_signal": metric.get("risk_signal"),
            "hard_gate_count": metric.get("hard_gate_count", 0),
            "elevated_count": metric.get("elevated_count", 0),
            "missing": bool(metric.get("missing", False)),
            "interpretation": METRIC_INTERPRETATION.get(key, ""),
        }
    return overview


def _signal_to_score(signal: Any) -> float:
    value = _to_float(signal, 0.0) or 0.0
    return max(0.0, min(100.0, (value + 1.0) * 50.0))


def _candidate_hint(label: str, hard_gate_count: int, elevated_count: int, metric_overview: Mapping[str, Any]) -> tuple[str, str]:
    label = str(label or "insufficient").lower()
    direct_market_blocker = False
    for key in ("trading_halt_warning", "unfaithful_disclosure", "audit_opinion", "going_concern"):
        m = _as_dict(metric_overview.get(key))
        if _to_int(m.get("hard_gate_count"), 0) > 0 or str(m.get("risk_label") or "").lower() == "critical":
            direct_market_blocker = True
            break
    if label == "critical" or hard_gate_count > 0 or direct_market_blocker:
        return REJECT_CANDIDATE, "Risk hard constraint 후보: 자산운용 편입 부적합 또는 보류 후 원문 재검토 필요"
    if label == "insufficient":
        return SUPPLEMENT_REQUEST_CANDIDATE, "Risk Agent 근거 부족: Risk Intake/Agent 재실행 및 시장조치 원문 확인 필요"
    if label == "caution" or elevated_count > 0:
        return SUPPLEMENT_REQUEST_CANDIDATE, "Risk caution 후보: 편입 전 관리종목·공시·소송·감사의견 원문 확인 필요"
    return CONDITIONAL_CANDIDATE, "Risk 직접 제한 신호 낮음: Liquidity·Valuation과 함께 조건부 편입 검토 가능"


def build_asset_management_risk_bridge(*, company_dir: str, company: str, field: str = "반도체") -> dict[str, Any]:
    path = infer_risk_packet_path(company_dir=company_dir, company=company, field=field)
    if not path:
        row, summary_path = _find_risk_universe_row(company_dir=company_dir, company=company, field=field)
        if row:
            domain_label = str(row.get("domain_label") or "insufficient")
            domain_signal = _to_float(row.get("domain_signal"), 0.0) or 0.0
            hard_gate_count = _to_int(row.get("hard_gate_count"), 0)
            elevated_count = _to_int(row.get("elevated_count"), 0)
            hint, reason = _candidate_hint(domain_label, hard_gate_count, elevated_count, {})
            summary_rel = rel_project_path(summary_path) if summary_path else ""
            return {
                "status": "ready",
                "found": True,
                "source_agent": "risk",
                "source_mode": "risk_universe_summary_fallback",
                "packet_path": str(row.get("packet_json") or ""),
                "risk_universe_summary_path": summary_rel,
                "risk_agent_status": "UNIVERSE_SUMMARY_FALLBACK",
                "domain_label": domain_label,
                "domain_signal": domain_signal,
                "asset_management_risk_score": _signal_to_score(domain_signal),
                "candidate_label_hint": hint,
                "candidate_label_hint_ko": candidate_label_ko(hint),
                "candidate_label_hint_reason": reason,
                "summary": "Risk Agent packet은 직접 찾지 못했으나 risk_agent_universe_summary.csv의 집계 row를 사용해 자산운용 Risk bridge를 구성함",
                "key_metrics": {
                    "hard_gate_count": hard_gate_count,
                    "elevated_count": elevated_count,
                    "watch_event_count": None,
                    "trading_halt_warning": None,
                    "unfaithful_disclosure": None,
                    "audit_opinion": None,
                    "going_concern": None,
                    "litigation": None,
                    "sanction": None,
                    "restatement_correction_events": None,
                    "internal_control_weakness_events": None,
                },
                "metric_interpretation": METRIC_INTERPRETATION,
                "representative_events": [],
                "source_refs": [
                    {
                        "source_type": "risk_universe_summary_csv",
                        "source_agent": "risk",
                        "source_packet": str(row.get("packet_json") or ""),
                        "path": summary_rel,
                        "company": row.get("company"),
                        "company_dir": row.get("company_dir"),
                    }
                ],
                "key_findings": ["Risk universe summary fallback으로 domain_label/domain_signal/hard_gate/elevated count만 연결됨"],
                "key_risks": [f"Risk summary fallback: domain_label={domain_label}, hard_gate_count={hard_gate_count}, elevated_count={elevated_count}"],
                "conditions": ["Risk packet 원문 생성 후 상세 이벤트 단위로 재검증 필요"],
                "required_followups": ["Risk Agent packet을 생성해 universe summary fallback을 원문 packet bridge로 교체"],
                "data_gaps": ["Risk Agent packet not found; used risk_agent_universe_summary fallback"],
                "decision_boundary": "Risk summary fallback은 임시 bridge이며 최종 승인/부결은 Auditor/Chair가 원문 packet 확인 후 수행한다.",
            }
        return {
            "status": "ready",
            "found": False,
            "source_agent": "risk",
            "source_mode": "no_risk_source_fallback",
            "packet_path": "",
            "risk_agent_status": "MISSING_SOURCE_FALLBACK",
            "domain_label": "insufficient",
            "domain_signal": 0.0,
            "asset_management_risk_score": 35.0,
            "candidate_label_hint": SUPPLEMENT_REQUEST_CANDIDATE,
            "candidate_label_hint_ko": candidate_label_ko(SUPPLEMENT_REQUEST_CANDIDATE),
            "candidate_label_hint_reason": "Risk packet과 universe summary를 모두 찾지 못해 편입 부적합이 아니라 유보·보완요청으로 처리",
            "summary": "Risk 원천 부재: 자산운용 편입 판단은 보완요청 상태로 제한",
            "key_metrics": {
                "hard_gate_count": 0,
                "elevated_count": 0,
                "watch_event_count": None,
                "trading_halt_warning": None,
                "unfaithful_disclosure": None,
                "audit_opinion": None,
                "going_concern": None,
                "litigation": None,
                "sanction": None,
                "restatement_correction_events": None,
                "internal_control_weakness_events": None,
            },
            "metric_interpretation": METRIC_INTERPRETATION,
            "representative_events": [],
            "source_refs": [],
            "key_findings": [],
            "key_risks": ["Risk source missing; no hard-gate should be inferred without evidence"],
            "conditions": [],
            "required_followups": ["Run Risk Intake/Agent for this company before final JB자산운용 judgment"],
            "data_gaps": ["Risk Agent packet not found", "Risk universe summary row not found"],
            "decision_boundary": "원천이 없으면 reject로 추정하지 않고 유보·보완요청으로 제한한다.",
        }

    packet = _read_json(path)
    risk_packet_path = rel_project_path(path)
    domain_label = str(packet.get("domain_label") or "insufficient")
    domain_signal = _to_float(packet.get("domain_signal"), 0.0) or 0.0
    hard_gate_count = _to_int(packet.get("hard_gate_count"), len(_events(packet, "hard_gate_events")))
    elevated_count = _to_int(packet.get("elevated_count"), len(_events(packet, "elevated_events")))
    hard_events = _filter_events(_events(packet, "hard_gate_events"))
    elevated_events = _filter_events(_events(packet, "elevated_events"))
    watch_summary = _as_dict(packet.get("watch_events_summary"))
    overview = _metric_overview(packet)
    hint, reason = _candidate_hint(domain_label, hard_gate_count, elevated_count, overview)
    source_refs = [_source_ref_for_event(event, risk_packet_path=risk_packet_path) for event in (hard_events + elevated_events)[:20]]
    if not source_refs:
        for key in ASSET_MANAGEMENT_RISK_METRICS:
            metric = _metric_by_name(packet, key)
            if metric:
                source_refs.append(_source_ref_for_metric(metric, risk_packet_path=risk_packet_path))
    key_risks = _str_list(packet.get("key_risks"))
    if hard_events:
        key_risks = [f"Risk hard-gate: {e.get('metric_name') or _metric_key(e)} / {e.get('title') or e.get('report_nm') or ''}" for e in hard_events[:5]] + key_risks
    elif elevated_events:
        key_risks = [f"Risk elevated: {e.get('metric_name') or _metric_key(e)} / {e.get('title') or e.get('report_nm') or ''}" for e in elevated_events[:5]] + key_risks
    if not key_risks and domain_label in {"neutral", "positive"}:
        key_risks = ["Risk Agent 수집 범위 내 자산운용 편입 제약 수준의 hard-gate/elevated 사건은 직접 확인되지 않음"]
    conditions: list[str] = []
    if hard_gate_count > 0:
        conditions.append("hard-gate 사건별 공시 원문, 후속 정정, 현재 진행상태 확인 전 포트폴리오 편입 금지 또는 유보")
    if elevated_count > 0:
        conditions.append("elevated risk 사건별 원문 확인 후 편입 비중 제한, 관찰기간, 리밸런싱 조건 설정")
    if not conditions:
        conditions.append("Risk Agent 최신 재실행 주기와 공시 업데이트 확인 조건 하에 Liquidity/Valuation과 함께 검토")
    followups = _str_list(packet.get("required_followups"))
    if not followups:
        followups = ["최신 DART/KIND/KRX 시장조치 업데이트 시 Risk Intake와 Risk Agent를 재실행"]
    return {
        "status": "ready",
        "found": True,
        "source_agent": "risk",
        "source_mode": "risk_packet_direct_or_fuzzy_match",
        "packet_path": risk_packet_path,
        "risk_agent_status": packet.get("status"),
        "domain_label": domain_label,
        "domain_signal": domain_signal,
        "asset_management_risk_score": _signal_to_score(domain_signal),
        "candidate_label_hint": hint,
        "candidate_label_hint_ko": candidate_label_ko(hint),
        "candidate_label_hint_reason": reason,
        "summary": packet.get("summary"),
        "key_metrics": {
            "hard_gate_count": hard_gate_count,
            "elevated_count": elevated_count,
            "watch_event_count": watch_summary.get("total_watch_events"),
            "trading_halt_warning": overview.get("trading_halt_warning"),
            "unfaithful_disclosure": overview.get("unfaithful_disclosure"),
            "audit_opinion": overview.get("audit_opinion"),
            "going_concern": overview.get("going_concern"),
            "litigation": overview.get("litigation"),
            "sanction": overview.get("sanction"),
            "restatement_correction_events": overview.get("restatement_correction_events"),
            "internal_control_weakness_events": overview.get("internal_control_weakness_events"),
        },
        "metric_interpretation": METRIC_INTERPRETATION,
        "representative_events": _representative_events(hard_events + elevated_events),
        "source_refs": source_refs,
        "key_findings": _str_list(packet.get("key_findings"))[:5],
        "key_risks": list(dict.fromkeys(key_risks))[:12],
        "conditions": list(dict.fromkeys(conditions)),
        "required_followups": list(dict.fromkeys(followups)),
        "data_gaps": _str_list(packet.get("data_gaps")),
        "decision_boundary": "Risk Agent는 자산운용 편입 리스크 조건만 해석하며 최종 승인/부결은 Auditor/Chair가 수행한다.",
    }


def _append_unique(items: list[Any], value: Any) -> None:
    if value and value not in items:
        items.append(value)


def _remove_values(items: list[Any], values: set[str]) -> list[Any]:
    return [item for item in items if str(item) not in values]


def _metric_snapshot(bridge: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "name": BRIDGE_METRIC_NAME,
        "value": dict(bridge),
        "unit": "risk_agent_bridge",
        "period": "current_run",
        "formula": "Risk Agent packet -> JB자산운용 asset_management_fit bridge",
        "source_refs": _as_list(bridge.get("source_refs")),
        "missing": bridge.get("status") != "ready",
        "interpretation": "JB자산운용 포트폴리오 편입 가능성 판단에 Risk Agent의 hard-gate/elevated 사건·시장조치·공시신뢰성·내부통제 리스크를 연결한 metric",
    }


def apply_risk_bridge_to_jb_payload(
    payload: dict[str, Any],
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
) -> dict[str, Any]:
    bridge = build_asset_management_risk_bridge(company_dir=company_dir, company=company, field=field)
    payload["asset_management_risk_bridge"] = bridge

    metrics = payload.setdefault("metric_snapshots", [])
    if isinstance(metrics, list):
        metrics[:] = [m for m in metrics if not (isinstance(m, dict) and m.get("name") == BRIDGE_METRIC_NAME)]
        metrics.append(_metric_snapshot(bridge))

    if bridge.get("status") != "ready":
        payload.setdefault("data_gaps", [])
        for gap in _str_list(bridge.get("data_gaps")):
            _append_unique(payload["data_gaps"], f"JB자산운용 Risk bridge: {gap}")
        payload.setdefault("required_followups", [])
        for followup in _str_list(bridge.get("required_followups")):
            _append_unique(payload["required_followups"], followup)
        return payload

    acf = _as_dict(payload.get("affiliate_category_fit"))
    asset_fit = _as_dict(acf.get("asset_management_fit"))
    if asset_fit:
        asset_fit["risk_agent_bridge_status"] = "ready"
        asset_fit["risk_agent_domain_label"] = bridge.get("domain_label")
        asset_fit["risk_agent_domain_signal"] = bridge.get("domain_signal")
        asset_fit["risk_agent_summary"] = bridge.get("summary")
        asset_fit["risk_agent_key_metrics"] = bridge.get("key_metrics")
        asset_fit["risk_agent_candidate_label_hint"] = bridge.get("candidate_label_hint")
        asset_fit["risk_agent_candidate_label_hint_ko"] = bridge.get("candidate_label_hint_ko")
        asset_fit["risk_bridge"] = bridge
        if bridge.get("candidate_label_hint") == REJECT_CANDIDATE:
            asset_fit["category_status"] = "risk_blocker_connected_liquidity_valuation_check_required"
            asset_fit["fit_confidence"] = "low_until_risk_cleared"
            try:
                asset_fit["category_score"] = min(int(asset_fit.get("category_score") or 0), int(_to_float(bridge.get("asset_management_risk_score"), 0) or 0))
            except Exception:
                pass
        else:
            asset_fit["category_status"] = "liquidity_risk_connected_valuation_check_required"
            asset_fit["fit_confidence"] = "medium_with_liquidity_risk_until_valuation_check"
        notes = asset_fit.setdefault("notes", [])
        if isinstance(notes, list):
            _append_unique(notes, "Risk Agent packet을 읽어 자산운용 포트폴리오 편입 리스크를 연결했다.")
            _append_unique(notes, "Liquidity가 양호하더라도 Risk hard-gate 또는 critical이면 최종 편입은 Auditor/Chair에서 제한해야 한다.")
        required = asset_fit.setdefault("required_specialist_agents", [])
        if isinstance(required, list):
            _append_unique(required, "risk")

        for affiliate_item in _as_list(asset_fit.get("affiliates")):
            item = _as_dict(affiliate_item)
            if item.get("affiliate") != "JB자산운용":
                continue
            item["risk_agent_found"] = True
            item["risk_agent_domain_label"] = bridge.get("domain_label")
            item["risk_agent_domain_signal"] = bridge.get("domain_signal")
            item["risk_agent_candidate_label_hint"] = bridge.get("candidate_label_hint")
            item["risk_agent_candidate_label_hint_ko"] = bridge.get("candidate_label_hint_ko")
            item["available_specialist_agent_summaries"] = _str_list(item.get("available_specialist_agent_summaries"))
            _append_unique(item["available_specialist_agent_summaries"], "risk")
            item["missing_required_agent_summaries"] = _remove_values(_as_list(item.get("missing_required_agent_summaries")), {"risk"})
            item["missing_required_count"] = len(item["missing_required_agent_summaries"])
            item["fit_status"] = "risk_blocker_specialist_check_required" if bridge.get("candidate_label_hint") == REJECT_CANDIDATE else "liquidity_risk_connected_specialist_check_remaining"
            item["fit_confidence"] = "low_until_risk_cleared" if bridge.get("candidate_label_hint") == REJECT_CANDIDATE else "medium_with_liquidity_risk"
        acf["asset_management_fit"] = asset_fit
        payload["affiliate_category_fit"] = acf

    precheck = _as_dict(payload.get("affiliate_policy_precheck"))
    am = _as_dict(precheck.get("JB자산운용"))
    if am:
        am["available_agent_checks"] = _str_list(am.get("available_agent_checks"))
        _append_unique(am["available_agent_checks"], "risk")
        am["missing_agent_checks"] = _remove_values(_as_list(am.get("missing_agent_checks")), {"risk"})
        am.setdefault("basis", [])
        if isinstance(am["basis"], list):
            _append_unique(am["basis"], "Risk Agent가 관리종목/거래정지, 불성실공시, 감사의견, 계속기업, 소송·제재, 내부통제 리스크를 제공했다.")
        for key, values in [
            ("conditions", _str_list(bridge.get("conditions"))),
            ("followups", _str_list(bridge.get("required_followups"))),
            ("risk_notes", _str_list(bridge.get("key_risks"))),
        ]:
            am.setdefault(key, [])
            if isinstance(am[key], list):
                for value in values:
                    _append_unique(am[key], value)
        if bridge.get("candidate_label_hint") == REJECT_CANDIDATE:
            am["candidate_label"] = REJECT_CANDIDATE
            am["korean_label"] = candidate_label_ko(REJECT_CANDIDATE)
        elif bridge.get("candidate_label_hint") == SUPPLEMENT_REQUEST_CANDIDATE and am.get("candidate_label") != REJECT_CANDIDATE:
            am["candidate_label"] = SUPPLEMENT_REQUEST_CANDIDATE
            am["korean_label"] = candidate_label_ko(SUPPLEMENT_REQUEST_CANDIDATE)
        elif am.get("candidate_label") == SUPPLEMENT_REQUEST_CANDIDATE and bridge.get("candidate_label_hint") == CONDITIONAL_CANDIDATE:
            am["candidate_label"] = CONDITIONAL_CANDIDATE
            am["korean_label"] = candidate_label_ko(CONDITIONAL_CANDIDATE)
        precheck["JB자산운용"] = am
        payload["affiliate_policy_precheck"] = precheck

    payload.setdefault("key_findings", [])
    _append_unique(payload["key_findings"], f"JB자산운용 자산운용 적합도에 Risk Agent 결과를 연결했다: label={bridge.get('domain_label')}, signal={bridge.get('domain_signal')}, hard_gate={bridge.get('key_metrics', {}).get('hard_gate_count')}, elevated={bridge.get('key_metrics', {}).get('elevated_count')}.")
    for finding in _str_list(bridge.get("key_findings"))[:3]:
        _append_unique(payload["key_findings"], f"Risk bridge: {finding}")

    payload.setdefault("key_risks", [])
    for risk in _str_list(bridge.get("key_risks")):
        _append_unique(payload["key_risks"], f"Risk bridge: {risk}")

    payload.setdefault("condition_candidates", [])
    for condition in _str_list(bridge.get("conditions")):
        _append_unique(payload["condition_candidates"], f"JB자산운용/Risk: {condition}")

    payload.setdefault("required_followups", [])
    for followup in _str_list(bridge.get("required_followups")):
        _append_unique(payload["required_followups"], f"JB자산운용/Risk: {followup}")

    dma = _as_dict(payload.get("dma_inputs"))
    notes = dma.setdefault("notes", [])
    if isinstance(notes, list):
        _append_unique(notes, "Risk Agent packet을 JB자산운용 asset_management_fit에 post-run bridge로 연결했다.")
    payload["dma_inputs"] = dma
    return payload


__all__ = [
    "build_asset_management_risk_bridge",
    "apply_risk_bridge_to_jb_payload",
    "infer_risk_packet_path",
]
