"""
매크로 투자 신호 리포트 생성기
================================
코드1(ECOS), 코드2(FRED/yfinance), 코드3(희토류/헬륨), 코드4(뉴스/규제)에서
저장된 CSV를 읽어 리포트를 txt로 출력합니다.

사용법:
    python report_generator.py

CSV 파일명 규칙 (코드1~4에서 저장 시 아래 이름으로 맞춰주세요):
    ecos_일별_YYYYMMDD.csv        → 코드1 일별
    ecos_월별_YYYYMMDD.csv        → 코드1 월별
    ecos_분기별_YYYYMMDD.csv      → 코드1 분기별
    ext_일별_YYYYMMDD.csv         → 코드2 일별 외부지표
    ext_월별_YYYYMMDD.csv         → 코드2 월별 외부지표
    뉴스_YYYYMMDD.csv             → 코드4 외신뉴스
    규제_YYYYMMDD.csv             → 코드4 규제공고

CSV 파일이 없는 항목은 자동으로 건너뜁니다.
"""

import os
import glob
import pandas as pd
from datetime import datetime, date
from pathlib import Path
import json

TODAY = datetime.today()
today_str = TODAY.strftime("%Y-%m-%d")
today_file = TODAY.strftime("%Y%m%d")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = BASE_DIR / "data"

# 출력 리포트 폴더
REPORT_DIR = BASE_DIR / "report"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
# ============================================================
# 유틸: 가장 최신 CSV 로드
# ============================================================

def load_latest_csv(pattern):
    """패턴에 맞는 가장 최신 파일을 로드합니다."""
    files = sorted(glob.glob(str(DATA_DIR / pattern)), reverse=True)
    if not files:
        return pd.DataFrame()
    try:
        df = pd.read_csv(files[0], encoding="utf-8-sig")
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
        return df
    except Exception as e:
        print(f"  ⚠️ 파일 로드 실패 ({files[0]}): {e}")
        return pd.DataFrame()


def latest_val(df, col):
    """DataFrame에서 특정 컬럼의 가장 최신 non-null 값을 반환합니다."""
    if df is None or df.empty or col not in df.columns:
        return None
    tmp = df[["date", col]].dropna()
    if tmp.empty:
        return None
    return tmp.sort_values("date").iloc[-1][col]


def prev_val(df, col, n=1):
    """최신에서 n번째 이전 값을 반환합니다."""
    if df is None or df.empty or col not in df.columns:
        return None
    tmp = df[["date", col]].dropna().sort_values("date")
    if len(tmp) <= n:
        return None
    return tmp.iloc[-(n+1)][col]


# ============================================================
# 점수 계산 함수
# ============================================================

def score_us10y(val):
    """미국 국채 10년 금리 — 높을수록 부정(할인율 상승)"""
    if val is None: return None
    if val < 3.0:   return 90
    if val < 4.0:   return 60
    if val < 4.5:   return 45
    return 25


def score_dxy(val):
    """달러인덱스 — 강달러일수록 신흥국 자금 이탈, 원화 약세"""
    if val is None: return None
    if val < 95:    return 70
    if val < 100:   return 50
    if val < 105:   return 35
    return 20


def score_hy_spread(val):
    """HY 크레딧 스프레드 — 확대될수록 신용위기 신호"""
    if val is None: return None
    if val < 2.0:   return 80
    if val < 3.0:   return 62
    if val < 5.0:   return 40
    return 15


def score_wti(val):
    """WTI 유가 — 적정 범위(60~80) 벗어나면 부정"""
    if val is None: return None
    if 60 <= val <= 80: return 70
    if val < 60:        return 30   # 수요 위축
    if val <= 90:       return 50
    return 30   # 인플레 압력


def score_copper(val):
    """구리 — 경기 선행지표('닥터 코퍼'), 높을수록 긍정"""
    if val is None: return None
    if val > 4.5:   return 65
    if val > 3.5:   return 45
    return 25


