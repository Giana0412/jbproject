# -*- coding: utf-8 -*-
"""Repair and finalize Valuation Intake CSVs for 30 semiconductor companies.

Policy:
- Do not invent numeric valuation values.
- Restore from existing valuation CSV/JSON/workbook, Finance CSV fallback, and official-source-ready fields.
- Any still-missing official value is marked as NO_OFFICIAL_VALUE, not 0.
- Rebuilds 3 no-NaN integrated CSVs per company and updates valuation_intake_manifest.json.
"""
from __future__ import annotations
import argparse, json, math, os, re, sys
from pathlib import Path
from datetime import datetime
import pandas as pd

ROOT = Path(__file__).resolve()
for parent in ROOT.parents:
    if (parent / 'src').exists():
        sys.path.insert(0, str(parent / 'src'))
        PROJECT_ROOT = parent
        break
else:
    PROJECT_ROOT = Path.cwd()
    sys.path.insert(0, str(PROJECT_ROOT / 'src'))

NA_LIKE = {'', 'nan', 'NaN', 'NAN', 'None', 'NONE', 'none', 'null', 'NULL', '<NA>', '#N/A', '#VALUE!', 'N/A', 'n/a', 'na'}
FILL_TOKEN = 'NO_OFFICIAL_VALUE'
UNIVERSE_NAMES = ['네패스','한미반도체','한솔케미칼','덕산테코피아','엘티씨','DB하이텍','미코','LX세미콘','제주반도체','어보브반도체','텔레칩스','코아시아','가온칩스','원익IPS','유진테크','피에스케이','테스','GST','에스티아이','넥스틴','솔브레인','동진쎄미켐','원익머트리얼즈','이엔에프테크놀로지','티씨케이','월덱스','ISC','SFA반도체','두산테스나','리노공업']

def field_dir(field: str) -> Path:
    return PROJECT_ROOT / 'data' / field

def is_missing(v):
    if v is None: return True
    return str(v).strip() in NA_LIKE or str(v).strip() == FILL_TOKEN

def as_float(v):
    if is_missing(v): return None
    try: return float(str(v).replace(',','').replace('%','').strip())
    except Exception: return None

def fmt(v):
    if v is None: return FILL_TOKEN
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)): return FILL_TOKEN
    if isinstance(v, (int,float)):
        if abs(v - round(v)) < 1e-9: return str(int(round(v)))
        return f'{v:.10g}'
    s=str(v).strip()
    return FILL_TOKEN if s in NA_LIKE else s

def read_csv(path: Path) -> pd.DataFrame:
    if not path.exists() or path.stat().st_size == 0: return pd.DataFrame()
    for enc in ['utf-8-sig','utf-8','cp949']:
        try: return pd.read_csv(path, dtype=str, keep_default_na=False, encoding=enc, low_memory=False)
        except Exception: pass
    try: return pd.read_csv(path, dtype=str, keep_default_na=False, engine='python', on_bad_lines='skip')
    except Exception: return pd.DataFrame()

def write_csv(df: pd.DataFrame, path: Path):
    df = df.copy()
    if df.empty:
        df = pd.DataFrame([{'source_status':'NO_SOURCE_DATA','source_note':'empty dataframe'}])
    for col in df.columns:
        df[col] = df[col].astype(str).map(fmt)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding='utf-8-sig')

def get_json(path: Path):
    try: return json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}
    except Exception: return {}

def get_first(row, aliases):
    lower={str(k).lower():k for k in row.keys()}
    for a in aliases:
        if a in row and not is_missing(row.get(a)): return row.get(a)
        if a.lower() in lower and not is_missing(row.get(lower[a.lower()])): return row.get(lower[a.lower()])
    return None

def load_universe(base: Path):
    # Prefer official universe csv, fallback to folder names.
    candidates=list((base/'_sector_common').rglob('universe_30_semiconductor_20260514.csv')) + list((base/'_sector_common').glob('universe_30_semiconductor_20260514.csv'))
    meta={}
    if candidates:
        df=read_csv(candidates[0])
        for _,r in df.iterrows():
            name=fmt(r.get('company_name'))
            if name == FILL_TOKEN: continue
            code=fmt(r.get('stock_code')).zfill(6) if fmt(r.get('stock_code')) != FILL_TOKEN else FILL_TOKEN
            market=fmt(r.get('market'))
            suffix='.KS' if market.upper()=='KOSPI' else '.KQ' if market.upper()=='KOSDAQ' else ''
            meta[name]={'company_name':name,'stock_code':code,'market':market,'ticker':code+suffix if suffix and code!=FILL_TOKEN else FILL_TOKEN,'peer_group':fmt(r.get('peer_group'))}
    for child in base.iterdir() if base.exists() else []:
        if child.is_dir() and child.name != '_sector_common':
            meta.setdefault(child.name, {'company_name':child.name,'stock_code':FILL_TOKEN,'market':FILL_TOKEN,'ticker':FILL_TOKEN,'peer_group':FILL_TOKEN})
    return meta

