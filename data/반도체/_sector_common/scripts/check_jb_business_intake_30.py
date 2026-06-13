# -*- coding: utf-8 -*-
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
PROJECT_ROOT=Path(__file__).resolve().parents[4]; SRC=PROJECT_ROOT/'src'
if str(SRC) not in sys.path: sys.path.insert(0,str(SRC))
from common.data_paths import company_root, DATA_DIR, safe_name, decode_escaped_unicode
from common.universe_targets import load_universe_targets
def _read_json(p):
    try: return json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    except UnicodeDecodeError: return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else {}
    except Exception: return {}
def _escape_unicode(text: str) -> str:
    return ''.join(f"#U{ord(ch):04x}" if ord(ch) > 127 else ch for ch in str(text or ''))
def _candidate_roots(root, target, field):
    out=[]
    def add(p):
        if p not in out: out.append(p)
    add(root)
    for f in [field, safe_name(field,'반도체'), _escape_unicode(field), decode_escaped_unicode(field)]:
        for c in [target.company, target.company_dir, safe_name(target.company,target.company), _escape_unicode(target.company)]:
            add(DATA_DIR/f/c)
    try:
        aliases={str(target.company), str(target.company_dir), safe_name(target.company,target.company), _escape_unicode(target.company)}
        for p in DATA_DIR.glob('*/ *'.replace(' ', '')):
            if p.is_dir() and (p.name in aliases or decode_escaped_unicode(p.name) in aliases or decode_escaped_unicode(p.name)==str(target.company)):
                add(p)
    except Exception:
        pass
    return out
def _router_status(root, target, field):
    for base in _candidate_roots(root,target,field):
        for p in [base/'jb_affiliate_router'/'jb_affiliate_routing_context.json', base/'jb_business'/'jb_affiliate_routing_context.json']:
            if p.exists(): return 'FOUND'
    return 'MISSING' 
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--field',default='반도체'); ap.add_argument('--only'); ap.add_argument('--strict-ready',action='store_true'); ap.add_argument('--require-router',action='store_true'); args=ap.parse_args()
    rows=[]; fails=[]
    for t in load_universe_targets(args.field, only=args.only, strict_count=None):
        root=company_root(t.company_dir, field=args.field, create=True); intake=root/'jb_business'/'intake'
        manifest=intake/'jb_business_intake_manifest.json'; bundle=intake/'jb_business_intake_bundle.json'; smap=intake/'jb_business_intake_source_map.json'
        row={'company':t.company,'company_dir':t.company_dir,'ticker':t.ticker,'manifest':str(manifest),'bundle':str(bundle),'source_map':str(smap),'status':'MISSING','ok':False,'reason':''}
        if not manifest.exists(): row['reason']='manifest_missing'
        elif not bundle.exists(): row['reason']='bundle_missing'
        else:
            m=_read_json(manifest); status=str(m.get('status') or ''); bridge=m.get('jb_business_intake_router_bridge') or m.get('upstream_jb_affiliate_router') or {}; router_status=bridge.get('upstream_router_status') if isinstance(bridge,dict) else ''; router_status = router_status or _router_status(root, t, args.field)
            row.update({'status':status,'router_status':router_status})
            ok_status=status=='BUNDLE_READY' if args.strict_ready else status in {'BUNDLE_READY','PARTIAL_BUNDLE'}
            ok_router=(router_status=='FOUND') if args.require_router else True
            if not ok_status: row['reason']='bad_status'
            elif not ok_router: row['reason']='router_missing'
            else: row['ok']=True
        rows.append(row)
        if not row.get('ok'): fails.append(row)
    payload={'check':'jb_business_intake_30','field':args.field,'target_count':len(rows),'pass_count':len(rows)-len(fails),'fail_count':len(fails),'failures':fails,'rows':rows}
    print(json.dumps(payload, ensure_ascii=False, indent=2)); return 0 if not fails else 1
if __name__=='__main__': raise SystemExit(main())