def score_kr_rate(val, prev=None):
    """한국 기준금리 — 인하 사이클이면 +10점 보너스"""
    if val is None: return None
    if val < 2.0:   base = 70
    elif val < 3.0: base = 60
    else:           base = 40
    if prev is not None and val < prev:
        base = min(100, base + 10)   # 인하 보너스
    return base


def score_usdkrw(val):
    """원/달러 — 약세(높은 값)일수록 외국인 이탈 우려"""
    if val is None: return None
    if val < 1200:  return 80
    if val < 1300:  return 65
    if val < 1400:  return 50
    if val < 1500:  return 30
    return 15


def score_bsi(val):
    """BSI 전산업 전망 — 100 기준선, 미달이면 위축"""
    if val is None: return None
    if val > 100:   return 75
    if val > 90:    return 55
    if val > 80:    return 45
    return 35


def score_gdp_qoq(val):
    """GDP 전기비 — 역성장은 직접적 투자심리 타격"""
    if val is None: return None
    if val > 0.5:   return 80
    if val > 0.0:   return 60
    if val > -0.5:  return 35
    return 20


def score_us_unemployment(val):
    """미국 실업률 — 상승은 경기 둔화 선행"""
    if val is None: return None
    if val < 4.0:   return 70
    if val < 4.5:   return 45
    if val < 5.0:   return 35
    return 20


def score_news_risk(count):
    """뉴스 집중도 기반 리스크 — 건수가 많을수록 리스크 현재화"""
    if count is None or count == 0: return 60
    if count >= 10: return 28
    if count >= 5:  return 35
    return 50


def signal_label(score):
    """점수 → 신호 텍스트"""
    if score is None:   return "데이터없음"
    if score >= 65:     return "매수"
    if score >= 40:     return "중립"
    if score >= 30:     return "매도"
    return "주의"


def composite_score(scores):
    """유효 점수들의 평균으로 종합 점수 계산"""
    valid = [s for s in scores if s is not None]
    if not valid: return 0
    return round(sum(valid) / len(valid))


def composite_label(score):
    if score >= 65:     return "적극 매수"
    if score >= 55:     return "매수 우위"
    if score >= 45:     return "관망 / 선별적 매수"
    if score >= 35:     return "관망 / 선별적 매도"
    return "매도 우위 / 현금 확보"


# ============================================================
# 방향 화살표
# ============================================================

def arrow(cur, prv, higher_is_bad=False):
    if cur is None or prv is None: return "—"
    diff = cur - prv
    if abs(diff) < 1e-6: return "—"
    if higher_is_bad:
        return f"▼ {diff:+.2f}" if diff < 0 else f"▲ {diff:+.2f}"
    return f"▲ {diff:+.2f}" if diff > 0 else f"▼ {diff:+.2f}"


# ============================================================
# CSV 로드
# ============================================================

print("=" * 55)
print("  CSV 파일 로드 중...")
print("=" * 55)

df_daily      = load_latest_csv("ecos_일별_*.csv")
df_monthly    = load_latest_csv("ecos_월별_*.csv")
df_quarterly  = load_latest_csv("ecos_분기별_*.csv")
df_daily_ext  = load_latest_csv("ext_일별_*.csv")
df_monthly_ext= load_latest_csv("ext_월별_*.csv")
df_news       = load_latest_csv("뉴스_*.csv")
df_reg        = load_latest_csv("규제_*.csv")

for name, df in [
    ("ECOS 일별", df_daily), ("ECOS 월별", df_monthly),
    ("ECOS 분기별", df_quarterly), ("외부 일별", df_daily_ext),
    ("외부 월별", df_monthly_ext), ("뉴스", df_news), ("규제", df_reg),
]:
    status = f"{len(df)}행" if not df.empty else "없음(건너뜀)"
    print(f"  {name:12s}: {status}")


