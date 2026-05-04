from __future__ import annotations
import argparse, json, os, sys
from pathlib import Path
from typing import Any
import yaml
from .config import DEFAULT_TEMPLATE_PATH, OUTPUT_DIR, ROOT_DIR
from .evidence_harvester import harvest_all_tech_evidence, write_evidence_harvest
from .formula_rules import write_formula_catalog
from .high_quality_report import build_sections, build_score_report, build_tech_to_value_bridge, build_claims_and_evidences, write_outputs
from .patent_harvester import harvest_patent_evidence, write_patent_outputs
from .utils import clean_text

ROOT=ROOT_DIR

def resolve_company_dir(company:str)->str:
    raw=str(company or "").strip().strip('"').strip("'")
    if not raw: raise ValueError("회사 입력값이 비어 있습니다.")
    p=Path(raw)
    if not p.is_absolute(): p=ROOT/p
    if p.name.lower()=="company.yaml": return p.parent.name
    if p.exists() and p.is_dir() and (p/"company.yaml").exists(): return p.name
    parts=Path(raw.replace("\\","/")).parts
    if parts and parts[-1].lower()=="company.yaml" and len(parts)>=2: return parts[-2]
    cand=ROOT/"workspace"/"companies"/raw/"company.yaml"
    if cand.exists(): return raw
    cr=ROOT/"workspace"/"companies"; low=raw.lower()
    if cr.exists():
        for yp in cr.glob("*/company.yaml"):
            try: data=yaml.safe_load(yp.read_text(encoding="utf-8")) or {}
            except Exception: continue
            cands={str(data.get("slug") or ""),str(data.get("corp_name") or ""),str(data.get("name") or ""),str(data.get("corp_name_en") or ""),str(data.get("stock_code") or ""),*[str(x) for x in (data.get("aliases") or [])]}
            if raw in cands or low in {x.lower() for x in cands if x}: return yp.parent.name
    raise FileNotFoundError(f"company.yaml을 찾을 수 없습니다: {company}")

def load_company(company_dir:str)->dict[str,Any]:
    p=ROOT/"workspace"/"companies"/company_dir/"company.yaml"
    if not p.exists(): raise FileNotFoundError(f"회사 설정 파일이 없습니다: {p}")
    d=yaml.safe_load(p.read_text(encoding="utf-8")) or {}; d.setdefault("slug",company_dir); return d

def run(company_dir:str, company_name:str|None=None)->dict[str,Any]:
    cdir=resolve_company_dir(company_dir); company=load_company(cdir)
    if company_name: company["corp_name"]=company_name
    cname=clean_text(company.get("corp_name") or company.get("name") or cdir)
    print(f"[Tech Agent v12] 근거 수집 시작: {cname} ({cdir})")
    formula_files=write_formula_catalog(cdir,DEFAULT_TEMPLATE_PATH,OUTPUT_DIR)
    harvest=harvest_all_tech_evidence(company,cdir,template_path=DEFAULT_TEMPLATE_PATH)

    # KIPRIS/특허 원천 파일이 있으면 Tech Agent 실행 시 자동으로 정규화·정량화한다.
    # 원천 파일 위치: workspace/data/tech_sources/<company_dir>/ 또는 workspace/data/patents/<company_dir>/
    # 원천 파일이 없어도 전체 실행은 중단하지 않고 품질 플래그만 남긴다.
    patent_harvest=harvest_patent_evidence(company,cdir)
    patent_files=write_patent_outputs(cdir,patent_harvest,OUTPUT_DIR)
    harvest["patent_harvest"]=patent_harvest
    harvest.setdefault("docs",[])
    harvest["docs"].extend(patent_harvest.get("docs") or [])
    harvest.setdefault("quality_flags",[])
    for flag in patent_harvest.get("quality_flags") or []:
        harvest["quality_flags"].append(f"특허/IP: {flag}")

    harvest_files=write_evidence_harvest(cdir,harvest,OUTPUT_DIR)
    sections=build_sections(harvest, company)
    score_report=build_score_report(company,sections,harvest)
    bridge=build_tech_to_value_bridge(company,harvest,sections,score_report)
    claims,evidences=build_claims_and_evidences(company,sections,bridge,harvest)
    files=write_outputs(cdir,company,sections,score_report,bridge,harvest,claims,evidences,OUTPUT_DIR)
    files.update({"formula_catalog_json":formula_files.get("json"),"formula_catalog_md":formula_files.get("md"),"evidence_harvest_json":harvest_files.get("json"),"evidence_harvest_md":harvest_files.get("md"),"patent_json":patent_files.get("json"),"patent_md":patent_files.get("md"),"patent_csv":patent_files.get("csv")})
    result={"agent":"tech","company":cname,"company_dir":cdir,"opinion":"매수" if score_report["total_score"]>=29 else "보유" if score_report["total_score"]>=18 else "매도","claims":claims,"evidences":evidences,"source_contexts":[{"title":d.get("title"),"url":d.get("url"),"path":d.get("path"),"snippet":clean_text(d.get("text"))[:350],"relevance_score":d.get("relevance_score")} for d in (harvest.get("docs") or [])[:12]],"limitations":["기술 점수만으로 매수/매도 결론을 만들지 않고 Tech-to-Value Bridge로 고객 채택·양산·매출 전환·FCF 연결성을 확인한다.","회사 식별어 없는 일반 테마 뉴스/저관련 URL은 제외한다.","수식 정리 시트는 정량 표현 표준화용이며 목표주가나 확정 신용등급을 직접 산출하지 않는다."],"tech_score":score_report["total_score"],"score_report":score_report,"tech_to_value_inputs":bridge,"formula_catalog_summary":{"json":formula_files.get("json"),"md":formula_files.get("md"),"rule_count":harvest.get("formula_rule_count")},"evidence_harvest_summary":{"document_count":harvest.get("document_count"),"accepted_url_count":harvest.get("accepted_url_count"),"rejected_url_count":harvest.get("rejected_url_count"),"quality_flags":harvest.get("quality_flags"),"patent_record_count":patent_harvest.get("normalized_record_count"),"patent_company_matched_count":patent_harvest.get("company_matched_record_count")},"output_files":files,"categories":sections}
    print(f"[Tech Agent v12] 완료: score={score_report['total_score']}/35, bridge={bridge['score']}/100, grade={bridge['grade']}, patents={patent_harvest.get('normalized_record_count',0)}건")
    for k,v in files.items(): print(f"  - {k}: {v}")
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
