from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[4]
AGENTS = [
    'finance','valuation','liquidity','market','macro','risk',
    'credit_collateral','customer_contract','facility_leasing','tech','jb_business'
]
BAD_UNITS = {'', 'ratio', 'numeric_or_mentions', 'KRW_or_ratio', 'count_or_ratio', 'mentions', 'N/A', 'NA'}
BAD_TEXT = ['schema_version','runtime','method_references','references','paper_basis','domain_signal_meaning','formula_catalog_file','N/A','null','numeric_or_mentions','KRW_or_ratio','count_or_ratio']
BAD_PHRASES = ['방향 신호 산정','관찰치','data/','원천 텍스트','DMA 평균','domain_signal ','keyword_scan','확인되었습니다','Agent가 읽은','공시 원문을 대조해야 합니다','건는','원는','회은','회이','%은','원/주과']
ALLOWED_UNITS = {'%','배','KRW','원/주','건','회','bp','index','|수익률|/거래대금','KRW/USD 또는 index','files/rows'}

def read_json(p: Path):
    for enc in ('utf-8','utf-8-sig','cp949'):
        try:
            return json.loads(p.read_text(encoding=enc))
        except Exception:
            pass
    return None

def _walk(v):
    if isinstance(v, dict):
        for x in v.values(): yield from _walk(x)
    elif isinstance(v, list):
        for x in v: yield from _walk(x)
    else:
        yield v

def main(argv=None):
    pa=argparse.ArgumentParser()
    pa.add_argument('--field', default='반도체')
    pa.add_argument('--only', default='')
    args=pa.parse_args(argv)
    root=PROJECT_ROOT/'data'/args.field
    companies=[Path(args.only).name] if args.only else [p.name for p in root.iterdir() if p.is_dir() and not p.name.startswith('_')]
    total=0; issues=[]
    for company in companies:
        for agent in AGENTS:
            p=root/company/agent/f'{company}_{agent}.json'
            if not p.exists():
                issues.append((str(p),'missing_file'))
                continue
            total+=1
            obj=read_json(p)
            if not isinstance(obj, dict):
                issues.append((str(p),'invalid_json'))
                continue
            text=json.dumps(obj, ensure_ascii=False)
            for bad in BAD_TEXT:
                if bad in text:
                    issues.append((str(p),f'forbidden_text:{bad}'))
            if re.search(r'\d+(?:\.\d+)?e\+?\d+', text, re.I):
                issues.append((str(p),'scientific_notation_in_output'))
            for section in ('key_findings','key_risks'):
                vals=obj.get(section, [])
                if not isinstance(vals, list) or len(vals) < 5:
                    issues.append((str(p),f'{section}_less_than_5'))
                for line in vals:
                    s=str(line)
                    if any(bit in s for bit in BAD_PHRASES):
                        issues.append((str(p),f'non_interpretive_{section}:{s[:100]}'))
                    if re.search(r'\d+(?:\.\d+)?e\+?\d+', s, re.I):
                        issues.append((str(p),f'scientific_notation_{section}:{s[:100]}'))
            if agent != 'jb_business':
                ms=obj.get('metric_snapshots', [])
                if not isinstance(ms, list) or not ms:
                    issues.append((str(p),'missing_metric_snapshots'))
                for m in ms if isinstance(ms, list) else []:
                    unit=str(m.get('unit','')).strip()
                    if unit in BAD_UNITS:
                        issues.append((str(p),f'bad_unit:{m.get("name")}={unit}'))
                    if unit not in ALLOWED_UNITS:
                        issues.append((str(p),f'unexpected_unit:{m.get("name")}={unit}'))
                    val=m.get('value')
                    if isinstance(val, float) and len(str(val).split('.')[-1]) > 2:
                        issues.append((str(p),f'value_not_rounded_2dp:{m.get("name")}={val}'))
    print(json.dumps({'checked_files': total, 'issue_count': len(issues), 'issues': issues[:500]}, ensure_ascii=False, indent=2))
    return 1 if issues else 0
if __name__ == '__main__':
    raise SystemExit(main())