# ============================================================
# 값 추출
# ============================================================

v = {}

# 미국 지표 (외부 일별/월별)
v["us10y"]          = latest_val(df_daily_ext, "미국_국채_10년")
v["us10y_prev"]     = prev_val(df_daily_ext,   "미국_국채_10년", 5)  # 1주 전
v["dxy"]            = latest_val(df_daily_ext, "달러인덱스_DXY")
v["dxy_prev"]       = prev_val(df_daily_ext,   "달러인덱스_DXY", 5)
v["hy_spread"]      = latest_val(df_daily_ext, "미국_하이일드_스프레드")
v["hy_spread_prev"] = prev_val(df_daily_ext,   "미국_하이일드_스프레드", 5)
v["ig_spread"]      = latest_val(df_daily_ext, "미국_IG_스프레드")
v["wti"]            = latest_val(df_daily_ext, "유가_WTI")
v["wti_prev"]       = prev_val(df_daily_ext,   "유가_WTI", 5)
v["brent"]          = latest_val(df_daily_ext, "유가_Brent")
v["copper"]         = latest_val(df_daily_ext, "구리")
v["copper_prev"]    = prev_val(df_daily_ext,   "구리", 5)
v["natgas"]         = latest_val(df_daily_ext, "천연가스")
v["aaa_yield"]      = latest_val(df_monthly_ext, "미국_회사채_AAA")
v["bbb_yield"]      = latest_val(df_monthly_ext, "미국_회사채_BBB")
v["us_unemp"]       = latest_val(df_monthly_ext, "미국_실업률")
v["us_unemp_prev"]  = prev_val(df_monthly_ext,   "미국_실업률", 1)
v["us_emp"]         = latest_val(df_monthly_ext, "미국_고용률")
v["ffr"]            = latest_val(df_monthly_ext, "미국_기준금리_FFR")
v["cli_kor"]        = latest_val(df_monthly_ext, "OECD_CLI_한국")
v["cli_usa"]        = latest_val(df_monthly_ext, "OECD_CLI_미국")
v["cli_g20"]        = latest_val(df_monthly_ext, "G20_CLI")

# 한국 지표 (ECOS)
v["kr_rate"]        = latest_val(df_monthly, "한국_기준금리")
v["kr_rate_prev"]   = prev_val(df_monthly,   "한국_기준금리", 1)
v["kr10y"]          = latest_val(df_daily,   "국고채_10년")
v["kr10y_prev"]     = prev_val(df_daily,     "국고채_10년", 5)
v["kr3y"]           = latest_val(df_daily,   "국고채_3년")
v["usdkrw"]         = latest_val(df_daily,   "원달러")
v["usdkrw_prev"]    = prev_val(df_daily,     "원달러", 5)
v["eurkrw"]         = latest_val(df_daily,   "원유로")
v["kr_unemp"]       = latest_val(df_monthly, "실업률")
v["kr_unemp_prev"]  = prev_val(df_monthly,   "실업률", 1)
v["kr_emp"]         = latest_val(df_monthly, "고용률_15세이상")
v["bsi_fwd"]        = latest_val(df_monthly, "BSI_전산업_전망")
v["bsi_fwd_prev"]   = prev_val(df_monthly,   "BSI_전산업_전망", 1)
v["cpi"]            = latest_val(df_monthly, "CPI_전년비")
v["fx_reserve"]     = latest_val(df_monthly, "외환보유액_백만달러")
v["fx_reserve_prev"]= prev_val(df_monthly,   "외환보유액_백만달러", 1)
v["gdp_qoq"]        = latest_val(df_quarterly, "GDP성장률_전기비")
v["gdp_yoy"]        = latest_val(df_quarterly, "GDP성장률_전년비")
v["credit_aa"]      = latest_val(df_daily,   "신용스프레드_AA-")
v["credit_bbb"]     = latest_val(df_daily,   "신용스프레드_BBB-")


