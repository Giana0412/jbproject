import json
import pandas as pd
import numpy as np
from pathlib import Path
from html import escape
import streamlit as st
from dashboard.state import get_chair_report_dir


@st.cache_data
def load_data(company_dir: Path):
    # JSON
    json_files = list(company_dir.glob("*_chair.json"))
    data = {}
    if json_files:
        with open(json_files[0], encoding="utf-8") as f:
            data = json.load(f)

    # 주식 CSV
    finance_dir = company_dir.parent / "finance"
    stock_files = list(finance_dir.glob("*_주식.csv"))
    df_stock = None
    if stock_files:
        df_stock = pd.read_csv(stock_files[0], parse_dates=["Date"])
        df_stock = df_stock.sort_values("Date").reset_index(drop=True)
        df_stock = df_stock[df_stock["Volume"] > 0]

    return data, df_stock


def calc_metrics(df: pd.DataFrame):
    latest = df.iloc[-1]
    current_price = latest["Close"]
    date_str = latest["Date"].strftime("%m/%d")

    idx = max(0, len(df) - 21)
    price_1m_ago = df.iloc[idx]["Close"]
    ret_1m = (current_price / price_1m_ago - 1) * 100

    recent_30 = df["일수익률_%"].dropna().tail(30)
    vol_30 = recent_30.std() * np.sqrt(252)

    mdd_1y = df["드로다운_%"].tail(252).min()

    return {
        "current_price": current_price,
        "date_str": date_str,
        "ret_1m": ret_1m,
        "vol_30": vol_30,
        "mdd_1y": mdd_1y,
    }


def render_chart(df_stock: pd.DataFrame) -> None:
    periods = ["3M", "6M", "1Y", "2Y", "3Y"]
    cols = st.columns(len(periods))
    for col, period in zip(cols, periods):
        with col:
            if st.button(
                period,
                key=f"period_{period}",
                type="primary" if st.session_state.chart_period == period else "secondary",
            ):
                st.session_state.chart_period = period
                st.rerun()

    period = st.session_state.chart_period
    today = df_stock["Date"].max()
    delta = {
        "3M": pd.DateOffset(months=3),
        "6M": pd.DateOffset(months=6),
        "1Y": pd.DateOffset(years=1),
        "2Y": pd.DateOffset(years=2),
        "3Y": pd.DateOffset(years=3),
    }
    df_filtered = df_stock[df_stock["Date"] >= today - delta[period]]

    st.markdown('<div style="font-size:13px;font-weight:700;color:#17213a;margin-bottom:4px;">근 3개월 주가 추이</div>', unsafe_allow_html=True)
    st.line_chart(
        df_filtered.set_index("Date")["Close"],
        height=180,
    )


def render_investor_report() -> None:
    selected_sector = escape(st.session_state.selected_sector or "")
    selected_company_name = escape(
        st.session_state.company_name or ""
    )

    company_dir = get_chair_report_dir()

    # 기업 미선택 시
    if company_dir is None:
        st.markdown(
            f"""
            <main class="main-shell">
                <div class="selection-row">
                    <span class="selection-pill">{selected_sector}</span>
                </div>
                <p style="color:#667085;font-size:14px;">Chair 투자자 보고서</p>
            </main>
            """,
            unsafe_allow_html=True,
        )
        st.info("기업을 선택해주세요.")
        return

    data, df_stock = load_data(company_dir)

    # JSON에서 최종 의견 가져오기
    opinion = data.get("opinion", "보유")
    opinion_color = {
        "매수": "#e6fff0",
        "보유": "#e6fff0",
        "매도": "#fff0f0",
    }.get(opinion, "#e6fff0")
    opinion_text_color = {
        "매수": "#0a7c3e",
        "보유": "#0a7c3e",
        "매도": "#e74c3c",
    }.get(opinion, "#0a7c3e")

    # 헤더: 기업명 + 섹터 뱃지 + 최종 의견
    st.markdown(
        f"""
        <main class="main-shell">
            <div style="display:flex;align-items:center;gap:12px;margin-bottom:4px;">
                <h1 class="page-title">{selected_company_name}</h1>
                <span class="selection-pill">{selected_sector}</span>
                <span class="selection-pill" style="background:{opinion_color};color:{opinion_text_color};">최종 의견: {opinion}</span>
            </div>
            <p style="color:#667085;font-size:14px;margin:0 0 20px;">Chair 투자자 보고서</p>
        """,
        unsafe_allow_html=True,
    )

    if df_stock is not None and len(df_stock) > 0:
        m = calc_metrics(df_stock)
        ret_sign = "+" if m["ret_1m"] >= 0 else ""
        ret_color = "#27ae60" if m["ret_1m"] > 0 else "#e74c3c"

        # 지표 4개(왼쪽) + 차트(오른쪽) 나란히
        col_left, col_right = st.columns([1, 1])

        with col_left:
            st.markdown(
                f"""
                <div style="display:flex;flex-direction:column;gap:12px;">
                    <div style="display:flex;gap:12px;">
                        <div class="metric-card">
                            <div class="metric-label">현재가</div>
                            <div class="metric-value">{int(m['current_price']):,} 원</div>
                            <div class="metric-sub">({m['date_str']} 종가)</div>
                        </div>
                        <div class="metric-card">
                            <div class="metric-label">1개월 수익률</div>
                            <div class="metric-value" style="color:{ret_color};">{ret_sign}{m['ret_1m']:.2f}%</div>
                            <div class="metric-sub">(1M)</div>
                        </div>
                    </div>
                    <div style="display:flex;gap:12px;">
                        <div class="metric-card">
                            <div class="metric-label">변동성 (30일)</div>
                            <div class="metric-value">{m['vol_30']:.1f}%</div>
                            <div class="metric-sub">(연환산)</div>
                        </div>
                        <div class="metric-card">
                            <div class="metric-label">MDD (1년)</div>
                            <div class="metric-value" style="color:#e74c3c;">{m['mdd_1y']:.1f}%</div>
                            <div class="metric-sub">(고점 대비)</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_right:
            render_chart(df_stock)

    else:
        st.warning("주식 데이터를 찾을 수 없습니다.")

    st.markdown("</main>", unsafe_allow_html=True)