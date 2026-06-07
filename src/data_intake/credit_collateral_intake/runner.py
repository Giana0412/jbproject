# src/data_intake/credit_collateral_intake/runner.py
"""
Credit & Collateral Intake Runner
담보제공자산, 우발채무, 약정사항을 DART API에서 수집합니다.

출처: DART 정기보고서 재무제표 주석
  - '담보제공자산' 주석
  - '우발부채 및 약정사항' 주석
  - '특수관계자 거래' 주석 (보증 관련)

사용 예시:
  python -m src.data_intake.credit_collateral_intake.runner \
    --company-dir DB하이텍 --company DB하이텍 --stock 000990
"""

from __future__ import annotations

import argparse
import json
import os
import re
import zipfile
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any, Sequence

from dotenv import load_dotenv
import requests
load_dotenv()

from common.data_paths import company_agent_dir

AGENT_NAME    = "credit_collateral"
INTAKE_NAME   = "credit_collateral_intake"
DISPLAY_NAME  = "Credit & Collateral"
DATA_OWNERSHIP = [
    "담보제공자산, 질권, 지급보증",
    "우발채무, 약정사항, 미사용 여신한도",
    "신용보강 가능성 및 담보 커버리지 proxy",
]

# 주석에서 담보/우발 관련 섹션을 찾는 키워드
_COLLATERAL_KEYWORDS = ["담보", "담보제공", "질권", "저당"]
_CONTINGENT_KEYWORDS = ["우발", "우발채무", "약정", "지급보증", "보증"]
_RELATED_PARTY_KEYWORDS = ["특수관계자", "관계회사", "보증제공"]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


# ─────────────────────────────────────────────────────────────
# 최신본 호환 보강: company_dir/company만 넘어와도 stock_code/ticker 자동 해결
# ─────────────────────────────────────────────────────────────
def _resolve_stock_code_from_context(company_dir: str | None = None, company: str | None = None) -> str | None:
    """Resolve a 6-digit KRX stock code from CLI args, company.yaml, or corp_codes.csv.

    최신 unified data_intake runner는 개별 intake에 company_dir/company만 넘기는 경우가 있어,
    구버전 수집 로직을 100% 살리면서도 최신본에서 바로 실행되도록 종목코드를 보완한다.
    """
    candidates = [str(company_dir or "").strip(), str(company or "").strip()]
    for raw in candidates:
        if raw.isdigit() and len(raw) <= 6:
            return raw.zfill(6)

    # 1) common.data_paths의 company.yaml/known alias 기반 해결
    try:
        from common.data_paths import company_config_path, company_slug  # type: ignore
        slug = company_slug(company_dir or company or "")
        cfg_path = company_config_path(slug, create_parent=False)
        if cfg_path.exists():
            try:
                import yaml  # type: ignore
                cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
            except UnicodeDecodeError:
                import yaml  # type: ignore
                cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8-sig")) or {}
            except Exception:
                cfg = {}
            stock_code = str(cfg.get("stock_code") or cfg.get("ticker") or "").strip()
            if stock_code:
                return stock_code.zfill(6) if stock_code.isdigit() else stock_code
    except Exception:
        pass

    # 2) data/_global_common/corp_codes.csv 정확 매칭 기반 해결
    try:
        import csv
        base = Path(__file__).resolve().parents[3]
        csv_path = base / "data" / "_global_common" / "corp_codes.csv"
        names = {x for x in candidates if x}
        if csv_path.exists() and names:
            with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    corp_name = str(row.get("corp_name") or "").strip()
                    stock_code = str(row.get("stock_code") or "").strip()
                    if corp_name in names and stock_code:
                        return stock_code.zfill(6) if stock_code.isdigit() else stock_code
    except Exception:
        pass

    return None


# ─────────────────────────────────────────────────────────────
# 1. DART API 헬퍼
# ─────────────────────────────────────────────────────────────

