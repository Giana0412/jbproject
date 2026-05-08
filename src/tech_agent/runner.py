from __future__ import annotations
import argparse, json, os, sys
from pathlib import Path
from typing import Any
import yaml
from .config import DEFAULT_TEMPLATE_PATH, OUTPUT_DIR, ROOT_DIR
from .evidence_harvester import harvest_all_tech_evidence, write_evidence_harvest
from .formula_rules import write_formula_catalog
from .high_quality_report import build_sections, build_score_report, build_tech_to_value_bridge, build_claims_and_evidences, write_outputs
from .chair_summary import build_tech_chair_summary
from .tech_full_report import build_tech_full_report
from .patent_harvester import harvest_patent_evidence, write_patent_outputs
from .utils import clean_text
from common.output_paths import agent_output_dir, agent_output_path, output_candidates, read_json_first, rel_project_path as common_rel_project_path, write_json
from common.data_paths import company_config_path, company_slug

import re
ROOT=ROOT_DIR


def _rel_project_path(value: Any) -> str:
    """Return a project-relative path string for repo portability."""
    if value is None:
        return ""
    raw = str(value).strip()
    if not raw:
        return ""
    raw = raw.replace("\\", "/")
    try:
        p = Path(raw)
        if p.is_absolute():
            return str(p.resolve().relative_to(ROOT)).replace("\\", "/")
    except Exception:
        pass
    m = re.search(r"(?:^|.*?)(data[\/].*)$", raw)
    if m:
        return m.group(1).replace("\\", "/")
    m = re.search(r"(?:^|.*?)(workspace[\/].*)$", raw)
    if m:
        return m.group(1).replace("\\", "/")
    m = re.search(r"(?:^|.*?)(src[\/].*)$", raw)
    if m:
        return m.group(1).replace("\\", "/")
    return raw.replace("\\", "/")


def _relativize_dict_paths(data: Any) -> Any:
    if isinstance(data, dict):
        return {k: _relativize_dict_paths(v) for k, v in data.items()}
    if isinstance(data, list):
        return [_relativize_dict_paths(v) for v in data]
    if isinstance(data, (str, Path)):
        s = str(data)
        if "data" in s or "workspace" in s or ":\\" in s or ":/" in s or s.startswith("/"):
            return _rel_project_path(s)
    return data


def resolve_company_dir(company:str)->str:
    raw=str(company or "").strip().strip('"').strip("'")
    if not raw:
        raise ValueError("회사 입력값이 비어 있습니다.")
    p=Path(raw)
    if not p.is_absolute():
        p=ROOT/p
    if p.name.lower()=="company.yaml":
        return company_slug(p.parent.parent.name if p.parent.name == "common" else p.parent.name)
    if p.exists() and p.is_dir() and (p/"common"/"company.yaml").exists():
        return company_slug(p.name)
    return company_slug(raw)

def load_company(company_dir:str)->dict[str,Any]:
    p=company_config_path(company_dir)
    if not p.exists():
        raise FileNotFoundError(f"회사 설정 파일이 없습니다: {p}")
    d=yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    d.setdefault("slug", company_slug(company_dir))
    return d

