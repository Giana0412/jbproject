from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

try:
    from common.data_paths import DATA_DIR, KNOWN_COMPANY_DIRS, KNOWN_COMPANY_DIR_TO_NAME, KNOWN_COMPANY_NAME_TO_DIR, normalize_field_name, safe_name
    from common.stdio import configure_utf8_stdio
except Exception:  # pragma: no cover
    DATA_DIR = Path(__file__).resolve().parents[2] / "data"  # type: ignore
    KNOWN_COMPANY_DIRS = []  # type: ignore
    KNOWN_COMPANY_DIR_TO_NAME = {}  # type: ignore
    KNOWN_COMPANY_NAME_TO_DIR = {}  # type: ignore
    def normalize_field_name(value: Any = None, default: str = "반도체") -> str: return str(value or default or "반도체")
    def safe_name(value: Any, default: str = "output") -> str: return str(value or default or "output").replace("/","_").replace("\\","_")
    def configure_utf8_stdio() -> None: return None

from .llm_client import call_chair_llm, get_chair_llm_config
from .prompts import (
    AGENT_ORDER, CANONICAL_AFFILIATES, CANONICAL_DECISION_LABELS, CHAIR_REVIEW_AFFILIATES,
    CHAIR_SYSTEM_PROMPT, build_chair_prompt, build_chair_markdown, clean_text, agent_name,
)

configure_utf8_stdio()
ROOT = Path(__file__).resolve().parents[2]


def _norm(s: Any) -> str:
    return re.sub(r"[^0-9a-zA-Z가-힣]+", "", str(s or "").lower())


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def _field_root(field: str) -> Path:
    return DATA_DIR / normalize_field_name(field, "반도체")


def _company_candidates(field: str) -> list[tuple[str,str,str]]:
    root = _field_root(field)
    rows: list[tuple[str,str,str]] = []
    # prefer known 30 universe order; root folders are Korean in latest project.
    for d in KNOWN_COMPANY_DIRS:
        name = KNOWN_COMPANY_DIR_TO_NAME.get(d, d)
        p1 = root / name
        p2 = root / d
        chosen = p1 if p1.exists() else p2
        rows.append((name, d, str(chosen)))
    if not rows and root.exists():
        for p in sorted(root.iterdir()):
            if p.is_dir() and not p.name.startswith("_"):
                rows.append((p.name, KNOWN_COMPANY_NAME_TO_DIR.get(p.name, p.name), str(p)))
    return rows


def _find_company_root(field: str, only: str | None, company_dir: str | None = None) -> tuple[str,str,Path]:
    root = _field_root(field)
    if only:
        key = str(only).strip()
        d = KNOWN_COMPANY_NAME_TO_DIR.get(key) or KNOWN_COMPANY_NAME_TO_DIR.get(key.upper()) or company_dir or key
        name = KNOWN_COMPANY_DIR_TO_NAME.get(d, key)
        candidates = [root / name, root / d, root / safe_name(name, name), root / safe_name(d, d)]
        want = {_norm(key), _norm(d), _norm(name)}
        if root.exists():
            candidates.extend([p for p in root.iterdir() if p.is_dir() and _norm(p.name) in want])
        for p in candidates:
            if p.exists() and p.is_dir():
                return name if name else p.name, d if d else p.name, p
        return name, d, root / name
    raise ValueError("company is required")


def _all_companies(field: str, only: str | None) -> list[tuple[str,str,Path]]:
    if only:
        return [_find_company_root(field, only)]
    out = []
    for name, d, p in _company_candidates(field):
        path = Path(p)
        if path.exists() and path.is_dir():
            out.append((name, d, path))
    return out


def _find_agent_file(company_root: Path, company_name: str, agent: str) -> Path | None:
    preferred = company_root / agent / f"{company_name}_{agent}.json"
    if preferred.exists():
        return preferred
    folder = company_root / agent
    if folder.exists():
        matches = sorted(folder.glob(f"*_{agent}.json"))
        matches = [p for p in matches if "packet" not in p.name and "manifest" not in p.name and "summary" not in p.name]
        if matches:
            return matches[0]
    return None


