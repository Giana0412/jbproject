# -*- coding: utf-8 -*-
from __future__ import annotations

"""Canonical company-universe target loader.

This module prevents batch runners from accidentally using every folder under
``data/<field>`` as the evaluation universe.  The canonical source is the
30-company universe CSV under ``data/<field>/_sector_common/universe``.  If the
CSV is unavailable in a checkout, a hard fallback matching the same universe is
used so CLI batch jobs still target exactly the intended 30 companies.
"""

import csv
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Iterable

try:
    from common.data_paths import DATA_DIR, normalize_field_name, safe_name, company_name, company_slug
except Exception:  # pragma: no cover
    DATA_DIR = Path.cwd() / "data"

    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")

    def safe_name(value: Any, default: str = "output") -> str:
        return str(value or default or "output").replace("/", "_").replace("\\", "_")

    def company_name(value: Any) -> str:
        return str(value or "")

    def company_slug(value: Any, default: str | None = None) -> str:
        return safe_name(value or default or "company")


@dataclass(frozen=True)
class UniverseTarget:
    company_dir: str
    company: str
    ticker: str = ""
    market: str = ""
    field: str = "반도체"
    sector: str = "반도체"
    peer_group: str = ""
    source: str = "fallback_universe_30"
    source_path: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


FALLBACK_UNIVERSE_30: tuple[dict[str, str], ...] = (
    {"company": "네패스", "company_dir": "nepes", "ticker": "033640", "market": "KOSDAQ", "peer_group": "후공정/패키징/테스트"},
    {"company": "한미반도체", "company_dir": "hanmi", "ticker": "042700", "market": "KOSPI", "peer_group": "후공정/패키징/테스트"},
    {"company": "한솔케미칼", "company_dir": "hansol", "ticker": "014680", "market": "KOSPI", "peer_group": "소재"},
    {"company": "덕산테코피아", "company_dir": "duksan", "ticker": "317330", "market": "KOSDAQ", "peer_group": "소재"},
    {"company": "엘티씨", "company_dir": "ltc", "ticker": "170920", "market": "KOSDAQ", "peer_group": "소재/장비"},
    {"company": "DB하이텍", "company_dir": "dbhitek", "ticker": "000990", "market": "KOSPI", "peer_group": "파운드리/제조"},
    {"company": "미코", "company_dir": "mico", "ticker": "059090", "market": "KOSDAQ", "peer_group": "소재/부품"},
    {"company": "LX세미콘", "company_dir": "lxsemicon", "ticker": "108320", "market": "KOSPI", "peer_group": "팹리스/설계"},
    {"company": "제주반도체", "company_dir": "jeju_semicon", "ticker": "080220", "market": "KOSDAQ", "peer_group": "팹리스/메모리"},
    {"company": "어보브반도체", "company_dir": "abov", "ticker": "102120", "market": "KOSDAQ", "peer_group": "팹리스/설계"},
    {"company": "텔레칩스", "company_dir": "telechips", "ticker": "054450", "market": "KOSDAQ", "peer_group": "팹리스/설계"},
    {"company": "코아시아", "company_dir": "coasia", "ticker": "045970", "market": "KOSDAQ", "peer_group": "팹리스/설계"},
    {"company": "가온칩스", "company_dir": "gaochips", "ticker": "399720", "market": "KOSDAQ", "peer_group": "팹리스/설계"},
    {"company": "원익IPS", "company_dir": "wonik_ips", "ticker": "240810", "market": "KOSDAQ", "peer_group": "장비"},
    {"company": "유진테크", "company_dir": "eugene_tech", "ticker": "084370", "market": "KOSDAQ", "peer_group": "장비"},
    {"company": "피에스케이", "company_dir": "psk", "ticker": "319660", "market": "KOSDAQ", "peer_group": "장비"},
    {"company": "테스", "company_dir": "tes", "ticker": "095610", "market": "KOSDAQ", "peer_group": "장비"},
    {"company": "GST", "company_dir": "gst", "ticker": "083450", "market": "KOSDAQ", "peer_group": "장비"},
    {"company": "에스티아이", "company_dir": "sti", "ticker": "039440", "market": "KOSDAQ", "peer_group": "장비"},
    {"company": "넥스틴", "company_dir": "nextin", "ticker": "348210", "market": "KOSDAQ", "peer_group": "장비"},
    {"company": "솔브레인", "company_dir": "soulbrain", "ticker": "357780", "market": "KOSDAQ", "peer_group": "소재"},
    {"company": "동진쎄미켐", "company_dir": "dongjin_semichem", "ticker": "005290", "market": "KOSDAQ", "peer_group": "소재"},
    {"company": "원익머트리얼즈", "company_dir": "wonik_materials", "ticker": "104830", "market": "KOSDAQ", "peer_group": "소재"},
    {"company": "이엔에프테크놀로지", "company_dir": "enf_tech", "ticker": "102710", "market": "KOSDAQ", "peer_group": "소재"},
    {"company": "티씨케이", "company_dir": "tck", "ticker": "064760", "market": "KOSDAQ", "peer_group": "부품/소재"},
    {"company": "월덱스", "company_dir": "woldex", "ticker": "101160", "market": "KOSDAQ", "peer_group": "부품/소재"},
    {"company": "ISC", "company_dir": "isc", "ticker": "095340", "market": "KOSDAQ", "peer_group": "후공정/패키징/테스트"},
    {"company": "SFA반도체", "company_dir": "sfa_semicon", "ticker": "036540", "market": "KOSDAQ", "peer_group": "후공정/패키징/테스트"},
    {"company": "두산테스나", "company_dir": "doosan_tesna", "ticker": "131970", "market": "KOSDAQ", "peer_group": "후공정/패키징/테스트"},
    {"company": "리노공업", "company_dir": "leeno", "ticker": "058470", "market": "KOSDAQ", "peer_group": "후공정/테스트소켓"},
)

