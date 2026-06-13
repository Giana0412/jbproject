
# -*- coding: utf-8 -*-
from __future__ import annotations
import argparse, subprocess, sys
from pathlib import Path

def main() -> int:
    ap=argparse.ArgumentParser(description='Run Facility & Leasing Intake then Agent for 30 companies')
    ap.add_argument('--field', default='반도체')
    ap.add_argument('--max-workers', type=int, default=3)
    ap.add_argument('--skip-network', action='store_true')
    args=ap.parse_args()
    here=Path(__file__).resolve().parent
    intake=here/'run_facility_leasing_intake_30.py'
    agent=here/'run_facility_leasing_agent_30.py'
    check=here/'check_facility_leasing_agent_30.py'
    cmd=[sys.executable, str(intake), '--field', args.field, '--max-workers', str(args.max_workers)]
    if args.skip_network: cmd.append('--skip-network')
    rc=subprocess.call(cmd)
    if rc: return rc
    rc=subprocess.call([sys.executable, str(agent), '--field', args.field, '--max-workers', str(args.max_workers)])
    if rc: return rc
    return subprocess.call([sys.executable, str(check), '--field', args.field, '--require-input-manifest', '--require-facility-leasing-intake'])
if __name__=='__main__': raise SystemExit(main())
