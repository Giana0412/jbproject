from __future__ import annotations

import argparse
import json
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from .analyzer import analyze_finance
from .config import COMPANIES_DIR, WORKSPACE_DIR
from .data_loader import check_warning_stock, load_finance_data, load_stock_data, get_stock_data_range
from .prompts import build_prompt, build_extended_prompt

try:
    from common.data_paths import (
        company_name as _canonical_company_name,
        company_slug as _company_slug,
        decode_escaped_unicode as _decode_escaped_unicode,
        warning_csv_path as _canonical_warning_csv_path,
    )
except Exception:  # pragma: no cover - standalone fallback
    _canonical_company_name = None  # type: ignore[assignment]
    _company_slug = None  # type: ignore[assignment]
    _canonical_warning_csv_path = None  # type: ignore[assignment]

    def _decode_escaped_unicode(value: Any) -> str:  # type: ignore[no-redef]
        return str(value or "")


def _safe_company_slug(value: str, default: str | None = None) -> str:
    if callable(_company_slug):
        try:
            return str(_company_slug(value, default=default)).strip()
        except Exception:
            pass
    return (default or value or "").strip()


def _safe_company_display(value: str, fallback: str | None = None) -> str:
    if callable(_canonical_company_name):
        try:
            return str(_canonical_company_name(value)).strip()
        except Exception:
            pass
    return (fallback or value or "").strip()


def _first_existing_path(candidates: list[Path], default: Path) -> Path:
    for path in candidates:
        if path.exists():
            return path
    return default


def resolve_company_files(company_name: str, display_name: str | None = None) -> tuple[Path, Path, str]:
    """Resolve the fixed finance-agent input files.

    Canonical input layout:
      data/반도체/<회사명>/finance/<회사명>_재무.csv
      data/반도체/<회사명>/finance/<회사명>_주식.csv
    """
    raw = _decode_escaped_unicode(str(company_name or "")).strip()
    display = _decode_escaped_unicode(str(display_name or "")).strip()
    slug = _safe_company_slug(raw or display, default=raw or display)
    canonical_display = _safe_company_display(slug, fallback=display or raw or slug)
    finance_dir = COMPANIES_DIR / canonical_display / "finance"
    finance_candidates = [
        finance_dir / f"{canonical_display}_재무.csv",
        finance_dir / f"{canonical_display}_재무데이터.csv",
        finance_dir / f"{canonical_display}_finance.csv",
        finance_dir / f"{slug}_finance.csv",
        finance_dir / f"{slug}_재무.csv",
    ]
    stock_candidates = [
        finance_dir / f"{canonical_display}_주식.csv",
        finance_dir / f"{canonical_display}_stock.csv",
        finance_dir / f"{canonical_display}_주가.csv",
        finance_dir / f"{slug}_stock.csv",
        finance_dir / f"{slug}_주식.csv",
        finance_dir / f"{slug}_주가.csv",
    ]
    finance_path = _first_existing_path(finance_candidates, finance_candidates[0])
    stock_path = _first_existing_path(stock_candidates, stock_candidates[0])

    return finance_path, stock_path, slug


def finance_output_paths(finance_path: Path, company_name: str) -> tuple[Path, Path]:
    output_dir = finance_path.parent
    return (
        output_dir / f"{company_name}_finance.json",
        output_dir / f"{company_name}_finance_agent_packet.json",
    )


