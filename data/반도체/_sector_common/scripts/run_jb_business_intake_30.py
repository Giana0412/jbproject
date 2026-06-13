# -*- coding: utf-8 -*-
from __future__ import annotations
import argparse, concurrent.futures as futures, csv, json, sys
from datetime import datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common.data_paths import company_root, field_dir, DATA_DIR, safe_name, decode_escaped_unicode
from common.universe_targets import load_universe_targets
from data_intake.jb_business_intake.runner import run_jb_business_intake

DEFAULT_FIELD = "반도체"

def _now(): return datetime.now().isoformat(timespec="seconds")
def _read_json(p: Path) -> dict[str, Any]:
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except UnicodeDecodeError:
        return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else {}
    except Exception:
        return {}
def _write_json(p: Path, payload: dict[str, Any]):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
def _rel(p: Path | None):
    if not p: return ""
    try: return str(p.resolve().relative_to(PROJECT_ROOT.resolve()))
    except Exception: return str(p)
def _as_list(v):
    if isinstance(v, list): return v
    if v is None: return []
    return [v]
def _escape_unicode(text: str) -> str:
    return ''.join(f"#U{ord(ch):04x}" if ord(ch) > 127 else ch for ch in str(text or ''))
def _candidate_roots(root: Path, target=None, field: str='반도체'):
    out=[]
    def add(p):
        if p not in out: out.append(p)
    add(root)
    if target is not None:
        field_names=[field, safe_name(field,'반도체'), _escape_unicode(field), decode_escaped_unicode(field)]
        company_names=[target.company, target.company_dir, safe_name(target.company,target.company), _escape_unicode(target.company)]
        for f in field_names:
            for c in company_names:
                add(DATA_DIR / f / c)
        # Last-resort scan for zip-escaped roots already present in lightweight zips.
        try:
            aliases={str(target.company), str(target.company_dir), safe_name(target.company,target.company), _escape_unicode(target.company)}
            aliases={a for a in aliases if a}
            for p in DATA_DIR.glob('*/ *'.replace(' ', '')):
                if not p.is_dir():
                    continue
                decoded=decode_escaped_unicode(p.name)
                if p.name in aliases or decoded in aliases or decoded == str(target.company):
                    add(p)
        except Exception:
            pass
    return out
def _find_router(root: Path, target=None, field: str='반도체'):
    for base in _candidate_roots(root, target, field):
        for p in [base/'jb_affiliate_router'/'jb_affiliate_routing_context.json', base/'jb_business'/'jb_affiliate_routing_context.json']:
            if p.exists(): return _read_json(p), p
    return {}, None
def _find_deal(root: Path, target=None, field: str='반도체'):
    for base in _candidate_roots(root, target, field):
        p=base/'deal_role'/'deal_role_policy_context.json'
        if p.exists(): return _read_json(p), p
    return {}, None
def _router_summary(router: dict[str, Any]):
    routing = router.get('routing') if isinstance(router.get('routing'), dict) else {}
    return {
        'primary_role': router.get('primary_role') or router.get('deal_role') or routing.get('primary_role'),
        'primary_affiliates': _as_list(router.get('primary_affiliates') or routing.get('primary_affiliates')),
        'secondary_affiliates': _as_list(router.get('secondary_affiliates') or routing.get('secondary_affiliates')),
        'group_coordinators': _as_list(router.get('group_coordinators') or routing.get('group_coordinators')),
    }
def _inject_latest(target, field: str, bundle: dict[str, Any]):
    root=company_root(target.company_dir, field=field, create=True)
    intake=root/'jb_business'/'intake'
    manifest_path=intake/'jb_business_intake_manifest.json'
    bundle_path=intake/'jb_business_intake_bundle.json'
    source_map_path=intake/'jb_business_intake_source_map.json'
    router, router_path=_find_router(root, target, field); deal, deal_path=_find_deal(root, target, field); summary=_router_summary(router)
    bridge={
        'bridge_version':'jb_business_intake_latest_router_bridge_v1.0',
        'upstream_router_status':'FOUND' if router_path else 'MISSING',
        'upstream_router_path':_rel(router_path),
        'upstream_deal_role_status':'FOUND' if deal_path else 'MISSING',
        'upstream_deal_role_path':_rel(deal_path),
        **summary,
        'intake_output_scope':['JB 계열사 업무/정책/법령/FISIS/그룹전략 근거 번들 생성','JB Business Agent/Auditor/Chair handoff','최종 승인/조건부/유보/부결 판단 제외'],
    }
    decision_scope={'stage':'jb_business_intake','final_approval_decision_allowed':False,'allowed_labels':[],'reserved_for':['auditor','chair']}
    bundle['latest_bridge_version']='jb_business_intake_latest_bridge_v1.0'
    bundle['upstream_jb_affiliate_router']=bridge
    bundle['jb_business_intake_router_bridge']=bridge
    bundle['decision_label_scope']=decision_scope
    bundle['company_ticker']=target.ticker
    bundle['market']=target.market
    bundle['peer_group']=target.peer_group
    _write_json(bundle_path, bundle)
    manifest=_read_json(manifest_path)
    manifest.update({'latest_bridge_version':'jb_business_intake_latest_bridge_v1.0','company_ticker':target.ticker,'market':target.market,'peer_group':target.peer_group,'upstream_jb_affiliate_router':bridge,'jb_business_intake_router_bridge':bridge,'decision_label_scope':decision_scope})
    _write_json(manifest_path, manifest)
    source_map={'created_at':_now(),'company':target.company,'company_dir':target.company_dir,'ticker':target.ticker,'source_policy':'legacy_jb_business_intake_sources_restored__latest_router_preserved','source_files':{'deal_role_policy_context':_rel(deal_path),'jb_affiliate_router':_rel(router_path),'law_api_results':bundle.get('upstream_files',{}).get('law_api_results_json',''),'financial_statistics_results':bundle.get('upstream_files',{}).get('financial_statistics_results_json',''),'group_strategy_results':bundle.get('upstream_files',{}).get('group_strategy_results_json',''),'bundle':_rel(bundle_path),'manifest':_rel(manifest_path)}}
    _write_json(source_map_path, source_map)
    print(f"[JB Business Intake] source_map 저장: {source_map_path}", flush=True)
    return bundle