def _read_compact_agents(company_root: Path, company_name: str) -> dict[str, Any]:
    data: dict[str, Any] = {}
    for agent in AGENT_ORDER:
        path = _find_agent_file(company_root, company_name, agent)
        if not path:
            continue
        try:
            item = _read_json(path)
            if isinstance(item, dict):
                item["_source_path"] = str(path)
                data[agent] = item
        except Exception as exc:
            data[agent] = {"agent": agent, "read_error": str(exc), "_source_path": str(path)}
    return data


def _read_first_auditor(company_root: Path) -> dict[str, Any]:
    candidates = [
        company_root / "auditor" / "first_auditor" / "first_auditor_4step_packet.json",
        company_root / "auditor" / "auditor_packet.json",
        company_root / "auditor" / "first_auditor" / "first_auditor_receipt.json",
    ]
    for p in candidates:
        if p.exists():
            try:
                obj = _read_json(p)
                if isinstance(obj, dict):
                    obj["_source_path"] = str(p)
                    return obj
            except Exception as exc:
                return {"read_error": str(exc), "_source_path": str(p)}
    return {"status": "FIRST_AUDITOR_MISSING", "warnings": ["First Auditor packet not found; Chair will use JB Business and compact Agent evidence as fallback."]}


def _read_optional(company_root: Path, field: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    bridge = company_root / "jb_business" / f"{company_root.name}_jb_business_bridge.json"
    if not bridge.exists():
        bridges = list((company_root / "jb_business").glob("*_jb_business_bridge.json")) if (company_root / "jb_business").exists() else []
        bridge = bridges[0] if bridges else bridge
    if bridge.exists():
        try: out["jb_business_bridge"] = _read_json(bridge)
        except Exception as e: out["jb_business_bridge_error"] = str(e)
    eval_dir = _field_root(field) / "_sector_common" / "evaluation"
    for name in ["dma_posterior_weights.json", "agent_signal_export.csv", "agent_outcome_history.csv", "affiliate_outcome_history.csv"]:
        p = eval_dir / name
        if not p.exists():
            continue
        if p.suffix == ".json":
            try: out[name[:-5]] = _read_json(p)
            except Exception as e: out[name[:-5]+"_error"] = str(e)
        else:
            try:
                rows = []
                with p.open("r", encoding="utf-8-sig", newline="") as f:
                    for i,row in enumerate(csv.DictReader(f)):
                        if i >= 300: break
                        rows.append(row)
                out[name[:-4]] = rows
            except Exception as e: out[name[:-4]+"_error"] = str(e)
    return out


def _label_from_signal(signal: Any) -> str:
    try: x = float(signal)
    except Exception: return "유보·보완요청"
    if x <= -0.60: return "부결"
    if x <= -0.20: return "유보·보완요청"
    if x < 0.45: return "조건부 승인"
    return "승인"


def _decision_from_auditor(auditor: dict[str, Any], jb: dict[str, Any]) -> tuple[str,str]:
    texts = []
    for key in ["auditor_output", "step4_dma_evidence_weighted_recommendation"]:
        val = auditor.get(key)
        if isinstance(val, dict):
            texts.extend([str(val.get("recommendation") or ""), str(val.get("auditor_recommendation") or ""), str(val.get("decision_label") or "")])
    if isinstance(jb, dict):
        texts.extend([str(jb.get("decision_label") or ""), str(jb.get("recommended_decision") or "")])
    joined = " ".join(texts)
    for label in CANONICAL_DECISION_LABELS:
        if label in joined:
            return label, clean_text(joined)[:700]
    return "조건부 승인", "Auditor와 JB Business 근거를 종합하면 실행 전 보완자료 확인을 전제로 조건부 검토가 적절합니다."


def _affiliate_from_bundle(auditor: dict[str, Any], jb: dict[str, Any]) -> tuple[str,str]:
    candidates = []
    for key in ["auditor_output", "step4_dma_evidence_weighted_recommendation"]:
        val = auditor.get(key)
        if isinstance(val, dict):
            candidates += [val.get("best_affiliate_fit"), val.get("recommended_affiliate"), val.get("affiliate")]
    if isinstance(jb, dict):
        candidates += [jb.get("best_affiliate_fit"), jb.get("recommended_affiliate"), jb.get("best_affiliate")]
        bf = jb.get("best_affiliate_fit")
        if isinstance(bf, dict): candidates += [bf.get("affiliate"), bf.get("name")]
    text = " ".join(str(x or "") for x in candidates)
    for aff in ["JB우리캐피탈", "전북은행", "JB자산운용", "JB인베스트먼트", "JB금융지주", "광주은행"]:
        if aff in text:
            canon = "전북은행" if aff == "광주은행" else aff
            return canon, clean_text(text)[:500]
    return "JB우리캐피탈", "설비금융·상환재원·담보성 근거를 중심으로 1차 검토할 수 있습니다."


def _agent_summary(agent: str, item: dict[str, Any]) -> str:
    for key in ["summary", "key_findings", "key_risks"]:
        val = item.get(key)
        if isinstance(val, list):
            for x in val:
                t = clean_text(x)
                if t: return t
        else:
            t = clean_text(val)
            if t: return t
    snaps = item.get("metric_snapshots") if isinstance(item.get("metric_snapshots"), list) else []
    if snaps:
        s = snaps[0]
        return clean_text(f"{s.get('name')} {s.get('value')}{s.get('unit','')}를 중심으로 검토됩니다.")
    return ""


def _agent_domain(agent: str, item: dict[str, Any]) -> dict[str, Any]:
    return {
        "agent": agent,
        "agent_name": agent_name(agent),
        "domain_label": item.get("domain_label", "확인 필요"),
        "domain_signal": item.get("domain_signal", "확인 필요"),
        "summary": _agent_summary(agent, item),
    }


def _build_fallback_report(company: str, field: str, auditor: dict[str, Any], compact: dict[str, Any], opt: dict[str, Any]) -> dict[str, Any]:
    jb = compact.get("jb_business") or {}
    decision_label, decision_reason = _decision_from_auditor(auditor, jb)
    affiliate, affiliate_reason = _affiliate_from_bundle(auditor, jb)
    agent_rows = [_agent_domain(a, compact[a]) for a in AGENT_ORDER if isinstance(compact.get(a), dict)]

    def detail(agent: str) -> dict[str,str]:
        return {"agent": agent, "agent_name": agent_name(agent), "summary": _agent_summary(agent, compact.get(agent, {}))}

    core = [
        {"rank":1,"title":"상환능력·담보성·설비금융 가능성","source_agents":["finance","facility_leasing","credit_collateral","risk"],"agent_evidence_details":[detail(a) for a in ["finance","facility_leasing","credit_collateral","risk"] if a in compact],"evidence":"상환재원, 설비금융 목적, 담보·보증, hard-gate 리스크를 함께 검토해야 합니다.","review_implication":"조건부 승인 여부는 상환재원과 담보·설비 회수 가능성 확인에 좌우됩니다."},
        {"rank":2,"title":"고객계약·시장성·유동성","source_agents":["customer_contract","liquidity","market","macro"],"agent_evidence_details":[detail(a) for a in ["customer_contract","liquidity","market","macro"] if a in compact],"evidence":"고객기반, 거래 유동성, 시장 모멘텀, 업황 변동성을 함께 확인합니다.","review_implication":"매출 지속성과 회수 가능성, 포트폴리오 편입 가능성 판단에 연결됩니다."},
        {"rank":3,"title":"기술/IP·밸류에이션·계열사 적합성","source_agents":["tech","valuation","jb_business","risk"],"agent_evidence_details":[detail(a) for a in ["tech","valuation","jb_business","risk"] if a in compact],"evidence":"기술/IP, 회수 구조, 계열사 배정, 공시 리스크를 함께 확인합니다.","review_implication":"전략투자 또는 그룹 공동검토 여부를 판단하는 근거입니다."},
    ]
    risks = []
    for agent in ["risk","finance","facility_leasing","customer_contract","liquidity"]:
        item = compact.get(agent) or {}
        risk_text = ""
        if isinstance(item, dict):
            for x in item.get("key_risks") or []:
                risk_text = clean_text(x); break
        if not risk_text:
            defaults = {
                "risk":"감사의견, 정정공시, 거래정지 등 hard-gate성 사건은 실행 전 우선 확인해야 합니다.",
                "finance":"상환재원과 차입금 만기구조가 불명확하면 한도와 만기를 보수적으로 설정해야 합니다.",
                "facility_leasing":"대상 설비의 소유권, 보험, 담보권 설정, 잔존가치 확인이 필요합니다.",
                "customer_contract":"주요 고객 계약 지속성과 매출채권 회수 가능성이 확인되어야 합니다.",
                "liquidity":"거래대금과 가격충격이 불리하면 포트폴리오 편입·회수 부담이 커질 수 있습니다.",
            }
            risk_text = defaults[agent]
        risks.append({"rank":len(risks)+1,"title":agent_name(agent),"risk":risk_text,"source_agent":agent,"severity":"medium","review_impact":"조건부 검토, 보완자료 요청, 한도·만기·담보조건 설정에 영향을 줍니다.","required_response":"원천자료와 최신 공시, 계약·담보·상환자료를 제출받아 확인해야 합니다."})

    materials = [
        ("최근 3개년 감사보고서 및 최근 분기 재무제표","finance","상환능력과 재무 안정성을 동일 기준으로 확인하기 위해 필요합니다.","전북은행"),
        ("차입금 상세 내역 및 만기구조","finance","1년 내 만기도래와 차환 부담을 확인하기 위해 필요합니다.","전북은행"),
        ("설비투자 계획서, 장비 목록, 견적서, 소유권·보험 자료","facility_leasing","설비금융 목적과 회수 가능성을 확인하기 위해 필요합니다.","JB우리캐피탈"),
        ("담보 제공 가능 자산 및 보증·우발채무 내역","credit_collateral","신용보강 가능성을 확인하기 위해 필요합니다.","전북은행"),
        ("주요 고객별 매출 비중, 공급계약, 수주잔고, 매출채권 연령분석","customer_contract","매출 지속성과 현금 회수 가능성을 확인하기 위해 필요합니다.","전북은행"),
        ("핵심 특허 권리상태, 청구항 범위, 사업화·양산·고객 채택 근거","tech","기술/IP가 실제 사업화와 연결되는지 확인하기 위해 필요합니다.","JB인베스트먼트"),
        ("peer multiple, 희석 가능성, 회수전략 자료","valuation","투자조건과 회수 가능성을 확인하기 위해 필요합니다.","JB인베스트먼트"),
        ("거래정지·정정공시·소송·제재·우발채무 관련 최신 내역","risk","hard-gate 여부와 보완자료 필요성을 판단하기 위해 필요합니다.","JB금융지주"),
    ]
    materials_out=[{"rank":i+1,"material":m,"requested_from_or_agent":ag,"reason":r,"related_affiliate":aff} for i,(m,ag,r,aff) in enumerate(materials)]

    fit = (opt.get("jb_business_bridge") or {}).get("affiliate_fit") if isinstance(opt.get("jb_business_bridge"), dict) else None
    aff_points=[]
    for aff in CHAIR_REVIEW_AFFILIATES:
        review_agents = {
            "전북은행":["finance","credit_collateral","customer_contract","risk"],
            "광주은행":["finance","credit_collateral","customer_contract","risk"],
            "JB우리캐피탈":["facility_leasing","finance","credit_collateral","risk"],
            "JB자산운용":["liquidity","valuation","market","risk"],
            "JB인베스트먼트":["tech","customer_contract","valuation","market"],
            "JB금융지주":["jb_business","macro","risk","market"],
        }[aff]
        fit_level = "primary" if aff == affiliate or (aff == "광주은행" and affiliate == "전북은행") else "secondary" if aff in ["전북은행","JB우리캐피탈","JB금융지주"] else "watch"
        status = "검토 가능" if fit_level == "primary" else "제한적 검토" if fit_level == "secondary" else "후속 관찰"
        aff_points.append({"affiliate":aff,"fit_level":fit_level,"review_status":status,"reason":f"{', '.join(agent_name(a) for a in review_agents[:2])} 근거를 중심으로 검토합니다.","review_direction":"상환재원, 담보성, 사업 지속성, 리스크 보완 여부를 계열사 역할에 맞춰 확인합니다.","key_check_items":[m[0] for m in materials if m[3]==aff][:4] or ["관련 Agent 근거와 보완자료 확인"],"caution":"최종 실행은 보완자료와 hard-gate 확인 이후 결정해야 합니다.","review_points":[detail(a)["summary"] for a in review_agents if a in compact and detail(a)["summary"]][:3]})

    dma_rows=[]
    weights = opt.get("dma_posterior_weights") or {}
    if isinstance(weights, dict):
        for section in ["agent_weights", "portfolio_fit_weights", "affiliate_weights"]:
            val = weights.get(section)
            if isinstance(val, dict):
                for k,v in val.items():
                    dma_rows.append({"group":section,"name":k,"weight":v})
    if not dma_rows:
        for r in agent_rows:
            dma_rows.append({"group":"agent_signal","name":r["agent"],"weight":r.get("domain_signal")})

    report = {
        "agent":"chair",
        "company":company,
        "field":field,
        "status":"CHAIR_REPORT_READY" if auditor.get("status") != "FIRST_AUDITOR_MISSING" else "CHAIR_REPORT_REPAIR_REQUESTED",
        "chair_handoff":{
            "final_review_opinion":{"label":decision_label,"one_line":f"{company}는 {affiliate} 중심의 {decision_label} 검토 대상으로 정리됩니다.","reason":decision_reason},
            "recommended_affiliate":{"affiliate":affiliate,"reason":affiliate_reason,"priority_ranking":[{"rank":"1순위","affiliate":affiliate,"reason":affiliate_reason,"review_method":"주관 계열사 중심 심사","preconditions":["추가 요청자료 제출", "hard-gate 리스크 최신 확인"]},{"rank":"2순위","affiliate":"전북은행" if affiliate != "전북은행" else "JB우리캐피탈","reason":"보조 또는 공동검토 관점에서 제한적으로 검토할 수 있습니다.","limitations":["주관 계열사 검토 이후 조건부 참여"]},{"rank":"후순위","affiliate":"기타 계열사","reason":"본 건의 1차 검토 목적과 직접성이 상대적으로 낮습니다."}]},
            "decision_label":{"label":decision_label,"reason":decision_reason,"reasons":[decision_reason, "11개 Specialist Agent와 First Auditor 검증 근거를 종합했습니다.", "실행 전 보완자료와 계열사별 조건 확인이 필요합니다."],"conditions":["추가 요청자료 제출", "담보·상환재원·고객계약·공시 리스크 확인", "계열사별 내부 기준에 따른 최종 승인 절차 진행"]},
            "core_evidence":core,
            "key_risks":risks,
            "additional_requested_materials":materials_out,
            "affiliate_review_points":aff_points,
            "joint_review":{"needed": affiliate in ["JB우리캐피탈","JB인베스트먼트","JB금융지주"], "candidate_affiliates":[affiliate,"전북은행","JB금융지주"], "reason":"상환재원, 담보성, 계열사 적합성, 그룹 리스크를 함께 확인하기 위해 공동검토가 유용합니다."},
            "next_best_actions":["보완자료 요청", "First Auditor repair inbox 확인", "계열사별 검토 탭 업데이트"],
            "post_monitoring_triggers":["거래정지·관리종목·감사의견 변동", "주요 고객계약 해지 또는 매출채권 악화", "유동성 급감 또는 가격충격 확대"],
        },
        "dashboard_payload":{
            "company_overview_and_overall_opinion":{"company":company,"decision_label":decision_label,"recommended_affiliate":affiliate,"one_line":f"{affiliate} 중심의 {decision_label} 검토 대상으로 정리됩니다."},
            "affiliate_fit_tabs":aff_points,
            "agent_analysis_results":agent_rows,
            "dma_weight_visualization":dma_rows,
        },
        "grounding_summary":{"auditor_status":auditor.get("status"),"agent_count":len(compact),"auditor_packet_present":auditor.get("status") != "FIRST_AUDITOR_MISSING"},
        "warnings": auditor.get("warnings", []),
        "errors": [],
    }
    return sanitize_report(report)


def sanitize_report(obj: Any) -> Any:
    forbidden_keys = {"schema_version", "runtime", "references", "paper_basis", "method_references"}
    if isinstance(obj, dict):
        clean = {}
        for k,v in obj.items():
            if k in forbidden_keys:
                continue
            clean[k] = sanitize_report(v)
        return clean
    if isinstance(obj, list):
        return [sanitize_report(x) for x in obj if x is not None]
    if obj is None:
        return "확인 필요"
    if isinstance(obj, str):
        t = clean_text(obj)
        return t if t else "확인 필요"
    return obj


def _build_input_bundle(field: str, company: str, company_dir: str, root: Path) -> dict[str, Any]:
    compact = _read_compact_agents(root, company)
    auditor = _read_first_auditor(root)
    opt = _read_optional(root, field)
    return {"field":field, "company":company, "company_dir":company_dir, "company_root":str(root), "first_auditor":auditor, "specialist_agents":compact, "optional_context":opt}


def run_chair_for_company(field: str, company: str, company_dir: str, root: Path, *, dry_run: bool = False) -> dict[str, Any]:
    bundle = _build_input_bundle(field, company, company_dir, root)
    compact = bundle["specialist_agents"]
    auditor = bundle["first_auditor"]
    opt = bundle["optional_context"]
    llm_trace: dict[str, Any] = {"skipped": True}
    report: dict[str, Any] | None = None
    if not dry_run:
        llm_report, llm_trace = call_chair_llm(system_prompt=CHAIR_SYSTEM_PROMPT, user_prompt=build_chair_prompt(bundle))
        if isinstance(llm_report, dict):
            report = sanitize_report(llm_report)
            report.setdefault("agent", "chair")
            report.setdefault("company", company)
            report.setdefault("field", field)
    if report is None:
        report = _build_fallback_report(company, field, auditor, compact, opt)
    # Always enforce dashboard payload/markdown compatibility even if LLM returns partial JSON.
    fallback = _build_fallback_report(company, field, auditor, compact, opt)
    for key in ["chair_handoff", "dashboard_payload"]:
        if not isinstance(report.get(key), dict):
            report[key] = fallback[key]
    report["company"] = company
    report["field"] = field
    report["chair_llm_trace"] = llm_trace
    report = sanitize_report(report)

    out_dir = root / "chair"
    prefix = safe_name(company, company_dir or company).lower()
    json_path = out_dir / f"{prefix}_chair.json"
    packet_path = out_dir / f"{prefix}_chair_agent_packet.json"
    md_path = out_dir / f"{prefix}_chair_report.md"
    dashboard_path = out_dir / "chair_dashboard_payload.json"
    debug_path = out_dir / f"{prefix}_chair_debug_packet.json"
    _write_json(json_path, report)
    _write_json(packet_path, report)
    _write_json(dashboard_path, report.get("dashboard_payload") or {})
    _write_json(debug_path, {"input_bundle_keys": list(bundle.keys()), "llm_trace": llm_trace})
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(build_chair_markdown(report), encoding="utf-8")
    return {"company":company,"status":report.get("status"),"json":str(json_path),"md":str(md_path),"dashboard":str(dashboard_path),"llm_ok":bool(llm_trace.get("ok"))}


def main(argv: Sequence[str] | None = None) -> int:
    pa = argparse.ArgumentParser(description="Run Chair Agent for JB Future Deal Screening AI.")
    pa.add_argument("--field", default="반도체")
    pa.add_argument("--only", default="")
    pa.add_argument("--dry-run", action="store_true")
    pa.add_argument("--sleep-between-companies", type=float, default=0.0)
    pa.add_argument("--print-chair-llm-config", action="store_true")
    args, _ = pa.parse_known_args(argv)
    os.environ.setdefault("CHAIR_LLM_PROVIDER", "nvidia")
    os.environ.setdefault("CHAIR_LLM_BASE_URL", "https://integrate.api.nvidia.com/v1")
    os.environ.setdefault("CHAIR_LLM_MODEL", "deepseek-ai/deepseek-v4-pro")
    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    if args.print_chair_llm_config:
        print(json.dumps(get_chair_llm_config().__dict__, ensure_ascii=False, indent=2))
    field = normalize_field_name(args.field, "반도체")
    only = args.only.strip() or None
    companies = _all_companies(field, only)
    rows=[]; fail=0
    for i,(name,d,root) in enumerate(companies,1):
        try:
            res = run_chair_for_company(field, name, d, root, dry_run=args.dry_run)
            rows.append(res)
            print(f"[chair] 저장: {name} status={res.get('status')} json={res.get('json')}", flush=True)
        except Exception as exc:
            fail += 1
            rows.append({"company":name,"status":"FAIL","error":str(exc)})
            print(f"[chair][FAIL] {name}: {exc}", file=sys.stderr, flush=True)
        if args.sleep_between_companies and i < len(companies):
            time.sleep(float(args.sleep_between_companies))
    summary_dir = _field_root(field) / "_sector_common" / "pipeline_runs"
    summary_dir.mkdir(parents=True, exist_ok=True)
    summary_path = summary_dir / f"chair_run_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    _write_json(summary_path, {"status":"PASS" if fail==0 else "FAILED", "total":len(companies), "fail_count":fail, "rows":rows})
    print(f"[chair] 완료: total={len(companies)} fail_count={fail} summary={summary_path}")
    return 0 if fail == 0 else 1

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