def _get_corp_code(stock_code: str, api_key: str) -> str | None:
    """종목코드 → DART corp_code 조회"""
    # corp_codes.csv가 있으면 우선 사용
    base = Path(__file__).resolve().parents[3]
    csv_path = base / "data" / "_global_common" / "corp_codes.csv"
    if csv_path.exists():
        try:
            import pandas as pd
            df = pd.read_csv(csv_path, dtype=str)
            matched = df[df["stock_code"] == str(stock_code).zfill(6)]
            if not matched.empty:
                return matched.iloc[0]["corp_code"]
        except Exception:
            pass

    # DART API에서 직접 조회 (fallback)
    try:
        r = requests.get(
            "https://opendart.fss.or.kr/api/company.json",
            params={"crtfc_key": api_key, "stock_code": str(stock_code).zfill(6)},
            timeout=10,
        )
        data = r.json()
        if data.get("status") == "000":
            return data.get("corp_code")
    except Exception:
        pass
    return None


def _get_report_rcept_no(api_key: str, corp_code: str, year: int) -> str | None:
    """연간 사업보고서 접수번호 조회"""
    try:
        r = requests.get(
            "https://opendart.fss.or.kr/api/list.json",
            params={
                "crtfc_key": api_key,
                "corp_code": corp_code,
                "bgn_de": f"{year}0101",
                "end_de": f"{year}1231",
                "pblntf_ty": "A",
                "pblntf_detail_ty": "A001",
                "page_count": 10,
            },
            timeout=10,
        )
        data = r.json()
        if data.get("status") != "000":
            return None
        items = data.get("list", [])
        return items[-1]["rcept_no"] if items else None
    except Exception:
        return None


def _download_zip_text(api_key: str, rcept_no: str) -> str | None:
    """사업보고서 ZIP 다운로드 → 텍스트 추출"""
    try:
        r = requests.get(
            "https://opendart.fss.or.kr/api/document.xml",
            params={"crtfc_key": api_key, "rcept_no": rcept_no},
            timeout=30,
        )
        if r.status_code != 200:
            return None

        with zipfile.ZipFile(BytesIO(r.content)) as zf:
            # 가장 큰 .xml 파일이 본문
            xml_files = sorted(
                [n for n in zf.namelist() if n.endswith(".xml")],
                key=lambda n: zf.getinfo(n).file_size,
                reverse=True,
            )
            if not xml_files:
                return None
            raw = zf.read(xml_files[0])
            for enc in ("utf-8", "cp949", "euc-kr"):
                try:
                    return raw.decode(enc)
                except UnicodeDecodeError:
                    continue
    except Exception:
        return None
    return None


# ─────────────────────────────────────────────────────────────
# 2. 주석 파싱
# ─────────────────────────────────────────────────────────────

def _extract_note_section(text: str, keywords: list[str], max_chars: int = 3000) -> str | None:
    """XML/HTML 텍스트에서 키워드가 포함된 주석 섹션 추출"""
    # 태그 제거
    clean = re.sub(r"<[^>]+>", " ", text)
    clean = re.sub(r"\s+", " ", clean)

    for kw in keywords:
        idx = clean.find(kw)
        if idx == -1:
            continue
        # 키워드 앞뒤 context 추출
        start = max(0, idx - 200)
        end   = min(len(clean), idx + max_chars)
        return clean[start:end].strip()
    return None


def _parse_amount_from_text(text: str) -> list[dict[str, Any]]:
    """텍스트에서 금액 패턴 파싱 (단위: 백만원 기준)"""
    # 숫자 패턴: 1,234,567 또는 1234567
    pattern = r"(\d{1,3}(?:,\d{3})*)"
    matches = re.findall(pattern, text)
    amounts = []
    for m in matches:
        try:
            val = int(m.replace(",", ""))
            if val > 0:
                amounts.append({"raw_text": m, "amount_million_krw": val})
        except ValueError:
            continue
    return amounts[:10]  # 최대 10개