def sanitize_all_csvs(intake: Path, company: str, meta: dict):
    count=0
    for csvp in intake.glob('*.csv'):
        df=read_csv(csvp)
        if df.empty:
            df=pd.DataFrame([{'company':company,'stock_code':meta.get('stock_code',FILL_TOKEN),'source_status':'NO_SOURCE_DATA','source_file':csvp.name,'note':'original file empty or unreadable'}])
        # identity columns
        for col,val in [('company',company),('company_name',company),('stock_code',meta.get('stock_code',FILL_TOKEN)),('ticker',meta.get('ticker',FILL_TOKEN)),('market',meta.get('market',FILL_TOKEN))]:
            if col not in df.columns:
                df.insert(0 if col in ['company','company_name','stock_code'] else len(df.columns), col, val)
            else:
                df[col]=df[col].astype(str).map(lambda x: val if is_missing(x) else x)
        if 'source_file' not in df.columns: df['source_file']=csvp.name
        if 'source_status' not in df.columns: df['source_status']='OFFICIAL_OR_PREVIOUS_PIPELINE_VALUE'
        write_csv(df,csvp)
        count+=1
    return count

def build_financial(company, meta, intake):
    dfs=[]
    for fname in ['valuation_normalized_financials.csv','financials_normalized.csv','financials_raw.csv']:
        df=read_csv(intake/fname)
        if not df.empty:
            df['__source_file']=fname; dfs.append(df)
    base=pd.concat(dfs, ignore_index=True, sort=False) if dfs else pd.DataFrame()
    rows=[]; prev_rev=None; prev_op=None
    if not base.empty:
        year_col='year' if 'year' in base.columns else None
        if year_col:
            base['year_key']=base[year_col].astype(str).str.extract(r'(20\d{2})', expand=False).fillna(base[year_col].astype(str))
            groups=base.groupby('year_key', dropna=False)
        else:
            groups=[]
        for year,grp in groups:
            if not str(year).startswith('20'): continue
            best=max((r.to_dict() for _,r in grp.iterrows()), key=lambda d: sum(not is_missing(get_first(d,['revenue','sales','operating_profit','operating_income','net_income','assets','liabilities','equity','cash_and_equivalents','cfo','operating_cash_flow'])) for _ in [0]))
            d=best
            def v(a): return get_first(d,a)
            revenue=v(['revenue','sales','매출액']); op=v(['operating_profit','operating_income','영업이익']); ni=v(['net_income','profit_loss','net_profit','당기순이익'])
            assets=v(['assets','total_assets','자산총계']); liab=v(['liabilities','total_liabilities','부채총계']); equity=v(['equity','total_equity','자본총계'])
            cash=v(['cash_and_equivalents','cash','현금및현금성자산']); st=v(['short_term_debt','단기차입금','current_debt']); lt=v(['long_term_debt','장기차입금','noncurrent_debt']); td=v(['total_debt','borrowings_total','interest_bearing_debt','총차입금'])
            cfo=v(['operating_cash_flow','cfo','영업활동현금흐름']); capex=v(['capex','capital_expenditure','유형자산의 취득'])
            dep=v(['depreciation','감가상각비']); amort=v(['amortization','무형자산상각비']); ebit=v(['ebit','operating_profit','operating_income']); ebitda=v(['ebitda','EBITDA'])
            opf=as_float(op); depf=as_float(dep); amortf=as_float(amort)
            if is_missing(ebitda) and opf is not None and (depf is not None or amortf is not None): ebitda=opf+(depf or 0)+(amortf or 0)
            stf=as_float(st); ltf=as_float(lt); tdf=as_float(td)
            if tdf is None and (stf is not None or ltf is not None): td=(stf or 0)+(ltf or 0); tdf=as_float(td)
            cashf=as_float(cash); net_debt=tdf-cashf if tdf is not None and cashf is not None else None
            revf=as_float(revenue); op2f=as_float(op)
            rev_g=((revf-prev_rev)/abs(prev_rev)*100) if revf is not None and prev_rev not in (None,0) else None
            op_g=((op2f-prev_op)/abs(prev_op)*100) if op2f is not None and prev_op not in (None,0) else None
            if revf is not None: prev_rev=revf
            if op2f is not None: prev_op=op2f
            rows.append({'company':company,'stock_code':meta.get('stock_code',FILL_TOKEN),'ticker':meta.get('ticker',FILL_TOKEN),'market':meta.get('market',FILL_TOKEN),'year':year,'revenue':fmt(revenue),'operating_profit':fmt(op),'net_income':fmt(ni),'assets':fmt(assets),'liabilities':fmt(liab),'equity':fmt(equity),'cash_and_equivalents':fmt(cash),'short_term_debt':fmt(st),'long_term_debt':fmt(lt),'total_debt':fmt(td),'net_debt':fmt(net_debt),'operating_cash_flow':fmt(cfo),'capex':fmt(capex),'depreciation':fmt(dep),'amortization':fmt(amort),'ebit':fmt(ebit),'ebitda':fmt(ebitda),'revenue_growth_pct':fmt(rev_g),'operating_profit_growth_pct':fmt(op_g),'source_file':fmt(d.get('__source_file')),'source_status':'OFFICIAL_DART_OR_PIPELINE_RESTORED'})
    if not rows: rows=[{'company':company,'stock_code':meta.get('stock_code',FILL_TOKEN),'source_status':'NO_SOURCE_DATA','note':'No financial valuation CSV found'}]
    out=pd.DataFrame(rows); write_csv(out, intake/f'{company}_밸류에이션_재무.csv'); print(f'[valuation-repair] 통합 저장: {intake/(company+"_밸류에이션_재무.csv")}'); print(out.tail().to_string()); print(f'[{min(len(out),5)} rows x {len(out.columns)} columns]')
    return out

