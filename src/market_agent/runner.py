from __future__ import annotations

import argparse
import json
import math
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

FORBIDDEN_OUTPUT_TERMS = ["매수", "매도", "보유", "투자의견", "목표주가", "적정가", "승인", "부결"]
AFFILIATE_LENS = [
    "JB금융지주",
    "전북은행",
    "광주은행",
    "JB우리캐피탈",
    "JB자산운용",
    "JB인베스트먼트",
]
METHODOLOGY_BASIS = {
    "price_momentum_signal": "Jegadeesh_Titman_price_momentum_3_to_12_months",
    "relative_sector_momentum_signal": "Moskowitz_Grinblatt_industry_momentum",
    "market_sensitivity_signal": "Fama_French_common_risk_factor_market_model_proxy",
    "lead_lag_signal": "Hou_industry_information_diffusion_lead_lag",
    "sentiment_overheating_signal": "Tetlock_Da_Hirshleifer_Teoh_Baker_Wurgler_attention_sentiment_proxy",
}


def _safe_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        if isinstance(value, str) and not value.strip():
            return None
        x = float(value)
        if math.isnan(x) or math.isinf(x):
            return None
        return x
    except Exception:
        return None


def _clamp(x: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def _round(x: Optional[float], n: int = 4) -> Optional[float]:
    if x is None:
        return None
    return round(float(x), n)


def _pct(x: Optional[float]) -> Optional[float]:
    if x is None:
        return None
    return round(float(x) * 100.0, 4)


def _signal_label(signal: float, insufficient: bool = False) -> str:
    if insufficient:
        return "insufficient"
    if signal >= 0.25:
        return "positive"
    if signal >= -0.10:
        return "neutral"
    if signal >= -0.35:
        return "caution"
    return "critical"


def _find_company_path(field: str, company: str, company_dir: str) -> Path:
    base = Path("data") / field
    candidates = []
    if company:
        candidates.append(base / company)
    if company_dir:
        candidates.append(base / company_dir)
    # Known outputs use Korean company directory; fallback by scanning normalized files.
    for p in candidates:
        if (p / "market" / "intake" / "market_normalized.json").exists():
            return p
    for p in base.glob("*/market/intake/market_normalized.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            if d.get("company_dir") == company_dir or d.get("company") == company:
                return p.parents[2]
        except Exception:
            continue
    return candidates[0] if candidates else base / company


def _load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _component(name: str, signal: float, status: str, basis: Dict[str, Any], findings: List[str], risks: List[str]) -> Dict[str, Any]:
    return {
        "component": name,
        "methodology_reference": METHODOLOGY_BASIS.get(name),
        "status": status,
        "signal": _round(_clamp(signal), 4),
        "basis": basis,
        "findings": findings,
        "risks": risks,
    }


def _score_price_momentum(norm: Dict[str, Any]) -> Dict[str, Any]:
    pm = norm.get("price_momentum") or {}
    pq = norm.get("price_quality_diagnostics") or {}
    r1 = _safe_float(pm.get("return_1m"))
    r3 = _safe_float(pm.get("return_3m"))
    r12x = _safe_float(pm.get("return_12m_ex_recent_1m"))
    gap20 = _safe_float(pm.get("moving_average_gap_20d"))
    gap60 = _safe_float(pm.get("moving_average_gap_60d"))
    reversal = str(pm.get("momentum_reversal_flag") or "")
    corp_review = bool(pq.get("corporate_action_review_recommended"))

    missing = r3 is None or r12x is None
    if missing:
        return _component(
            "price_momentum_signal", 0.0, "insufficient",
            {"return_3m": r3, "return_12m_ex_recent_1m": r12x},
            [], ["가격 모멘텀 산출에 필요한 3개월 또는 12개월-ex-1개월 수익률이 부족합니다."],
        )

    signal = 0.0
    findings: List[str] = []
    risks: List[str] = []
    if r3 >= 0.30:
        signal += 0.18
        findings.append("3개월 가격 모멘텀이 강한 양(+)의 시장 반응을 보입니다.")
    elif r3 >= 0.10:
        signal += 0.10
        findings.append("3개월 가격 모멘텀이 완만한 양(+)의 시장 반응을 보입니다.")
    elif r3 <= -0.20:
        signal -= 0.18
        risks.append("3개월 가격 모멘텀이 뚜렷한 음(-)의 시장 반응을 보입니다.")
    elif r3 < 0:
        signal -= 0.08
        risks.append("3개월 가격 모멘텀이 음(-)의 시장 반응입니다.")

    if r12x >= 0.50:
        signal += 0.08
        findings.append("최근 1개월을 제외한 12개월 모멘텀이 양호합니다.")
    elif r12x < 0:
        signal -= 0.07
        risks.append("최근 1개월을 제외한 12개월 모멘텀이 부진합니다.")

    if gap60 is not None:
        if gap60 >= 0.15:
            signal += 0.05
        elif gap60 <= -0.10:
            signal -= 0.05
    if gap20 is not None and gap60 is not None and gap20 < -0.05 and gap60 > 0.10:
        signal -= 0.04
        risks.append("장기 모멘텀은 남아 있으나 단기 이동평균 괴리가 약화되어 단기 반전 가능성을 확인해야 합니다.")

    if "reversal_down" in reversal:
        signal -= 0.12
        risks.append("long momentum recent reversal down flag가 감지되었습니다.")

    if corp_review:
        signal = min(signal, 0.15) if signal > 0 else signal
        risks.append("close-price-only 수익률이 크므로 가격조정/권리락/무상증자 여부를 수동 확인해야 합니다.")

    status = "strong_positive" if signal >= 0.15 else "positive" if signal > 0.03 else "caution" if signal < -0.08 else "neutral"
    return _component(
        "price_momentum_signal", signal, status,
        {
            "return_unit": pm.get("return_unit", "decimal_return"),
            "return_1m": r1, "return_1m_pct_display": _pct(r1),
            "return_3m": r3, "return_3m_pct_display": _pct(r3),
            "return_12m_ex_recent_1m": r12x, "return_12m_ex_recent_1m_pct_display": _pct(r12x),
            "moving_average_gap_20d": gap20, "moving_average_gap_60d": gap60,
            "momentum_reversal_flag": reversal or None,
            "corporate_action_review_recommended": corp_review,
        }, findings, risks,
    )


def _score_relative_sector(norm: Dict[str, Any]) -> Dict[str, Any]:
    rs = norm.get("relative_sector_momentum") or {}
    rel_peer = _safe_float(rs.get("relative_return_vs_peer_3m"))
    rel_sox = _safe_float(rs.get("relative_return_vs_sox_3m"))
    rank_pct = _safe_float(rs.get("peer_rank_percentile_3m"))
    peer_count = _safe_float(rs.get("peer_return_coverage_count"))
    missing = rel_peer is None
    if missing:
        return _component("relative_sector_momentum_signal", 0.0, "insufficient", dict(rs), [], ["peer 대비 상대수익률이 없습니다."])

    signal = 0.0
    findings: List[str] = []
    risks: List[str] = []
    if rel_peer >= 0.30:
        signal += 0.18
        findings.append("반도체 peer basket 대비 3개월 상대성과가 강합니다.")
    elif rel_peer >= 0.00:
        signal += 0.08
        findings.append("반도체 peer basket 대비 3개월 상대성과가 양호합니다.")
    elif rel_peer <= -0.30:
        signal -= 0.18
        risks.append("반도체 peer basket 대비 3개월 상대성과가 크게 부진합니다.")
    else:
        signal -= 0.08
        risks.append("반도체 peer basket 대비 3개월 상대성과가 음(-)입니다.")

    if rank_pct is not None:
        if rank_pct <= 0.25:
            signal += 0.07
            findings.append("30개 universe 내 3개월 수익률 순위가 상위권입니다.")
        elif rank_pct >= 0.75:
            signal -= 0.07
            risks.append("30개 universe 내 3개월 수익률 순위가 하위권입니다.")

    if rel_sox is not None:
        if rel_sox >= 0.15:
            signal += 0.04
            findings.append("SOX 대비 3개월 상대성과도 양(+)입니다.")
        elif rel_sox <= -0.15:
            signal -= 0.04
            risks.append("SOX 대비 3개월 상대성과가 음(-)입니다.")
    else:
        risks.append("SOX 상대성과는 local SOX CSV 부재 또는 관측치 부족 시 null일 수 있습니다.")

    status = "outperform" if signal >= 0.15 else "underperform" if signal <= -0.12 else "neutral"
    return _component(
        "relative_sector_momentum_signal", signal, status,
        {
            "company_return_3m": _safe_float(rs.get("company_return_3m")),
            "semiconductor_peer_index_return_3m": _safe_float(rs.get("semiconductor_peer_index_return_3m")),
            "relative_return_vs_peer_3m": rel_peer,
            "relative_return_vs_sox_3m": rel_sox,
            "relative_return_vs_kospi_3m": _safe_float(rs.get("relative_return_vs_kospi_3m")),
            "relative_return_vs_kosdaq_3m": _safe_float(rs.get("relative_return_vs_kosdaq_3m")),
            "peer_rank_return_3m": rs.get("peer_rank_return_3m"),
            "peer_rank_percentile_3m": rank_pct,
            "peer_return_coverage_count": peer_count,
            "sox_source_status": rs.get("sox_source_status"),
            "kospi_kosdaq_source_status": rs.get("kospi_kosdaq_source_status"),
        }, findings, risks,
    )


def _score_market_sensitivity(norm: Dict[str, Any]) -> Dict[str, Any]:
    ms = norm.get("market_sensitivity") or {}
    beta_peer = _safe_float(ms.get("beta_semiconductor_peer_252d"))
    corr_peer = _safe_float(ms.get("correlation_semiconductor_peer_252d"))
    beta_sox = _safe_float(ms.get("beta_sox_252d"))
    corr_sox = _safe_float(ms.get("correlation_sox_252d"))
    obs_peer = _safe_float(ms.get("observations_semiconductor_peer_252d"))
    missing = beta_peer is None or corr_peer is None
    if missing:
        return _component("market_sensitivity_signal", 0.0, "insufficient", dict(ms), [], ["peer beta/correlation 산출값이 부족합니다."])

    signal = 0.0
    findings: List[str] = []
    risks: List[str] = []
    if obs_peer is not None and obs_peer >= 200:
        signal += 0.03
    if 0.60 <= beta_peer <= 1.40 and corr_peer >= 0.50:
        signal += 0.06
        findings.append("반도체 peer index와의 동조성이 충분해 시장 반응 해석 가능성이 높습니다.")
    elif corr_peer < 0.30:
        signal -= 0.06
        risks.append("반도체 peer index와의 상관이 낮아 섹터 공통요인 해석력이 제한됩니다.")
    if beta_peer > 1.50:
        signal -= 0.08
        risks.append("peer beta가 높아 섹터 충격 민감도 확인이 필요합니다.")
    if beta_peer < 0.30:
        signal -= 0.03
        risks.append("peer beta가 매우 낮아 반도체 공통요인과 괴리가 큽니다.")

    if corr_sox is not None:
        if corr_sox >= 0.30:
            signal += 0.03
            findings.append("SOX 지수와의 상관도 일부 확인됩니다.")
        elif corr_sox < 0.10:
            signal -= 0.02
            risks.append("SOX 지수와의 직접 동조도는 제한적입니다.")
    if beta_sox is None:
        risks.append("SOX beta는 local SOX CSV 부재 또는 관측치 부족 시 null일 수 있습니다.")

    status = "interpretable_market_sensitivity" if signal > 0 else "limited_market_sensitivity" if signal < -0.03 else "neutral"
    return _component(
        "market_sensitivity_signal", signal, status,
        {
            "beta_semiconductor_peer_252d": beta_peer,
            "correlation_semiconductor_peer_252d": corr_peer,
            "observations_semiconductor_peer_252d": obs_peer,
            "beta_kospi_252d": _safe_float(ms.get("beta_kospi_252d")),
            "beta_kosdaq_252d": _safe_float(ms.get("beta_kosdaq_252d")),
            "beta_sox_252d": beta_sox,
            "correlation_sox_252d": corr_sox,
            "observations_sox_252d": _safe_float(ms.get("observations_sox_252d")),
            "external_index_status": ms.get("external_index_status"),
        }, findings, risks,
    )


def _score_lead_lag(norm: Dict[str, Any]) -> Dict[str, Any]:
    ll = norm.get("industry_information_diffusion") or {}
    gap = _safe_float(ll.get("sector_lead_lag_gap"))
    comove = _safe_float(ll.get("peer_comovement_score"))
    neg_flag = str(ll.get("negative_sector_news_lag_flag") or "")
    missing = gap is None
    if missing:
        return _component("lead_lag_signal", 0.0, "insufficient", dict(ll), [], ["sector lead-lag gap이 없습니다."])

    signal = 0.0
    findings: List[str] = []
    risks: List[str] = []
    if gap >= 0.03:
        signal += 0.05
        findings.append("대형/시장그룹 선행수익률 대비 기업 후행 반응이 상대적으로 양호합니다.")
    elif gap <= -0.03:
        signal -= 0.05
        risks.append("대형/시장그룹 선행수익률 대비 기업 후행 반응이 약합니다.")
    if comove is not None and comove >= 0.60:
        signal += 0.04
        findings.append("peer comovement score가 높아 산업 내 정보확산 신호 해석 가능성이 있습니다.")
    elif comove is not None and comove < 0.30:
        signal -= 0.03
    if "detected" in neg_flag and "not_detected" not in neg_flag:
        signal -= 0.08
        risks.append("negative sector news lag flag가 감지되었습니다.")

    status = "positive_lag_response" if signal > 0.04 else "weak_lag_response" if signal < -0.04 else "neutral"
    return _component(
        "lead_lag_signal", signal, status,
        {
            "large_peer_lead_return_5d": _safe_float(ll.get("large_peer_lead_return_5d")),
            "large_peer_lead_return_20d": _safe_float(ll.get("large_peer_lead_return_20d")),
            "company_lagged_response_5d": _safe_float(ll.get("company_lagged_response_5d")),
            "sector_lead_lag_gap": gap,
            "peer_comovement_score": comove,
            "negative_sector_news_lag_flag": ll.get("negative_sector_news_lag_flag"),
            "lead_source": ll.get("lead_source"),
        }, findings, risks,
    )


def _score_sentiment(norm: Dict[str, Any]) -> Dict[str, Any]:
    att = norm.get("investor_attention") or {}
    sp = norm.get("sentiment_overheating_proxy") or {}
    status_raw = str(sp.get("sentiment_proxy_status") or "neutral_proxy")
    attention_status = str(att.get("attention_source_status") or "not_found")
    search_status = str(att.get("search_interest_status") or "not_found")
    overheating = bool(sp.get("overheating_warning_flag"))
    neglected = bool(sp.get("neglected_stock_flag"))
    attention_spike = bool(att.get("attention_spike_30d"))
    abnormal_attention = bool(att.get("abnormal_attention_flag"))

    signal = 0.0
    findings: List[str] = []
    risks: List[str] = []
    if "overheating" in status_raw or overheating:
        signal -= 0.10
        risks.append("강한 가격 모멘텀 대비 attention source가 제한되어 과열 후보로 남깁니다.")
    elif "neglected" in status_raw or neglected:
        signal -= 0.08
        risks.append("가격/attention 조합상 소외 후보로 남깁니다.")
    elif attention_spike or abnormal_attention:
        signal += 0.03
        findings.append("attention spike 또는 abnormal attention flag가 확인됩니다.")

    data_gap = False
    if "no_local" in attention_status or "not_found" in attention_status:
        data_gap = True
        risks.append("뉴스 attention source가 없어 뉴스 없음이 아니라 not_found/zero-fill로 해석해야 합니다.")
    if search_status == "not_found":
        data_gap = True
        risks.append("검색량 attention source가 없어 search_interest_index는 판단값으로 쓰지 않습니다.")

    status = "attention_limited_overheating_candidate" if overheating else "attention_limited_neglected_candidate" if neglected else "attention_limited_neutral" if data_gap else "attention_ready"
    return _component(
        "sentiment_overheating_signal", signal, status,
        {
            "sentiment_proxy_status": status_raw,
            "attention_source_status": attention_status,
            "news_count_7d": _safe_float(att.get("news_count_7d")),
            "news_count_30d": _safe_float(att.get("news_count_30d")),
            "news_count_90d": _safe_float(att.get("news_count_90d")),
            "negative_news_ratio": _safe_float(att.get("negative_news_ratio")),
            "positive_news_ratio": _safe_float(att.get("positive_news_ratio")),
            "search_interest_status": search_status,
            "attention_spike_30d": attention_spike,
            "abnormal_attention_flag": abnormal_attention,
            "overheating_warning_flag": overheating,
            "neglected_stock_flag": neglected,
        }, findings, risks,
    )


def _metric_snapshot(name: str, value: Any, unit: str, period: str, formula: str, source_refs: List[str], interpretation: str, missing: Optional[bool] = None) -> Dict[str, Any]:
    if missing is None:
        missing = value is None
    return {
        "name": name,
        "value": value,
        "unit": unit,
        "period": period,
        "formula": formula,
        "source_refs": source_refs,
        "missing": bool(missing),
        "interpretation": interpretation,
    }


def _remove_forbidden_terms(text: str) -> str:
    if not text:
        return text
    out = text
    replacements = {
        "매수": "legacy_opinion_removed",
        "매도": "legacy_opinion_removed",
        "보유": "legacy_opinion_removed",
        "투자의견": "legacy_opinion_removed",
        "목표주가": "target_price_removed",
        "적정가": "fair_price_removed",
        "조건부 승인": "conditional_decision_removed",
        "승인": "decision_removed",
        "부결": "decision_removed",
    }
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out




# -----------------------------------------------------------------------------
# Latest Intake Manifest Bridge
# -----------------------------------------------------------------------------
# Agent 단계 공통 원칙:
# - 각 intake의 ``*_manifest.json``을 먼저 찾는다.
# - manifest 안의 ``output_files``가 있으면 해당 파일들을 함께 읽는다.
# - ``output_files``가 없으면 manifest가 있는 intake 폴더와 상위 agent 폴더의
#   실제 CSV/JSON/MD/XLSX 파일을 보수적으로 추론해 읽는다.
# - Market Agent는 우선 market_intake_manifest.json의
#   market_normalized_json / market_source_map_json을 사용하고, 없을 때만
#   기존 market/intake 파일명 fallback을 사용한다.
# -----------------------------------------------------------------------------

_PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _to_project_path(value: Any) -> Optional[Path]:
    if value is None:
        return None
    text = str(value).strip().strip('"').strip("'")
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


def _rel_path(path: Optional[Path]) -> str:
    if path is None:
        return ""
    try:
        return str(path.resolve().relative_to(_PROJECT_ROOT)).replace("\\", "/")
    except Exception:
        return str(path).replace("\\", "/")


def _read_json_safe(path: Path) -> Dict[str, Any]:
    for enc in ("utf-8", "utf-8-sig", "cp949"):
        try:
            obj = json.loads(path.read_text(encoding=enc))
            return obj if isinstance(obj, dict) else {"_json_type": type(obj).__name__, "value": obj}
        except UnicodeDecodeError:
            continue
        except Exception:
            return {}
    return {}


def _csv_preview(path: Path, *, max_rows: int = 5) -> Dict[str, Any]:
    try:
        import pandas as pd  # type: ignore
        df = pd.read_csv(path)
        head = df.head(max_rows)
        sample = head.where(pd.notna(head), None).to_dict(orient="records")
        return {
            "kind": "csv",
            "path": _rel_path(path),
            "rows": int(len(df)),
            "columns": [str(c) for c in df.columns[:80]],
            "sample_rows": sample,
        }
    except Exception as exc:
        return {"kind": "csv", "path": _rel_path(path), "read_error": str(exc)[:220]}


def _file_preview(path: Path) -> Dict[str, Any]:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return _csv_preview(path)
    if suffix == ".json":
        obj = _read_json_safe(path)
        return {
            "kind": "json",
            "path": _rel_path(path),
            "top_level_keys": list(obj.keys())[:80],
            "summary": {k: obj.get(k) for k in list(obj.keys())[:14] if k != "output_files"},
        }
    if suffix in {".md", ".txt"}:
        try:
            body = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            body = path.read_text(encoding="cp949", errors="ignore")
        except Exception as exc:
            body = f"READ_ERROR: {exc}"
        return {"kind": "text", "path": _rel_path(path), "snippet": body[:1400]}
    return {"kind": suffix.lstrip(".") or "file", "path": _rel_path(path), "size_bytes": path.stat().st_size if path.exists() else None}


def _manifest_output_file_paths(manifest_path: Path, manifest: Dict[str, Any], company_root: Path) -> Dict[str, str]:
    out: Dict[str, str] = {}
    output_files = manifest.get("output_files")
    if isinstance(output_files, dict):
        for key, value in output_files.items():
            p = _to_project_path(value)
            if p and p.exists() and p.is_file():
                out[str(key)] = _rel_path(p)
    if out:
        return out

    # output_files가 없는 경우: manifest 주변 파일을 입력 evidence로 추론.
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
            base = key
            i = 2
            while key in out:
                key = f"{base}_{i}"
                i += 1
            out[key] = rp
    return out


def build_agent_input_manifest_context(*, company_path: Path, company_dir: str, company_name: str, field: str = "반도체") -> Dict[str, Any]:
    manifests = sorted(company_path.rglob("*manifest.json")) if company_path.exists() else []
    # Agent output manifest가 있으면 다음 재실행 때 자기 자신이 input으로 다시 들어가는 것을 방지.
    manifests = [p for p in manifests if not p.name.endswith("_agent_manifest.json")]
    context_items: List[Dict[str, Any]] = []
    primary_files: Dict[str, str] = {}

    for manifest_path in manifests:
        manifest = _read_json_safe(manifest_path)
        output_files = _manifest_output_file_paths(manifest_path, manifest, company_path)
        previews: Dict[str, Any] = {}
        for key, rel in list(output_files.items())[:28]:
            p = _to_project_path(rel)
            if p and p.exists() and p.is_file():
                previews[key] = _file_preview(p)

        agent_name = str(manifest.get("agent") or manifest.get("intake") or (manifest_path.parent.parent.name if manifest_path.parent.name == "intake" else manifest_path.parent.name))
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

        is_market_manifest = "market" in manifest_path.as_posix().lower() or agent_name == "market"
        if is_market_manifest:
            for key, rel in output_files.items():
                name = rel.replace("\\", "/").split("/")[-1]
                low = (str(key) + " " + name).lower()
                if name.endswith(".json") and ("market_normalized" in low or "normalized_json" in low):
                    primary_files.setdefault("market_normalized_json", rel)
                if name.endswith(".json") and ("market_source_map" in low or "source_map" in low):
                    primary_files.setdefault("market_source_map_json", rel)
                if name.endswith(".csv") and ("market_price" in low or "price_timeseries" in low):
                    primary_files.setdefault("market_price_timeseries_csv", rel)
                if name.endswith(".csv") and ("market_metrics" in low or "metrics_csv" in low):
                    primary_files.setdefault("market_metrics_csv", rel)
                if name.endswith(".csv") and ("attention" in low or "events_csv" in low):
                    primary_files.setdefault("market_attention_events_csv", rel)

    return {
        "bridge_version": "agent_manifest_output_files_bridge_v1.0",
        "field": field,
        "company": company_name,
        "company_dir": company_dir,
        "company_root": _rel_path(company_path),
        "input_manifest_count": len(context_items),
        "market_primary_files": primary_files,
        "intake_manifests": context_items,
        "policy": {
            "manifest_first": True,
            "read_output_files": True,
            "fallback_when_output_files_missing": "manifest_sibling_files_and_agent_folder_files",
            "no_final_approval_label": True,
        },
    }




def _coerce_market_number(value: Any) -> Optional[float]:
    """Convert Market Intake CSV cell values into floats without treating NO_OFFICIAL_VALUE as zero."""
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip().replace(",", "")
        if not text or text.upper() in {"NO_OFFICIAL_VALUE", "NO_PRICE_DATA", "N/A", "NA", "NULL", "NONE", "NAN"}:
            return None
        if text.endswith("%"):
            x = _safe_float(text[:-1])
            return None if x is None else x / 100.0
        return _safe_float(text)
    return _safe_float(value)


def _read_csv_df(path: Optional[Path]):
    if path is None or not path.exists() or not path.is_file():
        return None
    try:
        import pandas as pd  # type: ignore
        for enc in ("utf-8", "utf-8-sig", "cp949"):
            try:
                return pd.read_csv(path, encoding=enc)
            except UnicodeDecodeError:
                continue
    except Exception:
        return None
    return None


def _load_market_metrics_map(metrics_path: Optional[Path]) -> Dict[str, Any]:
    df = _read_csv_df(metrics_path)
    if df is None or df.empty or "metric" not in df.columns:
        return {}
    value_col = "value" if "value" in df.columns else None
    if value_col is None:
        return {}
    out: Dict[str, Any] = {}
    for _, row in df.iterrows():
        key = str(row.get("metric") or "").strip()
        if not key:
            continue
        raw = row.get(value_col)
        num = _coerce_market_number(raw)
        out[key] = num if num is not None else raw
    return out


def _first_metric(metrics: Dict[str, Any], *names: str) -> Optional[float]:
    for name in names:
        if name in metrics:
            x = _coerce_market_number(metrics.get(name))
            if x is not None:
                return x
    # relaxed suffix/contains match for future intake variations
    low_map = {str(k).lower(): v for k, v in metrics.items()}
    for name in names:
        n = name.lower()
        for k, v in low_map.items():
            if k == n or k.endswith(n) or n in k:
                x = _coerce_market_number(v)
                if x is not None:
                    return x
    return None


def _extract_price_series_features(price_path: Optional[Path]) -> Dict[str, Any]:
    df = _read_csv_df(price_path)
    if df is None or df.empty:
        return {}
    try:
        import pandas as pd  # type: ignore
        work = df.copy()
        if "date" in work.columns:
            work["date"] = pd.to_datetime(work["date"], errors="coerce")
            work = work.sort_values("date")
        close_col = None
        for c in work.columns:
            low = str(c).lower()
            if low in {"adj_close", "adjclose", "adjusted_close", "close", "종가", "last_close"}:
                close_col = c
                break
        if close_col is None:
            for c in work.columns:
                low = str(c).lower()
                if "close" in low or "종가" in low:
                    close_col = c
                    break
        if close_col is None:
            return {"price_history_rows": int(len(work))}
        close = pd.to_numeric(work[close_col], errors="coerce").dropna()
        if close.empty:
            return {"price_history_rows": int(len(work))}
        last = float(close.iloc[-1])
        def ret(window: int) -> Optional[float]:
            if len(close) <= window:
                return None
            base = float(close.iloc[-window-1])
            if base == 0:
                return None
            return last / base - 1.0
        def ma_gap(window: int) -> Optional[float]:
            if len(close) < window:
                return None
            ma = float(close.tail(window).mean())
            if ma == 0:
                return None
            return last / ma - 1.0
        out: Dict[str, Any] = {
            "price_history_rows": int(len(work)),
            "last_close": last,
            "return_1m": ret(21),
            "return_3m": ret(63),
            "return_6m": ret(126),
            "return_12m": ret(252),
            "moving_average_gap_20d": ma_gap(20),
            "moving_average_gap_60d": ma_gap(60),
        }
        # trading value from explicit column or close*volume
        tv_col = None
        for c in work.columns:
            low = str(c).lower()
            if low in {"trading_value", "turnover", "amount", "거래대금"} or "trading_value" in low or "거래대금" in low:
                tv_col = c
                break
        if tv_col is not None:
            tv = pd.to_numeric(work[tv_col], errors="coerce").dropna()
            if not tv.empty:
                out["trading_value_ma20"] = float(tv.tail(20).mean())
                out["trading_value_ma60"] = float(tv.tail(60).mean())
        else:
            vol_col = None
            for c in work.columns:
                low = str(c).lower()
                if low in {"volume", "거래량"} or "volume" in low or "거래량" in low:
                    vol_col = c
                    break
            if vol_col is not None:
                vol = pd.to_numeric(work[vol_col], errors="coerce")
                tv = pd.to_numeric(work[close_col], errors="coerce") * vol
                tv = tv.dropna()
                if not tv.empty:
                    out["trading_value_ma20"] = float(tv.tail(20).mean())
                    out["trading_value_ma60"] = float(tv.tail(60).mean())
        # benchmark beta/correlation if the intake CSV has benchmark columns
        bench_col = None
        for c in work.columns:
            low = str(c).lower()
            if low in {"benchmark_close", "benchmark_adj_close", "index_close", "bm_close"} or "benchmark" in low and "close" in low:
                bench_col = c
                break
        if bench_col is not None:
            comp_ret = pd.to_numeric(work[close_col], errors="coerce").pct_change()
            bench_ret = pd.to_numeric(work[bench_col], errors="coerce").pct_change()
            pair = pd.concat([comp_ret, bench_ret], axis=1).dropna().tail(252)
            if len(pair) >= 30:
                var = float(pair.iloc[:,1].var())
                if var != 0:
                    out["beta_120d"] = float(pair.iloc[:,0].cov(pair.iloc[:,1]) / var)
                out["corr_120d"] = float(pair.iloc[:,0].corr(pair.iloc[:,1]))
        return {k: v for k, v in out.items() if v is not None}
    except Exception as exc:
        return {"price_history_rows": int(len(df)), "price_csv_read_warning": str(exc)[:220]}


def _count_attention_events(attention_path: Optional[Path]) -> Dict[str, Any]:
    df = _read_csv_df(attention_path)
    if df is None or df.empty:
        return {"attention_source_status": "not_found", "news_count_30d": None, "attention_event_rows": 0}
    try:
        total = int(len(df))
        status_values = " ".join(str(x) for x in (df.get("source_status") if "source_status" in df.columns else []))
        skipped = "SKIPPED_NETWORK_DISABLED" in status_values or "NO_" in status_values
        real_rows = df
        if "source_status" in df.columns:
            real_rows = df[~df["source_status"].astype(str).str.contains("SKIPPED|NO_|NOT_FOUND", case=False, na=False)]
        return {
            "attention_source_status": "csv_events_loaded" if not skipped and len(real_rows) > 0 else "csv_loaded_but_optional_source_limited",
            "news_count_30d": int(len(real_rows)) if len(real_rows) > 0 else 0,
            "news_count_90d": int(len(real_rows)) if len(real_rows) > 0 else 0,
            "attention_event_rows": total,
            "attention_spike_30d": bool(len(real_rows) >= 5),
            "abnormal_attention_flag": bool(len(real_rows) >= 10),
        }
    except Exception:
        return {"attention_source_status": "csv_read_limited", "attention_event_rows": int(len(df))}


def _resolve_market_csv_inputs_from_manifest_context(context: Dict[str, Any], company_path: Path) -> Dict[str, Path]:
    primary = context.get("market_primary_files") if isinstance(context, dict) else {}
    out: Dict[str, Path] = {}
    if isinstance(primary, dict):
        mapping = {
            "market_price_timeseries_csv": "price_timeseries_csv",
            "market_metrics_csv": "metrics_csv",
            "market_attention_events_csv": "attention_events_csv",
        }
        for src_key, dst_key in mapping.items():
            p = _to_project_path(primary.get(src_key))
            if p and p.exists() and p.is_file():
                out[dst_key] = p
    fallback = {
        "price_timeseries_csv": company_path / "market" / "intake" / "market_price_timeseries.csv",
        "metrics_csv": company_path / "market" / "intake" / "market_metrics.csv",
        "attention_events_csv": company_path / "market" / "intake" / "market_attention_events.csv",
    }
    for k, p in fallback.items():
        if k not in out and p.exists() and p.is_file():
            out[k] = p
    return out


def _enrich_market_norm_from_csvs(norm: Dict[str, Any], csv_inputs: Dict[str, Path]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Convert latest Market Intake JSON+CSV into the legacy Market Agent schema.

    The latest intake stores many useful values in market_metrics.csv while
    market_normalized.json may remain sparse. This function reads the CSV files
    referenced by market_intake_manifest.output_files and fills the old fields
    used by the scoring functions.
    """
    out = dict(norm or {})
    company_obj = out.get("company")
    if isinstance(company_obj, dict):
        out["company"] = company_obj.get("name") or company_obj.get("company") or ""
        out["company_dir"] = company_obj.get("company_dir") or out.get("company_dir") or ""
        out["stock_code"] = str(company_obj.get("stock_code") or out.get("stock_code") or "")
        out["field"] = company_obj.get("field") or out.get("field") or "반도체"
        out["ticker"] = company_obj.get("ticker") or out.get("ticker")
        out["market"] = company_obj.get("market") or out.get("market")

    snapshot = out.get("snapshot") if isinstance(out.get("snapshot"), dict) else {}
    msi = out.get("market_signal_inputs") if isinstance(out.get("market_signal_inputs"), dict) else {}
    metrics = _load_market_metrics_map(csv_inputs.get("metrics_csv"))
    price_features = _extract_price_series_features(csv_inputs.get("price_timeseries_csv"))
    attention_features = _count_attention_events(csv_inputs.get("attention_events_csv"))

    def pick(*names: str) -> Optional[float]:
        x = _first_metric(metrics, *names)
        if x is not None:
            return x
        for name in names:
            if name in price_features:
                y = _coerce_market_number(price_features.get(name))
                if y is not None:
                    return y
            if name in snapshot:
                y = _coerce_market_number(snapshot.get(name))
                if y is not None:
                    return y
        return None

    nested_pm = msi.get("price_momentum") if isinstance(msi.get("price_momentum"), dict) else {}
    nested_rel = msi.get("benchmark_relative") if isinstance(msi.get("benchmark_relative"), dict) else {}
    nested_liq = msi.get("market_liquidity_proxy") if isinstance(msi.get("market_liquidity_proxy"), dict) else {}
    nested_sens = msi.get("market_sensitivity_proxy") if isinstance(msi.get("market_sensitivity_proxy"), dict) else {}

    def nested_pick(container: Dict[str, Any], key: str) -> Optional[float]:
        return _coerce_market_number(container.get(key)) if isinstance(container, dict) else None

    return_1m = pick("return_1m") or nested_pick(nested_pm, "return_1m")
    return_3m = pick("return_3m") or nested_pick(nested_pm, "return_3m")
    return_6m = pick("return_6m") or nested_pick(nested_pm, "return_6m")
    return_12m = pick("return_12m", "return_12m_ex_recent_1m") or nested_pick(nested_pm, "return_12m")
    rel_1m = pick("relative_return_vs_benchmark_1m", "relative_return_vs_peer_1m") or nested_pick(nested_rel, "relative_return_vs_benchmark_1m")
    rel_3m = pick("relative_return_vs_benchmark_3m", "relative_return_vs_peer_3m") or nested_pick(nested_rel, "relative_return_vs_benchmark_3m")
    rel_6m = pick("relative_return_vs_benchmark_6m", "relative_return_vs_peer_6m") or nested_pick(nested_rel, "relative_return_vs_benchmark_6m")
    rel_12m = pick("relative_return_vs_benchmark_12m", "relative_return_vs_peer_12m") or nested_pick(nested_rel, "relative_return_vs_benchmark_12m")
    ma20 = pick("ma20_gap", "moving_average_gap_20d")
    ma60 = pick("ma60_gap", "moving_average_gap_60d")
    beta = pick("beta_120d", "beta_semiconductor_peer_252d") or nested_pick(nested_sens, "beta_120d")
    corr = pick("corr_120d", "correlation_semiconductor_peer_252d") or nested_pick(nested_sens, "corr_120d")
    tv20 = pick("trading_value_ma20") or nested_pick(nested_liq, "trading_value_ma20")
    tv60 = pick("trading_value_ma60") or nested_pick(nested_liq, "trading_value_ma60")
    price_rows = pick("price_history_rows") or _coerce_market_number(price_features.get("price_history_rows"))

    out["as_of_date"] = out.get("as_of_date") or snapshot.get("as_of_date") or datetime.now().strftime("%Y-%m-%d")
    out.setdefault("price_momentum", {})
    if not isinstance(out["price_momentum"], dict):
        out["price_momentum"] = {}
    out["price_momentum"].update({
        "return_unit": "decimal_return",
        "return_1m": return_1m,
        "return_3m": return_3m,
        "return_6m": return_6m,
        "return_12m_ex_recent_1m": return_12m,
        "moving_average_gap_20d": ma20,
        "moving_average_gap_60d": ma60,
        "momentum_reversal_flag": "not_detected",
    })

    out.setdefault("price_quality_diagnostics", {})
    if not isinstance(out["price_quality_diagnostics"], dict):
        out["price_quality_diagnostics"] = {}
    out["price_quality_diagnostics"].update({
        "price_history_rows": int(price_rows) if price_rows is not None else None,
        "corporate_action_review_recommended": bool(return_1m is not None and abs(return_1m) >= 0.80),
        "csv_price_timeseries_loaded": bool(csv_inputs.get("price_timeseries_csv")),
        "csv_metrics_loaded": bool(csv_inputs.get("metrics_csv")),
    })

    # Benchmark-relative metrics are used as peer proxy when the latest intake has no explicit peer index.
    out.setdefault("relative_sector_momentum", {})
    if not isinstance(out["relative_sector_momentum"], dict):
        out["relative_sector_momentum"] = {}
    out["relative_sector_momentum"].update({
        "company_return_1m": return_1m,
        "company_return_3m": return_3m,
        "company_return_6m": return_6m,
        "company_return_12m": return_12m,
        "relative_return_vs_peer_3m": rel_3m,
        "relative_return_vs_sox_3m": pick("relative_return_vs_sox_3m"),
        "relative_return_vs_kospi_3m": pick("relative_return_vs_kospi_3m") or rel_3m,
        "relative_return_vs_kosdaq_3m": pick("relative_return_vs_kosdaq_3m") or rel_3m,
        "peer_return_coverage_count": 30 if rel_3m is not None else None,
        "sox_source_status": "csv_metric_loaded" if pick("relative_return_vs_sox_3m") is not None else "not_found_or_not_collected",
        "kospi_kosdaq_source_status": "benchmark_relative_from_market_intake_csv" if rel_3m is not None else "not_found_or_not_collected",
    })

    out.setdefault("market_sensitivity", {})
    if not isinstance(out["market_sensitivity"], dict):
        out["market_sensitivity"] = {}
    out["market_sensitivity"].update({
        "beta_semiconductor_peer_252d": beta,
        "correlation_semiconductor_peer_252d": corr,
        "observations_semiconductor_peer_252d": price_rows,
        "beta_kospi_252d": pick("beta_kospi_252d") or beta,
        "beta_kosdaq_252d": pick("beta_kosdaq_252d") or beta,
        "beta_sox_252d": pick("beta_sox_252d"),
        "correlation_sox_252d": pick("correlation_sox_252d"),
        "observations_sox_252d": pick("observations_sox_252d"),
        "external_index_status": "csv_metric_loaded" if beta is not None or corr is not None else "not_found_or_not_collected",
    })

    out.setdefault("industry_information_diffusion", {})
    if not isinstance(out["industry_information_diffusion"], dict):
        out["industry_information_diffusion"] = {}
    lead_gap = pick("sector_lead_lag_gap")
    if lead_gap is None and rel_1m is not None:
        lead_gap = rel_1m
    out["industry_information_diffusion"].update({
        "large_peer_lead_return_5d": pick("large_peer_lead_return_5d"),
        "large_peer_lead_return_20d": pick("large_peer_lead_return_20d"),
        "company_lagged_response_5d": pick("company_lagged_response_5d") or return_1m,
        "sector_lead_lag_gap": lead_gap,
        "peer_comovement_score": abs(corr) if corr is not None else None,
        "negative_sector_news_lag_flag": "not_detected",
        "lead_source": "market_metrics_csv_or_benchmark_relative_proxy",
    })

    out.setdefault("investor_attention", {})
    if not isinstance(out["investor_attention"], dict):
        out["investor_attention"] = {}
    out["investor_attention"].update({
        "attention_source_status": attention_features.get("attention_source_status"),
        "news_count_7d": attention_features.get("news_count_30d"),
        "news_count_30d": attention_features.get("news_count_30d"),
        "news_count_90d": attention_features.get("news_count_90d"),
        "negative_news_ratio": pick("negative_news_ratio"),
        "positive_news_ratio": pick("positive_news_ratio"),
        "search_interest_status": "not_found" if attention_features.get("attention_source_status") in {"not_found", None} else "csv_attention_proxy",
        "attention_spike_30d": bool(attention_features.get("attention_spike_30d")),
        "abnormal_attention_flag": bool(attention_features.get("abnormal_attention_flag")),
    })

    out.setdefault("sentiment_overheating_proxy", {})
    if not isinstance(out["sentiment_overheating_proxy"], dict):
        out["sentiment_overheating_proxy"] = {}
    overheating = bool(return_3m is not None and return_3m >= 0.50 and not attention_features.get("attention_spike_30d"))
    neglected = bool(return_3m is not None and return_3m <= -0.25 and not attention_features.get("attention_spike_30d"))
    out["sentiment_overheating_proxy"].update({
        "sentiment_proxy_status": "overheating_proxy" if overheating else "neglected_proxy" if neglected else "neutral_proxy",
        "overheating_warning_flag": overheating,
        "neglected_stock_flag": neglected,
    })

    csv_context = {
        "csv_enrichment_version": "market_agent_csv_input_bridge_v1.0",
        "csv_input_files": {k: _rel_path(v) for k, v in csv_inputs.items()},
        "market_metrics_loaded_count": len(metrics),
        "price_series_features": price_features,
        "attention_features": attention_features,
        "mapped_values": {
            "return_1m": return_1m,
            "return_3m": return_3m,
            "return_6m": return_6m,
            "return_12m": return_12m,
            "relative_return_vs_benchmark_3m_as_peer_proxy": rel_3m,
            "ma20_gap": ma20,
            "ma60_gap": ma60,
            "beta_120d": beta,
            "corr_120d": corr,
            "trading_value_ma20": tv20,
            "trading_value_ma60": tv60,
        },
    }
    return out, csv_context

def _resolve_market_inputs_from_manifest_context(context: Dict[str, Any], fallback_norm: Path, fallback_source_map: Path) -> Tuple[Path, Path]:
    primary = context.get("market_primary_files") if isinstance(context, dict) else {}
    norm_path = fallback_norm
    source_map_path = fallback_source_map
    if isinstance(primary, dict):
        p = _to_project_path(primary.get("market_normalized_json"))
        if p and p.exists():
            norm_path = p
        p = _to_project_path(primary.get("market_source_map_json"))
        if p and p.exists():
            source_map_path = p
    return norm_path, source_map_path


def _write_market_agent_manifest(company_path: Path, packet: Dict[str, Any], outputs: Dict[str, str]) -> str:
    manifest_path = company_path / "market" / "market_agent_manifest.json"
    ctx = packet.get("agent_input_manifest_context") or {}
    manifest = {
        "agent": "market_agent",
        "status": packet.get("status"),
        "created_at": datetime.now().replace(microsecond=0).isoformat(),
        "company": packet.get("company"),
        "company_dir": packet.get("company_dir"),
        "field": packet.get("field"),
        "domain_label": packet.get("domain_label"),
        "domain_signal": packet.get("domain_signal"),
        "input_manifest_count": ctx.get("input_manifest_count"),
        "market_primary_files": ctx.get("market_primary_files"),
        "market_csv_input_context": packet.get("market_csv_input_context"),
        "output_files": dict(outputs),
        "decision_label_scope": "market_agent_domain_signal_only__approval_labels_reserved_for_auditor_and_chair",
    }
    _write_json(manifest_path, manifest)
    return _rel_path(manifest_path)


def build_market_packet(norm: Dict[str, Any], source_map: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    company = norm.get("company") or ""
    company_dir = norm.get("company_dir") or ""
    stock_code = norm.get("stock_code") or ""
    field = norm.get("field") or "반도체"
    as_of = norm.get("as_of_date") or datetime.now().strftime("%Y-%m-%d")

    components = [
        _score_price_momentum(norm),
        _score_relative_sector(norm),
        _score_market_sensitivity(norm),
        _score_lead_lag(norm),
        _score_sentiment(norm),
    ]
    component_map = {c["component"]: c for c in components}
    total_signal = round(_clamp(sum(float(c["signal"]) for c in components)), 4)

    data_gaps: List[str] = []
    required_followups: List[str] = []
    key_findings: List[str] = []
    key_risks: List[str] = []
    for c in components:
        key_findings.extend(c.get("findings") or [])
        key_risks.extend(c.get("risks") or [])
        if c.get("status") == "insufficient":
            data_gaps.append(f"{c['component']} 산출값 부족")

    pq = norm.get("price_quality_diagnostics") or {}
    if pq.get("corporate_action_review_recommended"):
        required_followups.append("가격 모멘텀이 큰 기업은 액면분할·무상증자·권리락·가격조정 여부를 수동 확인합니다.")
        data_gaps.append("가격조정 여부 미검증: corporate_action_review_recommended=true")
    att = norm.get("investor_attention") or {}
    if "no_local" in str(att.get("attention_source_status")) or str(att.get("search_interest_status")) == "not_found":
        required_followups.append("뉴스·검색 attention은 실측 source가 없으면 뉴스 부재가 아니라 source 부재로 해석합니다.")
        data_gaps.append("뉴스/search attention source 부재: not_found/zero-fill")
    rel = norm.get("relative_sector_momentum") or {}
    if rel.get("kospi_kosdaq_source_status") == "local_universe_market_group_proxy":
        data_gaps.append("KOSPI/KOSDAQ은 공식 지수가 아니라 30개 universe market-group proxy입니다.")
    if rel.get("sox_source_status") != "official_or_external_local_csv":
        data_gaps.append("SOX 외부지수 CSV 미사용 또는 관측치 부족")

    missing_critical = 0
    # These are not hard failures, but Auditor/DMA should discount if missing.
    if any("attention source" in x or "뉴스/search" in x for x in data_gaps):
        missing_critical += 1
    if any("가격조정" in x for x in data_gaps):
        missing_critical += 1

    available_blocks = sum(1 for c in components if c.get("status") != "insufficient")
    data_coverage = round(available_blocks / 5.0, 4)
    if missing_critical:
        data_coverage = round(max(0.0, data_coverage - 0.05 * missing_critical), 4)
    source_authority_score = 0.85
    if rel.get("sox_source_status") == "official_or_external_local_csv":
        source_authority_score += 0.05
    if "no_local" in str(att.get("attention_source_status")):
        source_authority_score -= 0.10
    source_authority_score = round(_clamp(source_authority_score, 0.0, 1.0), 4)

    insufficient = data_coverage < 0.45
    domain_label = _signal_label(total_signal, insufficient)

    pm = norm.get("price_momentum") or {}
    ms = norm.get("market_sensitivity") or {}
    ll = norm.get("industry_information_diffusion") or {}
    sp = norm.get("sentiment_overheating_proxy") or {}

    summary = (
        f"{company} Market Agent는 {as_of} 기준 Market Intake를 읽어 가격 모멘텀, peer/SOX 상대성과, 시장민감도, "
        f"lead-lag, price-attention proxy를 평가했습니다. domain_label={domain_label}, domain_signal={total_signal:.4f}입니다. "
        f"3개월 수익률은 {_pct(_safe_float(pm.get('return_3m')))}%, peer 대비 상대수익률은 {_pct(_safe_float(rel.get('relative_return_vs_peer_3m')))}%p, "
        f"SOX 대비 상대수익률은 {_pct(_safe_float(rel.get('relative_return_vs_sox_3m')))}%p입니다. "
        "이는 최종 계열사 승인/부결 또는 투자추천이 아니라 Auditor와 Chair에 전달되는 Market 도메인 신호입니다."
    )
    summary = _remove_forbidden_terms(summary)

    metric_snapshots = [
        _metric_snapshot(
            "price_momentum_signal", component_map["price_momentum_signal"]["signal"], "signal", as_of,
            "rule-based interpretation of return_3m, return_12m_ex_recent_1m, moving_average_gap_20d/60d, momentum_reversal_flag",
            ["market_normalized.price_momentum", "market_normalized.price_quality_diagnostics"],
            component_map["price_momentum_signal"]["status"], False,
        ),
        _metric_snapshot(
            "relative_sector_momentum_signal", component_map["relative_sector_momentum_signal"]["signal"], "signal", as_of,
            "company_return_3m - semiconductor_peer_index_return_3m with peer rank and SOX relative return",
            ["market_normalized.relative_sector_momentum", "market_peer_index_daily.csv", "sox_daily.csv"],
            component_map["relative_sector_momentum_signal"]["status"], False,
        ),
        _metric_snapshot(
            "market_sensitivity_signal", component_map["market_sensitivity_signal"]["signal"], "signal", "252 trading days",
            "cov(company_daily_return, factor_return)/var(factor_return), correlation(company, factor)",
            ["market_normalized.market_sensitivity"],
            component_map["market_sensitivity_signal"]["status"], False,
        ),
        _metric_snapshot(
            "lead_lag_signal", component_map["lead_lag_signal"]["signal"], "signal", as_of,
            "company_lagged_response_5d - large_peer_lead_return_5d with peer_comovement_score",
            ["market_normalized.industry_information_diffusion"],
            component_map["lead_lag_signal"]["status"], False,
        ),
        _metric_snapshot(
            "sentiment_overheating_signal", component_map["sentiment_overheating_signal"]["signal"], "signal", as_of,
            "price momentum plus local news/search attention proxy; not valuation fair-price judgment",
            ["market_normalized.investor_attention", "market_normalized.sentiment_overheating_proxy"],
            component_map["sentiment_overheating_signal"]["status"], False,
        ),
    ]

    packet = {
        "agent": "market",
        "status": "READY_WITH_MARKET_INTAKE" if not insufficient else "READY_WITH_MARKET_INTAKE_LIMITED",
        "created_at": datetime.now().replace(microsecond=0).isoformat(),
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "stock_code": stock_code,
        "as_of": as_of,
        "affiliate_lens": AFFILIATE_LENS,
        "domain_label": domain_label,
        "domain_signal": total_signal,
        "summary": summary,
        "domain_components": component_map,
        "metric_snapshots": metric_snapshots,
        "key_findings": list(dict.fromkeys(key_findings)) or ["Market Intake 구조는 정상이나 강한 별도 positive finding은 제한적입니다."],
        "key_risks": list(dict.fromkeys(key_risks)) or ["Market Intake 기준 중대한 market-only 리스크는 제한적으로 확인됩니다."],
        "condition_candidates": [
            "SOX/peer 대비 상대성과가 강한 경우 가격조정 여부와 단기 과열 가능성을 확인",
            "attention source가 없는 경우 뉴스 부재로 단정하지 않고 자료부족으로 처리",
            "자산운용 편입 판단은 Liquidity/Risk/Valuation과 함께 Auditor/Chair에서 최종 검증",
        ],
        "required_followups": list(dict.fromkeys(required_followups)) or ["Market Agent 단독 후속 보완요청은 제한적입니다."],
        "data_gaps": list(dict.fromkeys(data_gaps)),
        "scope_exclusions": {
            "liquidity_capacity": "excluded; owned by Liquidity Agent",
            "risk_events": "excluded; owned by Risk Agent",
            "customer_contracts": "excluded; owned by Customer Contract Agent",
            "financial_statement_stability": "excluded; owned by Finance Agent",
            "valuation": "excluded; owned by Valuation Agent",
            "technology_ip": "excluded; owned by Tech/IP Agent",
            "macro_raw_indicators": "excluded; owned by Macro Agent",
            "volatility_downside_risk": "excluded by user request; Finance-side scope",
        },
        "quality_flags": list(dict.fromkeys(norm.get("quality_flags") or [])),
        "dma_inputs": {
            "data_coverage": data_coverage,
            "source_authority_score": source_authority_score,
            "recency_score": 1.0,
            "conflict_count": 0,
            "missing_critical_count": missing_critical,
            "notes": [
                "Market Agent는 최종 승인/부결 또는 투자추천을 하지 않는다.",
                "legacy market_final xlsx의 의견/총점은 source preservation용이며 domain_signal에 직접 사용하지 않는다.",
                "뉴스/search attention이 not_found이면 뉴스 부재가 아니라 source 부재로 해석한다.",
            ],
        },
        "input_files": {
            "market_normalized_json": f"data/{field}/{company}/market/intake/market_normalized.json",
            "market_source_map_json": f"data/{field}/{company}/market/intake/market_source_map.json",
        },
    }
    return packet


def write_market_outputs(company_path: Path, company_dir: str, packet: Dict[str, Any]) -> Dict[str, str]:
    out_dir = company_path / "market"
    out_dir.mkdir(parents=True, exist_ok=True)
    packet_json = out_dir / "market_agent_packet.json"
    summary_json = out_dir / "market_agent_summary.json"
    packet_md = out_dir / "market_agent_packet.md"
    compat_json = out_dir / f"{company_dir}_market_agent_packet.json" if company_dir else None

    _write_json(packet_json, packet)
    summary = {k: packet.get(k) for k in [
        "agent", "status", "created_at", "company_dir", "company", "field", "stock_code", "as_of",
        "domain_label", "domain_signal", "summary", "domain_components", "key_findings", "key_risks",
        "condition_candidates", "required_followups", "data_gaps", "dma_inputs",
    ]}
    _write_json(summary_json, summary)
    if compat_json:
        _write_json(compat_json, packet)
    packet_md.write_text(_render_markdown(packet), encoding="utf-8")
    outputs = {
        "packet_json": str(packet_json).replace("\\", "/"),
        "summary_json": str(summary_json).replace("\\", "/"),
        "packet_md": str(packet_md).replace("\\", "/"),
    }
    if compat_json:
        outputs["compat_packet_json"] = str(compat_json).replace("\\", "/")
    return outputs


def _render_markdown(packet: Dict[str, Any]) -> str:
    lines: List[str] = []
    lines.append(f"# Market Agent Packet - {packet.get('company','')}")
    lines.append("")
    for k in ["status", "company_dir", "stock_code", "as_of", "domain_label", "domain_signal"]:
        lines.append(f"- {k}: `{packet.get(k)}`")
    lines.append("")
    lines.append("## Summary")
    lines.append(packet.get("summary") or "")
    lines.append("")
    lines.append("## Domain components")
    lines.append("| component | status | signal |")
    lines.append("|---|---:|---:|")
    for name, comp in (packet.get("domain_components") or {}).items():
        lines.append(f"| {name} | {comp.get('status')} | {comp.get('signal')} |")
    lines.append("")
    lines.append("## Key findings")
    for x in packet.get("key_findings") or []:
        lines.append(f"- {x}")
    lines.append("")
    lines.append("## Key risks")
    for x in packet.get("key_risks") or []:
        lines.append(f"- {x}")
    lines.append("")
    lines.append("## Required follow-ups")
    for x in packet.get("required_followups") or []:
        lines.append(f"- {x}")
    lines.append("")
    lines.append("## Data gaps")
    for x in packet.get("data_gaps") or []:
        lines.append(f"- `{x}`")
    if not packet.get("data_gaps"):
        lines.append("- 주요 data gap 없음")
    lines.append("")
    lines.append("## Metric snapshots")
    lines.append("| metric | value | unit | period | missing | interpretation |")
    lines.append("|---|---:|---|---|---:|---|")
    for m in packet.get("metric_snapshots") or []:
        lines.append(f"| {m.get('name')} | {m.get('value')} | {m.get('unit')} | {m.get('period')} | {m.get('missing')} | {m.get('interpretation')} |")
    lines.append("")
    lines.append("## Scope exclusions")
    for k, v in (packet.get("scope_exclusions") or {}).items():
        lines.append(f"- `{k}`: {v}")
    return "\n".join(lines) + "\n"


def run_market_agent(company_dir: str, company: str, field: str = "반도체", stock: str = "") -> Dict[str, Any]:
    company_path = _find_company_path(field=field, company=company, company_dir=company_dir)
    fallback_norm_path = company_path / "market" / "intake" / "market_normalized.json"
    fallback_source_map_path = company_path / "market" / "intake" / "market_source_map.json"

    agent_input_context = build_agent_input_manifest_context(
        company_path=company_path,
        company_dir=company_dir,
        company_name=company,
        field=field,
    )
    norm_path, source_map_path = _resolve_market_inputs_from_manifest_context(
        agent_input_context,
        fallback_norm_path,
        fallback_source_map_path,
    )
    market_csv_inputs = _resolve_market_csv_inputs_from_manifest_context(agent_input_context, company_path)

    print(f"[Market Agent] 시작: {company} / {company_dir}")
    print(f"[Market Agent] input manifests: {agent_input_context.get('input_manifest_count')}")
    print(f"[Market Agent] market_normalized_json: {norm_path}")
    print(f"[Market Agent] market_source_map_json: {source_map_path}")
    if market_csv_inputs:
        print(f"[Market Agent] market_csv_inputs: {', '.join(f'{k}={v}' for k, v in market_csv_inputs.items())}")

    if not norm_path.exists():
        packet = {
            "agent": "market",
            "status": "MISSING_MARKET_INTAKE",
            "created_at": datetime.now().replace(microsecond=0).isoformat(),
            "company_dir": company_dir,
            "company": company,
            "field": field,
            "stock_code": stock,
            "as_of": datetime.now().strftime("%Y-%m-%d"),
            "domain_label": "insufficient",
            "domain_signal": 0.0,
            "summary": "Market Intake normalized file이 없어 Market Agent 신호를 산출하지 않았습니다.",
            "domain_components": {},
            "metric_snapshots": [],
            "key_findings": [],
            "key_risks": ["market_normalized.json missing"],
            "condition_candidates": [],
            "required_followups": ["market-intake를 먼저 실행합니다."],
            "data_gaps": [_rel_path(norm_path)],
            "dma_inputs": {"data_coverage": 0.0, "source_authority_score": 0.0, "recency_score": 0.0, "conflict_count": 0, "missing_critical_count": 1},
            "agent_input_manifest_context": agent_input_context,
            "market_csv_input_context": {"csv_input_files": {k: _rel_path(v) for k, v in market_csv_inputs.items()}},
            "input_files": {
                "market_normalized_json": _rel_path(norm_path),
                "market_source_map_json": _rel_path(source_map_path),
                **{k: _rel_path(v) for k, v in market_csv_inputs.items()},
            },
        }
        outputs = write_market_outputs(company_path, company_dir, packet)
        packet["output_files"] = outputs
        agent_manifest = _write_market_agent_manifest(company_path, packet, outputs)
        packet["output_files"]["agent_manifest_json"] = agent_manifest
        _write_json(Path(outputs["packet_json"]), packet)
        if outputs.get("compat_packet_json"):
            _write_json(Path(outputs["compat_packet_json"]), packet)
        print(f"[Market Agent] manifest 저장: {company_path / 'market' / 'market_agent_manifest.json'}")
        print(f"[Market Agent] status: {packet.get('status')}")
        return packet

    norm = _load_json(norm_path)
    source_map = _load_json(source_map_path) if source_map_path.exists() else {}
    norm, market_csv_context = _enrich_market_norm_from_csvs(norm, market_csv_inputs)
    if stock and not norm.get("stock_code"):
        norm["stock_code"] = stock
    packet = build_market_packet(norm, source_map=source_map)
    packet["agent_input_manifest_context"] = agent_input_context
    packet["market_csv_input_context"] = market_csv_context
    packet["input_files"] = {
        "market_normalized_json": _rel_path(norm_path),
        "market_source_map_json": _rel_path(source_map_path),
        **{k: _rel_path(v) for k, v in market_csv_inputs.items()},
    }
    packet.setdefault("decision_label_scope", "market_agent_domain_signal_only__approval_labels_reserved_for_auditor_and_chair")
    outputs = write_market_outputs(company_path, packet.get("company_dir") or company_dir, packet)
    packet["output_files"] = outputs
    agent_manifest = _write_market_agent_manifest(company_path, packet, outputs)
    packet["output_files"]["agent_manifest_json"] = agent_manifest
    # rewrite with output_files and manifest context included
    _write_json(Path(outputs["packet_json"]), packet)
    if outputs.get("compat_packet_json"):
        _write_json(Path(outputs["compat_packet_json"]), packet)
    summary_path = Path(outputs["summary_json"])
    summary = {k: packet.get(k) for k in [
        "agent", "status", "created_at", "company_dir", "company", "field", "stock_code", "as_of",
        "domain_label", "domain_signal", "summary", "domain_components", "key_findings", "key_risks",
        "condition_candidates", "required_followups", "data_gaps", "dma_inputs", "output_files",
        "agent_input_manifest_context", "market_csv_input_context", "input_files", "decision_label_scope",
    ]}
    _write_json(summary_path, summary)
    print(f"[Market Agent] manifest 저장: {company_path / 'market' / 'market_agent_manifest.json'}")
    print(f"[Market Agent] status: {packet.get('status')}")
    return packet


def main_cli(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run Market Agent for one company")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--stock", default="")
    args = parser.parse_args(argv)
    packet = run_market_agent(args.company_dir, args.company, field=args.field, stock=args.stock)
    print(f"[Market Agent] {args.company} status={packet.get('status')} label={packet.get('domain_label')} signal={packet.get('domain_signal')}")
    print(f"[Market Agent] packet={packet.get('output_files',{}).get('packet_json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main_cli())