def _run_one(target, field: str, strict_ready: bool=False):
    root=company_root(target.company_dir, field=field, create=True)
    _, router_path=_find_router(root, target, field)
    print(f"[jb-business-intake] {target.company} ({target.ticker}) / latest_structure=True", flush=True)
    print(f"[JB Business Intake] 시작: {target.company} ({target.ticker}) / {target.company_dir}", flush=True)
    print(f"[JB Business Intake] output_dir={root/'jb_business'/'intake'}", flush=True)
    print(f"[JB Business Intake] upstream router: {'FOUND' if router_path else 'MISSING'} / {router_path or ''}", flush=True)
    try:
        bundle=run_jb_business_intake(company_dir=target.company_dir, company=target.company, field=field)
        bundle=_inject_latest(target, field, bundle)
        status=str(bundle.get('status') or 'UNKNOWN')
        manifest=root/'jb_business'/'intake'/'jb_business_intake_manifest.json'; bpath=root/'jb_business'/'intake'/'jb_business_intake_bundle.json'
        print(f"[JB Business Intake] bundle 저장: {bpath}", flush=True)
        print(f"[JB Business Intake] manifest 저장: {manifest}", flush=True)
        print(f"[JB Business Intake] status: {status}", flush=True)
        ok=status in {'BUNDLE_READY','PARTIAL_BUNDLE'} and manifest.exists() and bpath.exists()
        if strict_ready and status!='BUNDLE_READY': ok=False
        return {'company':target.company,'company_dir':target.company_dir,'ticker':target.ticker,'status':status,'ok':ok,'router_status':'FOUND' if router_path else 'MISSING','bundle_json':_rel(bpath),'manifest_json':_rel(manifest),'error':'' if ok else 'status_or_file_check_failed'}
    except Exception as exc:
        print(f"[JB Business Intake][ERROR] {target.company}: {exc}", flush=True)
        return {'company':target.company,'company_dir':target.company_dir,'ticker':target.ticker,'status':'ERROR','ok':False,'router_status':'FOUND' if router_path else 'MISSING','bundle_json':'','manifest_json':'','error':str(exc)}
def _summary(field, rows):
    out=field_dir(field, create=True)/'_sector_common'/'jb_business'/'intake'; out.mkdir(parents=True, exist_ok=True)
    fails=[r for r in rows if not r.get('ok')]
    payload={'intake':'jb_business_intake','status':'OK' if not fails else 'PARTIAL','created_at':_now(),'field':field,'target_count':len(rows),'pass_count':len(rows)-len(fails),'fail_count':len(fails),'failures':fails,'rows':rows}
    _write_json(out/'jb_business_intake_30_run_summary.json', payload)
    cols=['company','company_dir','ticker','status','ok','router_status','bundle_json','manifest_json','error']
    with (out/'jb_business_intake_30_run_summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows([{c:r.get(c,'') for c in cols} for r in rows])
    (out/'jb_business_intake_30_run_summary.md').write_text(f"# JB Business Intake 30 Run Summary\n\n- pass_count: {payload['pass_count']}\n- fail_count: {payload['fail_count']}\n", encoding='utf-8')
    print(f"[JB Business Intake] summary 저장: {out/'jb_business_intake_30_run_summary.json'}", flush=True)
    return payload
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--field',default=DEFAULT_FIELD); ap.add_argument('--only'); ap.add_argument('--max-workers',type=int,default=3); ap.add_argument('--no-parallel',action='store_true'); ap.add_argument('--strict-ready',action='store_true')
    args=ap.parse_args(); targets=load_universe_targets(args.field, only=args.only, strict_count=None); rows=[]
    if not args.no_parallel and len(targets)>1:
        print(f"[JB Business Intake] 병렬 실행 활성화: max_workers={args.max_workers}", flush=True)
        with futures.ThreadPoolExecutor(max_workers=args.max_workers) as ex:
            for fut in futures.as_completed({ex.submit(_run_one,t,args.field,args.strict_ready):t for t in targets}): rows.append(fut.result())
    else:
        print('[JB Business Intake] 순차 실행', flush=True)
        for t in targets: rows.append(_run_one(t,args.field,args.strict_ready))
    order={t.company:i for i,t in enumerate(targets)}; rows.sort(key=lambda r: order.get(str(r.get('company')),9999))
    payload=_summary(args.field, rows)
    print(f"[JB Business Intake] 완료: pass_count={payload['pass_count']} fail_count={payload['fail_count']}", flush=True)
    print(json.dumps({'pass_count':payload['pass_count'],'fail_count':payload['fail_count'],'failures':payload['failures']}, ensure_ascii=False, indent=2), flush=True)
    return 0 if payload['fail_count']==0 else 1
if __name__=='__main__': raise SystemExit(main())