# ============================================================
# 뉴스 건수 집계
# ============================================================

news_counts = {}
if not df_news.empty and "category" in df_news.columns:
    news_counts = df_news["category"].value_counts().to_dict()

reg_counts = {}
if not df_reg.empty and "type" in df_reg.columns:
    reg_counts = df_reg["type"].value_counts().to_dict()

semi_count   = news_counts.get("반도체_공급망", 0) + news_counts.get("반도체_수출규제", 0)
trade_count  = news_counts.get("미중_무역", 0)
geo_count    = news_counts.get("지정학_리스크", 0)
energy_count = news_counts.get("원자재_에너지", 0)
cbam_count   = reg_counts.get("환경규제", 0)


# ============================================================
# 점수 계산
# ============================================================

s = {}
s["us10y"]     = score_us10y(v["us10y"])
s["dxy"]       = score_dxy(v["dxy"])
s["hy_spread"] = score_hy_spread(v["hy_spread"])
s["wti"]       = score_wti(v["wti"])
s["copper"]    = score_copper(v["copper"])
s["kr_rate"]   = score_kr_rate(v["kr_rate"], v["kr_rate_prev"])
s["usdkrw"]    = score_usdkrw(v["usdkrw"])
s["bsi"]       = score_bsi(v["bsi_fwd"])
s["gdp_qoq"]   = score_gdp_qoq(v["gdp_qoq"])
s["us_unemp"]  = score_us_unemployment(v["us_unemp"])
s["semi_risk"] = score_news_risk(semi_count)
s["cbam_risk"] = score_news_risk(cbam_count)

total_score = composite_score(list(s.values()))
total_label = composite_label(total_score)

buy_n  = sum(1 for sc in s.values() if sc is not None and sc >= 65)
neu_n  = sum(1 for sc in s.values() if sc is not None and 40 <= sc < 65)
sell_n = sum(1 for sc in s.values() if sc is not None and sc < 40)


# ============================================================
# 포맷 헬퍼
# ============================================================

def fmt(val, fmt_str=".2f", fallback="N/A"):
    if val is None: return fallback
    return format(val, fmt_str)

def fmt_arrow(cur, prv, higher_is_bad=False):
    if cur is None: return "N/A"
    a = arrow(cur, prv, higher_is_bad)
    return f"{fmt(cur)} {a}"


# ============================================================
# 리포트 생성
# ============================================================

lines = []
SEP  = "=" * 60
SEP2 = "-" * 60

def add(line=""): lines.append(line)

add(SEP)
add(f"  매크로 투자 신호 리포트   기준일: {today_str}")
add(SEP)

# 종합 판단
add()
add("[ 종합 판단 ]")
add(SEP2)
add(f"  종합 점수   : {total_score} / 100   (0=공포 / 100=탐욕)")
add(f"  종합 판단   : {total_label}")
add(f"  신호 분포   : 매수 {buy_n}개 / 중립 {neu_n}개 / 매도·주의 {sell_n}개")
add()
add("  * 미국 관세 충격·달러 약세·유가 변동으로 글로벌 불확실성 고조.")
add("    한국 금리 인하 사이클·고용 양호는 중기 기회 요인이나,")
add("    원화 약세·GDP 흐름은 단기 부담으로 작용 가능.")

# 지표별 신호 매트릭스
add()
add("[ 지표별 신호 매트릭스 ]")
add(SEP2)

col_w = [22, 16, 6, 8, 28]
header = (
    f"{'지표':<{col_w[0]}}"
    f"{'현재값':>{col_w[1]}}"
    f"{'점수':>{col_w[2]}}"
    f"{'신호':{col_w[3]}}"
    f"{'코멘트'}"
)
add(header)
add("-" * 60)