# ─────────────────────────────────────────────────────────────
# 3. 수집 파이프라인
# ─────────────────────────────────────────────────────────────

def _collect_collateral_data(
    api_key: str,
    corp_code: str,
    years: list[int],
) -> dict[str, Any]:
    """담보·우발채무 원천 데이터 수집"""
    results: dict[str, Any] = {
        "collateral_notes": {},    # 연도별 담보 주석
        "contingent_notes": {},    # 연도별 우발채무 주석
        "related_party_notes": {}, # 연도별 특수관계자 보증
        "parsed_amounts": {},      # 연도별 파싱된 금액
        "collection_errors": [],
    }

    for year in years:
        rcept_no = _get_report_rcept_no(api_key, corp_code, year)
        if not rcept_no:
            results["collection_errors"].append(f"{year}: 사업보고서 접수번호 없음")
            continue

        text = _download_zip_text(api_key, rcept_no)
        if not text:
            results["collection_errors"].append(f"{year}: ZIP 다운로드 실패")
            continue

        # 담보 주석
        collateral_text = _extract_note_section(text, _COLLATERAL_KEYWORDS)
        results["collateral_notes"][str(year)] = collateral_text or "주석 미발견"

        # 우발채무 주석
        contingent_text = _extract_note_section(text, _CONTINGENT_KEYWORDS)
        results["contingent_notes"][str(year)] = contingent_text or "주석 미발견"

        # 특수관계자 보증
        related_text = _extract_note_section(text, _RELATED_PARTY_KEYWORDS, max_chars=2000)
        results["related_party_notes"][str(year)] = related_text or "주석 미발견"

        # 금액 파싱 (담보 + 우발 합산)
        combined = (collateral_text or "") + " " + (contingent_text or "")
        results["parsed_amounts"][str(year)] = _parse_amount_from_text(combined)

    return results


def _normalize_collateral(raw: dict[str, Any]) -> dict[str, Any]:
    """수집된 원천 데이터를 에이전트 입력 형태로 정규화"""
    normalized: dict[str, Any] = {
        "pledged_assets_note_available": {},
        "contingent_liabilities_note_available": {},
        "data_quality": {},
    }

    for year_str in raw.get("collateral_notes", {}):
        note = raw["collateral_notes"][year_str]
        normalized["pledged_assets_note_available"][year_str] = note != "주석 미발견"

    for year_str in raw.get("contingent_notes", {}):
        note = raw["contingent_notes"][year_str]
        normalized["contingent_liabilities_note_available"][year_str] = note != "주석 미발견"

    # 데이터 품질 요약
    total_years = len(raw.get("collateral_notes", {}))
    collateral_found = sum(
        1 for v in raw.get("collateral_notes", {}).values() if v != "주석 미발견"
    )
    normalized["data_quality"] = {
        "years_attempted": total_years,
        "collateral_notes_found": collateral_found,
        "coverage_ratio": round(collateral_found / total_years, 2) if total_years else 0.0,
        "collection_errors": raw.get("collection_errors", []),
    }

    return normalized


def _validate_collateral(normalized: dict[str, Any]) -> list[str]:
    """수집 품질 검증"""
    issues = []
    dq = normalized.get("data_quality", {})
    if dq.get("coverage_ratio", 0) < 0.5:
        issues.append(f"담보 주석 수집률 낮음: {dq.get('coverage_ratio')} (50% 미만)")
    if dq.get("collection_errors"):
        for err in dq["collection_errors"]:
            issues.append(f"수집 오류: {err}")
    return issues


# ─────────────────────────────────────────────────────────────
# 4. 저장
# ─────────────────────────────────────────────────────────────