EXCLUDED_FROM_UNIVERSE_30 = {"덕산네오룩스", "duksan_neolux", "디티앤씨", "dtnc", "앤씨앤", "ncn"}


def decode_escaped_unicode(text: Any) -> str:
    return re.sub(r"#U([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), str(text or ""))


def encode_escaped_unicode(text: Any) -> str:
    out: list[str] = []
    for ch in str(text or ""):
        if "\uac00" <= ch <= "\ud7a3" or ord(ch) > 127:
            out.append(f"#U{ord(ch):04x}")
        else:
            out.append(ch)
    return "".join(out)


def _read_csv_rows(path: Path) -> list[dict[str, Any]]:
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            with path.open("r", encoding=enc, newline="") as f:
                return [dict(row) for row in csv.DictReader(f)]
        except UnicodeDecodeError:
            continue
        except Exception:
            return []
    return []


def field_root_candidates(field: str = "반도체") -> list[Path]:
    norm = normalize_field_name(field or "반도체", "반도체")
    values = [str(norm), safe_name(norm, "반도체"), encode_escaped_unicode(norm), decode_escaped_unicode(norm)]
    out: list[Path] = []
    for value in values:
        if not value:
            continue
        p = DATA_DIR / value
        if p not in out:
            out.append(p)
    try:
        for child in DATA_DIR.iterdir():
            if not child.is_dir():
                continue
            if decode_escaped_unicode(child.name) == str(norm) and child not in out:
                out.append(child)
    except Exception:
        pass
    return out


def canonical_output_field_root(field: str = "반도체", *, create: bool = True) -> Path:
    norm = normalize_field_name(field or "반도체", "반도체")
    root = DATA_DIR / safe_name(norm, "반도체")
    if create:
        root.mkdir(parents=True, exist_ok=True)
    return root


def find_universe_csv(field: str = "반도체") -> Path | None:
    candidates: list[Path] = []
    for root in field_root_candidates(field):
        candidates.extend(sorted((root / "_sector_common" / "universe").glob("universe_30_semiconductor*.csv")))
        candidates.extend(sorted((root / "_sector_common" / "universe").glob("*universe*30*.csv")))
        candidates.append(root / "_sector_common" / "universe" / "universe_30_semiconductor_20260514.csv")
    # Last resort: scan data tree, but prefer a file explicitly named universe_30.
    try:
        candidates.extend(sorted(DATA_DIR.rglob("universe_30_semiconductor*.csv")))
    except Exception:
        pass
    seen: set[Path] = set()
    for path in candidates:
        if path in seen:
            continue
        seen.add(path)
        if path.exists() and path.is_file():
            return path
    return None


def _pick(row: dict[str, Any], keys: Iterable[str]) -> str:
    for key in keys:
        value = str(row.get(key) or "").strip()
        if value:
            return value
    return ""


def _row_to_target(row: dict[str, Any], source_path: Path) -> UniverseTarget | None:
    include = str(row.get("include_in_evaluation") or row.get("include") or "1").strip().lower()
    if include in {"0", "false", "n", "no", "exclude"}:
        return None
    company = _pick(row, ["company_name", "company", "corp_name", "name", "display_name", "기업명", "종목명"])
    company_dir = _pick(row, ["company_dir", "slug", "company_slug", "folder", "folder_name", "dir"])
    ticker = _pick(row, ["stock_code", "ticker", "ticker6", "종목코드"])
    market = _pick(row, ["market", "시장"])
    field = _pick(row, ["field", "분야"]) or "반도체"
    sector = _pick(row, ["sector", "섹터"]) or field
    peer_group = _pick(row, ["peer_group", "reference_group", "비교군"])
    if not company and company_dir:
        try:
            company = company_name(company_dir)
        except Exception:
            company = company_dir
    if not company_dir and company:
        try:
            company_dir = company_slug(company)
        except Exception:
            company_dir = safe_name(company, company)
    if not company or not company_dir:
        return None
    return UniverseTarget(
        company_dir=company_dir,
        company=company,
        ticker=ticker.zfill(6) if ticker.isdigit() else ticker,
        market=market,
        field=field,
        sector=sector,
        peer_group=peer_group,
        source="universe_csv",
        source_path=str(source_path),
    )


def _fallback_targets(field: str = "반도체") -> list[UniverseTarget]:
    return [
        UniverseTarget(
            company_dir=r["company_dir"], company=r["company"], ticker=r["ticker"], market=r.get("market", ""),
            field=field, sector="반도체", peer_group=r.get("peer_group", ""), source="fallback_universe_30", source_path="",
        )
        for r in FALLBACK_UNIVERSE_30
    ]


def _match_only(target: UniverseTarget, only: str | None) -> bool:
    if not only:
        return True
    raw = str(only).strip()
    keys = {target.company, target.company_dir, target.ticker, safe_name(target.company, target.company), safe_name(target.company_dir, target.company_dir)}
    return raw in keys


def load_universe_targets(field: str = "반도체", *, only: str | None = None, strict_count: int | None = 30) -> list[UniverseTarget]:
    csv_path = find_universe_csv(field)
    targets: list[UniverseTarget] = []
    if csv_path:
        for row in _read_csv_rows(csv_path):
            target = _row_to_target(row, csv_path)
            if target is not None:
                targets.append(target)
    if not targets:
        targets = _fallback_targets(normalize_field_name(field or "반도체", "반도체"))

    # Deduplicate while preserving universe CSV order.
    deduped: list[UniverseTarget] = []
    seen: set[tuple[str, str]] = set()
    for t in targets:
        key = (t.company_dir, t.ticker or t.company)
        if key in seen:
            continue
        seen.add(key)
        if _match_only(t, only):
            deduped.append(t)

    if strict_count and len(deduped) != strict_count:
        # Do not silently run a wrong 31-company folder scan.  Fall back to the
        # embedded canonical universe only when CSV parsing produced a wrong size.
        fallback = [t for t in _fallback_targets(normalize_field_name(field or "반도체", "반도체")) if _match_only(t, only)]
        if len(fallback) == strict_count or only:
            return fallback
    return deduped


def universe_target_tokens(target: UniverseTarget) -> set[str]:
    tokens = {target.company, target.company_dir, target.ticker, safe_name(target.company, target.company), safe_name(target.company_dir, target.company_dir)}
    tokens.add(encode_escaped_unicode(target.company))
    tokens.add(encode_escaped_unicode(target.company_dir))
    tokens.add(decode_escaped_unicode(target.company))
    tokens.add(decode_escaped_unicode(target.company_dir))
    return {x for x in tokens if x}


def target_by_company(company_dir: str, company: str = "", ticker: str = "", field: str = "반도체") -> UniverseTarget | None:
    wanted = {x for x in [company_dir, company, ticker, safe_name(company_dir, company_dir), safe_name(company, company)] if x}
    for target in load_universe_targets(field, strict_count=None):
        if wanted & universe_target_tokens(target):
            return target
    return None