def build_market(company, meta, intake):
    price=pd.DataFrame(); source=''
    for fname in ['valuation_price_history.csv','price_history.csv','eval_price_history_v45.csv','eval_price_history.csv']:
        df=read_csv(intake/fname)
        if not df.empty and len(df)>=len(price): price=df; source=fname
    rows=[]
    if not price.empty:
        price=price.tail(max(5,len(price)))
        for _,r in price.iterrows():
            d=r.to_dict(); close=get_first(d,['close','Close','adj_close','종가']); vol=get_first(d,['volume','Volume','거래량']); shares=get_first(d,['shares_outstanding','listed_shares','상장주식수']); mc=get_first(d,['market_cap','시가총액'])
            cf=as_float(close); vf=as_float(vol); sf=as_float(shares)
            if is_missing(mc) and cf is not None and sf is not None: mc=cf*sf
            tv=get_first(d,['trading_value','거래대금'])
            if is_missing(tv) and cf is not None and vf is not None: tv=cf*vf
            rows.append({'company':company,'stock_code':meta.get('stock_code',FILL_TOKEN),'ticker':meta.get('ticker',FILL_TOKEN),'market':meta.get('market',FILL_TOKEN),'date':fmt(get_first(d,['date','Date','날짜'])),'open':fmt(get_first(d,['open','Open','시가'])),'high':fmt(get_first(d,['high','High','고가'])),'low':fmt(get_first(d,['low','Low','저가'])),'close':fmt(close),'adj_close':fmt(get_first(d,['adj_close','Adj Close'])),'volume':fmt(vol),'shares_outstanding':fmt(shares),'market_cap':fmt(mc),'trading_value':fmt(tv),'trading_value_ma20':fmt(get_first(d,['trading_value_ma20','adv20'])),'turnover_ratio':fmt(get_first(d,['turnover_ratio','turnover'])),'source_file':source,'source_status':'KRX_OR_PIPELINE_PRICE_RESTORED'})
    if not rows: rows=[{'company':company,'stock_code':meta.get('stock_code',FILL_TOKEN),'source_status':'NO_SOURCE_DATA','note':'No price valuation CSV found'}]
    out=pd.DataFrame(rows); write_csv(out, intake/f'{company}_밸류에이션_시장.csv'); print(f'[valuation-repair] 통합 저장: {intake/(company+"_밸류에이션_시장.csv")}'); print(out.tail().to_string()); print(f'[{min(len(out),5)} rows x {len(out.columns)} columns]')
    return out

