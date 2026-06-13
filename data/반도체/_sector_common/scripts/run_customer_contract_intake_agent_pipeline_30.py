# -*- coding: utf-8 -*-
from __future__ import annotations
import argparse, subprocess, sys, os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]

def run(cmd):
    print(' '.join(cmd), flush=True)
    r=subprocess.run(cmd, cwd=str(ROOT))
    if r.returncode != 0: raise SystemExit(r.returncode)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--field', default='반도체')
    ap.add_argument('--max-workers', type=int, default=1)
    ap.add_argument('--only', default='')
    ap.add_argument('--skip-network', action='store_true')
    args=ap.parse_args()
    os.environ.setdefault('PYTHONPATH','src')
    intake=[sys.executable,'data/반도체/_sector_common/scripts/run_customer_contract_intake_30.py','--field',args.field,'--max-workers',str(args.max_workers)]
    if args.only: intake += ['--only', args.only]
    if args.skip_network: intake += ['--skip-network']
    run(intake)
    agent=[sys.executable,'data/반도체/_sector_common/scripts/run_customer_contract_agent_30.py','--field',args.field,'--max-workers',str(args.max_workers)]
    if args.only: agent += ['--only', args.only]
    run(agent)
    check=[sys.executable,'data/반도체/_sector_common/scripts/check_customer_contract_agent_30.py','--field',args.field,'--require-input-manifest','--require-customer-contract-intake']
    if args.only: check += ['--only', args.only]
    run(check)
    return 0
if __name__=='__main__': raise SystemExit(main())