matrix_rows = [
    ("미국 국채 10년",    f"{fmt(v['us10y'])}%",         s["us10y"],     "관망 — 고금리 유지"),
    ("달러인덱스 DXY",    fmt(v["dxy"]),                  s["dxy"],       "달러 약세·신뢰 하락" if (v["dxy"] or 100) < 100 else "달러 강세"),
    ("HY 크레딧 스프레드",f"{fmt(v['hy_spread'])}%",      s["hy_spread"], "신용위험 안정" if (v["hy_spread"] or 5) < 3 else "신용위험 확대"),
    ("유가 WTI",          f"${fmt(v['wti'])}",            s["wti"],       "유가 급락·수요 위축" if (v["wti"] or 80) < 70 else "유가 상승·인플레 압력" if (v["wti"] or 0) > 90 else "유가 적정 범위"),
    ("구리",              f"${fmt(v['copper'])}/lb",      s["copper"],    "경기 회복 기대 반등"),
    ("한국 기준금리",     f"{fmt(v['kr_rate'])}%",        s["kr_rate"],   "인하 사이클 지속"),
    ("원/달러 환율",      fmt(v["usdkrw"], ".1f"),        s["usdkrw"],    "원화 약세 — 외국인 이탈 가능" if (v["usdkrw"] or 0) > 1400 else "원화 안정"),
    ("한국 BSI 전망",     fmt(v["bsi_fwd"], ".0f"),       s["bsi"],       "위축권(100 미만) 미탈출" if (v["bsi_fwd"] or 100) < 100 else "확장권"),
    ("한국 GDP 전기비",   f"{fmt(v['gdp_qoq'])}%",       s["gdp_qoq"],   "전기비 역성장" if (v["gdp_qoq"] or 0) < 0 else "성장 유지"),
    ("미국 실업률",       f"{fmt(v['us_unemp'])}%",       s["us_unemp"],  "완만한 상승세"),
    ("반도체 공급망 리스크", f"뉴스 {semi_count}건",      s["semi_risk"], "수출규제·공급망 재편"),
    ("EU CBAM 규제",      f"규제 {cbam_count}건",         s["cbam_risk"], "탄소세 수출비용 증가"),
]

for label, cur_str, sc, comment in matrix_rows:
    sig = signal_label(sc) if sc is not None else "N/A"
    sc_str = str(sc) if sc is not None else "N/A"
    row = (
        f"{label:<{col_w[0]}}"
        f"{cur_str:>{col_w[1]}}"
        f"{sc_str:>{col_w[2]}}"
        f"  {sig:<{col_w[3]-2}}"
        f"{comment}"
    )
    add(row)

# 미국 매크로 상세
add()
add("[ 미국 매크로 지표 ]")
add(SEP2)
add(f"  {'지표':<26} {'최신값':>12}  {'전주 대비':>12}  {'평가'}")
add("-" * 60)

us_rows = [
    ("국채 10년",         v["us10y"],     v["us10y_prev"],     "%",   True,  "중립"),
    ("달러인덱스 DXY",    v["dxy"],       v["dxy_prev"],       "",    True,  "약세 주의" if (v["dxy"] or 100) < 100 else "강세"),
    ("HY 크레딧 스프레드",v["hy_spread"], v["hy_spread_prev"], "%",   True,  "양호" if (v["hy_spread"] or 5) < 3 else "주의"),
    ("IG 스프레드",       v["ig_spread"], None,                "%",   True,  "안정 양호"),
    ("유가 WTI",          v["wti"],       v["wti_prev"],       "$",   True,  "급락 경고" if v["wti_prev"] and v["wti"] and (v["wti"]-v["wti_prev"]) < -10 else "안정"),
    ("유가 Brent",        v["brent"],     None,                "$",   True,  "안정"),
    ("구리",              v["copper"],    v["copper_prev"],    "$/lb",False, "긍정"),
    ("천연가스",          v["natgas"],    None,                "$",   False, "안정"),
    ("회사채 AAA",        v["aaa_yield"], None,                "%",   True,  "안정 중립"),
    ("회사채 BBB",        v["bbb_yield"], None,                "%",   True,  "안정 중립"),
    ("실업률",            v["us_unemp"],  v["us_unemp_prev"],  "%",   True,  "중립"),
    ("고용률",            v["us_emp"],    None,                "%",   False, "중립"),
]

