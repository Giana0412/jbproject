# -*- coding: utf-8 -*-
from __future__ import annotations
import argparse, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]; S=ROOT/'data'/'반도체'/'_sector_common'/'scripts'
def run(cmd): print('[pipeline] '+' '.join(cmd), flush=True); subprocess.run(cmd, cwd=ROOT, check=True)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--field',default='반도체'); ap.add_argument('--layout',default='canonical'); ap.add_argument('--compat-copy-to-jb-business',action='store_true'); ap.add_argument('--skip-deal-role',action='store_true'); ap.add_argument('--skip-router',action='store_true'); ap.add_argument('--jb-business-intake-only',action='store_true'); ap.add_argument('--max-workers',type=int,default=3); args=ap.parse_args(); py=sys.executable
    if not args.jb_business_intake_only and not args.skip_deal_role and (S/'run_deal_role_30.py').exists(): run([py,str(S/'run_deal_role_30.py'),'--field',args.field,'--layout',args.layout])
    if not args.jb_business_intake_only and not args.skip_router and (S/'run_jb_affiliate_router_30.py').exists():
        cmd=[py,str(S/'run_jb_affiliate_router_30.py'),'--field',args.field,'--layout',args.layout]
        if args.compat_copy_to_jb_business: cmd.append('--compat-copy-to-jb-business')
        run(cmd)
    run([py,str(S/'run_jb_business_intake_30.py'),'--field',args.field,'--max-workers',str(args.max_workers)])
    run([py,str(S/'check_jb_business_intake_30.py'),'--field',args.field])
if __name__=='__main__': raise SystemExit(main())
