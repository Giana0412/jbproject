from html import escape

import streamlit as st

from dashboard.state import get_chair_report_dir


def render_quant_dashboard() -> None:
    selected_sector = escape(st.session_state.selected_sector)
    selected_company_name = escape(
        st.session_state.selected_company_name or "선택된 기업 없음"
    )

    st.markdown(
        f"""
        <main class="main-shell">
            <div class="selection-row">
                <span class="selection-pill">분야: {selected_sector}</span>
                <span class="selection-pill">기업: {selected_company_name}</span>
            </div>
            <h1 class="page-title">정량 대시보드</h1>
            <p class="page-copy">정량 대시보드 페이지입니다.</p>
        </main>
        """,
        unsafe_allow_html=True,
    )

    _ = get_chair_report_dir()