for label, cur, prv, unit, hib, comment in us_rows:
    if cur is None:
        cur_str = "N/A"
        arr_str = "—"
    else:
        if unit == "$":
            cur_str = f"${cur:.1f}"
        elif unit == "$/lb":
            cur_str = f"${cur:.2f}/lb"
        elif unit == "%":
            cur_str = f"{cur:.2f}%"
        else:
            cur_str = f"{cur:.1f}"

        if prv is not None:
            diff = cur - prv
            sign = "▲" if diff > 0 else "▼"
            arr_str = f"{sign} {diff:+.2f}"
        else:
            arr_str = "—"

    add(f"  {label:<26} {cur_str:>12}  {arr_str:>12}  {comment}")

# 한국 매크로 상세
add()
add("[ 한국 매크로 지표 ]")
add(SEP2)
add(f"  {'지표':<26} {'최신값':>12}  {'전월/전기':>12}  {'평가'}")
add("-" * 60)

kr_rows = [
    ("기준금리",       v["kr_rate"],     v["kr_rate_prev"],     "%",   True,  "인하 사이클 긍정" if v["kr_rate"] and v["kr_rate_prev"] and v["kr_rate"] < v["kr_rate_prev"] else "동결"),
    ("국고채 10년",    v["kr10y"],       v["kr10y_prev"],       "%",   True,  "중립"),
    ("국고채 3년",     v["kr3y"],        None,                  "%",   True,  "안정 중립"),
    ("원/달러",        v["usdkrw"],      v["usdkrw_prev"],      "",    True,  "원화 약세 부정" if (v["usdkrw"] or 0) > 1400 else "안정"),
    ("원/유로",        v["eurkrw"],      None,                  "",    True,  "안정 중립"),
    ("실업률",         v["kr_unemp"],    v["kr_unemp_prev"],    "%",   True,  "개선 긍정" if v["kr_unemp"] and v["kr_unemp_prev"] and v["kr_unemp"] < v["kr_unemp_prev"] else "유지"),
    ("고용률",         v["kr_emp"],      None,                  "%",   False, "중립"),
    ("BSI 전산업 전망",v["bsi_fwd"],     v["bsi_fwd_prev"],     "",    False, "중립"),
    ("CPI 전년비",     v["cpi"],         None,                  "",    True,  "중립"),
    ("외환보유액(억$)",v["fx_reserve"],  v["fx_reserve_prev"],  "M$",  False, "중립"),
    ("GDP 전기비(분기)",v["gdp_qoq"],    None,                  "%",   False, "부정" if (v["gdp_qoq"] or 0) < 0 else "중립"),
    ("GDP 전년비(분기)",v["gdp_yoy"],    None,                  "%",   False, "중립"),
]

for label, cur, prv, unit, hib, comment in kr_rows:
    if cur is None:
        cur_str = "N/A"
        arr_str = "—"
    else:
        if unit == "%":
            cur_str = f"{cur:.2f}%"
        elif unit == "M$":
            cur_str = f"${cur:,.0f}M"
        else:
            cur_str = f"{cur:.1f}"

        if prv is not None:
            diff = cur - prv
            sign = "▲" if diff > 0 else "▼"
            arr_str = f"{sign} {diff:+.2f}"
        else:
            arr_str = "—"

    add(f"  {label:<26} {cur_str:>12}  {arr_str:>12}  {comment}")