def _save_manifest(
    *,
    company_dir: str,
    company: str,
    field: str,
    raw: dict[str, Any],
    normalized: dict[str, Any],
    issues: list[str],
    stock_code: str | None,
    years: list[int],
    status: str,
) -> dict[str, Any]:
    out_dir = company_agent_dir(company_dir, AGENT_NAME, create=True) / "intake"
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = out_dir / f"{AGENT_NAME}_intake_manifest.json"
    raw_path      = out_dir / f"{AGENT_NAME}_raw.json"

    # raw 저장
    raw_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest: dict[str, Any] = {
        "agent":         AGENT_NAME,
        "intake":        INTAKE_NAME,
        "display_name":  DISPLAY_NAME,
        "status":        status,
        "created_at":    _now(),
        "company_dir":   company_dir,
        "company":       company,
        "field":         field,
        "stock_code":    stock_code,
        "years":         years,
        "data_ownership": DATA_OWNERSHIP,
        "collection_mode": "dart_api",
        "normalized":    normalized,
        "validation_issues": issues,
        "output_files": {
            "manifest_json": str(manifest_path),
            "raw_json":      str(raw_path),
        },
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{DISPLAY_NAME} Intake] 저장 완료: {manifest_path}")
    return manifest


# ─────────────────────────────────────────────────────────────
# 5. 진입점
# ─────────────────────────────────────────────────────────────

def run_credit_collateral_intake(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    stock_code: str | None = None,
    years: list[int] | None = None,
    skip_network: bool = False,
    **_: Any,
) -> dict[str, Any]:
    years = years or [2022, 2023, 2024, 2025]
    if not stock_code:
        stock_code = _resolve_stock_code_from_context(company_dir, company)
    api_key = os.getenv("DART_API_KEY", "")

    # ── 네트워크 생략 모드 ──────────────────────────────────
    if skip_network or not api_key:
        return _save_manifest(
            company_dir=company_dir, company=company, field=field,
            raw={}, normalized={},
            issues=["DART_API_KEY 없음 또는 skip_network 지정" if not api_key else "skip_network 지정"],
            stock_code=stock_code, years=years,
            status="SKIPPED_NETWORK_DISABLED",
        )

    # ── corp_code 확인 ─────────────────────────────────────
    corp_code = None
    if stock_code:
        corp_code = _get_corp_code(stock_code, api_key)

    if not corp_code:
        return _save_manifest(
            company_dir=company_dir, company=company, field=field,
            raw={}, normalized={},
            issues=[f"corp_code 조회 실패: stock_code={stock_code}"],
            stock_code=stock_code, years=years,
            status="FAILED_NO_CORP_CODE",
        )

    # ── 수집 ──────────────────────────────────────────────
    print(f"[{DISPLAY_NAME} Intake] {company} ({corp_code}) 담보·우발채무 수집 시작")
    raw = _collect_collateral_data(api_key, corp_code, years)

    # ── 정규화 ────────────────────────────────────────────
    normalized = _normalize_collateral(raw)

    # ── 검증 ──────────────────────────────────────────────
    issues = _validate_collateral(normalized)
    if issues:
        print(f"[{DISPLAY_NAME} Intake] 검증 이슈: {issues}")

    status = "OK" if not raw.get("collection_errors") else "PARTIAL"

    return _save_manifest(
        company_dir=company_dir, company=company, field=field,
        raw=raw, normalized=normalized, issues=issues,
        stock_code=stock_code, years=years, status=status,
    )


def run_intake(*, company_dir: str, company: str, field: str = "반도체", **kwargs: Any) -> dict[str, Any]:
    return run_credit_collateral_intake(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Run {DISPLAY_NAME} intake.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company",     required=True)
    parser.add_argument("--field",       default="반도체")
    parser.add_argument("--stock",       dest="stock_code", default=None)
    parser.add_argument("--years",       type=int, nargs="+", default=[2022, 2023, 2024, 2025])
    parser.add_argument("--skip-network", action="store_true")
    args = parser.parse_args(argv)

    run_credit_collateral_intake(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        stock_code=args.stock_code,
        years=args.years,
        skip_network=args.skip_network,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