def run(company_dir:str, company_name:str|None=None)->dict[str,Any]:
    cdir=resolve_company_dir(company_dir); company=load_company(cdir)
    if company_name: company["corp_name"]=company_name
    cname=clean_text(company.get("corp_name") or company.get("name") or cdir)
    print(f"[Tech Agent v12] 근거 수집 시작: {cname} ({cdir})")
    tech_output_dir = agent_output_dir(cdir, "tech")
    formula_files=write_formula_catalog(cdir,DEFAULT_TEMPLATE_PATH,tech_output_dir)
    harvest=harvest_all_tech_evidence(company,cdir,template_path=DEFAULT_TEMPLATE_PATH)

    # KIPRIS/특허 원천 파일이 있으면 Tech Agent 실행 시 자동으로 정규화·정량화한다.
    # 원천 파일 위치: data/<분야>/<기업명>/tech/source/ 또는 기존 workspace/data/tech_sources/<company_dir>/ fallback
    # 원천 파일이 없어도 전체 실행은 중단하지 않고 품질 플래그만 남긴다.
    patent_harvest=harvest_patent_evidence(company,cdir)
    patent_files=write_patent_outputs(cdir,patent_harvest,tech_output_dir)
    harvest["patent_harvest"]=patent_harvest
    harvest.setdefault("docs",[])
    harvest["docs"].extend(patent_harvest.get("docs") or [])
    harvest.setdefault("quality_flags",[])
    for flag in patent_harvest.get("quality_flags") or []:
        harvest["quality_flags"].append(f"특허/IP: {flag}")

    harvest_files=write_evidence_harvest(cdir,harvest,tech_output_dir)
    sections=build_sections(harvest, company)
    score_report=build_score_report(company,sections,harvest)
    bridge=build_tech_to_value_bridge(company,harvest,sections,score_report)
    claims,evidences=build_claims_and_evidences(company,sections,bridge,harvest)
    files=write_outputs(cdir,company,sections,score_report,bridge,harvest,claims,evidences,tech_output_dir)
    files.update({"formula_catalog_json":formula_files.get("json"),"formula_catalog_md":formula_files.get("md"),"evidence_harvest_json":harvest_files.get("json"),"evidence_harvest_md":harvest_files.get("md"),"patent_json":patent_files.get("json"),"patent_md":patent_files.get("md"),"patent_csv":patent_files.get("csv")})
    opinion = "매수" if score_report["total_score"]>=29 else "보유" if score_report["total_score"]>=18 else "매도"
    chair_summary = build_tech_chair_summary(
        company_dir=cdir,
        company_name=cname,
        opinion=opinion,
        sections=sections,
        score_report=score_report,
        bridge=bridge,
        patent_harvest=patent_harvest,
        output_files=files,
    )
    files.update(chair_summary.get("summary_files") or {})
 
    full_appendix = build_tech_full_report(
        company_dir=cdir,
        company_name=cname,
        opinion=opinion,
        score_report=score_report,
        bridge=bridge,
        patent_harvest=patent_harvest,
        chair_summary=chair_summary,
        output_files=files,
        save=True,
    )
    files.update({
        "tech_full_appendix_md": full_appendix.get("path"),
        "tech_full_appendix_json": full_appendix.get("meta_path"),
    })
    # Rewrite Tech Chair summary after the full appendix is created so Chair
    # can show a relative appendix link instead of a local absolute path.
    try:
        summary_path = agent_output_dir(cdir, "tech") / "tech_chair_summary.json"
        if summary_path.exists():
            summary_payload = json.loads(summary_path.read_text(encoding="utf-8"))
            summary_payload.setdefault("summary_files", {})["tech_full_appendix_md"] = _rel_project_path(full_appendix.get("path"))
            summary_payload.setdefault("summary_files", {})["tech_full_appendix_json"] = _rel_project_path(full_appendix.get("meta_path"))
            summary_payload["detail_files"] = _relativize_dict_paths(files)
            summary_path.write_text(json.dumps(summary_payload, ensure_ascii=False, indent=2), encoding="utf-8")
            chair_summary = summary_payload
    except Exception as exc:
        print(f"[Tech Agent] chair summary path normalization skipped: {exc}")
    result={"agent":"tech","company":cname,"company_dir":cdir,"opinion":opinion,"claims":claims,"evidences":evidences,"source_contexts":[{"title":d.get("title"),"url":d.get("url"),"path":d.get("path"),"snippet":clean_text(d.get("text"))[:350],"relevance_score":d.get("relevance_score")} for d in (harvest.get("docs") or [])[:12]],"limitations":["기술 점수만으로 매수/매도 결론을 만들지 않고 Tech-to-Value Bridge로 고객 채택·양산·매출 전환·FCF 연결성을 확인한다.","회사 식별어 없는 일반 테마 뉴스/저관련 URL은 제외한다.","수식 정리 시트는 정량 표현 표준화용이며 목표주가나 확정 신용등급을 직접 산출하지 않는다.","상세 Excel-frame/KIPRIS/IP/Tech ML 풀버전은 Tech Agent 부록에 보관하고 Chair에는 compact summary만 전달한다."],"tech_score":score_report["total_score"],"score_report":score_report,"tech_to_value_inputs":bridge,"tech_chair_summary":chair_summary,"formula_catalog_summary":{"json":formula_files.get("json"),"md":formula_files.get("md"),"rule_count":harvest.get("formula_rule_count")},"evidence_harvest_summary":{"document_count":harvest.get("document_count"),"accepted_url_count":harvest.get("accepted_url_count"),"rejected_url_count":harvest.get("rejected_url_count"),"quality_flags":harvest.get("quality_flags"),"patent_record_count":patent_harvest.get("normalized_record_count"),"patent_company_matched_count":patent_harvest.get("company_matched_record_count")},"output_files":_relativize_dict_paths(files),"categories":sections}

    # Canonical JSON outputs for the current data/<field>/<company>/<agent>/ structure.
    # Chair and Auditor can read either <slug>_tech.json or <slug>_tech_agent_packet.json.
    try:
        tech_json_path = agent_output_path(cdir, "tech", f"{cdir}_tech.json")
        tech_packet_path = agent_output_path(cdir, "tech", f"{cdir}_tech_agent_packet.json")
        result.setdefault("output_files", {}).update({
            "tech_json": _rel_project_path(tech_json_path),
            "tech_agent_packet_json": _rel_project_path(tech_packet_path),
        })
        write_json(tech_json_path, result)
        write_json(tech_packet_path, result)
    except Exception as exc:
        print(f"[Tech Agent] canonical JSON 저장 실패: {exc}")

    print(f"[Tech Agent v13] 완료: score={score_report['total_score']}/35, bridge={bridge['score']}/100, grade={bridge['grade']}, patents={patent_harvest.get('normalized_record_count',0)}건")
    print(f"[Tech Agent v13] Chair compact summary: {files.get('chair_summary_md')}")
    print(f"[Tech Agent v13] Tech full appendix: {files.get('tech_full_appendix_md')}")
    for k,v in files.items(): print(f"  - {k}: {_rel_project_path(v)}")
    return result

def run_tech_agent(company_dir:str, company:str|None=None)->dict[str,Any]: return run(company_dir,company)
def run_tech(company_dir:str, company:str|None=None)->dict[str,Any]: return run(company_dir,company)

def main(argv:list[str]|None=None)->int:
    parser=argparse.ArgumentParser(description="Tech Agent v12 - excel-frame + KIPRIS/IP quantification + Chair tech section")
    parser.add_argument("--company",type=str,required=False)
    parser.add_argument("--company-dir",type=str,required=False)
    parser.add_argument("--company-name","--name",dest="company_name",type=str,required=False)
    parser.add_argument("--json",action="store_true")
    args=parser.parse_args(argv)
    target=args.company_dir or args.company
    if not target: parser.error("--company 또는 --company-dir 중 하나는 필요합니다.")
    res=run_tech_agent(target,args.company_name)
    if args.json: print(json.dumps(res,ensure_ascii=False,indent=2))
    return 0
if __name__=="__main__": raise SystemExit(main())
