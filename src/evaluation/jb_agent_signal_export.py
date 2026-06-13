
from __future__ import annotations

import argparse, csv, json, sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / 'src'))

from common.data_paths import KNOWN_COMPANY_DIRS, company_name, normalize_field_name
from common.jb_dma_history_schema import SIGNAL_EXPORT_COLUMNS

AGENTS = ["finance", "valuation", "liquidity", "market", "macro", "risk", "credit_collateral", "customer_contract", "facility_leasing", "tech", "jb_business"]


def read_json(path: Path) -> Any:
    for enc in ('utf-8','utf-8-sig','cp949'):
        try:
            return json.loads(path.read_text(encoding=enc))
        except Exception:
            continue
    return None


def compact_path(field: str, company: str, agent: str) -> Path:
    display = company_name(company)
    return PROJECT_ROOT / 'data' / field / display / agent / f'{display}_{agent}.json'


def rows_for_agent(field: str, company: str, agent: str) -> list[dict[str, Any]]:
    p = compact_path(field, company, agent)
    obj = read_json(p)
    if not isinstance(obj, dict):
        return []
    comp = obj.get('component_signals') if isinstance(obj.get('component_signals'), dict) else {}
    weights = obj.get('component_weights') if isinstance(obj.get('component_weights'), dict) else {}
    snaps = {str(m.get('name')): m for m in obj.get('metric_snapshots', []) if isinstance(m, dict)}
    if not comp:
        return [{
            'as_of': obj.get('as_of',''), 'field': field, 'company': company, 'ticker': obj.get('company',{}).get('ticker',''),
            'agent': agent, 'domain_label': obj.get('domain_label',''), 'domain_signal': obj.get('domain_signal',''),
            'component_name': '', 'component_signal': '', 'component_weight': '', 'metric_value': '', 'metric_unit': '',
        }]
    rows=[]
    for cname, c in comp.items():
        snap = snaps.get(str(cname), {})
        rows.append({
            'as_of': obj.get('as_of',''), 'field': field, 'company': company, 'ticker': obj.get('company',{}).get('ticker',''),
            'agent': agent, 'domain_label': obj.get('domain_label',''), 'domain_signal': obj.get('domain_signal',''),
            'component_name': cname,
            'component_signal': c.get('signal','') if isinstance(c, dict) else '',
            'component_weight': weights.get(cname,''),
            'metric_value': snap.get('value',''),
            'metric_unit': snap.get('unit',''),
        })
    return rows


def export_signals(field: str, out_path: Path, only: str = '') -> int:
    field = normalize_field_name(field, '반도체')
    companies = [company_name(only)] if only else [company_name(x) for x in KNOWN_COMPANY_DIRS]
    rows=[]
    for company in companies:
        for agent in AGENTS:
            rows.extend(rows_for_agent(field, company, agent))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open('w', newline='', encoding='utf-8-sig') as f:
        w=csv.DictWriter(f, fieldnames=SIGNAL_EXPORT_COLUMNS)
        w.writeheader(); w.writerows([{c:r.get(c,'') for c in SIGNAL_EXPORT_COLUMNS} for r in rows])
    print(f'[signal-export] rows={len(rows)} path={out_path}')
    return len(rows)


def main(argv=None) -> int:
    ap=argparse.ArgumentParser()
    ap.add_argument('--field', default='반도체')
    ap.add_argument('--only', default='')
    ap.add_argument('--out', default='')
    args=ap.parse_args(argv)
    out = Path(args.out) if args.out else PROJECT_ROOT/'data'/normalize_field_name(args.field,'반도체')/'_sector_common'/'evaluation'/'agent_signal_export.csv'
    export_signals(args.field, out, args.only.strip())
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