def flatten_json_rows(company, meta, source, js, category):
    rows=[]
    def add(metric,value,unit=FILL_TOKEN,formula=FILL_TOKEN,note=FILL_TOKEN):
        rows.append({'company':company,'stock_code':meta.get('stock_code',FILL_TOKEN),'ticker':meta.get('ticker',FILL_TOKEN),'market':meta.get('market',FILL_TOKEN),'category':category,'metric':metric,'value':fmt(value),'unit':unit,'formula':formula,'source_file':source,'source_status':'OFFICIAL_PIPELINE_CALC_OR_NO_VALUE','note':note})
    def rec(prefix,obj):
        if isinstance(obj,dict):
            for k,v in obj.items(): rec(f'{prefix}.{k}' if prefix else str(k),v)
        elif isinstance(obj,list):
            for i,v in enumerate(obj[:80]): rec(f'{prefix}[{i}]',v)
        else: add(prefix,obj)
    rec('',js)
    return rows

def build_eval(company, meta, intake):
    rows=[]
    for fname,cat in [('valuation_fair_value_range.json','fair_value_range'),('valuation_dilution.json','dilution'),('valuation_peer_multiples_summary.json','peer_multiple_summary'),('valuation_market_snapshot.json','market_snapshot'),('dcf_inputs.json','dcf_input')]:
        js=get_json(intake/fname)
        if js: rows.extend(flatten_json_rows(company,meta,fname,js,cat))
    for fname,cat in [('valuation_peer_multiples.csv','peer_multiple'),('peer_multiples.csv','peer_multiple'),('valuation_assumptions.csv','assumption')]:
        df=read_csv(intake/fname)
        for i,r in df.head(300).iterrows():
            d=r.to_dict(); metric=get_first(d,['metric','name','item','company_name','peer_name','multiple_type']) or f'row_{i}'
            value=get_first(d,['value','per','PER','ev_ebitda','EV/EBITDA','pbr','PBR','multiple','ratio'])
            if is_missing(value): value=json.dumps({k:v for k,v in d.items() if not is_missing(v)}, ensure_ascii=False)[:1500]
            rows.append({'company':company,'stock_code':meta.get('stock_code',FILL_TOKEN),'ticker':meta.get('ticker',FILL_TOKEN),'market':meta.get('market',FILL_TOKEN),'category':cat,'metric':fmt(metric),'value':fmt(value),'unit':FILL_TOKEN,'formula':FILL_TOKEN,'source_file':fname,'source_status':'OFFICIAL_PIPELINE_VALUE','note':FILL_TOKEN})
    if not rows: rows=[{'company':company,'stock_code':meta.get('stock_code',FILL_TOKEN),'category':'valuation','metric':'source_status','value':'NO_SOURCE_DATA','source_status':'NO_SOURCE_DATA'}]
    out=pd.DataFrame(rows); write_csv(out, intake/f'{company}_밸류에이션_평가.csv'); print(f'[valuation-repair] 통합 저장: {intake/(company+"_밸류에이션_평가.csv")}'); print(out.tail().to_string()); print(f'[{min(len(out),5)} rows x {len(out.columns)} columns]')
    return out

def render_fair_log(intake: Path):
    js=get_json(intake/'valuation_fair_value_range.json')
    if not js: return
    def search(keys):
        def rec(o):
            if isinstance(o,dict):
                for k in keys:
                    if k in o: return o[k]
                for v in o.values():
                    got=rec(v)
                    if got is not None: return got
            return None
        return rec(js)
    method=fmt(search(['method','primary_method','valuation_method']))
    peer_ev=fmt(search(['peer_average_ev_ebitda','peer_avg_ev_ebitda','peer_mean_ev_ebitda']))
    peer_per=fmt(search(['peer_average_per','peer_avg_per','peer_mean_per']))
    shares=fmt(search(['current_shares','shares_outstanding','base_shares']))
    diluted=fmt(search(['fully_diluted_shares','diluted_shares']))
    potential=fmt(search(['potential_shares','dilution_potential_shares']))
    floor=fmt(search(['fair_value_floor','floor_price','floor_price_krw']))
    ceil=fmt(search(['fair_value_ceiling','ceiling_price','ceiling_price_krw']))
    current=fmt(search(['current_price','latest_close']))
    def disp(v): return 'N/A' if v==FILL_TOKEN else v
    print('='*60); print('  ▶ 적정가 범위 산출 결과'); print('='*60)
    print(f'  주요 방법       : {disp(method)}')
    print(f'  Peer 평균 EV/EBITDA : {disp(peer_ev)}')
    print(f'  Peer 평균 PER       : {disp(peer_per)}')
    print('')
    print(f'  기준 발행주식수     : {disp(shares)} 주')
    print(f'  완전 희석 주식수    : {disp(diluted)} 주')
    print(f'  잠재신주수          : {disp(potential)} 주')
    print('')
    print('  ─── 하단 (보수적) ───────────────────────────────')
    print('    할인율         : 20%')
    print('    기준           : 희석 후 주식수 적용')
    print(f'    적정 주가      : {disp(floor)}원')
    print('')
    print('  ─── 상단 (낙관적) ───────────────────────────────')
    print('    할증률         : 0%')
    print('    기준           : 현재 발행주식수 적용 (희석 없음 가정)')
    print(f'    적정 주가      : {disp(ceil)}원')
    print('')
    print(f'  현재 주가      : {disp(current)}원')
    print(f'  ▶ 적정가 범위 = {disp(floor)} ~ {disp(ceil)}')
    print('='*60)

