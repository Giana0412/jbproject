"""
quant_dashboard.py
정량 대시보드 – JSON payload 기반 7탭 구현
파일 경로: C:/Users/smile/team-a/dashboard/quant_dashboard.py
"""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard.peer_comparison import render_peer_comparison
from dashboard.state import get_chair_report_dir

# ──────────────────────────────────────────────
# 데이터 로딩
# ──────────────────────────────────────────────

@st.cache_data(show_spinner=False)
def _load_payload(valuation_dir: str) -> dict:
    """valuation 폴더의 *_dashboard_payload.json 중 가장 최신 파일을 로드."""
    vdir = Path(valuation_dir)
    files = sorted(
        vdir.glob("*_dashboard_payload.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not files:
        return {}
    with open(files[0], encoding="utf-8") as f:
        return json.load(f)


@st.cache_data(show_spinner=False)
def _load_sensitivity(valuation_dir: str) -> pd.DataFrame | None:
    """valuation 폴더의 *_valuation_workbook.xlsx 에서 민감도 시트를 읽음."""
    vdir = Path(valuation_dir)
    files = sorted(vdir.glob("*_valuation_workbook.xlsx"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        return None
    try:
        df = pd.read_excel(files[0], sheet_name="12_민감도", header=None)
        # row1 = header, row2+ = data
        df.columns = ["WACC", "영구성장률", "기업가치(EV)"]
        df = df.iloc[2:].reset_index(drop=True)
        df = df.apply(pd.to_numeric, errors="coerce").dropna()
        return df
    except Exception:
        return None


def _get_valuation_dir() -> Path | None:
    chair_dir = get_chair_report_dir()
    if chair_dir is None:
        return None
    return chair_dir.parent / "valuation"


# ──────────────────────────────────────────────
# 포매팅 헬퍼
# ──────────────────────────────────────────────

def _fmt(value, fmt: str) -> str:
    if value is None:
        return "–"
    try:
        v = float(value)
    except (TypeError, ValueError):
        return str(value)

    if fmt == "percent":
        return f"{v * 100:.1f}%"
    if fmt == "krw":
        t = round(v / 1e8)  # 억원
        return f"{t:,}억원"
    if fmt == "krw_per_share":
        return f"{int(round(v)):,}원"
    if fmt == "multiple":
        return f"{v:.2f}x"
    if fmt == "score":
        return f"{v:.1f}점"
    if fmt == "shares":
        return f"{int(v):,}주"
    if fmt == "count":
        return f"{int(v):,}개"
    if fmt == "text":
        return str(value)
    return str(value)


def _krw_억(v) -> str:
    try:
        return f"{round(float(v) / 1e8):,}억원"
    except Exception:
        return "–"


def _pct(v, digits=1) -> str:
    try:
        return f"{float(v) * 100:.{digits}f}%"
    except Exception:
        return "–"


def _num(v, digits=1) -> str:
    try:
        return f"{float(v):.{digits}f}"
    except Exception:
        return "–"


def _score_color(score: float) -> str:
    if score >= 70:
        return "#27ae60"
    if score >= 50:
        return "#f39c12"
    return "#e74c3c"


# ──────────────────────────────────────────────
# 메인 렌더러
# ──────────────────────────────────────────────

def render_quant_dashboard() -> None:
    selected_sector = escape(st.session_state.selected_sector or "선택된 분야 없음")
    company_name = escape(st.session_state.company_name or "선택된 기업 없음")

    st.markdown(
        f"""
        <main class="main-shell">
            <div class="selection-row">
                <span class="selection-pill">분야: {selected_sector}</span>
                <span class="selection-pill">기업: {company_name}</span>
            </div>
            <h1 class="page-title">정량 대시보드</h1>
        </main>
        """,
        unsafe_allow_html=True,
    )

    vdir = _get_valuation_dir()
    if vdir is None or not vdir.exists():
        st.info("기업을 선택하면 정량 대시보드가 표시됩니다.")
        return

    payload = _load_payload(str(vdir))
    if not payload:
        st.warning("대시보드 데이터 파일(payload JSON)을 찾을 수 없습니다.")
        return

    tabs = st.tabs(["요약", "시장성", "재무", "밸류에이션", "동종기업 비교", "리스크", "민감도"])
    tab_summary, tab_market, tab_finance, tab_valuation, tab_peer, tab_risk, tab_sensitivity = tabs

    with tab_summary:
        render_summary_tab(payload)
    with tab_market:
        render_market_tab(payload)
    with tab_finance:
        render_finance_tab(payload)
    with tab_valuation:
        render_valuation_tab(payload)
    with tab_peer:
        render_peer_comparison(payload)
    with tab_risk:
        render_risk_tab(payload)
    with tab_sensitivity:
        render_sensitivity_tab(payload, vdir)


# ──────────────────────────────────────────────
# 탭 1: 요약
# ──────────────────────────────────────────────

def render_summary_tab(p: dict) -> None:
    sc = p.get("summary_cards", {})
    company = p.get("company", "")
    validation = p.get("validation", {})

    # 검증 상태 뱃지
    vstatus = validation.get("status", "–")
    vcolor = "#27ae60" if vstatus == "PASS" else "#e74c3c"

    st.markdown(
        f"""
        <div style="display:flex;align-items:center;gap:12px;margin-bottom:20px;">
            <span style="font-size:20px;font-weight:800;color:#17213a;">{company}</span>
            <span style="padding:4px 14px;border-radius:8px;background:{vcolor};color:#fff;
                         font-size:13px;font-weight:700;">검증: {vstatus}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 핵심 지표 카드 – 2행 4열
    cards_row1 = [
        ("현재가", sc.get("latest_close", {})),
        ("DCF 내재주가", sc.get("implied_price", {})),
        ("괴리율", sc.get("upside_downside_pct", {})),
        ("WACC", sc.get("wacc", {})),
    ]
    cards_row2 = [
        ("종합 가치평가 점수", sc.get("advanced_valuation_score", {})),
        ("ML 보조 품질점수", sc.get("ml_composite_score", {})),
        ("가치범위 안전마진", sc.get("valuation_range_margin", {})),
        ("가치범위 중앙값", sc.get("valuation_range_base_price", {})),
    ]

    def _render_card_row(cards):
        cols = st.columns(len(cards))
        for col, (label, card) in zip(cols, cards):
            val_str = _fmt(card.get("value"), card.get("format", "text")) if card else "–"
            with col:
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-label">{label}</div>
                        <div class="metric-value">{val_str}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    _render_card_row(cards_row1)
    st.markdown("<div style='margin-top:12px;'></div>", unsafe_allow_html=True)
    _render_card_row(cards_row2)

    # 가치평가 종합 서술
    av = p.get("advanced_valuation", {})
    vscore_label = p.get("valuation_scorecard", {}).get("label_kr", "")
    narrative = p.get("valuation_scorecard", {}).get("narrative_kr", "")
    ml_label = p.get("ml_overlay", {}).get("label_kr", "")
    conf_grade = av.get("confidence_grade_kr", "")

    st.markdown("<div style='margin-top:20px;'></div>", unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**📊 가치평가 종합 의견**")
        st.info(f"**{vscore_label}** – {narrative}")
    with col2:
        st.markdown("**🤖 ML 보조 판단**")
        st.info(f"**{ml_label}** (신뢰도: {conf_grade})")

    # Football Field 요약
    ff = av.get("football_field", {})
    if ff:
        low_p = ff.get("low_price", 0)
        base_p = ff.get("base_price", 0)
        high_p = ff.get("high_price", 0)
        curr_p = ff.get("current_price", 0)
        mos = ff.get("margin_of_safety_pct", 0)

        st.markdown("<div style='margin-top:16px;'></div>", unsafe_allow_html=True)
        st.markdown("**📐 가치범위표 (Football Field)**")

        method_count = ff.get("method_count", 0)
        mos_color = "#27ae60" if mos > 0 else "#e74c3c"
        st.markdown(
            f"""
            <div style="padding:16px;border:1px solid #e2e8f0;border-radius:12px;background:#fff;">
                <div style="display:flex;gap:24px;flex-wrap:wrap;">
                    <div><span style="color:#667085;font-size:13px;">분석 방법 수</span><br>
                         <b style="font-size:18px;">{method_count}가지</b></div>
                    <div><span style="color:#667085;font-size:13px;">가치범위 하단</span><br>
                         <b style="font-size:18px;">{int(low_p):,}원</b></div>
                    <div><span style="color:#667085;font-size:13px;">가치범위 중앙</span><br>
                         <b style="font-size:18px;">{int(base_p):,}원</b></div>
                    <div><span style="color:#667085;font-size:13px;">가치범위 상단</span><br>
                         <b style="font-size:18px;">{int(high_p):,}원</b></div>
                    <div><span style="color:#667085;font-size:13px;">현재가</span><br>
                         <b style="font-size:18px;">{int(curr_p):,}원</b></div>
                    <div><span style="color:#667085;font-size:13px;">안전마진</span><br>
                         <b style="font-size:18px;color:{mos_color};">{mos*100:.1f}%</b></div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 검증 이슈
    issues = validation.get("issues", [])
    if issues:
        st.markdown("<div style='margin-top:16px;'></div>", unsafe_allow_html=True)
        st.markdown("**✅ 검증 결과**")
        for issue in issues:
            sev = issue.get("severity", "INFO")
            msg = issue.get("message", "")
            if sev == "INFO":
                st.success(msg)
            elif sev == "WARNING":
                st.warning(msg)
            else:
                st.error(msg)


# ──────────────────────────────────────────────
# 탭 2: 시장성
# ──────────────────────────────────────────────

def render_market_tab(p: dict) -> None:
    sc = p.get("summary_cards", {})
    ps = p.get("price_summary", {})
    ms = p.get("advanced_valuation", {}).get("market_snapshot", {})
    mim = p.get("advanced_valuation", {}).get("market_implied_multiples", {})

    st.markdown("### 📈 주가·시장 현황")

    # 주가 요약 카드
    col1, col2, col3, col4 = st.columns(4)
    metrics = [
        (col1, "현재가", f"{int(ps.get('latest_close', 0)):,}원", None),
        (col2, "52주 고가", f"{int(ps.get('high_52w', 0)):,}원", None),
        (col3, "52주 저가", f"{int(ps.get('low_52w', 0)):,}원", None),
        (col4, "시가총액", _krw_억(ps.get("market_cap")), None),
    ]
    for col, label, val, delta in metrics:
        with col:
            st.metric(label, val, delta)

    st.markdown("---")

    # 수익률·리스크
    st.markdown("### 📊 수익률 및 리스크")
    col1, col2, col3, col4 = st.columns(4)
    ret_1y = float(ps.get("return_1y", 0))
    ret_total = float(ps.get("return_total", 0))
    vol = float(ps.get("volatility_annualized", 0))
    mdd = float(ps.get("mdd", 0))

    with col1:
        st.metric("1년 수익률", f"{ret_1y*100:.1f}%", None)
    with col2:
        st.metric("누적 수익률", f"{ret_total*100:.1f}%", None)
    with col3:
        st.metric("연환산 변동성", f"{vol*100:.1f}%", None)
    with col4:
        st.metric("MDD", f"{mdd*100:.1f}%", None)

    st.markdown("---")

    # 주가 차트
    price_history = p.get("chart_series", {}).get("price_history", [])
    if price_history:
        st.markdown("### 📉 주가 차트 (최근 1년)")
        df_price = pd.DataFrame(price_history)
        df_price["date"] = pd.to_datetime(df_price["date"])
        df_price = df_price.sort_values("date")

        # 기간 필터
        periods = {"3M": 90, "6M": 180, "1Y": 365, "전체": None}
        if "market_period" not in st.session_state:
            st.session_state.market_period = "1Y"

        cols_btn = st.columns(len(periods))
        for col, (label, days) in zip(cols_btn, periods.items()):
            with col:
                if st.button(
                    label,
                    key=f"mkt_period_{label}",
                    type="primary" if st.session_state.market_period == label else "secondary",
                ):
                    st.session_state.market_period = label
                    st.rerun()

        sel = st.session_state.market_period
        days = periods[sel]
        if days:
            cutoff = df_price["date"].max() - pd.Timedelta(days=days)
            df_plot = df_price[df_price["date"] >= cutoff]
        else:
            df_plot = df_price

        chart_cols = [c for c in ["close", "ma20", "ma60", "ma120"] if c in df_plot.columns]
        st.line_chart(df_plot.set_index("date")[chart_cols], height=220)

    st.markdown("---")

    # 시장 내재 배수
    st.markdown("### 📐 시장 내재 배수 (현재가 기준)")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("시장내재 P/S", f"{mim.get('psr_market', 0):.2f}x")
    with col2:
        st.metric("시장내재 P/B", f"{mim.get('pbr_market', 0):.2f}x")
    with col3:
        st.metric("시장내재 PER", f"{mim.get('per_market', 0):.2f}x")
    with col4:
        st.metric("시장내재 FCF 수익률", f"{mim.get('fcf_yield_market', 0)*100:.2f}%")

    # 거래량
    st.markdown("---")
    st.markdown("### 🔄 거래 현황")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("20일 평균 거래대금", _krw_억(ps.get("avg_trading_value_20d")))
    with col2:
        st.metric("20일 평균 거래량", f"{int(ps.get('avg_volume_20d', 0)):,}주")
    with col3:
        st.metric("최근 거래회전율", _pct(ps.get("turnover_latest"), 3))


# ──────────────────────────────────────────────
# 탭 3: 재무
# ──────────────────────────────────────────────

def render_finance_tab(p: dict) -> None:
    lf = p.get("latest_financials", {})
    hist = p.get("chart_series", {}).get("historical_financials", [])

    st.markdown("### 📋 최신 연도 재무 요약")
    year = lf.get("year", "–")
    st.caption(f"기준연도: {year}년")

    # 손익
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("매출액", _krw_억(lf.get("revenue")))
    with col2:
        st.metric("영업이익", _krw_억(lf.get("operating_profit")))
    with col3:
        st.metric("당기순이익", _krw_억(lf.get("net_income")))

    st.markdown("---")

    # 재무상태
    st.markdown("### 🏦 재무상태표")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("자산총계", _krw_억(lf.get("assets")))
    with col2:
        st.metric("부채총계", _krw_억(lf.get("liabilities")))
    with col3:
        st.metric("자본총계", _krw_억(lf.get("equity")))
    with col4:
        st.metric("현금성자산", _krw_억(lf.get("cash")))

    st.markdown("---")

    # 현금흐름
    st.markdown("### 💸 현금흐름")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("영업현금흐름 (CFO)", _krw_억(lf.get("cfo")))
    with col2:
        st.metric("CAPEX", _krw_억(lf.get("capex")))
    with col3:
        st.metric("잉여현금흐름 (FCF)", _krw_억(lf.get("fcf")))

    st.markdown("---")

    # 핵심 비율
    st.markdown("### 📊 핵심 수익성·안정성 지표")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("영업이익률", _pct(lf.get("op_margin")))
    with col2:
        st.metric("순이익률", _pct(lf.get("net_margin")))
    with col3:
        st.metric("ROE", _pct(lf.get("roe")))
    with col4:
        st.metric("ROA", _pct(lf.get("roa")))

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("부채/자산", _pct(lf.get("liability_to_assets")))
    with col2:
        st.metric("자본비율", _pct(lf.get("equity_ratio")))
    with col3:
        st.metric("FCF Margin", _pct(lf.get("fcf_margin")))
    with col4:
        st.metric("FCF 전환율", _num(lf.get("fcf_conversion"), 2) + "x")

    st.markdown("---")

    # 재무 추이 차트
    if hist:
        st.markdown("### 📈 재무 추이 (5개년)")
        df_hist = pd.DataFrame(hist)
        df_hist = df_hist.set_index("year")

        # 억원 단위 변환
        for col in ["revenue", "operating_profit", "fcf"]:
            if col in df_hist.columns:
                df_hist[col] = df_hist[col] / 1e8

        df_hist.index = df_hist.index.astype(str)
        df_hist.columns = ["매출액(억원)", "영업이익(억원)", "FCF(억원)"]

        tab_rev, tab_op, tab_fcf = st.tabs(["매출액", "영업이익", "FCF"])
        with tab_rev:
            st.bar_chart(df_hist[["매출액(억원)"]], height=200)
        with tab_op:
            st.bar_chart(df_hist[["영업이익(억원)"]], height=200)
        with tab_fcf:
            st.bar_chart(df_hist[["FCF(억원)"]], height=200)

    st.markdown("---")

    # 성장률
    st.markdown("### 📐 성장률")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("매출성장률 (YoY)", _pct(lf.get("revenue_growth")))
    with col2:
        st.metric("영업이익 성장률 (YoY)", _pct(lf.get("op_growth")))
    with col3:
        st.metric("자산 성장률 (YoY)", _pct(lf.get("asset_growth")))


# ──────────────────────────────────────────────
# 탭 4: 밸류에이션
# ──────────────────────────────────────────────

def render_valuation_tab(p: dict) -> None:
    sc = p.get("summary_cards", {})
    dcf = p.get("dcf", {})
    av = p.get("advanced_valuation", {})
    oe = av.get("owner_earnings", {})
    rdcf = av.get("reverse_dcf", {})
    wacc_d = p.get("wacc", {})
    vsc = p.get("valuation_scorecard", {})
    ff = av.get("football_field", {})

    # WACC
    st.markdown("### 🔧 WACC 구성")
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("WACC", _pct(wacc_d.get("wacc")))
    with col2:
        st.metric("자기자본비용", _pct(wacc_d.get("cost_of_equity")))
    with col3:
        st.metric("타인자본비용(세후)", _pct(wacc_d.get("after_tax_cost_of_debt")))
    with col4:
        st.metric("베타", f"{wacc_d.get('beta', 0):.1f}")
    with col5:
        st.metric("무위험수익률", _pct(wacc_d.get("risk_free_rate")))

    st.markdown("---")

    # DCF 핵심 결과
    st.markdown("### 📊 DCF 가치평가")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("현재가", f"{int(dcf.get('latest_close', 0)):,}원")
    with col2:
        st.metric("DCF 내재주가", f"{int(dcf.get('implied_price', 0)):,}원")
    with col3:
        upside = dcf.get("upside_downside_pct", 0)
        color_str = "normal" if upside >= 0 else "inverse"
        st.metric("현재가 대비 괴리율", f"{upside*100:.1f}%")
    with col4:
        st.metric("영구성장률 가정", _pct(dcf.get("terminal_growth_rate")))

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("DCF 기업가치", _krw_억(dcf.get("enterprise_value")))
    with col2:
        st.metric("PV(FCF 5년)", _krw_억(dcf.get("pv_fcf")))
    with col3:
        st.metric("PV(Terminal Value)", _krw_억(dcf.get("pv_terminal_value")))
    with col4:
        st.metric("DCF 지분가치", _krw_억(dcf.get("equity_value")))

    # DCF 가정
    st.markdown("**DCF 주요 가정**")
    dcf_col1, dcf_col2, dcf_col3 = st.columns(3)
    with dcf_col1:
        st.metric("매출 성장률 가정", _pct(dcf.get("assumed_revenue_growth")))
    with dcf_col2:
        st.metric("영업이익률 가정", _pct(dcf.get("assumed_op_margin")))
    with dcf_col3:
        st.metric("FCF Margin 가정", _pct(dcf.get("assumed_fcf_margin")))

    # FCF 추정 테이블
    fcf_proj = p.get("chart_series", {}).get("fcf_projection", [])
    if fcf_proj:
        st.markdown("**FCF 추정 (5개년)**")
        df_fcf = pd.DataFrame(fcf_proj)
        df_fcf_disp = df_fcf.copy()
        for col in ["revenue", "fcf", "pv_fcf"]:
            if col in df_fcf_disp.columns:
                df_fcf_disp[col] = df_fcf_disp[col].apply(lambda x: f"{round(x/1e8):,}억원")
        df_fcf_disp.columns = ["연도", "추정 매출액", "추정 FCF", "FCF 현재가치"]
        st.dataframe(df_fcf_disp, use_container_width=True, hide_index=True)

    st.markdown("---")

    # 7가지 밸류에이션 방법 비교
    methods = av.get("valuation_methods", [])
    if methods:
        st.markdown("### 📐 가치범위표 – 7가지 방법 비교")
        rows = []
        for m in methods:
            rows.append({
                "방법": m.get("method_kr", ""),
                "하단 주가": f"{int(m.get('low_implied_price', 0)):,}원",
                "중간 주가": f"{int(m.get('base_implied_price', 0)):,}원",
                "상단 주가": f"{int(m.get('high_implied_price', 0)):,}원",
            })
        df_methods = pd.DataFrame(rows)
        st.dataframe(df_methods, use_container_width=True, hide_index=True)

        # 현재가 vs 가치범위 요약
        curr = ff.get("current_price", 0)
        low = ff.get("low_price", 0)
        high = ff.get("high_price", 0)
        base = ff.get("base_price", 0)
        mos = ff.get("margin_of_safety_pct", 0)
        mos_color = "#27ae60" if mos > 0 else "#e74c3c"
        st.markdown(
            f"""
            <div style="margin-top:12px;padding:14px;border-radius:10px;background:#f8faff;border:1px solid #e2e8f0;">
                현재가 <b>{int(curr):,}원</b> | 범위 하단 <b>{int(low):,}원</b> ~ 중앙 <b>{int(base):,}원</b> ~ 상단 <b>{int(high):,}원</b>
                &nbsp;|&nbsp; 안전마진 <b style="color:{mos_color};">{mos*100:.1f}%</b>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("---")

    # 역산 DCF
    st.markdown("### 🔄 역산 DCF")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("현재가 요구 FCF 수익률", _pct(rdcf.get("required_fcf_yield_on_ev")))
    with col2:
        st.metric("역산 영구성장률", _pct(rdcf.get("implied_terminal_growth_rate")))
    with col3:
        gap = rdcf.get("market_vs_model_ev_gap_pct", 0)
        st.metric("시장EV vs 모델EV 괴리", f"{gap*100:.1f}%")

    interp = rdcf.get("interpretation_kr", "")
    if interp:
        st.caption(interp)

    st.markdown("---")

    # 오너 이익 / EPV / Graham
    st.markdown("### 💡 오너 이익 · EPV · Graham Number")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("오너이익 주당가치", f"{int(oe.get('owner_earnings_value_per_share', 0)):,}원")
    with col2:
        st.metric("EPV 주당가치", f"{int(oe.get('epv_price', 0)):,}원")
    with col3:
        st.metric("Graham Number", f"{int(oe.get('graham_number', 0)):,}원")
    with col4:
        st.metric("EPS", f"{int(oe.get('eps', 0)):,}원")

    note = oe.get("method_note_kr", "")
    if note:
        st.caption(note)

    st.markdown("---")

    # 종합 점수
    st.markdown("### 🎯 종합 가치평가 점수")
    adv_score = av.get("advanced_valuation_score", 0)
    scorecard_score = vsc.get("score", 0)
    ml_score = p.get("ml_overlay", {}).get("composite_score", 0)

    col1, col2, col3 = st.columns(3)
    with col1:
        color = _score_color(adv_score)
        st.markdown(
            f"""<div class="metric-card" style="text-align:center;">
                <div class="metric-label">종합 가치평가 점수</div>
                <div class="metric-value" style="color:{color};font-size:28px;">{adv_score:.1f}점</div>
                <div class="metric-sub">{av.get("confidence_grade_kr","")}</div>
            </div>""",
            unsafe_allow_html=True,
        )
    with col2:
        color2 = _score_color(scorecard_score)
        st.markdown(
            f"""<div class="metric-card" style="text-align:center;">
                <div class="metric-label">보조 가치평가 점수</div>
                <div class="metric-value" style="color:{color2};font-size:28px;">{scorecard_score:.1f}점</div>
                <div class="metric-sub">{vsc.get("label_kr","")}</div>
            </div>""",
            unsafe_allow_html=True,
        )
    with col3:
        color3 = _score_color(ml_score)
        st.markdown(
            f"""<div class="metric-card" style="text-align:center;">
                <div class="metric-label">ML 보조 품질점수</div>
                <div class="metric-value" style="color:{color3};font-size:28px;">{ml_score:.1f}점</div>
                <div class="metric-sub">{p.get("ml_overlay", {}).get("label_kr","")}</div>
            </div>""",
            unsafe_allow_html=True,
        )

    method_note = vsc.get("method_kr", "")
    if method_note:
        st.caption(f"산출 방식: {method_note}")


# ──────────────────────────────────────────────
# 탭 5: 동종기업 비교
# ──────────────────────────────────────────────

def render_peer_tab(p: dict) -> None:
    pc = p.get("peer_comps", {})
    peer_rows = pc.get("peer_rows", [])
    ml_factors = p.get("ml_overlay", {}).get("factors", [])
    ref_rows = p.get("reference_universe_focus_rows", [])

    st.markdown("### 👥 비교기업 멀티플 비교")

    # 피어 테이블
    if peer_rows:
        display_cols = [
            "company", "market", "latest_close", "market_cap",
            "psr", "per", "pbr", "ev_sales", "ev_ebit", "p_fcf",
            "op_margin", "roe", "return_1y", "mdd",
        ]
        col_kr = {
            "company": "기업명", "market": "시장", "latest_close": "현재가",
            "market_cap": "시가총액", "psr": "P/S", "per": "PER",
            "pbr": "PBR", "ev_sales": "EV/Sales", "ev_ebit": "EV/EBIT",
            "p_fcf": "P/FCF", "op_margin": "영업이익률", "roe": "ROE",
            "return_1y": "1년수익률", "mdd": "MDD",
        }
        rows = []
        for r in peer_rows:
            row = {}
            for c in display_cols:
                val = r.get(c)
                if c in ("psr", "per", "pbr", "ev_sales", "ev_ebit", "p_fcf"):
                    row[col_kr[c]] = f"{float(val):.2f}x" if val else "–"
                elif c in ("op_margin", "roe", "return_1y", "mdd"):
                    row[col_kr[c]] = f"{float(val)*100:.1f}%" if val else "–"
                elif c == "latest_close":
                    row[col_kr[c]] = f"{int(float(val)):,}원" if val else "–"
                elif c == "market_cap":
                    row[col_kr[c]] = _krw_억(val)
                else:
                    row[col_kr[c]] = val or "–"
            rows.append(row)

        df_peer = pd.DataFrame(rows)
        st.dataframe(df_peer, use_container_width=True, hide_index=True)

    # 중앙값 요약
    st.markdown("---")
    st.markdown("### 📊 비교기업 멀티플 중앙값")
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    medians = [
        (col1, "P/S 중앙값", f"{pc.get('median_psr', 0):.2f}x"),
        (col2, "PER 중앙값", f"{pc.get('median_per', 0):.2f}x"),
        (col3, "PBR 중앙값", f"{pc.get('median_pbr', 0):.2f}x"),
        (col4, "EV/Sales 중앙값", f"{pc.get('median_ev_sales', 0):.2f}x"),
        (col5, "EV/EBIT 중앙값", f"{pc.get('median_ev_ebit', 0):.2f}x"),
        (col6, "P/FCF 중앙값", f"{pc.get('median_p_fcf', 0):.2f}x"),
    ]
    for col, label, val in medians:
        with col:
            st.metric(label, val)

    # 대상기업 vs 중앙값
    st.markdown("---")
    st.markdown("### 🎯 대상기업 vs 비교군 중앙값")
    target_psr = pc.get("target_psr", 0)
    median_psr = pc.get("median_psr", 0)
    psr_gap = pc.get("psr_gap_to_median", (target_psr / median_psr - 1) if median_psr else 0)
    gap_color = "#27ae60" if psr_gap < 0 else "#e74c3c"

    st.markdown(
        f"""
        <div style="padding:14px;border-radius:10px;background:#f8faff;border:1px solid #e2e8f0;">
            대상기업 P/S: <b>{target_psr:.2f}x</b> &nbsp;|&nbsp;
            비교군 중앙값: <b>{median_psr:.2f}x</b> &nbsp;|&nbsp;
            중앙값 대비: <b style="color:{gap_color};">{(target_psr/median_psr-1)*100:.1f}%</b>
            (낮을수록 상대적으로 저평가)
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")

    # ML 요인 분석
    if ml_factors:
        st.markdown("### 🤖 ML 보조 품질 요인 분석")
        rows_ml = []
        for f in ml_factors:
            score = float(f.get("score", 0))
            rows_ml.append({
                "요인": f.get("factor", ""),
                "점수": f"{score:.1f}점",
                "방향": f.get("direction", ""),
                "평가": "우수" if score >= 70 else ("보통" if score >= 40 else "미흡"),
            })
        df_ml = pd.DataFrame(rows_ml)
        st.dataframe(df_ml, use_container_width=True, hide_index=True)

    # 208개 반도체 유니버스 상대위치
    if ref_rows:
        st.markdown("---")
        st.markdown(f"### 🌐 208개 반도체 유니버스 상대 위치 (상위 {min(len(ref_rows), 10)}개)")
        display_ref = [
            "universe_rank", "company_name", "peer_group",
            "valuation_proxy_label_kr", "valuation_confidence_bucket_kr",
            "credit_proxy_label_kr", "credit_confidence_bucket_kr",
            "focus_reason",
        ]
        col_kr_ref = {
            "universe_rank": "순위", "company_name": "기업명", "peer_group": "피어그룹",
            "valuation_proxy_label_kr": "가치평가 라벨",
            "valuation_confidence_bucket_kr": "가치평가 신뢰도",
            "credit_proxy_label_kr": "신용위험 라벨",
            "credit_confidence_bucket_kr": "신용 신뢰도",
            "focus_reason": "선정 사유",
        }
        rows_ref = []
        for r in ref_rows[:10]:
            row = {col_kr_ref[c]: r.get(c, "–") for c in display_ref}
            rows_ref.append(row)
        df_ref = pd.DataFrame(rows_ref)
        st.dataframe(df_ref, use_container_width=True, hide_index=True)


# ──────────────────────────────────────────────
# 탭 6: 리스크
# ──────────────────────────────────────────────

def render_risk_tab(p: dict) -> None:
    ps = p.get("price_summary", {})
    av = p.get("advanced_valuation", {})
    diagnostics = av.get("valuation_quality_diagnostics", [])
    source_plan = av.get("source_completion_plan", [])
    validation = p.get("validation", {})
    ml_factors = p.get("ml_overlay", {}).get("factors", [])

    st.markdown("### ⚠️ 주가 리스크 지표")
    col1, col2, col3, col4 = st.columns(4)
    vol = float(ps.get("volatility_annualized", 0))
    mdd = float(ps.get("mdd", 0))
    ret_1y = float(ps.get("return_1y", 0))
    turnover = float(ps.get("turnover_20d", 0))

    with col1:
        color = "#e74c3c" if vol > 0.4 else "#f39c12" if vol > 0.25 else "#27ae60"
        st.markdown(
            f"""<div class="metric-card">
                <div class="metric-label">연환산 변동성</div>
                <div class="metric-value" style="color:{color};">{vol*100:.1f}%</div>
                <div class="metric-sub">{"고위험" if vol > 0.4 else "중위험" if vol > 0.25 else "저위험"}</div>
            </div>""",
            unsafe_allow_html=True,
        )
    with col2:
        color_mdd = "#e74c3c" if mdd < -0.5 else "#f39c12" if mdd < -0.3 else "#27ae60"
        st.markdown(
            f"""<div class="metric-card">
                <div class="metric-label">MDD (최대낙폭)</div>
                <div class="metric-value" style="color:{color_mdd};">{mdd*100:.1f}%</div>
                <div class="metric-sub">고점 대비</div>
            </div>""",
            unsafe_allow_html=True,
        )
    with col3:
        st.metric("1년 수익률", f"{ret_1y*100:.1f}%")
    with col4:
        st.metric("20일 평균 회전율", f"{turnover*100:.2f}%")

    # ML 요인 중 리스크 관련
    if ml_factors:
        risk_factors_ml = [f for f in ml_factors if "위험" in f.get("factor", "") or "MDD" in f.get("factor", "") or "변동성" in f.get("factor", "")]
        if risk_factors_ml:
            st.markdown("---")
            st.markdown("### 🤖 ML 리스크 요인")
            for f in risk_factors_ml:
                score = float(f.get("score", 0))
                color = _score_color(score)
                st.markdown(
                    f"""<div style="display:flex;align-items:center;gap:16px;padding:10px 14px;
                        border-radius:8px;background:#fff;border:1px solid #e2e8f0;margin-bottom:8px;">
                        <div style="flex:1;font-weight:700;color:#17213a;">{f.get("factor","")}</div>
                        <div style="color:{color};font-weight:800;font-size:18px;">{score:.1f}점</div>
                        <div style="color:#667085;font-size:13px;">{f.get("direction","")}</div>
                    </div>""",
                    unsafe_allow_html=True,
                )

    st.markdown("---")

    # 가치평가 품질 진단
    if diagnostics:
        st.markdown("### 🔍 가치평가 품질 진단")
        rows_diag = []
        for d in diagnostics:
            rows_diag.append({
                "진단항목": d.get("진단항목", ""),
                "상태": d.get("상태", ""),
                "근거값": d.get("근거값", ""),
                "해석": d.get("해석", ""),
            })
        df_diag = pd.DataFrame(rows_diag)
        st.dataframe(df_diag, use_container_width=True, hide_index=True)

    # 데이터 커버리지
    if source_plan:
        st.markdown("---")
        st.markdown("### 📦 데이터 수집 현황")
        rows_src = []
        for s in source_plan:
            rows_src.append({
                "데이터블록": s.get("데이터블록", ""),
                "상태": s.get("상태", ""),
                "수집경로": s.get("수집경로", ""),
                "가치평가 활용": s.get("가치평가 활용", ""),
            })
        df_src = pd.DataFrame(rows_src)
        st.dataframe(df_src, use_container_width=True, hide_index=True)

    # 검증 감사 추적
    audit = validation.get("audit_trail", [])
    if audit:
        st.markdown("---")
        st.markdown("### ✅ 검증 감사 추적")
        rows_audit = []
        for a in audit:
            rows_audit.append({
                "단계": a.get("step", ""),
                "상태": a.get("status", ""),
                "상세": str({k: v for k, v in a.items() if k not in ("step", "status")}),
            })
        df_audit = pd.DataFrame(rows_audit)
        st.dataframe(df_audit, use_container_width=True, hide_index=True)


# ──────────────────────────────────────────────
# 탭 7: 민감도
# ──────────────────────────────────────────────

def render_sensitivity_tab(p: dict, vdir: Path) -> None:
    dcf = p.get("dcf", {})
    shares = dcf.get("shares_outstanding", 1)
    cash = dcf.get("cash", 0)
    debt = dcf.get("debt_proxy_liabilities", 0)
    base_wacc = dcf.get("wacc", 0)
    base_tgr = dcf.get("terminal_growth_rate", 0)

    st.markdown("### 📊 WACC × 영구성장률 민감도 분석")
    st.caption(
        f"기준 WACC: {base_wacc*100:.2f}% | 기준 영구성장률: {base_tgr*100:.1f}% | "
        f"발행주식: {int(shares):,}주 | 현금: {_krw_억(cash)} | 부채(보수적): {_krw_억(debt)}"
    )

    # 엑셀에서 민감도 읽기
    df_sens = _load_sensitivity(str(vdir))
    if df_sens is not None and not df_sens.empty:
        _render_sensitivity_matrix(df_sens, shares, cash, debt, base_wacc, base_tgr)
    else:
        # 폴백: JSON에서 직접 계산
        st.info("민감도 엑셀 파일을 찾을 수 없어 DCF 파라미터로 간략 추정합니다.")
        _render_sensitivity_inline(p, shares, cash, debt)


def _render_sensitivity_matrix(
    df: pd.DataFrame,
    shares: float,
    cash: float,
    debt: float,
    base_wacc: float,
    base_tgr: float,
) -> None:
    """민감도 테이블: 행=WACC, 열=영구성장률, 값=주당가치(원)"""
    # 주당가치 계산: (EV + cash - debt) / shares
    df["implied_price"] = (df["기업가치(EV)"] + cash - debt) / shares

    waccs = sorted(df["WACC"].unique())
    tgrs = sorted(df["영구성장률"].unique())

    # pivot
    pivot = df.pivot_table(index="WACC", columns="영구성장률", values="implied_price")
    pivot.index = [f"{w*100:.2f}%" for w in pivot.index]
    pivot.columns = [f"{g*100:.1f}%" for g in pivot.columns]
    pivot = pivot.map(lambda x: f"{int(round(x)):,}원" if pd.notna(x) else "–")

    pivot.index.name = "WACC \\ 영구성장률"
    st.dataframe(pivot, use_container_width=True)

    # 기준값 강조 설명
    base_row = df[
        (abs(df["WACC"] - base_wacc) < 1e-5) &
        (abs(df["영구성장률"] - base_tgr) < 1e-5)
    ]
    if not base_row.empty:
        base_price = int(round(base_row.iloc[0]["implied_price"]))
        st.success(
            f"기준 케이스 (WACC {base_wacc*100:.2f}%, 영구성장률 {base_tgr*100:.1f}%) → "
            f"내재주가 **{base_price:,}원**"
        )

    # EV 기준 피벗도 제공
    st.markdown("---")
    st.markdown("**기업가치(EV) 기준 민감도 (억원)**")
    pivot_ev = df.pivot_table(index="WACC", columns="영구성장률", values="기업가치(EV)")
    pivot_ev.index = [f"{w*100:.2f}%" for w in pivot_ev.index]
    pivot_ev.columns = [f"{g*100:.1f}%" for g in pivot_ev.columns]
    pivot_ev = pivot_ev.map(lambda x: f"{round(x/1e8):,}억" if pd.notna(x) else "–")
    pivot_ev.index.name = "WACC \\ 영구성장률"
    st.dataframe(pivot_ev, use_container_width=True)


def _render_sensitivity_inline(p: dict, shares: float, cash: float, debt: float) -> None:
    """폴백: JSON dcf 데이터로 간단 민감도"""
    dcf = p.get("dcf", {})
    pv_fcf = dcf.get("pv_fcf", 0)
    base_tv = dcf.get("pv_terminal_value", 0)
    base_wacc = dcf.get("wacc", 0)
    base_tgr = dcf.get("terminal_growth_rate", 0.015)

    waccs = [base_wacc - 0.02, base_wacc - 0.01, base_wacc, base_wacc + 0.01, base_wacc + 0.02]
    tgrs = [0.005, 0.01, 0.015, 0.02, 0.025]

    rows = {}
    for w in waccs:
        row = {}
        for g in tgrs:
            # 단순 TV 재계산: TV_new ≈ TV_base * (wacc_base - tgr_base) / (w - g)
            if w > g:
                ratio = (base_wacc - base_tgr) / (w - g)
                adj_tv = base_tv * ratio
            else:
                adj_tv = base_tv
            ev = pv_fcf + adj_tv
            price = (ev + cash - debt) / shares
            row[f"{g*100:.1f}%"] = f"{int(round(price)):,}원"
        rows[f"{w*100:.2f}%"] = row

    df_fallback = pd.DataFrame(rows).T
    df_fallback.index.name = "WACC \\ 영구성장률"
    st.dataframe(df_fallback, use_container_width=True)