def write_json(path: Path, payload: dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


# -----------------------------------------------------------------------------
# Latest Intake Manifest Bridge
# -----------------------------------------------------------------------------
# Agent 단계 공통 원칙:
# - 각 intake의 ``*_manifest.json``을 먼저 찾는다.
# - manifest 안의 ``output_files``가 있으면 해당 파일들을 함께 읽는다.
# - ``output_files``가 없으면 manifest가 있는 intake 폴더와 상위 agent 폴더의
#   실제 CSV/JSON/MD 파일을 보수적으로 추론해 읽는다.
# - Finance Agent는 우선 finance_intake_manifest.json에서 재무/주식 CSV를 찾고,
#   없을 때만 기존 ``<회사>_재무.csv``/``<회사>_주식.csv`` fallback을 사용한다.
# -----------------------------------------------------------------------------

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DATA_ROOT = _PROJECT_ROOT / "data"


def _to_project_path(value: Any) -> Path | None:
    if value is None:
        return None
    text = _decode_escaped_unicode(str(value)).strip().strip('"').strip("'")
    if not text:
        return None
    text_norm = text.replace("\\", "/")
    marker = "/data/"
    if marker in text_norm:
        text_norm = "data/" + text_norm.split(marker, 1)[1]
    elif text_norm.startswith("data/"):
        pass
    p = Path(text_norm)
    if p.is_absolute():
        return p
    return (_PROJECT_ROOT / p).resolve()


def _rel_path(path: Path | None) -> str:
    if path is None:
        return ""
    try:
        return str(path.resolve().relative_to(_PROJECT_ROOT)).replace("\\", "/")
    except Exception:
        return str(path).replace("\\", "/")


def _read_json_safe(path: Path) -> dict[str, Any]:
    for enc in ("utf-8", "utf-8-sig", "cp949"):
        try:
            obj = json.loads(path.read_text(encoding=enc))
            return obj if isinstance(obj, dict) else {"_json_type": type(obj).__name__, "value": obj}
        except UnicodeDecodeError:
            continue
        except Exception:
            return {}
    return {}


def _csv_preview(path: Path, *, max_rows: int = 5) -> dict[str, Any]:
    try:
        import pandas as pd  # type: ignore
        df = pd.read_csv(path)
        sample = df.head(max_rows).where(pd.notna(df.head(max_rows)), None).to_dict(orient="records")
        return {
            "kind": "csv",
            "path": _rel_path(path),
            "rows": int(len(df)),
            "columns": [str(c) for c in df.columns[:80]],
            "sample_rows": sample,
        }
    except Exception as exc:
        return {"kind": "csv", "path": _rel_path(path), "read_error": str(exc)[:180]}


def _file_preview(path: Path) -> dict[str, Any]:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return _csv_preview(path)
    if suffix == ".json":
        obj = _read_json_safe(path)
        return {
            "kind": "json",
            "path": _rel_path(path),
            "top_level_keys": list(obj.keys())[:80],
            "summary": {k: obj.get(k) for k in list(obj.keys())[:12] if k != "output_files"},
        }
    if suffix in {".md", ".txt"}:
        try:
            body = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            body = path.read_text(encoding="cp949", errors="ignore")
        except Exception as exc:
            body = f"READ_ERROR: {exc}"
        return {"kind": "text", "path": _rel_path(path), "snippet": body[:1200]}
    return {"kind": suffix.lstrip(".") or "file", "path": _rel_path(path), "size_bytes": path.stat().st_size if path.exists() else None}


def _company_root_for(display_name: str, company_dir: str | None = None) -> Path:
    candidates: list[Path] = []
    if display_name:
        candidates.append(COMPANIES_DIR / display_name)
    if company_dir:
        canonical = _safe_company_display(company_dir, fallback=company_dir)
        candidates.append(COMPANIES_DIR / canonical)
        candidates.append(COMPANIES_DIR / company_dir)
    for p in candidates:
        if p.exists():
            return p
    return candidates[0] if candidates else COMPANIES_DIR / display_name


def _manifest_output_file_paths(manifest_path: Path, manifest: dict[str, Any], company_root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    output_files = manifest.get("output_files")
    if isinstance(output_files, dict):
        for key, value in output_files.items():
            p = _to_project_path(value)
            if p and p.exists() and p.is_file():
                out[str(key)] = _rel_path(p)

    if out:
        return out

    # output_files가 없는 legacy/new intake manifest fallback.
    # 1) manifest가 있는 intake 폴더의 파일
    # 2) 바로 상위 agent 폴더의 핵심 CSV/JSON/MD 파일
    search_dirs = [manifest_path.parent]
    if manifest_path.parent.name == "intake":
        search_dirs.append(manifest_path.parent.parent)
    seen: set[str] = set()
    for root in search_dirs:
        if not root.exists():
            continue
        for p in sorted(root.glob("*")):
            if not p.is_file():
                continue
            if p.name.startswith(".") or p.suffix.lower() not in {".csv", ".json", ".md", ".txt", ".xlsx"}:
                continue
            rp = _rel_path(p)
            if rp in seen:
                continue
            seen.add(rp)
            key = p.stem
            # key collision 안전 처리
            base = key
            i = 2
            while key in out:
                key = f"{base}_{i}"
                i += 1
            out[key] = rp
    return out


def build_agent_input_manifest_context(*, company_dir: str, company_name: str, field: str = "반도체") -> dict[str, Any]:
    company_root = _company_root_for(company_name, company_dir)
    manifests = sorted(company_root.rglob("*manifest.json")) if company_root.exists() else []
    context_items: list[dict[str, Any]] = []
    primary_files: dict[str, str] = {}

    for manifest_path in manifests:
        manifest = _read_json_safe(manifest_path)
        output_files = _manifest_output_file_paths(manifest_path, manifest, company_root)
        previews: dict[str, Any] = {}
        for key, rel in list(output_files.items())[:24]:
            p = _to_project_path(rel)
            if p and p.exists() and p.is_file():
                previews[key] = _file_preview(p)

        agent_name = str(manifest.get("agent") or manifest_path.parent.parent.name if manifest_path.parent.name == "intake" else manifest_path.parent.name)
        item = {
            "agent": agent_name,
            "manifest_path": _rel_path(manifest_path),
            "status": manifest.get("status") or manifest.get("bundle_status") or manifest.get("collection_status"),
            "company": manifest.get("company") or company_name,
            "company_dir": manifest.get("company_dir") or company_dir,
            "created_at": manifest.get("created_at") or manifest.get("ended_at"),
            "output_files": output_files,
            "file_previews": previews,
        }
        context_items.append(item)

        # Finance Agent가 직접 사용할 핵심 원천 파일 우선 탐색
        if "finance" in manifest_path.as_posix().lower() or agent_name == "finance":
            for key, rel in output_files.items():
                name = rel.replace("\\", "/").split("/")[-1]
                low = (key + " " + name).lower()
                if ("재무" in name or "financial" in low or "finance" in low) and name.endswith(".csv"):
                    primary_files.setdefault("financial_csv", rel)
                if ("주식" in name or "주가" in name or "stock" in low or "price" in low) and name.endswith(".csv"):
                    primary_files.setdefault("stock_csv", rel)

    return {
        "bridge_version": "agent_manifest_output_files_bridge_v1.0",
        "field": field,
        "company": company_name,
        "company_dir": company_dir,
        "company_root": _rel_path(company_root),
        "input_manifest_count": len(context_items),
        "finance_primary_files": primary_files,
        "intake_manifests": context_items,
        "policy": {
            "manifest_first": True,
            "read_output_files": True,
            "fallback_when_output_files_missing": "manifest_sibling_files_and_agent_folder_files",
            "no_final_approval_label": True,
        },
    }


def _resolve_finance_inputs_from_manifest_context(context: dict[str, Any], fallback_finance: Path, fallback_stock: Path) -> tuple[Path, Path]:
    primary = context.get("finance_primary_files") if isinstance(context, dict) else {}
    finance_path = fallback_finance
    stock_path = fallback_stock
    if isinstance(primary, dict):
        p = _to_project_path(primary.get("financial_csv"))
        if p and p.exists():
            finance_path = p
        p = _to_project_path(primary.get("stock_csv"))
        if p and p.exists():
            stock_path = p
    return finance_path, stock_path


# -----------------------------------------------------------------------------
# Finance packet builder using prompts.py as the primary interpretation layer
# -----------------------------------------------------------------------------
# 목적
# - 팀원이 만든 prompts.py는 그대로 사용한다.
# - LLM이 prompts.py 규칙에 따라 만든 summary/key_thesis/key_risks를
#   최종 Chair 보고서에 최대한 반영한다.
# - 다만 First Auditor는 claim 단위로 숫자·기간·단위·evidence_id를 검증하므로,
#   pass/fail 대상 claims[]는 로컬 CSV에서 직접 확인 가능한 수치로 정규화한다.
#
# 구조
# 1) prompts.py → analyze_finance() → llm_data 생성
# 2) 로컬 CSV metric을 보고서용 report_core_points에 반영
# 3) LLM의 key_thesis/key_risks는 Chair View에 반영
# 4) Auditor용 claims[]는 evidence_id와 1:1 연결된 안전 claim만 생성
# 5) 검증 packet은 중복 alias 없이 evidence/claims와 최소 raw_payload만 보존
# -----------------------------------------------------------------------------


def _num(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            return None
        return float(value)
    text = str(value).strip().replace(",", "").replace("%", "")
    if not text or text.lower() in {"nan", "none", "null", "확인 제한"}:
        return None
    try:
        value_f = float(text)
    except Exception:
        return None
    if math.isnan(value_f) or math.isinf(value_f):
        return None
    return value_f


def _fmt_metric_value(value: Any, unit: str | None = None, digits: int = 2) -> str:
    value_f = _num(value)
    if value_f is None:
        return "확인 제한"
    if unit == "원":
        return f"{value_f:,.0f}원"
    if unit:
        return f"{value_f:.{digits}f}{unit}"
    return f"{value_f:.{digits}f}"


def _latest_row(rows: list[dict[str, Any]]) -> dict[str, Any]:
    clean_rows = [r for r in rows if isinstance(r, dict) and _num(r.get("year")) is not None]
    if not clean_rows:
        return {}
    return max(clean_rows, key=lambda r: int(_num(r.get("year")) or 0))


def _is_annual_financial_row(row: dict[str, Any]) -> bool:
    """사업보고서/annual 행을 연간 심사용 기준 행으로 식별한다."""
    if not isinstance(row, dict):
        return False
    period_type = str(row.get("period_type") or "").strip().lower()
    report_name = str(row.get("report_name") or "").strip()
    report_code = str(row.get("report_code") or "").strip()
    return period_type == "annual" or report_code == "11011" or report_name == "사업보고서"


def _is_interim_financial_row(row: dict[str, Any]) -> bool:
    """분기/반기 보고서 행을 최신 참고용으로 식별한다."""
    if not isinstance(row, dict):
        return False
    period_type = str(row.get("period_type") or "").strip().lower()
    report_name = str(row.get("report_name") or "").strip()
    report_code = str(row.get("report_code") or "").strip()
    return period_type == "interim" or report_code in {"11012", "11013", "11014"} or any(k in report_name for k in ("분기보고서", "반기보고서"))


def _latest_annual_financial_row(rows: list[dict[str, Any]]) -> dict[str, Any]:
    annual_rows = [r for r in rows if isinstance(r, dict) and _num(r.get("year")) is not None and _is_annual_financial_row(r)]
    if annual_rows:
        return max(annual_rows, key=lambda r: int(_num(r.get("year")) or 0))
    return _latest_row(rows)


def _latest_interim_financial_row(rows: list[dict[str, Any]]) -> dict[str, Any]:
    interim_rows = [r for r in rows if isinstance(r, dict) and _num(r.get("year")) is not None and _is_interim_financial_row(r)]
    if interim_rows:
        return max(interim_rows, key=lambda r: int(_num(r.get("year")) or 0))
    return {}


def _financial_period_label(row: dict[str, Any]) -> str | None:
    year = _num(row.get("year")) if isinstance(row, dict) else None
    if year is None:
        return None
    report_name = str(row.get("report_name") or "").strip() if isinstance(row, dict) else ""
    return f"{int(year)} {report_name}".strip()


def _latest_recent_stock(recent_rows: list[dict[str, Any]]) -> dict[str, Any]:
    rows = [r for r in recent_rows if isinstance(r, dict) and r.get("date")]
    if not rows:
        return {}
    rows = sorted(rows, key=lambda r: str(r.get("date")))
    return rows[-1]


def _clean_source_name(path: Path) -> str:
    try:
        return path.name
    except Exception:
        return str(path)


def _clean_text(text: Any, limit: int = 260) -> str:
    text = str(text or "").replace("\n", " ").strip()
    text = re.sub(r"\s+", " ", text)
    if len(text) > limit:
        return text[: limit - 1].rstrip() + "…"
    return text


def _evidence(
    *,
    evidence_id: str,
    source_type: str,
    source: str,
    metric: str,
    value: Any,
    unit: str | None,
    period: str | int | None,
    snippet: str,
    label: str | None = None,
    prompt_rationale: str | None = None,
) -> dict[str, Any]:
    numeric_value = _num(value)
    return {
        "evidence_id": evidence_id,
        "source_type": source_type,
        "source": source,
        "metric": metric,
        "label": label or metric,
        "value": numeric_value if numeric_value is not None else value,
        "unit": unit,
        "period": str(period) if period not in (None, "") else None,
        "snippet": snippet,
        "prompt_rationale": prompt_rationale,
    }


def _claim(claim_id: str, text: str, evidence_ids: list[str], *, audit_safe: bool = True) -> dict[str, Any]:
    return {
        "claim_id": claim_id,
        "text": text,
        "evidence_ids": evidence_ids,
        "audit_safe": audit_safe,
    }


METRIC_LABELS: dict[str, str] = {
    "sales_growth": "매출성장률",
    "operating_margin": "영업이익률",
    "roe": "ROE",
    "fcf": "FCF",
    "debt_ratio": "부채비율",
    "current_ratio_%": "유동비율",
    "ocf_coverage": "OCF Coverage",
    "net_debt_to_ebitda": "Net Debt/EBITDA",
    "debt_to_ebitda": "Debt/EBITDA",
    "ebitda_interest_coverage": "EBITDA 이자보상배율",
    "interest_coverage": "이자보상배율",
    "debt_due_within_1y_ratio": "1년 내 만기도래 비중",
    "rnd_intensity": "R&D 집중도",
    "capex_total": "CAPEX Total",
    "annual_return_%": "연수익률",
    "annual_mdd_%": "연간 MDD",
    "volume_mean": "거래량",
    "ma20_ratio_mean": "MA20 대비 비율",
    "vkospi_mean": "변동성지수",
    "latest_close": "최근 종가",
    "warning_stock": "투자경고 여부",
}


METRIC_DESCRIPTIONS: dict[str, str] = {
    "sales_growth": "성장성 방향을 보여주는 핵심 재무 지표입니다.",
    "operating_margin": "영업 단계 수익성 부담 여부를 판단하는 핵심 지표입니다.",
    "roe": "자기자본 대비 수익성 수준을 확인하는 지표입니다.",
    "fcf": "투자·운전자본 변동을 반영한 현금창출력을 확인하는 지표입니다.",
    "debt_ratio": "재무 레버리지와 안정성 부담을 확인하는 지표입니다.",
    "current_ratio_%": "단기 지급능력과 유동성 버퍼를 확인하는 지표입니다.",
    "ocf_coverage": "영업현금흐름으로 이자성차입금을 얼마나 커버할 수 있는지 보여주는 상환재원 지표입니다.",
    "net_debt_to_ebitda": "순차입금이 EBITDA 대비 몇 배인지 보여주는 차입 부담 지표입니다.",
    "debt_to_ebitda": "총이자성차입금이 EBITDA 대비 몇 배인지 보여주는 차입 부담 지표입니다.",
    "ebitda_interest_coverage": "EBITDA로 이자비용을 감당할 수 있는 정도를 보여주는 지표입니다.",
    "interest_coverage": "영업이익으로 이자비용을 감당할 수 있는 정도를 보여주는 지표입니다.",
    "debt_due_within_1y_ratio": "총이자성차입금 중 1년 내 상환 부담이 큰 비중을 보여주는 만기구조 지표입니다.",
    "rnd_intensity": "매출 대비 연구개발비 비중으로 딥테크 투자강도를 보여주는 보조 지표입니다.",
    "capex_total": "현금흐름표 기준 유형·무형자산 취득 합계로 과거 투자 집행 규모를 보여주는 지표입니다.",
    "annual_return_%": "해당 연도 주가 성과를 보여주는 지표입니다.",
    "annual_mdd_%": "투자자가 경험할 수 있는 최대 낙폭 위험을 보여주는 지표입니다.",
    "volume_mean": "해당 연도 평균 거래량을 통해 시장 관심과 유동성을 확인하는 지표입니다.",
    "ma20_ratio_mean": "현재 가격이 20일 이동평균선(MA20) 대비 얼마나 떨어져/올라가 있는지 보여주는 지표입니다.",
    "vkospi_mean": "시장 변동성 환경을 함께 확인하기 위한 보조 지표입니다.",
}


def _build_report_points_from_metrics(
    *,
    company_name: str,
    evidence_by_metric: dict[str, dict[str, Any]],
) -> tuple[list[str], list[str]]:
    report_points: list[str] = []
    missing_metrics: list[str] = []
    mandatory_order = [
        "sales_growth",
        "operating_margin",
        "roe",
        "fcf",
        "debt_ratio",
        "annual_return_%",
        "annual_mdd_%",
        "volume_mean",
        "ma20_ratio_mean",
        "vkospi_mean",
    ]
    for metric in mandatory_order:
        label = METRIC_LABELS.get(metric, metric)
        if metric in evidence_by_metric:
            ev = evidence_by_metric[metric]
            value_text = _fmt_metric_value(ev.get("value"), ev.get("unit"))
            period = ev.get("period") or "최근"
            report_points.append(
                f"{label}: {company_name} {period} 기준 {label} 값은 {value_text}이며, {METRIC_DESCRIPTIONS.get(metric, '재무·주가 판단에 필요한 지표입니다')}"
            )
        else:
            missing_metrics.append(label)

    return report_points, missing_metrics


def build_auditor_safe_finance_packet(
    *,
    company_dir: str,
    company_name: str,
    finance_path: Path,
    stock_path: Path,
    warning_path: Path,
    finance_result: dict[str, Any],
    stock_result: dict[str, Any],
    warning_info: dict[str, Any],
    llm_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """prompts.py 분석 결과를 보고서에 살리고, audit claims는 CSV 기반으로 안정화한다."""
    llm_data = dict(llm_data or {})

    finance_rows = finance_result.get("finance_data") if isinstance(finance_result, dict) else []
    stock_metrics = stock_result.get("annual_metrics") if isinstance(stock_result, dict) else []
    yearly_summary = stock_result.get("yearly_summary") if isinstance(stock_result, dict) else []
    recent_1m = stock_result.get("recent_1m") if isinstance(stock_result, dict) else []

    finance_rows_list = finance_rows if isinstance(finance_rows, list) else []
    latest_fin = _latest_row(finance_rows_list)
    latest_annual_fin = _latest_annual_financial_row(finance_rows_list)
    latest_interim_fin = _latest_interim_financial_row(finance_rows_list)
    latest_stock = _latest_row(stock_metrics if isinstance(stock_metrics, list) else [])
    latest_yearly = _latest_row(yearly_summary if isinstance(yearly_summary, list) else [])
    latest_recent = _latest_recent_stock(recent_1m if isinstance(recent_1m, list) else [])

    year = int(_num(latest_annual_fin.get("year")) or _num(latest_fin.get("year")) or _num(latest_stock.get("year")) or 0) or None
    latest_fin_year = int(_num(latest_fin.get("year")) or year or 0) or None
    annual_year = int(_num(latest_annual_fin.get("year")) or year or 0) or None
    interim_year = int(_num(latest_interim_fin.get("year")) or 0) or None
    stock_year = int(_num(latest_stock.get("year")) or year or 0) or None
    yearly_stock_year = int(_num(latest_yearly.get("year")) or stock_year or 0) or None
    latest_date = latest_recent.get("date")
    annual_screening_period = _financial_period_label(latest_annual_fin)
    interim_reference_period = _financial_period_label(latest_interim_fin)

    finance_source = _clean_source_name(finance_path)
    stock_source = _clean_source_name(stock_path)
    warning_source = _clean_source_name(warning_path)

    evidences: list[dict[str, Any]] = []
    claims: list[dict[str, Any]] = []
    evidence_by_metric: dict[str, dict[str, Any]] = {}

    def add_metric(
        *,
        idx: int,
        source_type: str,
        source: str,
        row: dict[str, Any],
        metric: str,
        unit: str | None,
        period: str | int | None,
        digits: int = 2,
        prompt_rationale: str | None = None,
    ) -> None:
        value = row.get(metric)
        value_n = _num(value)
        if value_n is None or period in (None, ""):
            return
        label = METRIC_LABELS.get(metric, metric)
        value_text = _fmt_metric_value(value_n, unit, digits=digits)
        evidence_id = f"finance.ev.{idx:03d}"
        ev = _evidence(
            evidence_id=evidence_id,
            source_type=source_type,
            source=source,
            metric=metric,
            label=label,
            value=value_n,
            unit=unit,
            period=period,
            snippet=(
                f"{company_name} {period} 기준 {label} 값은 {value_text}입니다."
                + (f" (basis={prompt_rationale})" if prompt_rationale else "")
            ),
            prompt_rationale=(f"basis={prompt_rationale}" if prompt_rationale else None),
        )
        evidences.append(ev)
        evidence_by_metric[metric] = ev
        claims.append(
            _claim(
                f"finance.safe_cl.{idx:03d}",
                f"{company_name} {period} 기준 {label} 값은 {value_text}입니다.",
                [evidence_id],
            )
        )

    add_metric(idx=1, source_type="financial_csv", source=finance_source, row=latest_annual_fin, metric="sales_growth", unit="%", period=annual_year, prompt_rationale=str(latest_annual_fin.get("sales_growth_basis") or "LATEST_ANNUAL_FINANCIAL_ROW"))
    add_metric(idx=2, source_type="financial_csv", source=finance_source, row=latest_annual_fin, metric="operating_margin", unit="%", period=annual_year, prompt_rationale="LATEST_ANNUAL_FINANCIAL_ROW")
    add_metric(idx=3, source_type="financial_csv", source=finance_source, row=latest_annual_fin, metric="roe", unit="%", period=annual_year, prompt_rationale="LATEST_ANNUAL_FINANCIAL_ROW")
    add_metric(idx=4, source_type="financial_csv", source=finance_source, row=latest_annual_fin, metric="fcf", unit="원", period=annual_year, digits=0, prompt_rationale="LATEST_ANNUAL_FINANCIAL_ROW")
    add_metric(idx=5, source_type="financial_csv", source=finance_source, row=latest_annual_fin, metric="debt_ratio", unit="%", period=annual_year, prompt_rationale="LATEST_ANNUAL_FINANCIAL_ROW")
    add_metric(idx=6, source_type="financial_csv", source=finance_source, row=latest_annual_fin, metric="current_ratio_%", unit="%", period=annual_year, prompt_rationale="LATEST_ANNUAL_FINANCIAL_ROW")
    add_metric(idx=14, source_type="financial_csv", source=finance_source, row=latest_annual_fin, metric="ocf_coverage", unit="배", period=annual_year, prompt_rationale="LATEST_ANNUAL_FINANCIAL_ROW")
    add_metric(idx=15, source_type="financial_csv", source=finance_source, row=latest_annual_fin, metric="net_debt_to_ebitda", unit="배", period=annual_year, prompt_rationale="LATEST_ANNUAL_FINANCIAL_ROW")
    add_metric(idx=16, source_type="financial_csv", source=finance_source, row=latest_annual_fin, metric="ebitda_interest_coverage", unit="배", period=annual_year, prompt_rationale="LATEST_ANNUAL_FINANCIAL_ROW")
    add_metric(idx=17, source_type="financial_csv", source=finance_source, row=latest_annual_fin, metric="debt_due_within_1y_ratio", unit="%", period=annual_year, prompt_rationale="LATEST_ANNUAL_FINANCIAL_ROW")
    add_metric(idx=18, source_type="financial_csv", source=finance_source, row=latest_annual_fin, metric="rnd_intensity", unit="%", period=annual_year, prompt_rationale="LATEST_ANNUAL_FINANCIAL_ROW")
    add_metric(idx=19, source_type="financial_csv", source=finance_source, row=latest_annual_fin, metric="capex_total", unit="원", period=annual_year, digits=0, prompt_rationale="LATEST_ANNUAL_FINANCIAL_ROW")
    add_metric(idx=7, source_type="stock_csv", source=stock_source, row=latest_stock, metric="annual_return_%", unit="%", period=stock_year)
    add_metric(idx=8, source_type="stock_csv", source=stock_source, row=latest_stock, metric="annual_mdd_%", unit="%", period=stock_year)
    add_metric(idx=9, source_type="stock_csv", source=stock_source, row=latest_yearly, metric="volume_mean", unit="주", period=yearly_stock_year, digits=0)
    add_metric(idx=10, source_type="stock_csv", source=stock_source, row=latest_yearly, metric="ma20_ratio_mean", unit="배", period=yearly_stock_year, digits=4)
    add_metric(idx=11, source_type="stock_csv", source=stock_source, row=latest_yearly, metric="vkospi_mean", unit=None, period=yearly_stock_year)

    latest_close = latest_recent.get("close")
    if latest_date and _num(latest_close) is not None:
        evidence_id = "finance.ev.012"
        ev = _evidence(
            evidence_id=evidence_id,
            source_type="stock_csv",
            source=stock_source,
            metric="latest_close",
            label="최근 종가",
            value=_num(latest_close),
            unit="원",
            period=latest_date,
            snippet=f"{company_name} {latest_date} 최근 종가 값은 {_fmt_metric_value(latest_close, '원')}입니다.",
        )
        evidences.append(ev)
        evidence_by_metric["latest_close"] = ev

    if warning_info:
        warning_flag = bool(warning_info.get("warning"))
        evidence_id = "finance.ev.013"
        ev = _evidence(
            evidence_id=evidence_id,
            source_type="warning_stock_csv",
            source=warning_source,
            metric="warning_stock",
            label="투자경고 여부",
            value=1 if warning_flag else 0,
            unit=None,
            period=warning_info.get("date") or warning_info.get("source_date") or "최근",
            snippet=(
                warning_info.get("message")
                or f"{company_name} 투자경고종목 해당 여부 값은 {1 if warning_flag else 0}입니다."
            ),
        )
        evidences.append(ev)
        evidence_by_metric["warning_stock"] = ev

    if not claims and evidences:
        first = evidences[0]
        claims.append(
            _claim(
                "finance.safe_cl.001",
                f"{company_name} finance 데이터에서 {first.get('label') or first.get('metric')} 값은 {first.get('value')}입니다.",
                [str(first.get("evidence_id"))],
            )
        )

    report_core_points, missing_metrics = _build_report_points_from_metrics(
        company_name=company_name,
        evidence_by_metric=evidence_by_metric,
    )

    key_thesis: list[str] = []
    # Finance Agent의 핵심 thesis는 재실행 안정성을 위해 CSV-grounded annual evidence를 우선한다.
    for point in report_core_points[:5]:
        clean_point = re.sub(r"\s*\(검증값:.*?\)$", "", point).strip()
        if clean_point and clean_point not in key_thesis:
            key_thesis.append(clean_point)
    for value in (llm_data.get("key_thesis") or llm_data.get("key_findings") or []):
        text = _clean_text(value, 220)
        if text and text not in key_thesis and len(key_thesis) < 8:
            key_thesis.append(text)


    # LLM 문장은 raw_payload에 보존하되, 최종 summary/key_risks는 CSV evidence 기반으로 재작성한다.
    # 이유: annual/interim 기간 혼재, 과도한 낙관적 domain_label을 방지하기 위함.
    llm_key_risks = [_clean_text(v, 220) for v in (llm_data.get("key_risks") or []) if _clean_text(v, 220)]

    def _metric_value(metric: str) -> float | None:
        return _num(evidence_by_metric.get(metric, {}).get("value"))

    def _period(metric: str) -> str:
        return str(evidence_by_metric.get(metric, {}).get("period") or annual_year or "")

    def _add_unique(target: list[str], text: str) -> None:
        text = _clean_text(text, 260)
        if text and text not in target:
            target.append(text)

    key_risks: list[str] = []
    debt_ratio_v = _metric_value("debt_ratio")
    current_ratio_v = _metric_value("current_ratio_%")
    ocf_cov_v = _metric_value("ocf_coverage")
    nd_ebitda_v = _metric_value("net_debt_to_ebitda")
    ebitda_icr_v = _metric_value("ebitda_interest_coverage")
    due_1y_v = _metric_value("debt_due_within_1y_ratio")
    operating_margin_v = _metric_value("operating_margin")
    fcf_v = _metric_value("fcf")
    annual_mdd_v = _num(latest_stock.get("annual_mdd_%"))

    if debt_ratio_v is not None and debt_ratio_v >= 150:
        _add_unique(key_risks, f"{annual_year}년 부채비율은 {_fmt_metric_value(debt_ratio_v, '%')}로 재무 레버리지 부담을 확인해야 합니다.")
    if current_ratio_v is not None and current_ratio_v < 100:
        _add_unique(key_risks, f"{annual_year}년 유동비율은 {_fmt_metric_value(current_ratio_v, '%')}로 단기 지급능력 버퍼가 충분한지 확인해야 합니다.")
    if ocf_cov_v is not None and ocf_cov_v < 0.4:
        _add_unique(key_risks, f"{annual_year}년 OCF Coverage는 {_fmt_metric_value(ocf_cov_v, '배')}로 영업현금흐름만으로 이자성차입금을 빠르게 축소하기에는 제한적입니다.")
    if due_1y_v is not None and due_1y_v >= 40:
        _add_unique(key_risks, f"{annual_year}년 1년 내 만기도래 비중은 {_fmt_metric_value(due_1y_v, '%')}로 차환 일정과 만기 분산 확인이 필요합니다.")
    if ebitda_icr_v is not None and ebitda_icr_v < 3:
        _add_unique(key_risks, f"{annual_year}년 EBITDA 이자보상배율은 {_fmt_metric_value(ebitda_icr_v, '배')}로 이자비용 감당 여력을 추가 점검해야 합니다.")
    if operating_margin_v is not None and operating_margin_v < 0:
        _add_unique(key_risks, f"{annual_year}년 영업이익률은 {_fmt_metric_value(operating_margin_v, '%')}로 본업 수익성 부담을 확인해야 합니다.")
    if fcf_v is not None and fcf_v < 0:
        _add_unique(key_risks, f"{annual_year}년 FCF는 {_fmt_metric_value(fcf_v, '원')}로 투자 후 현금흐름 버퍼가 약합니다.")
    if annual_mdd_v is not None and annual_mdd_v <= -25:
        _add_unique(key_risks, f"연간 MDD {_fmt_metric_value(annual_mdd_v, '%')}로 주가 낙폭 리스크를 확인해야 합니다.")
    for text in llm_key_risks:
        # LLM의 연도 혼재 문장은 뒤로 밀되, 명확한 수치 기반 리스크만 보조로 유지한다.
        if len(key_risks) < 8 and any(token in text for token in ("부채", "차입", "현금", "이자", "만기", "FCF", "R&D")):
            _add_unique(key_risks, text)
    key_risks = key_risks[:8]

    def _safe_metric_text(metric: str, unit: str | None, default: str = "확인 제한") -> str:
        value = _metric_value(metric)
        if value is None:
            return default
        return _fmt_metric_value(value, unit)

    summary_parts: list[str] = []
    annual_label = annual_screening_period or (f"{annual_year} 사업보고서" if annual_year else "최신 사업보고서")
    summary_parts.append(
        f"{company_name}는 {annual_label} 기준 매출성장률 {_safe_metric_text('sales_growth', '%')}, 영업이익률 {_safe_metric_text('operating_margin', '%')}, 부채비율 {_safe_metric_text('debt_ratio', '%')}를 보입니다."
    )
    repayment_text = (
        f"OCF Coverage {_safe_metric_text('ocf_coverage', '배')}, "
        f"Net Debt/EBITDA {_safe_metric_text('net_debt_to_ebitda', '배')}, "
        f"EBITDA 이자보상배율 {_safe_metric_text('ebitda_interest_coverage', '배')}"
    )
    summary_parts.append(f"상환능력 측면에서는 {repayment_text}를 함께 확인합니다." if "확인 제한" not in repayment_text else f"상환능력 측면에서는 {repayment_text} 항목의 확인 가능 여부를 함께 점검합니다.")
    maturity_text = (
        f"1년 내 만기도래 비중은 {_safe_metric_text('debt_due_within_1y_ratio', '%')}, "
        f"유동비율은 {_safe_metric_text('current_ratio_%', '%')}"
    )
    summary_parts.append(f"만기구조 측면에서는 {maturity_text}를 기준으로 차환 부담과 단기 지급능력을 점검합니다." if "확인 제한" not in maturity_text else f"만기구조 측면에서는 {maturity_text}로 확인되며, 차환 부담과 단기 지급능력의 추가 확인이 필요합니다.")
    if interim_reference_period:
        summary_parts.append(f"{interim_reference_period} 데이터는 최신 분기 참고용으로 보존하되, 핵심 심사용 재무지표는 {annual_label} 기준으로 해석합니다.")
    summary = " ".join(summary_parts)


    def _metric_snapshot(name: str, metric: str, formula: str, interpretation: str) -> dict[str, Any]:
        ev = evidence_by_metric.get(metric)
        if not ev:
            return {
                "name": name,
                "value": None,
                "unit": "",
                "period": "",
                "formula": formula,
                "source_refs": [],
                "missing": True,
                "interpretation": f"{METRIC_LABELS.get(metric, metric)} 데이터가 없어 확인이 필요합니다.",
            }
        return {
            "name": name,
            "value": ev.get("value"),
            "unit": ev.get("unit") or "",
            "period": ev.get("period") or "",
            "formula": formula,
            "source_refs": [ev.get("evidence_id") or ev.get("source") or "financial_csv"],
            "missing": False,
            "interpretation": interpretation,
        }

    metric_snapshots = [
        _metric_snapshot("financial_stability", "debt_ratio", "total_liabilities / total_equity * 100", "부채비율 기준 재무 레버리지 부담을 확인합니다."),
        _metric_snapshot("liquidity_buffer", "current_ratio_%", "current_assets / current_liabilities * 100", "유동비율 기준 단기 지급능력을 확인합니다."),
        _metric_snapshot("repayment_capacity", "ocf_coverage", "operating_cash_flow / total_interest_bearing_debt", "영업현금흐름이 이자성차입금을 얼마나 커버하는지 확인합니다."),
        _metric_snapshot("leverage_to_cash_earnings", "net_debt_to_ebitda", "net_debt / ebitda", "순차입금 부담을 현금성 이익 대비로 확인합니다."),
        _metric_snapshot("interest_coverage", "ebitda_interest_coverage", "ebitda / interest_expense", "EBITDA 기준 이자비용 감당 능력을 확인합니다."),
        _metric_snapshot("debt_maturity_structure", "debt_due_within_1y_ratio", "(short_term_borrowings + current_portion_lt_debt) / total_interest_bearing_debt * 100", "1년 내 상환 부담이 총이자성차입금에서 차지하는 비중을 확인합니다."),
        _metric_snapshot("cashflow_buffer", "fcf", "operating_cash_flow - capex_total", "투자 집행 후 잔여 자유현금흐름을 확인합니다."),
        _metric_snapshot("growth", "sales_growth", "annual sales YoY growth", "최신 사업보고서 기준 매출 성장 방향을 확인합니다."),
        _metric_snapshot("profitability", "operating_margin", "operating_income / sales * 100", "영업 단계 수익성 회복 여부를 확인합니다."),
        _metric_snapshot("rnd_intensity", "rnd_intensity", "rnd / sales * 100", "딥테크 기업의 연구개발 투자강도를 확인합니다."),
    ]

    data_gaps = []
    for snap in metric_snapshots:
        if snap.get("missing"):
            data_gaps.append(f"{snap.get('name')} 산출을 위한 {snap.get('formula')} 데이터 확인 필요")
    if missing_metrics:
        data_gaps.extend([f"필수 지표 누락: {m}" for m in missing_metrics])

    required_followups = []
    if evidence_by_metric.get("debt_due_within_1y_ratio") and _num(evidence_by_metric["debt_due_within_1y_ratio"].get("value")) is not None:
        if (_num(evidence_by_metric["debt_due_within_1y_ratio"].get("value")) or 0) >= 45:
            required_followups.append("단기차입금·유동성장기부채 만기별 상환 스케줄과 차환 계획 확인")
    if not required_followups:
        required_followups.append("이자비용, 차입금 만기별 잔액, 약정/담보 조건 확인")
    if data_gaps:
        required_followups.append("missing=true 지표의 원천 계정 또는 DART 주석 재확인")

    condition_candidates = [
        "최신 사업보고서 기준 부채비율·유동비율·이자보상능력의 내부 기준 충족 여부 확인",
        "차입금 만기구조와 1년 내 상환 부담에 대한 차환 가능성 점검",
        "FCF와 OCF Coverage를 기준으로 상환재원 지속성 확인",
    ]

    present_count = sum(1 for snap in metric_snapshots if not snap.get("missing"))
    total_count = max(len(metric_snapshots), 1)
    data_coverage = round(present_count / total_count, 2)
    missing_critical_count = sum(1 for snap in metric_snapshots[:7] if snap.get("missing"))

    # Conservative finance-only signal.  변수축은 Basel 신용위험관리 원칙과
    # Beaver/Altman/Ohlson 계열 재무비율 기반 부실예측 문헌의 공통 축
    # (레버리지, 유동성, 현금흐름, 수익성, 차입부담)을 따른다.
    # 아래 cutoff는 내부 승인/부결 기준이 아니라 제출·시연용 보수적 domain signal 산식이다.
    score = 0.65
    score_reasons: list[str] = []

    if debt_ratio_v is None:
        score -= 0.08; score_reasons.append("debt_ratio_missing")
    elif debt_ratio_v >= 200:
        score -= 0.18; score_reasons.append("debt_ratio_ge_200")
    elif debt_ratio_v >= 150:
        score -= 0.12; score_reasons.append("debt_ratio_ge_150")
    elif debt_ratio_v < 100:
        score += 0.06; score_reasons.append("debt_ratio_lt_100")

    if current_ratio_v is None:
        score -= 0.06; score_reasons.append("current_ratio_missing")
    elif current_ratio_v < 80:
        score -= 0.12; score_reasons.append("current_ratio_lt_80")
    elif current_ratio_v < 100:
        score -= 0.08; score_reasons.append("current_ratio_lt_100")
    elif current_ratio_v >= 120:
        score += 0.04; score_reasons.append("current_ratio_ge_120")

    if ocf_cov_v is None:
        score -= 0.08; score_reasons.append("ocf_coverage_missing")
    elif ocf_cov_v < 0.2:
        score -= 0.14; score_reasons.append("ocf_coverage_lt_0_2")
    elif ocf_cov_v < 0.4:
        score -= 0.08; score_reasons.append("ocf_coverage_lt_0_4")
    elif ocf_cov_v >= 1.0:
        score += 0.08; score_reasons.append("ocf_coverage_ge_1")

    if due_1y_v is None:
        score -= 0.06; score_reasons.append("debt_due_within_1y_missing")
    elif due_1y_v >= 60:
        score -= 0.12; score_reasons.append("debt_due_within_1y_ge_60")
    elif due_1y_v >= 40:
        score -= 0.08; score_reasons.append("debt_due_within_1y_ge_40")

    if ebitda_icr_v is None:
        score -= 0.06; score_reasons.append("ebitda_interest_coverage_missing")
    elif ebitda_icr_v < 1.5:
        score -= 0.15; score_reasons.append("ebitda_interest_coverage_lt_1_5")
    elif ebitda_icr_v < 3:
        score -= 0.08; score_reasons.append("ebitda_interest_coverage_lt_3")
    elif ebitda_icr_v >= 8:
        score += 0.05; score_reasons.append("ebitda_interest_coverage_ge_8")

    if nd_ebitda_v is None:
        score -= 0.05; score_reasons.append("net_debt_to_ebitda_missing")
    elif nd_ebitda_v > 4:
        score -= 0.12; score_reasons.append("net_debt_to_ebitda_gt_4")
    elif nd_ebitda_v > 3:
        score -= 0.08; score_reasons.append("net_debt_to_ebitda_gt_3")
    elif nd_ebitda_v <= 2:
        score += 0.05; score_reasons.append("net_debt_to_ebitda_le_2")

    if operating_margin_v is not None:
        if operating_margin_v < 0:
            score -= 0.08; score_reasons.append("operating_margin_negative")
        elif operating_margin_v >= 5:
            score += 0.04; score_reasons.append("operating_margin_ge_5")
    if fcf_v is not None and fcf_v > 0:
        score += 0.04; score_reasons.append("fcf_positive")
    elif fcf_v is not None and fcf_v < 0:
        score -= 0.08; score_reasons.append("fcf_negative")

    score -= min(missing_critical_count * 0.04, 0.16)
    domain_signal = round(max(0.0, min(1.0, score)), 2)
    if data_coverage < 0.45:
        domain_label = "insufficient"
    elif domain_signal >= 0.70:
        domain_label = "positive"
    elif domain_signal >= 0.55:
        domain_label = "neutral"
    elif domain_signal >= 0.35:
        domain_label = "caution"
    else:
        domain_label = "critical"

    key_findings = list(dict.fromkeys(report_core_points[:5] + key_thesis[:3]))[:8]

    source_contexts = [
        f"financial_csv={finance_source}",
        f"stock_csv={stock_source}",
        f"warning_stock_csv={warning_source}",
        "prompts.py is used for LLM interpretation, but final summary/domain_label/domain_signal are evidence-grounded and deterministic.",
        "First Auditor claims are CSV-grounded one-to-one evidence claims for stable actual-information verification.",
    ]
    if missing_metrics:
        source_contexts.append("필수 지표 산출 한계: " + ", ".join(missing_metrics))

    packet = {
        "agent_name": "finance",
        "company_name": company_name,
        "company_dir": company_dir,
        "industry_type": llm_data.get("industry_type") or "deeptech_semiconductor",
        "summary": summary,
        "key_thesis": key_thesis[:8],
        "key_risks": key_risks[:8],
        "report_core_points": report_core_points[:12],
        "missing_prompt_metrics": missing_metrics,
        "evidence": evidences,
        "claims": claims,
        "warning_note": warning_info.get("message") if isinstance(warning_info, dict) else None,
        "domain_label": domain_label,
        "domain_signal": domain_signal,
        "metric_snapshots": metric_snapshots,
        "key_findings": key_findings,
        "condition_candidates": condition_candidates,
        "required_followups": required_followups,
        "data_gaps": data_gaps,
        "dma_inputs": {
            "data_coverage": data_coverage,
            "source_authority_score": 0.9,
            "recency_score": 0.9 if interim_reference_period else 0.8,
            "conflict_count": 0,
            "missing_critical_count": missing_critical_count,
        },
        "source_contexts": source_contexts,
        "raw_payload": {
            "latest_financial_row": latest_fin,
            "latest_annual_financial_row": latest_annual_fin,
            "latest_interim_financial_row": latest_interim_fin,
            "annual_screening_period": annual_screening_period,
            "interim_reference_period": interim_reference_period,
            "latest_stock_metric": latest_stock,
            "latest_yearly_summary": latest_yearly,
            "latest_recent_stock_row": latest_recent,
            "finance_metric_policy": "core_finance_metrics_use_latest_annual_report; interim_report_is_reference_only",
            "domain_signal_policy": {
                "policy_name": "conservative_credit_risk_ratio_rulebook",
                "role": "finance_only_domain_signal_not_final_approval",
                "score_reasons": score_reasons,
                "literature_basis": [
                    "Basel Committee Principles for the Management of Credit Risk: sound credit-granting, measurement, monitoring and control process",
                    "Beaver 1966: financial ratios as predictors of failure",
                    "Altman 1968: financial ratios and discriminant analysis for bankruptcy prediction",
                    "Ohlson 1980: financial ratios and probabilistic prediction of bankruptcy"
                ]
            },
            "audit_policy": "prompts_py_used_for_interpretation_claims_grounded_by_local_csv",
        },
    }

    packet["agent_summary"] = {
        "agent": "finance",
        "company": {
            "name": company_name,
            "ticker": (stock_result.get("meta") or {}).get("ticker") if isinstance(stock_result, dict) else "",
            "field": "반도체",
        },
        "company_name": company_name,
        "industry_type": packet.get("industry_type") or "deeptech_semiconductor",
        "as_of": annual_screening_period or str(year or ""),
        "summary": summary,
        "domain_label": domain_label,
        "domain_signal": domain_signal,
        "metric_snapshots": metric_snapshots,
        "key_findings": key_findings,
        "key_thesis": key_thesis[:8],
        "key_risks": key_risks[:8],
        "condition_candidates": condition_candidates,
        "required_followups": required_followups,
        "data_gaps": data_gaps,
        "dma_inputs": packet["dma_inputs"],
        "warning_note": packet.get("warning_note"),
        "annual_screening_period": annual_screening_period,
        "interim_reference_period": interim_reference_period,
    }

    return packet


def to_chair_view(packet: dict[str, Any]) -> dict[str, Any]:
    """Finance Agent terminal/Chair용 JSON을 prompts.py 스키마에 맞춰 추출한다.

    기존 Chair 호환을 위해 company_name, industry_type, key_thesis도 함께 남긴다.
    claims, raw_payload, source_contexts 등 auditor 전용 필드는 제외한다.
    """
    summary = packet.get("agent_summary")
    if isinstance(summary, dict) and summary:
        return dict(summary)
    return {
        "agent": "finance",
        "company": {"name": packet.get("company_name") or packet.get("company") or "", "ticker": "", "field": "반도체"},
        "company_name": packet.get("company_name") or packet.get("company") or "",
        "industry_type": packet.get("industry_type") or "deeptech_semiconductor",
        "as_of": "",
        "summary": packet.get("summary") or "",
        "domain_label": packet.get("domain_label") or "insufficient",
        "domain_signal": packet.get("domain_signal") or 0.0,
        "metric_snapshots": packet.get("metric_snapshots") or [],
        "key_findings": packet.get("key_findings") or [],
        "key_thesis": (packet.get("key_thesis") or [])[:8],
        "key_risks": (packet.get("key_risks") or [])[:8],
        "condition_candidates": packet.get("condition_candidates") or [],
        "required_followups": packet.get("required_followups") or [],
        "data_gaps": packet.get("data_gaps") or [],
        "dma_inputs": packet.get("dma_inputs") or {
            "data_coverage": 0.0,
            "source_authority_score": 0.0,
            "recency_score": 0.0,
            "conflict_count": 0,
            "missing_critical_count": 0,
        },
        "warning_note": packet.get("warning_note"),
    }


def run_finance_agent(company_name: str, display_name: str | None = None) -> dict:
    finance_path, stock_path, resolved_name = resolve_company_files(company_name, display_name)
    display_name = (display_name or _safe_company_display(resolved_name, fallback=resolved_name)).strip()
    input_manifest_context = build_agent_input_manifest_context(company_dir=resolved_name, company_name=display_name, field="반도체")
    finance_path, stock_path = _resolve_finance_inputs_from_manifest_context(input_manifest_context, finance_path, stock_path)

    print(f"[Finance Agent] 시작: {display_name} / {resolved_name}")
    print(f"[Finance Agent] input manifests: {input_manifest_context.get('input_manifest_count', 0)}")
    print(f"[Finance Agent] financial_csv: {finance_path}")
    print(f"[Finance Agent] stock_csv: {stock_path}")

    try:
        warning_path = _canonical_warning_csv_path() if callable(_canonical_warning_csv_path) else WORKSPACE_DIR / "투자경고종목.csv"
    except Exception:
        warning_path = WORKSPACE_DIR / "투자경고종목.csv"

    if not finance_path.exists():
        raise FileNotFoundError(f"재무 데이터 파일을 찾을 수 없습니다: {finance_path}")

    if not stock_path.exists():
        raise FileNotFoundError(f"주식 데이터 파일을 찾을 수 없습니다: {stock_path}")

    if not warning_path.exists():
        print(f"[경고] 투자경고종목 데이터 파일을 찾을 수 없습니다: {warning_path}. 경고 검사를 생략합니다.")
        warning_info = {"warning": False, "message": None, "source_date": None}
    else:
        warning_info = check_warning_stock(str(warning_path), display_name)

    finance_result = load_finance_data(str(finance_path))
    stock_result = load_stock_data(str(stock_path))

    # 팀원이 작성한 prompts.py를 그대로 사용한다.
    prompt = build_prompt(
        company_name=display_name,
        finance_result=finance_result,
        stock_result=stock_result,
        warning_info=warning_info,
    )

    def get_extended_data(start_date: str, end_date: str) -> str:
        extended_data = get_stock_data_range(str(stock_path), start_date, end_date)
        return build_extended_prompt(prompt, extended_data, start_date, end_date)

    llm_data: dict[str, Any] = {}
    try:
        response = analyze_finance(prompt, get_extended_data=get_extended_data)
        if hasattr(response, "model_dump"):
            llm_data = response.model_dump()
        elif hasattr(response, "dict"):
            llm_data = response.dict()
        else:
            llm_data = dict(response) if isinstance(response, dict) else {}
    except Exception as exc:
        # Gemini가 특정 기업에서 JSON 스키마를 깨뜨리거나 domain_signal에 문자열을
        # 반환하더라도 0→3 전체 파이프라인을 중단하지 않는다.
        # 최종 Finance packet의 evidence/claims/domain_signal은 아래
        # build_auditor_safe_finance_packet()에서 CSV 기반으로 다시 산출되므로,
        # 여기서는 LLM 요약만 보수적 fallback으로 대체한다.
        print(f"[finance] Gemini LLM 분석 실패 → 로컬 CSV 기반 Finance packet으로 계속 진행합니다: {exc}")
        llm_data = {
            "agent": "finance",
            "company_name": display_name,
            "industry_type": "deeptech_semiconductor",
            "summary": "제공된 로컬 재무·주가 데이터 기준으로 핵심 지표를 점검했습니다.",
            "key_thesis": [],
            "key_risks": ["Gemini 응답 형식 오류로 LLM 서술은 제한되며, CSV 기반 정량 패킷을 우선 사용합니다."],
            "warning_note": None,
            "llm_error": str(exc)[:500],
            "llm_fallback_policy": "pipeline_continues_with_csv_grounded_finance_packet",
        }

    # 1) Compact audit packet 생성 (auditor 검증용 구조 유지)
    audit_packet = build_auditor_safe_finance_packet(
        company_dir=company_name,
        company_name=display_name,
        finance_path=finance_path,
        stock_path=stock_path,
        warning_path=warning_path,
        finance_result=finance_result,
        stock_result=stock_result,
        warning_info=warning_info,
        llm_data=llm_data,
    )

    # 2) 최신 Agent handoff 입력 맥락: manifest + output_files preview를 packet에 보존한다.
    audit_packet["agent_input_manifest_context"] = input_manifest_context
    audit_packet.setdefault("source_contexts", []).append(
        "agent_input_manifest_context: every *_manifest.json and its output_files were discovered before Finance Agent execution."
    )
    if isinstance(audit_packet.get("raw_payload"), dict):
        audit_packet["raw_payload"]["agent_input_manifest_context"] = input_manifest_context

    # 3) Chair JSON과 audit packet을 분리하고, 각각 별도 JSON으로 저장한다.
    chair_json = to_chair_view(audit_packet)
    finance_json_path, packet_json_path = finance_output_paths(finance_path, display_name)
    manifest_path = finance_path.parent / "finance_agent_manifest.json"
    write_json(finance_json_path, chair_json)
    write_json(packet_json_path, audit_packet)
    write_json(manifest_path, {
        "agent": "finance_agent",
        "status": "OK",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "company": display_name,
        "company_dir": resolved_name,
        "input_manifest_count": input_manifest_context.get("input_manifest_count", 0),
        "input_manifests": [x.get("manifest_path") for x in input_manifest_context.get("intake_manifests", [])],
        "output_files": {
            "chair_json": _rel_path(finance_json_path),
            "finance_agent_packet_json": _rel_path(packet_json_path),
            "finance_agent_manifest_json": _rel_path(manifest_path),
        },
        "decision_label_scope": "finance_agent_domain_signal_only__approval_labels_reserved_for_auditor_and_chair",
    })

    print(f"[Finance Agent] manifest 저장: {manifest_path}")
    print("[Finance Agent] status: OK")

    return {
        "chair_json": chair_json,
        "_audit_packet": audit_packet,
        "output_files": {
            "finance_json": str(finance_json_path),
            "finance_agent_packet_json": str(packet_json_path),
            "finance_agent_manifest_json": str(manifest_path),
        },
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Finance Agent")
    parser.add_argument(
        "--company",
        type=str,
        required=True,
        help="표시용 회사명. 비우면 company.yaml의 corp_name 사용",
    )

    args = parser.parse_args(argv)
    result = run_finance_agent(args.company)

    # terminal 출력은 Chair Agent에 전달되는 경량 JSON만 사용한다.
    print("\n[분석 결과 (Chair View)]")
    print(json.dumps(result["chair_json"], ensure_ascii=False, indent=2))
    return 0