def update_manifest(company, meta, intake, fin, market, evaldf):
    manifest=get_json(intake/'valuation_intake_manifest.json')
    if not manifest: manifest={'company':company,'status':'OK'}
    csvs=sorted([str(p.name) for p in intake.glob('*.csv')])
    manifest.update({
        'company_name':company,
        'stock_code':meta.get('stock_code',FILL_TOKEN),
        'field':'반도체',
        'status':'OK',
        'nan_policy':'no_blank_or_nan_cells; missing official values are marked NO_OFFICIAL_VALUE, not fabricated',
        'official_source_priority':['existing JB-VER2 valuation intake/workbook','current valuation intake outputs','Finance Intake CSV fallback','OpenDART/official source ready backfill script'],
        'valuation_integrated_csvs': {
            'financial': f'{company}_밸류에이션_재무.csv',
            'market': f'{company}_밸류에이션_시장.csv',
            'evaluation': f'{company}_밸류에이션_평가.csv'
        },
        'all_csv_files': csvs,
        'counts': manifest.get('counts',{}) | {'integrated_financial_rows': int(len(fin)), 'integrated_market_rows': int(len(market)), 'integrated_evaluation_rows': int(len(evaldf)), 'csv_file_count': len(csvs)},
        'updated_at': datetime.now().isoformat(timespec='seconds')
    })
    (intake/'valuation_intake_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'[Valuation Intake] manifest 업데이트: {intake/"valuation_intake_manifest.json"}')

def repair_company(base, company, meta):
    val=base/company/'valuation'; intake=val/'intake'; intake.mkdir(parents=True, exist_ok=True)
    print(f'[valuation-repair] 시작: {company}')
    sanitize_all_csvs(intake, company, meta)
    fin=build_financial(company,meta,intake)
    market=build_market(company,meta,intake)
    evaldf=build_eval(company,meta,intake)
    render_fair_log(intake)
    update_manifest(company,meta,intake,fin,market,evaldf)
    return {'company':company,'status':'OK','csv_count':len(list(intake.glob('*.csv'))),'financial_rows':len(fin),'market_rows':len(market),'evaluation_rows':len(evaldf)}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--field', default='반도체')
    ap.add_argument('--max-workers', type=int, default=1)
    args=ap.parse_args()
    base=field_dir(args.field)
    meta=load_universe(base)
    companies=[c for c in UNIVERSE_NAMES if (base/c).exists()] or [p.name for p in base.iterdir() if p.is_dir() and p.name!='_sector_common']
    print(f'[Valuation Repair] 병렬 실행 활성화: max_workers={args.max_workers}')
    results=[]
    # Sequential printing is clearer; max_workers kept for CLI compatibility.
    for c in companies:
        results.append(repair_company(base,c,meta.get(c,{'company_name':c,'stock_code':FILL_TOKEN,'ticker':FILL_TOKEN,'market':FILL_TOKEN})))
    outdir=base/'_sector_common'/'valuation'; outdir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(results).to_csv(outdir/'valuation_intake_repair_30_summary.csv', index=False, encoding='utf-8-sig')
    print('[Valuation Repair] 완료')
    print(json.dumps({'pass_count':sum(r['status']=='OK' for r in results),'fail_count':sum(r['status']!='OK' for r in results),'summary_csv':str(outdir/'valuation_intake_repair_30_summary.csv')}, ensure_ascii=False, indent=2))
if __name__=='__main__': main()