# OECD CLI
add()
add("[ OECD 경기선행지수 (CLI) ]")
add(SEP2)
for label, val in [("한국 CLI", v["cli_kor"]), ("미국 CLI", v["cli_usa"]), ("G20 CLI", v["cli_g20"])]:
    val_str = f"{val:.2f}" if val is not None else "N/A"
    add(f"  {label:<20} {val_str}")

# 한국 신용스프레드
add()
add("[ 한국 신용스프레드 ]")
add(SEP2)
for label, val in [("회사채 AA- 스프레드", v["credit_aa"]), ("회사채 BBB- 스프레드", v["credit_bbb"])]:
    val_str = f"{val:.2f}%" if val is not None else "N/A"
    add(f"  {label:<26} {val_str}")

# 뉴스 리스크 신호
add()
add("[ 리스크 신호 — 뉴스 및 규제 동향 ]")
add(SEP2)
add(f"  {'카테고리':<22} {'건수':>6}  {'등급'}")
add("-" * 60)

risk_rows = [
    ("원자재·에너지",     energy_count, "주의" if energy_count >= 5 else "중립"),
    ("반도체 공급망",     semi_count,   "경고" if semi_count >= 10 else "주의" if semi_count >= 5 else "중립"),
    ("미중 무역",         trade_count,  "경고" if trade_count >= 10 else "주의"),
    ("Fed 정책",          news_counts.get("Fed_금리", 0), "중립"),
    ("지정학",            geo_count,    "주의" if geo_count >= 5 else "중립"),
    ("EU CBAM 환경규제",  cbam_count,   "경고" if cbam_count >= 3 else "주의"),
    ("수출규제",          reg_counts.get("수출규제", 0), "경고" if reg_counts.get("수출규제", 0) >= 5 else "주의"),
]

for label, cnt, grade in risk_rows:
    add(f"  {label:<22} {cnt:>6}건  {grade}")

# 최신 뉴스 미리보기
if not df_news.empty:
    add()
    add("[ 최신 뉴스 미리보기 (카테고리별 Top 2) ]")
    add(SEP2)
    for cat, grp in df_news.groupby("category"):
        add(f"\n  [{cat}]")
        for _, row in grp.head(2).iterrows():
            d = str(row.get("date", ""))[:10] if pd.notna(row.get("date")) else "날짜미상"
            title = str(row.get("title", ""))[:70]
            src   = str(row.get("source", ""))
            add(f"    {d}  [{src}]  {title}")

# 규제 공고 미리보기
if not df_reg.empty and "country" in df_reg.columns:
    add()
    add("[ 규제 공고 미리보기 (국가/유형별 Top 2) ]")
    add(SEP2)
    for (country, reg_type), grp in df_reg.groupby(["country", "type"]):
        add(f"\n  [{country} / {reg_type}]")
        for _, row in grp.head(2).iterrows():
            d     = str(row.get("date", ""))[:10] if pd.notna(row.get("date")) else "날짜미상"
            title = str(row.get("title", ""))[:65]
            src   = str(row.get("source", ""))
            add(f"    {d}  {title}")
            add(f"            ({src})")

# 투자 결론
add()
add("[ 투자 결론 및 시사점 ]")
add(SEP2)

pos = []
neg = []

if s["hy_spread"] and s["hy_spread"] >= 60:
    pos.append(f"HY 크레딧 스프레드 안정({fmt(v['hy_spread'])}%) → 신용시장 위기 없음")
if s["copper"] and s["copper"] >= 60:
    pos.append(f"구리 반등({fmt(v['copper'])}) → 중국 경기 회복 기대 살아있음")
if s["kr_rate"] and s["kr_rate"] >= 55:
    pos.append(f"한국 기준금리 인하 사이클 → 유동성 완화·채권 매력")
if v["kr_unemp"] and v["kr_unemp"] < 3.5:
    pos.append(f"한국 실업률 {fmt(v['kr_unemp'])}% → 내수 기반 양호")

