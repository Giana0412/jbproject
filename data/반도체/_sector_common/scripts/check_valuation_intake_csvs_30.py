# -*- coding: utf-8 -*-
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve()
for parent in ROOT.parents:
    if (parent/'src').exists():
        sys.path.insert(0, str(parent/'src')); PROJECT_ROOT=parent; break
else:
    PROJECT_ROOT=Path.cwd(); sys.path.insert(0, str(PROJECT_ROOT/'src'))
NA_BAD={'','nan','NaN','NAN','None','NONE','none','null','NULL','<NA>','#N/A','#VALUE!'}
UNIVERSE_NAMES=['네패스','한미반도체','한솔케미칼','덕산테코피아','엘티씨','DB하이텍','미코','LX세미콘','제주반도체','어보브반도체','텔레칩스','코아시아','가온칩스','원익IPS','유진테크','피에스케이','테스','GST','에스티아이','넥스틴','솔브레인','동진쎄미켐','원익머트리얼즈','이엔에프테크놀로지','티씨케이','월덱스','ISC','SFA반도체','두산테스나','리노공업']

def read_csv(path):
    if not path.exists() or path.stat().st_size==0: return pd.DataFrame()
    for enc in ['utf-8-sig','utf-8','cp949']:
        try: return pd.read_csv(path,dtype=str,keep_default_na=False,encoding=enc,low_memory=False)
        except Exception: pass
    try: return pd.read_csv(path,dtype=str,keep_default_na=False,engine='python',on_bad_lines='skip')
    except Exception: return pd.DataFrame()

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--field',default='반도체'); args=ap.parse_args()
    base=PROJECT_ROOT/'data'/args.field
    failures=[]; rows=[]; total_bad=0; total_csv=0
    for company in UNIVERSE_NAMES:
        intake=base/company/'valuation'/'intake'
        csvs=list(intake.glob('*.csv'))
        missing=[]
        for req in [f'{company}_밸류에이션_재무.csv',f'{company}_밸류에이션_시장.csv',f'{company}_밸류에이션_평가.csv','valuation_intake_manifest.json']:
            if not (intake/req).exists(): missing.append(req)
        bad_cells=0; empty_files=[]
        for p in csvs:
            total_csv+=1
            df=read_csv(p)
            if df.empty:
                empty_files.append(p.name); bad_cells+=1; continue
            for col in df.columns:
                bad_cells += int(df[col].astype(str).map(lambda x: x.strip() in NA_BAD).sum())
        total_bad+=bad_cells
        status='PASS' if not missing and not empty_files and bad_cells==0 else 'FAIL'
        if status!='PASS': failures.append({'company':company,'missing':missing,'empty_files':empty_files[:10],'bad_cells':bad_cells})
        rows.append({'company':company,'status':status,'csv_count':len(csvs),'missing_required_count':len(missing),'empty_file_count':len(empty_files),'bad_blank_or_nan_cells':bad_cells})
    outdir=base/'_sector_common'/'valuation'; outdir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(outdir/'valuation_intake_no_nan_check_30.csv', index=False, encoding='utf-8-sig')
    result={'pass_count':sum(r['status']=='PASS' for r in rows),'fail_count':sum(r['status']!='PASS' for r in rows),'total_csv_files':total_csv,'total_blank_or_nan_cells':total_bad,'failures':failures[:20], 'summary_csv':str(outdir/'valuation_intake_no_nan_check_30.csv')}
    print(json.dumps(result, ensure_ascii=False, indent=2))
if __name__=='__main__': main()
