from __future__ import annotations
import argparse
from pathlib import Path
AGENTS=["finance","valuation","liquidity","market","macro","risk","credit_collateral","customer_contract","facility_leasing","tech","jb_business"]
PATTERNS=[]
for a in AGENTS: PATTERNS += [f"*_{a}_agent_packet.json", f"{a}_agent_packet.json", f"*_{a}_agent_packet.md", f"{a}_agent_packet.md", f"*_{a}_agent_summary.json", f"{a}_agent_summary.json", f"{a}_agent_manifest.json"]
def main():
    p=argparse.ArgumentParser(); p.add_argument('--field',default='반도체'); p.add_argument('--delete',action='store_true'); p.add_argument('--min-mb',type=float,default=0.0); args=p.parse_args(); root=Path.cwd()/'data'/args.field; targets=[]
    for pat in PATTERNS: targets.extend(root.glob(f"*/**/{pat}"))
    seen=set(); total=0
    for path in sorted(targets):
        if path in seen or not path.is_file(): continue
        seen.add(path); size=path.stat().st_size
        if size < args.min_mb*1024*1024: continue
        total += size; print(f"{'DELETE' if args.delete else 'KEEP'}\t{size/1024/1024:.2f} MB\t{path}")
        if args.delete: path.unlink()
    print(f"matched_files={len(seen)} listed_size_mb={total/1024/1024:.2f} delete={args.delete}")
if __name__=='__main__': main()