if s["wti"] and s["wti"] <= 35:
    neg.append(f"유가 WTI ${fmt(v['wti'])} → 수요 위축·경기 침체 우려")
if s["dxy"] and s["dxy"] <= 40:
    neg.append(f"달러인덱스 {fmt(v['dxy'])} → 달러 신뢰 약화·자금 흐름 교란")
if s["usdkrw"] and s["usdkrw"] <= 35:
    neg.append(f"원/달러 {fmt(v['usdkrw'], '.1f')}원 → 외국인 순매도 지속 가능성")
if s["gdp_qoq"] and s["gdp_qoq"] <= 40:
    neg.append(f"한국 GDP 전기비 {fmt(v['gdp_qoq'])}% → 성장 모멘텀 둔화")
if trade_count >= 5:
    neg.append(f"미중 관세 충격 뉴스 {trade_count}건 → 수출 기업 이익 타격")

add()
add("  ▶ 긍정 요인")
for p in pos if pos else ["  해당 없음"]:
    add(f"    • {p}")

add()
add("  ▶ 부정 요인")
for n in neg if neg else ["  해당 없음"]:
    add(f"    • {n}")

add()
add("  ▶ 투자 전략 제안")
if total_score < 45:
    add("    • 현금 비중 확대 유지 (30~40%), 추가 하락 시 분할 매수 준비")
    add("    • 달러 약세 수혜 섹터 주목 (수입 원자재 의존도 낮은 내수주)")
    add("    • 반도체·수출주는 공급망 리스크 해소 확인 후 진입")
    add("    • 한국 채권(국고채 3~5년) 금리 인하 수혜 가능")
    add("    • EU CBAM 영향 받는 철강·알루미늄 섹터 비중 축소")
elif total_score < 60:
    add("    • 선별적 매수 — 방어주·배당주 중심 포트폴리오")
    add("    • 경기 선행지표(구리, CLI) 추가 개선 확인 후 비중 확대")
    add("    • 채권 비중 유지, 금리 인하 수혜주 관심")
else:
    add("    • 위험자산 비중 확대 검토")
    add("    • 경기민감주·수출주 선별 진입")

add()
add(SEP)
add(f"  본 리포트는 FRED·ECOS·외신뉴스·규제공고 데이터 기반으로")
add(f"  자동 생성되었습니다. 투자 결정의 최종 책임은 투자자 본인에게")
add(f"  있으며, 본 자료는 투자 권유가 아닙니다.")
add(f"  데이터 소스: FRED, 한국은행 ECOS, USGS, EU 집행위원회")
add(SEP)


# ============================================================
# 출력 + 파일 저장
# ============================================================

report_text = "\n".join(lines)
print("\n")
print(report_text)

# -------------------------------
# TXT 저장
# -------------------------------
# txt_filename = f"매크로_투자신호_리포트_{today_file}.txt"
# txt_path = REPORT_DIR / txt_filename

# with open(txt_path, "w", encoding="utf-8-sig") as f:
#     f.write(report_text)

# print(f"\n✅ TXT 저장 완료: {txt_path}")


# -------------------------------
# JSON 저장
# -------------------------------
json_filename = f"매크로_투자신호_리포트_{today_file}.json"
json_path = REPORT_DIR / json_filename

report_json = {
    "date": today_str,
    "summary": {
        "total_score": total_score,
        "total_label": total_label,
        "buy_count": buy_n,
        "neutral_count": neu_n,
        "sell_count": sell_n
    },
    "indicators": v,
    "scores": s,
    "news_counts": {
        "반도체": semi_count,
        "무역": trade_count,
        "지정학": geo_count,
        "에너지": energy_count,
        "CBAM": cbam_count
    },
    "report_text": report_text
}

with open(json_path, "w", encoding="utf-8-sig") as f:
    json.dump(report_json, f, ensure_ascii=False, indent=2, default=str)

print(f"✅ JSON 저장 완료: {json_path}")
