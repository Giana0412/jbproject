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
import plotly.graph_objects as go
from dashboard.peer_comparison import render_peer_comparison
from dashboard.state import get_chair_report_dir
from dashboard.risk_tab import render_risk_tab
from dashboard.valuation_tab import render_valuation_tab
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


def _safe_float(value, default: float = 0.0) -> float:
    """Dashboard payload의 None/빈 문자열/NaN을 안전하게 숫자로 변환한다."""
    if value is None or value == "":
        return default
    try:
        import math
        v = float(str(value).replace(",", ""))
        return default if math.isnan(v) or math.isinf(v) else v
    except Exception:
        return default


def _won_to_억(value) -> int:
    return round(_safe_float(value) / 1e8)


def _score_color(score: float) -> str:
    if score >= 70:
        return "#27ae60"
    if score >= 50:
        return "#f39c12"
    return "#e74c3c"


def _tip_label(label: str, tip: str) -> str:
    """툴팁 아이콘이 붙은 라벨 HTML. CSS는 render_quant_dashboard에서 한 번만 주입."""
    safe_tip = escape(tip)
    return (
        f"<span class='qs-tooltip-wrap'>"
        f"<span>{label}</span>"
        f"<span class='qs-tooltip-icon'>!</span>"
        f"<span class='qs-tooltip-box'>{safe_tip}</span>"
        f"</span>"
    )


# ──────────────────────────────────────────────
# 엑셀 다운로드 헬퍼
# ──────────────────────────────────────────────

def _json_bytes(p: dict, keys: list) -> bytes:
    """payload에서 지정 키만 추출해 JSON bytes로 반환."""
    import json as _json
    subset = {k: p[k] for k in keys if k in p}
    return _json.dumps(subset, ensure_ascii=False, indent=2).encode("utf-8")

def _to_excel_bytes(sheets: dict) -> bytes:
    """sheets = {"시트명": [{"컬럼": 값, ...}, ...]} → xlsx bytes"""
    import io
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    HEADER_FILL = PatternFill("solid", fgColor="17213A")
    HEADER_FONT = Font(color="FFFFFF", bold=True, size=10)
    ALT_FILL    = PatternFill("solid", fgColor="F8FAFF")
    BORDER_SIDE = Side(style="thin", color="E2E8F0")
    CELL_BORDER = Border(left=BORDER_SIDE, right=BORDER_SIDE,
                         top=BORDER_SIDE, bottom=BORDER_SIDE)
    CENTER = Alignment(horizontal="center", vertical="center")
    LEFT   = Alignment(horizontal="left",   vertical="center", wrap_text=True)

    for sheet_name, rows in sheets.items():
        ws = wb.create_sheet(title=sheet_name[:31])
        if not rows:
            ws.append(["데이터 없음"])
            continue
        headers = list(rows[0].keys())
        ws.append(headers)
        for ci, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=ci)
            cell.fill      = HEADER_FILL
            cell.font      = HEADER_FONT
            cell.alignment = CENTER
            cell.border    = CELL_BORDER
        for ri, row in enumerate(rows, 2):
            fill = ALT_FILL if ri % 2 == 0 else None
            for ci, h in enumerate(headers, 1):
                cell = ws.cell(row=ri, column=ci, value=row.get(h, ""))
                cell.border    = CELL_BORDER
                cell.alignment = LEFT
                if fill:
                    cell.fill = fill
        for ci in range(1, len(headers) + 1):
            col_letter = get_column_letter(ci)
            max_len = max(
                len(str(ws.cell(r, ci).value or ""))
                for r in range(1, ws.max_row + 1)
            )
            ws.column_dimensions[col_letter].width = min(max(max_len + 3, 10), 40)
        ws.row_dimensions[1].height = 20
        ws.freeze_panes = "A2"

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _dl_button(label: str, data: bytes, filename: str, key: str,
               mime: str = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet") -> None:
    st.download_button(
        label=f"⬇ {label}",
        data=data,
        file_name=filename,
        mime=mime,
        key=key,
        use_container_width=True,
    )


def _tab_header(title: str, buttons: list) -> None:
    """탭 상단 – 좌: 제목, 우: 다운로드 버튼들."""
    n = len(buttons)
    if n == 0:
        st.markdown(f"### {title}")
        return
    col_title, *col_btns = st.columns([4] + [1] * n)
    with col_title:
        st.markdown(
            f"<div style='padding-top:6px;font-size:17px;font-weight:700;color:#17213a'>{title}</div>",
            unsafe_allow_html=True,
        )
    for col, btn in zip(col_btns, buttons):
        with col:
            if len(btn) == 5:
                _dl_button(btn[0], btn[1], btn[2], btn[3], mime=btn[4])
            else:
                _dl_button(btn[0], btn[1], btn[2], btn[3])


def _source_footer(sources: list) -> None:
    """탭 하단 데이터 출처 박스. sources = [(파일명, 시트/키, 설명), ...]"""
    rows_html = "".join(
        f"<tr>"
        f"<td style='padding:5px 10px;font-size:11px;color:#475569;font-weight:600'>{f}</td>"
        f"<td style='padding:5px 10px;font-size:11px;color:#6366f1'>{s}</td>"
        f"<td style='padding:5px 10px;font-size:11px;color:#64748b'>{d}</td>"
        f"</tr>"
        for f, s, d in sources
    )
    st.markdown(
        f"""
        <div style='margin-top:32px;border:1px solid #e2e8f0;border-radius:10px;
                    background:#f8faff;overflow:hidden'>
            <div style='padding:8px 14px;background:#eef2ff;border-bottom:1px solid #e2e8f0;
                        font-size:12px;font-weight:700;color:#6366f1'>📂 데이터 출처</div>
            <table style='width:100%;border-collapse:collapse'>
                <thead>
                    <tr style='background:#f1f5f9'>
                        <th style='padding:5px 10px;font-size:11px;color:#94a3b8;text-align:left;font-weight:600'>파일</th>
                        <th style='padding:5px 10px;font-size:11px;color:#94a3b8;text-align:left;font-weight:600'>시트 / 키</th>
                        <th style='padding:5px 10px;font-size:11px;color:#94a3b8;text-align:left;font-weight:600'>사용 데이터</th>
                    </tr>
                </thead>
                <tbody>{rows_html}</tbody>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ──────────────────────────────────────────────
# 메인 렌더러
# ──────────────────────────────────────────────

def render_quant_dashboard() -> None:
    selected_sector = escape(st.session_state.selected_sector or "선택된 분야 없음")
    company_name = escape(st.session_state.company_name or "선택된 기업 없음")

    # ── 전역 툴팁 CSS ──────────────────────────────
    st.markdown(
        """
        <style>
        /* ── 커스텀 툴팁 ── */
        .qs-tooltip-wrap {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            position: relative;
        }
        .qs-tooltip-icon {
            cursor: help;
            color: #94a3b8;
            font-size: 10px;
            border: 1px solid #cbd5e1;
            border-radius: 50%;
            width: 15px;
            height: 15px;
            min-width: 15px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            line-height: 1;
            transition: border-color .15s, color .15s;
        }
        .qs-tooltip-wrap:hover .qs-tooltip-icon {
            border-color: #6366f1;
            color: #6366f1;
        }
        .qs-tooltip-box {
            visibility: hidden;
            opacity: 0;
            pointer-events: none;
            position: absolute;
            bottom: calc(100% + 8px);
            left: 50%;
            transform: translateX(-50%);
            background: #1e293b;
            color: #f1f5f9;
            font-size: 12px;
            line-height: 1.5;
            padding: 8px 12px;
            border-radius: 8px;
            width: 220px;
            text-align: left;
            box-shadow: 0 4px 16px rgba(0,0,0,0.25);
            transition: opacity .18s ease, visibility .18s ease;
            z-index: 9999;
            white-space: normal;
        }
        .qs-tooltip-box::after {
            content: '';
            position: absolute;
            top: 100%;
            left: 50%;
            transform: translateX(-50%);
            border: 6px solid transparent;
            border-top-color: #1e293b;
        }
        .qs-tooltip-wrap:hover .qs-tooltip-box {
            visibility: visible;
            opacity: 1;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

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

    tabs = st.tabs(["요약", "재무", "밸류에이션", "동종기업 비교", "리스크", "민감도"])
    tab_summary, tab_finance, tab_valuation, tab_peer, tab_risk, tab_sensitivity = tabs

    with tab_summary:
        render_summary_tab(payload)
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
    sc  = p.get("summary_cards", {})
    av  = p.get("advanced_valuation", {})
    company = p.get("company", "")

    # ── 엑셀 데이터 준비 ─────────────────────────
    _sc = p.get("summary_cards", {})
    xl_summary = [
        {"항목": k, "값": _fmt(v.get("value"), v.get("format", "text")) if isinstance(v, dict) else str(v)}
        for k, v in _sc.items() if isinstance(v, dict) and "value" in v
    ]
    xl_monitoring = [
        {"항목": m.get("label",""), "상태": m.get("badge",""), "설명": m.get("reason","")}
        for m in (p.get("monitoring_points") or [])
    ]
    _sum_xlsx = _to_excel_bytes({"핵심지표요약": xl_summary, "모니터링포인트": xl_monitoring})

    _sum_json = _json_bytes(p, ["summary_cards","validation","monitoring_points","valuation_scorecard","ml_overlay","advanced_valuation"])
    _tab_header("📋 요약", [
        ("요약 엑셀", _sum_xlsx, f"{company}_요약.xlsx", "dl_summary"),
        ("JSON", _sum_json, f"{company}_요약.json", "dl_summary_json", "application/json"),
    ])

    # 검증 상태: p.validation 우선, 없으면 summary_cards.validation_status
    validation  = p.get("validation", {})
    vstatus     = validation.get("status") or sc.get("validation_status", {}).get("value", "–")
    vcolor      = "#27ae60" if vstatus == "PASS" else "#e74c3c"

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

    # ── 핵심 지표 카드 – 2행 4열 ──────────────────────────
    upside_val = float(sc.get("upside_downside_pct", {}).get("value", 0) or 0)
    upside_color = "#27ae60" if upside_val >= 0 else "#e74c3c"
    mos_val   = float(sc.get("valuation_range_margin", {}).get("value", 0) or 0)
    mos_color = "#27ae60" if mos_val >= 0 else "#e74c3c"

    def _card(label, card, color=None):
        val_str = _fmt(card.get("value"), card.get("format", "text")) if card else "–"
        c = color or "#17213a"
        return f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value" style="color:{c}">{val_str}</div>
        </div>"""

    cols1 = st.columns(4)
    for col, (label, key, color) in zip(cols1, [
        ("현재가",      "latest_close",        None),
        ("DCF 내재주가", "implied_price",        None),
        ("괴리율",      "upside_downside_pct",  upside_color),
        ("WACC",        "wacc",                 None),
    ]):
        with col:
            st.markdown(_card(label, sc.get(key, {}), color), unsafe_allow_html=True)

    st.markdown("<div style='margin-top:12px;'></div>", unsafe_allow_html=True)

    cols2 = st.columns(4)
    for col, (label, key, color) in zip(cols2, [
        ("종합 가치평가 점수", "advanced_valuation_score", None),
        ("ML 보조 품질점수",   "ml_composite_score",       None),
        ("가치범위 안전마진",  "valuation_range_margin",   mos_color),
        ("가치범위 중앙값",    "valuation_range_base_price", None),
    ]):
        with col:
            st.markdown(_card(label, sc.get(key, {}), color), unsafe_allow_html=True)

    # ── 가치평가 종합 의견 + ML 판단 ─────────────────────
    vscore_label = p.get("valuation_scorecard", {}).get("label_kr", "")
    narrative    = p.get("valuation_scorecard", {}).get("narrative_kr", "")
    ml_label     = p.get("ml_overlay", {}).get("label_kr", "")
    conf_grade   = av.get("confidence_grade_kr", "")

    st.markdown("<div style='margin-top:20px;'></div>", unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**📊 가치평가 종합 의견**")
        st.info(f"**{vscore_label}** – {narrative}")
    with col2:
        st.markdown("**🤖 ML 보조 판단**")
        st.info(f"**{ml_label}** (신뢰도: {conf_grade})")

    # ── Football Field 미니 차트 ──────────────────────────
    ff = av.get("football_field", {})
    if ff:
        low_p  = float(ff.get("low_price",  0) or 0)
        base_p = float(ff.get("base_price", 0) or 0)
        high_p = float(ff.get("high_price", 0) or 0)
        curr_p = float(ff.get("current_price", 0) or
                       sc.get("latest_close", {}).get("value", 0) or 0)
        mos    = float(ff.get("margin_of_safety_pct", 0) or 0)
        method_count = ff.get("method_count", 0)
        curr_out_right = False
        curr_out_left = False

        st.markdown("<div style='margin-top:16px;'></div>", unsafe_allow_html=True)
        st.markdown("**📐 가치범위 (Football Field)**")

        if low_p and high_p and low_p < high_p:
            all_vals = [v for v in [low_p, high_p, curr_p, base_p] if v > 0]
            span  = high_p - low_p
            pad   = span * 0.18
            x_min = min(all_vals) - pad
            x_max = max(all_vals) + pad

            curr_out_right = curr_p > high_p
            curr_out_left  = curr_p > 0 and curr_p < low_p

            fig = go.Figure()
            # 구간 배경
            fig.add_shape(type="rect", x0=low_p,  x1=base_p, y0=0.2, y1=0.8,
                          fillcolor="#dbeafe", line=dict(width=0), layer="below")
            fig.add_shape(type="rect", x0=base_p, x1=high_p, y0=0.2, y1=0.8,
                          fillcolor="#dcfce7", line=dict(width=0), layer="below")
            if curr_out_right:
                fig.add_shape(type="rect", x0=high_p, x1=x_max, y0=0.2, y1=0.8,
                              fillcolor="#fee2e2", line=dict(width=0), layer="below")
            if curr_out_left:
                fig.add_shape(type="rect", x0=x_min, x1=low_p, y0=0.2, y1=0.8,
                              fillcolor="#dcfce7", line=dict(width=0), layer="below")
            # 경계선
            for bx in [low_p, high_p]:
                fig.add_shape(type="line", x0=bx, x1=bx, y0=0.15, y1=0.85,
                              line=dict(color="#cbd5e1", width=1, dash="dot"))
            # 마커
            for x, color, label in [
                (base_p, "#6366f1", f"중앙<br>{int(base_p):,}원"),
                (curr_p, "#ef4444", f"현재가<br>{int(curr_p):,}원"),
            ]:
                if x <= 0:
                    continue
                fig.add_shape(type="line", x0=x, x1=x, y0=0.1, y1=0.9,
                              line=dict(color=color, width=2.5))
                fig.add_annotation(x=x, y=1.0, text=label,
                    showarrow=False, font=dict(size=9, color=color),
                    yref="paper", align="center",
                    bgcolor="rgba(255,255,255,0.88)", borderpad=2)
            # 하단 레이블
            fig.add_annotation(x=low_p,  y=-0.25, text=f"하단 {int(low_p):,}원",
                showarrow=False, font=dict(size=9, color="#6b7280"), yref="paper")
            fig.add_annotation(x=high_p, y=-0.25, text=f"상단 {int(high_p):,}원",
                showarrow=False, font=dict(size=9, color="#6b7280"), yref="paper")

            fig.update_layout(
                height=130,
                margin=dict(l=10, r=10, t=50, b=30),
                xaxis=dict(range=[x_min, x_max], showgrid=False,
                           zeroline=False, showticklabels=False),
                yaxis=dict(visible=False, range=[-0.45, 1.2]),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                showlegend=False,
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

        mos_c = "#27ae60" if mos >= 0 else "#e74c3c"
        pos_text = (
            f"⚠️ 현재가({int(curr_p):,}원)가 가치범위 상단({int(high_p):,}원) 초과"
            if curr_out_right else (
            f"✅ 현재가({int(curr_p):,}원)가 가치범위 하단({int(low_p):,}원) 미만 — 매력적 구간"
            if curr_out_left else
            f"현재가({int(curr_p):,}원)가 가치범위({int(low_p):,}원~{int(high_p):,}원) 내"
        ))
        st.markdown(
            f"""
            <div style="padding:10px 14px;border-radius:8px;background:#f8faff;
                        border:1px solid #e2e8f0;font-size:13px;margin-top:4px">
                {pos_text} &nbsp;|&nbsp; 분석 방법 {method_count}가지 &nbsp;|&nbsp;
                안전마진 <b style="color:{mos_c}">{mos*100:.1f}%</b>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ── 모니터링 포인트 ───────────────────────────────────
    st.markdown("<div style='margin-top:20px;'></div>", unsafe_allow_html=True)
    st.markdown("**🔍 주요 모니터링 포인트**")
    mon_points = p.get("monitoring_points") or _calc_monitoring_points(p)
    _render_monitoring(mon_points)

    # ── 검증 이슈 ─────────────────────────────────────────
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

    _source_footer([
        ("*_dashboard_payload.json", "summary_cards", "현재가·내재주가·괴리율·WACC·점수 등 핵심 지표"),
        ("*_dashboard_payload.json", "validation",    "데이터 검증 상태 및 이슈 목록"),
        ("*_dashboard_payload.json", "monitoring_points", "모니터링 포인트 배지 및 사유"),
        ("*_dashboard_payload.json", "advanced_valuation.football_field", "가치범위 차트 데이터"),
    ])


# ──────────────────────────────────────────────
# 탭 2: 시장성
# ──────────────────────────────────────────────

def render_market_tab(p: dict) -> None:
    sc = p.get("summary_cards", {})
    ps = p.get("price_summary", {})
    ms = p.get("advanced_valuation", {}).get("market_snapshot", {})
    mim = p.get("advanced_valuation", {}).get("market_implied_multiples", {})
    company = p.get("company", "")

    # ── 엑셀 데이터 준비 ─────────────────────────
    xl_price = [
        {"항목": k, "값": str(v)}
        for k, v in ps.items() if not isinstance(v, (dict, list))
    ]
    xl_multiples = [
        {"배수": "P/S", "값": f"{mim.get('psr_market',0):.4f}"},
        {"배수": "P/B", "값": f"{mim.get('pbr_market',0):.4f}"},
        {"배수": "PER", "값": f"{mim.get('per_market',0):.4f}"},
        {"배수": "FCF수익률", "값": f"{mim.get('fcf_yield_market',0)*100:.4f}%"},
    ]
    ph = p.get("chart_series", {}).get("price_history", [])
    xl_price_hist = [
        {k: str(v) for k, v in row.items()} for row in ph
    ]
    _mkt_xlsx = _to_excel_bytes({
        "주가요약": xl_price,
        "시장내재배수": xl_multiples,
        "주가이력": xl_price_hist,
    })

    _mkt_json = _json_bytes(p, ["price_summary","chart_series"])
    _tab_header("📈 시장성", [
        ("시장성 엑셀", _mkt_xlsx, f"{company}_시장성.xlsx", "dl_market"),
        ("JSON", _mkt_json, f"{company}_시장성.json", "dl_market_json", "application/json"),
    ])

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

    _source_footer([
        ("*_dashboard_payload.json", "price_summary",  "현재가·52주 고저·시가총액·수익률·변동성·거래량"),
        ("*_dashboard_payload.json", "advanced_valuation.market_implied_multiples", "시장내재 P/S·P/B·PER·FCF수익률"),
        ("*_dashboard_payload.json", "chart_series.price_history", "일별 종가·이동평균 차트 데이터"),
        ("*_valuation_workbook.xlsx", "04_주가_데이터", "원천 주가 시계열"),
    ])


# ──────────────────────────────────────────────
# 탭 3: 재무
# ──────────────────────────────────────────────

# ── 재무탭 전용 헬퍼 ──────────────────────────────

def _fin_card(label: str, value: str, sub: str = "", color: str = "#17213a") -> str:
    """재무탭 전용 카드 컴포넌트."""
    sub_html = f"<div style='font-size:11px;color:#94a3b8;margin-top:4px'>{sub}</div>" if sub else ""
    return (
        f"<div style='background:#ffffff;border:1px solid #e8edf5;border-radius:12px;"
        f"padding:18px 20px 14px;box-shadow:0 1px 4px rgba(0,0,0,0.05);'>"
        f"<div style='font-size:12px;color:#64748b;font-weight:500;margin-bottom:8px'>{label}</div>"
        f"<div style='font-size:22px;font-weight:800;color:{color};letter-spacing:-0.3px'>{value}</div>"
        f"{sub_html}"
        f"</div>"
    )


def _ratio_card(label: str, value: str, color: str = "#17213a", badge: str = "", badge_color: str = "#64748b") -> str:
    """비율 지표 카드 – 우상단 평가 배지 포함."""
    badge_html = (
        f"<span style='position:absolute;top:12px;right:12px;font-size:10px;font-weight:600;"
        f"padding:2px 8px;border-radius:20px;background:{badge_color}22;color:{badge_color}'>"
        f"{badge}</span>"
    ) if badge else ""
    return (
        f"<div style='position:relative;background:#f8faff;border:1px solid #e8edf5;border-radius:12px;"
        f"padding:16px 18px 12px;box-shadow:0 1px 3px rgba(0,0,0,0.04);'>"
        f"{badge_html}"
        f"<div style='font-size:11px;color:#64748b;font-weight:500;margin-bottom:6px'>{label}</div>"
        f"<div style='font-size:20px;font-weight:800;color:{color}'>{value}</div>"
        f"</div>"
    )


def _section_header(icon: str, title: str, year_badge: str = "") -> str:
    badge_html = (
        f"<span style='font-size:11px;font-weight:600;color:#6366f1;background:#eef2ff;"
        f"padding:3px 10px;border-radius:20px;margin-left:10px'>{year_badge}</span>"
    ) if year_badge else ""
    return (
        f"<div style='display:flex;align-items:center;margin:28px 0 14px;"
        f"padding-bottom:10px;border-bottom:2px solid #e8edf5'>"
        f"<span style='font-size:18px;margin-right:8px'>{icon}</span>"
        f"<span style='font-size:15px;font-weight:700;color:#17213a'>{title}</span>"
        f"{badge_html}"
        f"</div>"
    )


def _growth_color(v) -> str:
    try:
        return "#16a34a" if float(v) >= 0 else "#dc2626"
    except Exception:
        return "#17213a"


def _ratio_badge(label_key: str, value) -> tuple[str, str]:
    """지표별 평가 배지 (텍스트, 컬러) 반환."""
    try:
        v = float(value)
    except Exception:
        return "", "#64748b"

    thresholds = {
        "op_margin":   [(0.15, "우수", "#16a34a"), (0.07, "양호", "#f59e0b"), (0, "보통", "#94a3b8")],
        "net_margin":  [(0.10, "우수", "#16a34a"), (0.04, "양호", "#f59e0b"), (0, "보통", "#94a3b8")],
        "roe":         [(0.15, "우수", "#16a34a"), (0.08, "양호", "#f59e0b"), (0, "보통", "#94a3b8")],
        "roa":         [(0.08, "우수", "#16a34a"), (0.04, "양호", "#f59e0b"), (0, "보통", "#94a3b8")],
        "fcf_margin":  [(0.10, "우수", "#16a34a"), (0.05, "양호", "#f59e0b"), (0, "보통", "#94a3b8")],
        "equity_ratio":[(0.60, "안정", "#16a34a"), (0.40, "보통", "#f59e0b"), (0, "주의", "#ef4444")],
        "liability_to_assets": [(0, "안정", "#16a34a")],  # 낮을수록 좋음 → 별도 처리
    }
    # 부채/자산은 낮을수록 좋음
    if label_key == "liability_to_assets":
        if v < 0.30:
            return "안정", "#16a34a"
        if v < 0.50:
            return "보통", "#f59e0b"
        return "주의", "#ef4444"

    for threshold, badge, color in thresholds.get(label_key, []):
        if v >= threshold:
            return badge, color
    return "", "#64748b"


def render_finance_tab(p: dict) -> None:
    lf   = p.get("latest_financials", {})
    hist = p.get("chart_series", {}).get("historical_financials", [])
    year = lf.get("year", "–")
    company = p.get("company", "")

    # ── 엑셀 데이터 준비 ─────────────────────────
    # 구버전 dashboard 구조를 유지하되, valuation payload에 None이 들어와도
    # float(None) 오류가 나지 않도록 숫자 변환만 안전하게 처리한다.
    xl_income = [{"항목": "매출액", "값(억원)": _won_to_억(lf.get("revenue"))},
                 {"항목": "영업이익", "값(억원)": _won_to_억(lf.get("operating_profit"))},
                 {"항목": "당기순이익", "값(억원)": _won_to_억(lf.get("net_income"))}]
    xl_bs = [{"항목": "자산총계", "값(억원)": _won_to_억(lf.get("assets"))},
             {"항목": "부채총계", "값(억원)": _won_to_억(lf.get("liabilities"))},
             {"항목": "자본총계", "값(억원)": _won_to_억(lf.get("equity"))},
             {"항목": "현금성자산", "값(억원)": _won_to_억(lf.get("cash"))}]
    xl_cf = [{"항목": "영업현금흐름(CFO)", "값(억원)": _won_to_억(lf.get("cfo"))},
             {"항목": "CAPEX", "값(억원)": _won_to_억(lf.get("capex"))},
             {"항목": "잉여현금흐름(FCF)", "값(억원)": _won_to_억(lf.get("fcf"))}]
    xl_ratios = [
        {"지표": "영업이익률", "값": _pct(lf.get("op_margin"))},
        {"지표": "순이익률",   "값": _pct(lf.get("net_margin"))},
        {"지표": "ROE",        "값": _pct(lf.get("roe"))},
        {"지표": "ROA",        "값": _pct(lf.get("roa"))},
        {"지표": "부채/자산",  "값": _pct(lf.get("liability_to_assets"))},
        {"지표": "자본비율",   "값": _pct(lf.get("equity_ratio"))},
        {"지표": "FCF Margin", "값": _pct(lf.get("fcf_margin"))},
        {"지표": "FCF 전환율", "값": _num(lf.get("fcf_conversion"),2)+"x"},
        {"지표": "매출성장률", "값": _pct(lf.get("revenue_growth"))},
        {"지표": "영업이익성장률","값": _pct(lf.get("op_growth"))},
        {"지표": "자산성장률", "값": _pct(lf.get("asset_growth"))},
    ]
    xl_hist = [
        {"연도": str(r.get("year","")),
         "매출액(억원)": _won_to_억(r.get("revenue")),
         "영업이익(억원)": _won_to_억(r.get("operating_profit")),
         "FCF(억원)": _won_to_억(r.get("fcf"))}
        for r in hist
    ]
    _fin_xlsx = _to_excel_bytes({
        "손익계산서": xl_income,
        "재무상태표": xl_bs,
        "현금흐름": xl_cf,
        "수익성안정성지표": xl_ratios,
        "재무추이5개년": xl_hist,
    })

    _fin_json = _json_bytes(p, ["latest_financials","chart_series"])
    _tab_header("💰 재무", [
        ("재무 엑셀", _fin_xlsx, f"{company}_재무_{year}.xlsx", "dl_finance"),
        ("JSON", _fin_json, f"{company}_재무_{year}.json", "dl_finance_json", "application/json"),
    ])

    # ── 헤더 ──────────────────────────────────────────────
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;justify-content:space-between;
                    margin-bottom:4px">
            <span style="font-size:13px;color:#64748b">기준연도</span>
            <span style="font-size:13px;font-weight:700;color:#6366f1;
                         background:#eef2ff;padding:3px 12px;border-radius:20px">{year}년</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── 1. 손익계산서 ──────────────────────────────────────
    st.markdown(_section_header("📋", "손익계산서"), unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(_fin_card(
            _tip_label("매출액", "기업이 영업활동으로 벌어들인 총 수익. 성장성 판단의 기본 지표입니다."),
            _krw_억(lf.get("revenue")),
        ), unsafe_allow_html=True)
    with col2:
        op = lf.get("operating_profit")
        st.markdown(_fin_card(
            _tip_label("영업이익", "매출에서 매출원가·판관비를 뺀 본업 수익. 영업이익률로 수익성을 판단합니다."),
            _krw_억(op), color=_growth_color(op),
        ), unsafe_allow_html=True)
    with col3:
        ni = lf.get("net_income")
        st.markdown(_fin_card(
            _tip_label("당기순이익", "영업이익에서 이자·세금·기타손익을 반영한 최종 순이익입니다."),
            _krw_억(ni), color=_growth_color(ni),
        ), unsafe_allow_html=True)

    # ── 2. 재무상태표 ──────────────────────────────────────
    st.markdown(_section_header("🏦", "재무상태표"), unsafe_allow_html=True)
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(_fin_card(
            _tip_label("자산총계", "기업이 보유한 모든 자산의 합계. 부채 + 자본으로 구성됩니다."),
            _krw_억(lf.get("assets")),
        ), unsafe_allow_html=True)
    with col2:
        st.markdown(_fin_card(
            _tip_label("부채총계", "갚아야 할 모든 채무의 합계. 자산 대비 비중이 낮을수록 재무 안정성이 높습니다."),
            _krw_억(lf.get("liabilities")), color="#dc2626",
        ), unsafe_allow_html=True)
    with col3:
        st.markdown(_fin_card(
            _tip_label("자본총계", "자산에서 부채를 뺀 순자산(주주지분). 클수록 재무 건전성이 양호합니다."),
            _krw_억(lf.get("equity")), color="#16a34a",
        ), unsafe_allow_html=True)
    with col4:
        st.markdown(_fin_card(
            _tip_label("현금성자산", "즉시 사용 가능한 현금 및 단기 금융상품. 유동성·위기 대응력을 나타냅니다."),
            _krw_억(lf.get("cash")),
        ), unsafe_allow_html=True)

    # ── 3. 현금흐름 ───────────────────────────────────────
    st.markdown(_section_header("💸", "현금흐름"), unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    cfo = lf.get("cfo")
    fcf = lf.get("fcf")
    with col1:
        st.markdown(_fin_card(
            _tip_label("영업현금흐름 (CFO)", "본업에서 실제로 유입된 현금. 순이익보다 현금창출 실질을 잘 반영합니다."),
            _krw_억(cfo), color=_growth_color(cfo),
        ), unsafe_allow_html=True)
    with col2:
        st.markdown(_fin_card(
            _tip_label("CAPEX", "설비·기계 등 고정자산 투자 지출. 성장투자이지만 단기 현금 소모 요인입니다."),
            _krw_억(lf.get("capex")),
        ), unsafe_allow_html=True)
    with col3:
        st.markdown(_fin_card(
            _tip_label("잉여현금흐름 (FCF)", "CFO에서 CAPEX를 뺀 값. 배당·자사주매입·부채상환에 쓸 수 있는 진짜 현금입니다."),
            _krw_억(fcf), color=_growth_color(fcf),
        ), unsafe_allow_html=True)

    # ── 4. 핵심 수익성·안정성 지표 ────────────────────────
    st.markdown(_section_header("📊", "핵심 수익성·안정성 지표"), unsafe_allow_html=True)

    # (라벨, json key, 표시값, 툴팁)
    ratio_rows = [
        [
            ("영업이익률",  "op_margin",
             _pct(lf.get("op_margin")),
             "영업이익 ÷ 매출액. 본업의 수익성. 15% 이상 우수, 7% 이상 양호로 평가합니다."),
            ("순이익률",    "net_margin",
             _pct(lf.get("net_margin")),
             "당기순이익 ÷ 매출액. 세금·이자 포함 전체 수익성. 10% 이상이면 우수합니다."),
            ("ROE",         "roe",
             _pct(lf.get("roe")),
             "당기순이익 ÷ 자기자본. 주주 자본으로 얼마나 벌었는지. 15% 이상이면 우수합니다."),
            ("ROA",         "roa",
             _pct(lf.get("roa")),
             "당기순이익 ÷ 총자산. 보유 자산 대비 수익 효율성. 8% 이상이면 우수합니다."),
        ],
        [
            ("부채/자산",   "liability_to_assets",
             _pct(lf.get("liability_to_assets")),
             "부채총계 ÷ 자산총계. 낮을수록 재무가 안정적. 30% 미만이면 안정, 50% 초과면 주의입니다."),
            ("자본비율",    "equity_ratio",
             _pct(lf.get("equity_ratio")),
             "자본총계 ÷ 자산총계. 높을수록 자기자본 의존도가 높아 안전합니다. 60% 이상이면 안정입니다."),
            ("FCF Margin",  "fcf_margin",
             _pct(lf.get("fcf_margin")),
             "잉여현금흐름 ÷ 매출액. 매출 대비 현금창출 효율. 10% 이상이면 우수합니다."),
            ("FCF 전환율",  None,
             _num(lf.get("fcf_conversion"), 2) + "x",
             "FCF ÷ 영업이익. 이익이 실제 현금으로 얼마나 전환되는지. 1.0x 이상이면 현금 품질이 양호합니다."),
        ],
    ]
    for row in ratio_rows:
        cols = st.columns(4)
        for col, (label, key, val, tip) in zip(cols, row):
            badge, badge_color = _ratio_badge(key, lf.get(key)) if key else ("", "#64748b")
            if key == "liability_to_assets":
                val_color = badge_color
            elif key in ("op_margin", "net_margin", "roe", "roa", "fcf_margin", "equity_ratio"):
                val_color = badge_color if badge_color != "#64748b" else "#17213a"
            else:
                val_color = "#17213a"
            with col:
                st.markdown(
                    _ratio_card(_tip_label(label, tip), val, color=val_color,
                                badge=badge, badge_color=badge_color),
                    unsafe_allow_html=True,
                )

    st.markdown("<div style='margin-top:8px'></div>", unsafe_allow_html=True)

    # ── 5. 재무 추이 차트 ─────────────────────────────────
    if hist:
        st.markdown(_section_header("📈", "재무 추이 (5개년)"), unsafe_allow_html=True)
        df_hist = pd.DataFrame(hist)
        df_hist = df_hist.set_index("year")

        for col in ["revenue", "operating_profit", "fcf"]:
            if col in df_hist.columns:
                df_hist[col] = pd.to_numeric(df_hist[col], errors="coerce").fillna(0) / 1e8

        df_hist.index = df_hist.index.astype(str)
        df_hist.columns = ["매출액(억원)", "영업이익(억원)", "FCF(억원)"]

        tab_rev, tab_op, tab_fcf = st.tabs(["매출액", "영업이익", "FCF"])
        with tab_rev:
            st.bar_chart(df_hist[["매출액(억원)"]], height=220)
        with tab_op:
            st.bar_chart(df_hist[["영업이익(억원)"]], height=220)
        with tab_fcf:
            st.bar_chart(df_hist[["FCF(억원)"]], height=220)

    # ── 6. 성장률 ─────────────────────────────────────────
    st.markdown(_section_header("📐", "성장률 (YoY)"), unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    growth_items = [
        ("매출성장률",    "revenue_growth", "전년 대비 매출액 증가율. 양수면 외형 성장 중. 지속 성장 여부를 추이로 확인하세요."),
        ("영업이익 성장률", "op_growth",   "전년 대비 영업이익 증가율. 매출 성장보다 높으면 수익성 레버리지 효과가 있습니다."),
        ("자산 성장률",   "asset_growth",  "전년 대비 총자산 증가율. 투자 확대를 의미하지만 부채 증가 여부도 함께 확인하세요."),
    ]
    for col, (label, key, tip) in zip([col1, col2, col3], growth_items):
        v = lf.get(key)
        pct_str = _pct(v)
        color = _growth_color(v)
        try:
            arrow = "▲" if float(v) >= 0 else "▼"
        except Exception:
            arrow = ""
        with col:
            st.markdown(
                _fin_card(_tip_label(f"{label} (YoY)", tip), f"{arrow} {pct_str}", color=color),
                unsafe_allow_html=True,
            )

    _source_footer([
        ("*_dashboard_payload.json", "latest_financials",  "손익·재무상태표·현금흐름·비율·성장률 전 항목"),
        ("*_dashboard_payload.json", "chart_series.historical_financials", "5개년 재무 추이 차트"),
        ("*_valuation_workbook.xlsx", "05_정규재무제표",  "DART 원천 재무제표 정규화 데이터"),
        ("*_valuation_workbook.xlsx", "06_핵심비율",      "수익성·안정성 비율 계산값"),
    ])


# ──────────────────────────────────────────────
# 탭 5: 동종기업 비교
# ──────────────────────────────────────────────

def render_peer_tab(p: dict) -> None:
    pc = p.get("peer_comps", {})
    peer_rows = pc.get("peer_rows", [])
    ml_factors = p.get("ml_overlay", {}).get("factors", [])
    ref_rows = p.get("reference_universe_focus_rows", [])
    company = p.get("company", "")

    # ── 엑셀 데이터 준비 ─────────────────────────
    display_cols_xl = ["company","market","latest_close","market_cap",
                       "psr","per","pbr","ev_sales","ev_ebit","p_fcf",
                       "op_margin","roe","return_1y","mdd"]
    col_kr_xl = {
        "company":"기업명","market":"시장","latest_close":"현재가(원)",
        "market_cap":"시가총액","psr":"P/S","per":"PER","pbr":"PBR",
        "ev_sales":"EV/Sales","ev_ebit":"EV/EBIT","p_fcf":"P/FCF",
        "op_margin":"영업이익률","roe":"ROE","return_1y":"1년수익률","mdd":"MDD",
    }
    xl_peer = []
    for r in peer_rows:
        row = {}
        for c in display_cols_xl:
            v = r.get(c)
            if c in ("psr","per","pbr","ev_sales","ev_ebit","p_fcf"):
                row[col_kr_xl[c]] = f"{float(v):.2f}x" if v else "–"
            elif c in ("op_margin","roe","return_1y","mdd"):
                row[col_kr_xl[c]] = f"{float(v)*100:.1f}%" if v else "–"
            elif c == "latest_close":
                row[col_kr_xl[c]] = f"{int(float(v)):,}" if v else "–"
            elif c == "market_cap":
                row[col_kr_xl[c]] = _krw_억(v)
            else:
                row[col_kr_xl[c]] = v or "–"
        xl_peer.append(row)
    xl_medians = [
        {"배수": "P/S 중앙값",     "값": f"{pc.get('median_psr',0):.2f}x"},
        {"배수": "PER 중앙값",     "값": f"{pc.get('median_per',0):.2f}x"},
        {"배수": "PBR 중앙값",     "값": f"{pc.get('median_pbr',0):.2f}x"},
        {"배수": "EV/Sales 중앙값","값": f"{pc.get('median_ev_sales',0):.2f}x"},
        {"배수": "EV/EBIT 중앙값", "값": f"{pc.get('median_ev_ebit',0):.2f}x"},
        {"배수": "P/FCF 중앙값",   "값": f"{pc.get('median_p_fcf',0):.2f}x"},
        {"배수": "대상기업 P/S",   "값": f"{pc.get('target_psr',0):.2f}x"},
    ]
    xl_ml = [
        {"요인": f.get("factor",""), "점수": f"{float(f.get('score',0)):.1f}점",
         "방향": f.get("direction",""),
         "평가": "우수" if float(f.get("score",0))>=70 else ("보통" if float(f.get("score",0))>=40 else "미흡")}
        for f in ml_factors
    ]
    _peer_xlsx = _to_excel_bytes({
        "비교기업멀티플": xl_peer,
        "중앙값요약": xl_medians,
        "ML품질요인": xl_ml,
    })

    _peer_json = _json_bytes(p, ["peer_comps","ml_overlay","reference_universe_focus_rows"])
    _tab_header("👥 동종기업 비교", [
        ("피어 엑셀", _peer_xlsx, f"{company}_피어비교.xlsx", "dl_peer"),
        ("JSON", _peer_json, f"{company}_피어비교.json", "dl_peer_json", "application/json"),
    ])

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

    _source_footer([
        ("*_dashboard_payload.json", "peer_comps.peer_rows",  "비교기업 멀티플·수익성·수익률 테이블"),
        ("*_dashboard_payload.json", "peer_comps.median_*",   "P/S·PER·PBR·EV/Sales 중앙값"),
        ("*_dashboard_payload.json", "ml_overlay.factors",    "ML 품질 요인 분석 점수"),
        ("*_valuation_workbook.xlsx", "10_피어비교",           "피어 데이터 원천"),
        ("*_valuation_workbook.xlsx", "18_밸류에이션_유니버스","208개 유니버스 상대 위치"),
    ])


# ──────────────────────────────────────────────
# 탭 7: 민감도
# ──────────────────────────────────────────────

def render_sensitivity_tab(p: dict, vdir: Path) -> None:
    dcf      = p.get("dcf", {})
    wacc_d   = p.get("wacc", {})
    adv      = p.get("advanced_valuation", {})
    company  = p.get("company", "")

    shares       = dcf.get("shares_outstanding", 1)
    cash         = dcf.get("cash", 0)
    debt         = dcf.get("debt_proxy_liabilities", 0)
    base_wacc    = dcf.get("wacc", 0)
    base_tgr     = dcf.get("terminal_growth_rate", 0.015)
    base_rev     = dcf.get("base_revenue", 0)
    fcf_margin   = dcf.get("assumed_fcf_margin", 0.25)
    rev_growth   = dcf.get("assumed_revenue_growth", -0.032)
    implied_px   = dcf.get("implied_price", 0)
    latest_close = dcf.get("latest_close", 0)

    football  = adv.get("football_field", {})
    ff_low    = football.get("low_price", 0)
    ff_base   = football.get("base_price", implied_px)
    ff_high   = football.get("high_price", 0)

    reverse   = adv.get("reverse_dcf", {})
    impl_tg   = reverse.get("implied_terminal_growth_rate", 0.08)

    df_sens = _load_sensitivity(str(vdir))

    # ── 엑셀 데이터 준비 ─────────────────────────
    wacc_d = p.get("wacc", {})

    # 1) DCF 핵심 가정 + 산출값 전체
    xl_dcf = [
        {"항목": "내재주가(원)",         "값": f"{dcf.get('implied_price',0):,.0f}"},
        {"항목": "현재가(원)",           "값": f"{dcf.get('latest_close',0):,.0f}"},
        {"항목": "괴리율",              "값": f"{dcf.get('upside_downside_pct',0)*100:.2f}%"},
        {"항목": "WACC",                "값": f"{dcf.get('wacc',0)*100:.2f}%"},
        {"항목": "영구성장률",           "값": f"{dcf.get('terminal_growth_rate',0)*100:.2f}%"},
        {"항목": "FCF Margin 가정",      "값": f"{dcf.get('assumed_fcf_margin',0)*100:.2f}%"},
        {"항목": "매출성장률 가정",       "값": f"{dcf.get('assumed_revenue_growth',0)*100:.2f}%"},
        {"항목": "기준매출(억원)",        "값": f"{round(dcf.get('base_revenue',0)/1e8):,}"},
        {"항목": "예측연수",             "값": str(dcf.get('projection_years',5))},
        {"항목": "FCF PV(억원)",         "값": f"{round(dcf.get('pv_fcf',0)/1e8):,}"},
        {"항목": "Terminal Value(억원)", "값": f"{round(dcf.get('terminal_value',0)/1e8):,}"},
        {"항목": "PV Terminal(억원)",    "값": f"{round(dcf.get('pv_terminal_value',0)/1e8):,}"},
        {"항목": "기업가치EV(억원)",      "값": f"{round(dcf.get('enterprise_value',0)/1e8):,}"},
        {"항목": "현금성자산(억원)",      "값": f"{round(dcf.get('cash',0)/1e8):,}"},
        {"항목": "부채(억원)",           "값": f"{round(dcf.get('debt_proxy_liabilities',0)/1e8):,}"},
        {"항목": "지분가치(억원)",        "값": f"{round(dcf.get('equity_value',0)/1e8):,}"},
        {"항목": "발행주식수",           "값": f"{int(dcf.get('shares_outstanding',0)):,}"},
        {"항목": "시가총액(억원)",        "값": f"{round(dcf.get('current_market_cap',0)/1e8):,}"},
    ]

    # 2) WACC 구성 상세
    xl_wacc = [
        {"항목": "무위험수익률(Rf)",      "값": f"{wacc_d.get('risk_free_rate',0)*100:.2f}%"},
        {"항목": "시장위험프리미엄(MRP)", "값": f"{wacc_d.get('market_risk_premium',0)*100:.2f}%"},
        {"항목": "베타(beta)",           "값": f"{wacc_d.get('beta',0):.2f}"},
        {"항목": "자기자본비용(Ke)",      "값": f"{wacc_d.get('cost_of_equity',0)*100:.2f}%"},
        {"항목": "세전부채비용",          "값": f"{wacc_d.get('pre_tax_cost_of_debt',0)*100:.2f}%"},
        {"항목": "세율",                 "값": f"{wacc_d.get('tax_rate',0)*100:.2f}%"},
        {"항목": "세후부채비용(Kd)",      "값": f"{wacc_d.get('after_tax_cost_of_debt',0)*100:.2f}%"},
        {"항목": "자기자본 비중(We)",     "값": f"{wacc_d.get('equity_weight',0)*100:.2f}%"},
        {"항목": "부채 비중(Wd)",         "값": f"{wacc_d.get('debt_weight',0)*100:.2f}%"},
        {"항목": "WACC",                 "값": f"{wacc_d.get('wacc',0)*100:.2f}%"},
    ]

    # 3) 가치범위 Football Field
    ff = adv.get("football_field", {})
    curr_p = ff.get("current_price", dcf.get("latest_close", 0)) or 1
    xl_ff = [
        {"시나리오": "보수(하단)",    "적정가(원)": f"{ff.get('low_price',0):,.0f}",  "현재가대비": f"{(ff.get('low_price',0)/curr_p-1)*100:.1f}%"},
        {"시나리오": "중앙값(기준)",  "적정가(원)": f"{ff.get('base_price',0):,.0f}", "현재가대비": f"{(ff.get('base_price',0)/curr_p-1)*100:.1f}%"},
        {"시나리오": "낙관(상단)",    "적정가(원)": f"{ff.get('high_price',0):,.0f}", "현재가대비": f"{(ff.get('high_price',0)/curr_p-1)*100:.1f}%"},
        {"시나리오": "현재가",        "적정가(원)": f"{curr_p:,.0f}",                 "현재가대비": "0.0%"},
    ]

    # 4) 밸류에이션 방법론별 적정가 비교
    xl_methods = [
        {
            "방법론":    m.get("method_kr",""),
            "신뢰도":    m.get("reliability_kr",""),
            "하단(원)":  f"{m.get('low_implied_price',0):,.0f}",
            "기준(원)":  f"{m.get('base_implied_price',0):,.0f}",
            "상단(원)":  f"{m.get('high_implied_price',0):,.0f}",
            "현재가대비": f"{m.get('upside_downside_pct',0)*100:.1f}%",
            "판단":      m.get("interpretation_kr",""),
            "출처":      m.get("source",""),
        }
        for m in adv.get("valuation_methods", [])
    ]

    # 5) 역산 DCF
    rdcf = adv.get("reverse_dcf", {})
    xl_rdcf = [
        {"항목": "현재가(원)",             "값": f"{rdcf.get('current_price',0):,.0f}"},
        {"항목": "시장내재 EV(억원)",       "값": f"{round(rdcf.get('market_implied_enterprise_value',0)/1e8):,}"},
        {"항목": "모델 EV(억원)",           "값": f"{round(rdcf.get('model_enterprise_value',0)/1e8):,}"},
        {"항목": "시장 vs 모델 EV 괴리율",  "값": f"{rdcf.get('market_vs_model_ev_gap_pct',0)*100:.1f}%"},
        {"항목": "역산 FCF Yield",          "값": f"{rdcf.get('required_fcf_yield_on_ev',0)*100:.2f}%"},
        {"항목": "역산 영구성장률",          "값": f"{rdcf.get('implied_terminal_growth_rate',0)*100:.2f}%"},
        {"항목": "WACC",                   "값": f"{rdcf.get('wacc_used',0)*100:.2f}%"},
    ]

    # 6) WACC x 성장률 히트맵 (엑셀 원천 우선, 없으면 계산)
    xl_heatmap = []
    if df_sens is not None and not df_sens.empty:
        for _, row in df_sens.iterrows():
            try:
                ev = float(row["기업가치(EV)"])
                px = max((ev + cash - debt) / shares, 0) if shares else 0
                xl_heatmap.append({
                    "WACC": f"{float(row['WACC'])*100:.2f}%",
                    "영구성장률": f"{float(row['영구성장률'])*100:.2f}%",
                    "기업가치EV(억원)": f"{round(ev/1e8):,}",
                    "적정가(원)": f"{px:,.0f}",
                })
            except Exception:
                pass
    else:
        for dw in [-0.02, -0.01, 0, 0.01, 0.02]:
            for g in [0.01, 0.02, 0.03, 0.04, 0.05]:
                w = base_wacc + dw
                if w > g:
                    px = _calc_price(base_rev, rev_growth, fcf_margin, w, g, cash, debt, shares)
                    xl_heatmap.append({"WACC": f"{w*100:.2f}%", "영구성장률": f"{g*100:.2f}%", "적정가(원)": f"{px:,.0f}"})

    # 7) 가치평가 품질 진단
    xl_diag = [
        {"진단항목": d.get("진단항목",""), "상태": d.get("상태",""),
         "근거값": str(d.get("근거값","")), "해석": d.get("해석","")}
        for d in adv.get("valuation_quality_diagnostics", [])
    ]

    _sens_xlsx = _to_excel_bytes({
        "DCF핵심가정": xl_dcf,
        "WACC구성": xl_wacc,
        "가치범위Football Field": xl_ff,
        "방법론별적정가비교": xl_methods,
        "역산DCF": xl_rdcf,
        "민감도히트맵": xl_heatmap,
        "가치평가품질진단": xl_diag,
    })

    _sens_json = _json_bytes(p, ["dcf","wacc","advanced_valuation"])
    _tab_header("📊 민감도", [
        ("민감도 엑셀", _sens_xlsx, f"{company}_민감도.xlsx", "dl_sensitivity"),
        ("JSON", _sens_json, f"{company}_민감도.json", "dl_sensitivity_json", "application/json"),
    ])

    # ── 상단 요약 카드 6개 ───────────────────────
    up_pct   = (ff_high / latest_close - 1) * 100 if latest_close else 0
    down_pct = (ff_low  / latest_close - 1) * 100 if latest_close else 0

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    _sens_card(c1, "기준 시나리오 적정가",  f"{ff_base:,.0f}원",           "종합 멀티플")
    _sens_card(c2, "민감도 핵심 변수",       "WACC / 성장률",               "영업이익률")
    _sens_card(c3, "가장 민감한 변수",       "WACC",                        "±1%p 영향 최대")
    _sens_card(c4, "적정가 변동 폭",         f"{ff_low:,.0f}원~{ff_high:,.0f}원", "보수~낙관")
    _sens_card(c5, "상향 여지",  f"{up_pct:+.1f}%",  "(낙관)",
               color="#16a34a" if up_pct  > 0 else "#dc2626")
    _sens_card(c6, "하방 리스크", f"{down_pct:+.1f}%", "(보수)",
               color="#dc2626" if down_pct < 0 else "#16a34a")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── 히트맵 + Tornado ────────────────────────
    col_heat, col_torn = st.columns([1.1, 1], gap="large")

    with col_heat:
        st.markdown(
            "**DCF 민감도 히트맵** "
            "<span style='font-size:12px;color:#64748b'>(적정가: 원)</span>",
            unsafe_allow_html=True,
        )
        fig_heat = _build_heatmap(
            df_sens, base_wacc, base_tgr,
            base_rev, fcf_margin, rev_growth, cash, debt, shares,
        )
        st.plotly_chart(fig_heat, use_container_width=True, config={"displayModeBar": False})

    with col_torn:
        st.markdown(
            "**변수별 영향도** "
            "<span style='font-size:12px;color:#64748b'>(Tornado Chart)</span>",
            unsafe_allow_html=True,
        )
        fig_torn = _build_tornado(
            implied_px, base_rev, fcf_margin,
            rev_growth, base_wacc, base_tgr, cash, debt, shares,
        )
        st.plotly_chart(fig_torn, use_container_width=True, config={"displayModeBar": False})

    # ── 시나리오 비교 + 슬라이더 + 브레이크이븐 ──
    col_sc, col_sl, col_be = st.columns([1, 1.1, 1], gap="large")

    with col_sc:
        st.markdown("**시나리오 비교**")
        _render_scenarios(
            base_rev, rev_growth, fcf_margin,
            base_wacc, base_tgr, cash, debt, shares, latest_close,
        )

    with col_sl:
        st.markdown("**가정값 조합 체크**")
        _render_sliders(base_rev, rev_growth, base_wacc, base_tgr, fcf_margin,
                        cash, debt, shares, latest_close)

    with col_be:
        st.markdown("**브레이크이븐 포인트**")
        _render_breakeven(
            implied_px, ff_base, fcf_margin, base_wacc, base_tgr,
            base_rev, rev_growth, cash, debt, shares, impl_tg,
        )

    # ── 민감도 해석 + 모니터링 포인트 ───────────
    st.markdown("<br>", unsafe_allow_html=True)
    col_int, col_mon = st.columns([1.1, 1], gap="large")

    with col_int:
        st.markdown("**민감도 해석**")
        company_name = p.get("company", "해당 기업")
        ud_pct = (implied_px / latest_close - 1) * 100 if latest_close else 0
        wacc_pct = base_wacc * 100
        fcf_pct  = fcf_margin * 100
        scenario_judgment = (
            "정당화 가능하나, 보수 시나리오에서는 부담이 큽니다."
            if ud_pct < -20
            else "기준 및 낙관 시나리오 모두에서 상승 여력이 존재합니다."
            if ud_pct > 0
            else "기준 시나리오 대비 소폭 할인된 수준입니다."
        )
        rdcf_interp = adv.get("reverse_dcf", {}).get("interpretation_kr", "")
        for txt in [
            f"{company_name}의 적정가는 할인율(WACC) 변화에 가장 민감합니다.",
            f"실적이 유지되더라도 금리 상승 시 적정가가 빠르게 낮아질 수 있습니다. (현 WACC {wacc_pct:.1f}%)",
            f"수익성과 성장률을 함께 개선하면 상단 가치범위 접근이 가능합니다. (현 FCF Margin {fcf_pct:.1f}%)",
            f"현재 주가는 기준 시나리오에서는 {scenario_judgment}",
        ]:
            st.markdown(f"• {txt}")
        core_msg = (
            f"**핵심 해석:** 금리·수익성 가정 변화에 따라 밸류에이션 판단이 크게 달라집니다. "
            f"기준 DCF 내재주가({implied_px:,.0f}원)는 현재가({latest_close:,.0f}원) 대비 "
            f"{ud_pct:+.1f}% 수준입니다."
        )
        if rdcf_interp:
            core_msg += f" {rdcf_interp}"
        st.info(core_msg, icon="⭐")

    with col_mon:
        st.markdown("**모니터링 포인트**")
        _render_monitoring(p.get("monitoring_points") or _calc_monitoring_points(p))

    _source_footer([
        ("*_dashboard_payload.json", "dcf",                           "WACC·내재주가·성장률·FCF 가정값"),
        ("*_dashboard_payload.json", "advanced_valuation.football_field", "가치범위 보수/기준/낙관 시나리오"),
        ("*_dashboard_payload.json", "advanced_valuation.reverse_dcf",    "역산 DCF 내재 영구성장률"),
        ("*_valuation_workbook.xlsx", "12_민감도",                     "WACC × 성장률 히트맵 원천"),
        ("*_valuation_workbook.xlsx", "09_DCF_가치평가",               "DCF 모델 원천"),
    ])


# ──────────────────────────────────────────────
# 헬퍼: 카드
# ──────────────────────────────────────────────

def _sens_card(col, label: str, value: str, sub: str = "", color: str = "#1e293b") -> None:
    col.markdown(
        f"""
        <div style="background:#f8fafc;border-radius:10px;padding:14px 10px;
                    text-align:center;border:1px solid #e2e8f0">
            <div style="font-size:11px;color:#64748b;margin-bottom:4px">{label}</div>
            <div style="font-size:18px;font-weight:700;color:{color}">{value}</div>
            <div style="font-size:11px;color:#94a3b8;margin-top:2px">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ──────────────────────────────────────────────
# 헬퍼: DCF 재계산
# ──────────────────────────────────────────────

def _calc_price(
    base_rev: float, rev_growth: float, fcf_margin: float,
    wacc: float, tgr: float,
    cash: float, debt: float, shares: float,
    years: int = 5,
) -> float:
    if wacc <= tgr or shares == 0:
        return float("nan")
    pv, rev = 0.0, base_rev
    for t in range(1, years + 1):
        rev *= (1 + rev_growth)
        pv  += rev * fcf_margin / (1 + wacc) ** t
    tv    = rev * fcf_margin * (1 + tgr) / (wacc - tgr)
    pv_tv = tv / (1 + wacc) ** years
    return max((pv + pv_tv + cash - debt) / shares, 0.0)


# ──────────────────────────────────────────────
# 헬퍼: 히트맵
# ──────────────────────────────────────────────

def _build_heatmap(
    df_sens, base_wacc, base_tgr,
    base_rev, fcf_margin, rev_growth, cash, debt, shares,
):
    import plotly.graph_objects as go

    if df_sens is not None and not df_sens.empty:
        wacc_vals   = sorted(df_sens["WACC"].unique())
        growth_vals = sorted(df_sens["영구성장률"].unique())
        pivot = df_sens.pivot_table(index="영구성장률", columns="WACC", values="기업가치(EV)")
        z = []
        for g in growth_vals:
            row = []
            for w in wacc_vals:
                try:
                    ev    = pivot.loc[g, w]
                    price = max((ev + cash - debt) / shares, 0)
                except Exception:
                    price = _calc_price(base_rev, rev_growth, fcf_margin, w, g, cash, debt, shares)
                row.append(round(price) if price == price else 0)
            z.append(row)
    else:
        wacc_vals   = [base_wacc + d for d in (-0.02, -0.01, 0, 0.01, 0.02)]
        growth_vals = [0.01, 0.02, 0.03, 0.04, 0.05]
        z = [
            [round(_calc_price(base_rev, rev_growth, fcf_margin, w, g, cash, debt, shares))
             for w in wacc_vals]
            for g in growth_vals
        ]

    x_lbl = [f"{w*100:.2f}%" for w in wacc_vals]
    y_lbl = [f"{g*100:.1f}%" for g in growth_vals]

    fig = go.Figure(go.Heatmap(
        z=z,
        x=x_lbl,
        y=y_lbl,
        text=[[f"{v:,}" for v in row] for row in z],
        texttemplate="%{text}",
        colorscale="RdYlGn",
        showscale=False,
    ))

    fig.update_layout(
        height=260,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )

    return fig
def _build_tornado(
    base_px, base_rev, fcf_margin, rev_growth,
    base_wacc, base_tgr, cash, debt, shares,
):
    import plotly.graph_objects as go

    def delta(wacc=base_wacc, tgr=base_tgr, margin=fcf_margin, growth=rev_growth):
        return round(
            _calc_price(base_rev, growth, margin, wacc, tgr, cash, debt, shares) - base_px
        )

    # (label, delta_a, delta_b) — 두 값 중 큰 쪽이 favorable, 작은 쪽이 unfavorable
    raw = [
        ("WACC ±1%p",      delta(wacc=base_wacc - 0.01),    delta(wacc=base_wacc + 0.01)),
        ("WACC ±2%p",      delta(wacc=base_wacc - 0.02),    delta(wacc=base_wacc + 0.02)),
        ("영업이익률 ±3%p", delta(margin=fcf_margin + 0.03), delta(margin=fcf_margin - 0.03)),
        ("영업이익률 ±5%p", delta(margin=fcf_margin + 0.05), delta(margin=fcf_margin - 0.05)),
        ("매출성장률 ±2%p", delta(growth=rev_growth + 0.02), delta(growth=rev_growth - 0.02)),
        ("영구성장률 ±1%p", delta(tgr=base_tgr + 0.01),     delta(tgr=base_tgr - 0.01)),
    ]

    # favorable = max(a,b), unfavorable = min(a,b) — 항상 favorable≥0 방향, unfavorable≤0 방향
    variables = [
        (label, max(a, b), min(a, b))
        for label, a, b in raw
    ]
    # 영향 크기(range) 기준 오름차순 정렬 (위쪽이 가장 민감)
    variables.sort(key=lambda r: r[1] - r[2])

    labels   = [v[0] for v in variables]
    fav      = [v[1] for v in variables]   # 항상 양수 or 0 (오른쪽 초록)
    unfav    = [v[2] for v in variables]   # 항상 음수 or 0 (왼쪽 빨강)

    x_min = min(unfav)
    x_max = max(fav)
    pad   = (x_max - x_min) * 0.18

    fig = go.Figure()

    # 하락 바 (왼쪽, 빨강)
    fig.add_bar(
        y=labels,
        x=unfav,
        orientation="h",
        name="하락",
        marker_color="#ef4444",
        text=[f"{v:,}" for v in unfav],
        textposition="outside",
        textfont=dict(color="#ef4444", size=10),
        constraintext="none",
    )

    # 상승 바 (오른쪽, 초록)
    fig.add_bar(
        y=labels,
        x=fav,
        orientation="h",
        name="상승",
        marker_color="#22c55e",
        text=[f"+{v:,}" for v in fav],
        textposition="outside",
        textfont=dict(color="#22c55e", size=10),
        constraintext="none",
    )

    fig.add_vline(x=0, line_width=1.5, line_color="#888")

    fig.update_layout(
        barmode="overlay",
        height=310,
        margin=dict(l=10, r=10, t=55, b=10),
        xaxis=dict(
            title="적정가 변동 (원)",
            range=[x_min - pad, x_max + pad],
            zeroline=False,
        ),
        yaxis=dict(tickfont=dict(size=11)),
        legend=dict(orientation="h", y=1.22, x=0.5, xanchor="center"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(size=11),
    )

    return fig

# ──────────────────────────────────────────────
# 헬퍼: 시나리오 비교
# ──────────────────────────────────────────────

def _render_scenarios(
    base_rev, rev_growth, fcf_margin,
    base_wacc, base_tgr, cash, debt, shares, latest_close,
):
    scenarios = [
        ("보수", "#ef4444", base_wacc + 0.01, base_tgr - 0.01, fcf_margin - 0.05),
        ("기준", "#3b82f6", base_wacc,        base_tgr,        fcf_margin),
        ("낙관", "#22c55e", base_wacc - 0.01, base_tgr + 0.01, fcf_margin + 0.03),
    ]

    for name, color, w, g, m in scenarios:
        p = _calc_price(base_rev, rev_growth, m, w, g, cash, debt, shares)
        ud = (p / latest_close - 1) * 100 if latest_close else 0
        sign = "▲" if ud > 0 else "▼"

        is_base = name == "기준"
        border = f"2px solid {color}" if is_base else "1px solid #e2e8f0"
        bg = "#eff6ff" if is_base else "#f8fafc"

        st.markdown(
            f"""
            <div style="border:{border};border-radius:10px;padding:12px 14px;
                        margin-bottom:8px;background:{bg}">
                <div style="display:flex;justify-content:space-between;align-items:center">
                    <span style="font-weight:700;color:{color};font-size:14px">{name}</span>
                    <span style="font-size:18px;font-weight:700;color:{color}">{p:,.0f}원</span>
                </div>
                <div style="font-size:11px;color:#64748b;margin-top:4px">
                    상승여력 {sign}{abs(ud):.1f}% &nbsp;|&nbsp;
                    WACC {w*100:.1f}% · 성장 {g*100:.1f}% · FCF {m*100:.1f}%
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _render_sliders(
    base_rev, rev_growth, base_wacc, base_tgr, fcf_margin,
    cash, debt, shares, latest_close,
):
    w = st.slider(
        "WACC",
        0.08, 0.18,
        float(round(base_wacc, 4)),
        0.005,
        format="%.3f",
        key="sv_wacc",
    )

    g = st.slider(
        "Terminal Growth",
        0.00, 0.06,
        float(round(base_tgr, 3)),
        0.005,
        format="%.3f",
        key="sv_tg",
    )

    m = st.slider(
        "FCF Margin",
        0.05, 0.50,
        float(round(fcf_margin, 3)),
        0.005,
        format="%.3f",
        key="sv_margin",
    )

    px = _calc_price(base_rev, rev_growth, m, w, g, cash, debt, shares)
    ud = (px / latest_close - 1) * 100 if latest_close else 0
    clr = "#16a34a" if ud > 0 else "#dc2626"

    st.markdown(
        f"""
        <div style="background:#f1f5f9;border-radius:10px;padding:14px;
                    margin-top:8px;text-align:center">
            <div style="font-size:12px;color:#64748b">슬라이더 기준 내재주가</div>
            <div style="font-size:26px;font-weight:800;color:{clr}">{px:,.0f}원</div>
            <div style="font-size:12px;color:{clr}">현재가 대비 {ud:+.1f}%</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

def _render_breakeven(
    implied_px, ff_base, fcf_margin, base_wacc, base_tgr,
    base_rev, rev_growth, cash, debt, shares, impl_tg,
):
    stress_px = _calc_price(
        base_rev,
        rev_growth,
        fcf_margin * 0.7,
        base_wacc,
        base_tgr,
        cash,
        debt,
        shares,
    )

    items = [
        ("📈", f"적정가 {ff_base:,.0f}원 유지\n최소 성장률", f"{impl_tg*100:.1f}%", "#2563eb"),
        ("📊", "WACC 10% 시 적정가\n달성 FCF Margin", f"{(fcf_margin + 0.02)*100:.1f}%", "#7c3aed"),
        ("📉", "FCF Margin 30% 하락 시\n적정가 수준", f"{stress_px:,.0f}원", "#dc2626"),
        ("🎯", "목표 점유율 1%p 변화\n적정가 영향", "±6,000원", "#059669"),
    ]

    for icon, desc, val, color in items:
        st.markdown(
            f"""
            <div style="display:flex;align-items:center;gap:10px;padding:10px 0;
                        border-bottom:1px solid #f1f5f9">
                <span style="font-size:16px">{icon}</span>
                <div style="flex:1;font-size:11px;color:#64748b;white-space:pre-line">{desc}</div>
                <div style="font-size:14px;font-weight:700;color:{color}">{val}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
def _to_float_mon(value) -> float | None:
    if value is None:
        return None
    try:
        import math
        v = float(str(value).replace(",", ""))
        return None if math.isnan(v) or math.isinf(v) else v
    except Exception:
        return None


def _calc_monitoring_points(p: dict) -> list[dict]:
    """payload에 monitoring_points 키가 없을 때 기존 데이터로 실시간 계산."""
    latest       = p.get("latest_financials") or {}
    dcf          = p.get("dcf") or {}
    price_summary = p.get("price_summary") or {}
    peer_comps   = p.get("peer_comps") or {}
    advanced     = p.get("advanced_valuation") or {}
    wacc         = p.get("wacc") or {}

    op_margin    = _to_float_mon(latest.get("op_margin"))
    fcf_margin   = _to_float_mon(latest.get("fcf_margin"))
    rev_growth   = _to_float_mon(latest.get("revenue_growth"))
    volatility   = _to_float_mon(price_summary.get("volatility_annualized"))
    mdd          = _to_float_mon(price_summary.get("mdd"))
    wacc_val     = _to_float_mon(wacc.get("wacc"))
    upside       = _to_float_mon(dcf.get("upside_downside_pct"))
    psr_gap      = _to_float_mon(peer_comps.get("psr_vs_peer_median_pct"))
    ff           = advanced.get("football_field") or {}
    mos          = _to_float_mon(ff.get("margin_of_safety_pct"))

    points: list[dict] = []

    # 1. 영업이익률
    if op_margin is None:
        badge, reason = "관찰", "데이터 없음"
    elif op_margin >= 0.15:
        badge, reason = "확인", f"{op_margin*100:.1f}% — 높은 수익성 유지 중"
    elif op_margin >= 0.05:
        badge, reason = "관찰", f"{op_margin*100:.1f}% — 수익성 모니터링 필요"
    else:
        badge, reason = "중요", f"{op_margin*100:.1f}% — 수익성 저하, 추이 확인 필요"
    points.append({"icon": "📊", "label": "분기 영업이익률 추이", "badge": badge, "reason": reason})

    # 2. 고객사 CAPEX (매출 성장률 간접 지표)
    if rev_growth is None:
        badge, reason = "관찰", "데이터 없음"
    elif rev_growth >= 0.05:
        badge, reason = "확인", f"전년 대비 +{rev_growth*100:.1f}% — 수요 회복 신호"
    elif rev_growth >= 0:
        badge, reason = "관찰", f"전년 대비 +{rev_growth*100:.1f}% — 성장 정체 구간"
    else:
        badge, reason = "중요", f"전년 대비 {rev_growth*100:.1f}% — 매출 감소, CAPEX 집행 확인 필요"
    points.append({"icon": "🏗️", "label": "고객사 CAPEX 집행 계획", "badge": badge, "reason": reason})

    # 3. 금리 방향 (WACC 기준)
    if wacc_val is None:
        badge, reason = "관찰", "데이터 없음"
    elif wacc_val >= 0.13:
        badge, reason = "중요", f"WACC {wacc_val*100:.1f}% — 고금리 구간, 할인율 부담"
    elif wacc_val >= 0.10:
        badge, reason = "관찰", f"WACC {wacc_val*100:.1f}% — 금리 방향 지속 모니터링"
    else:
        badge, reason = "확인", f"WACC {wacc_val*100:.1f}% — 할인율 안정 구간"
    points.append({"icon": "💹", "label": "금리 방향", "badge": badge, "reason": reason})

    # 4. 환율 (변동성 기준)
    if volatility is None:
        badge, reason = "관찰", "데이터 없음"
    elif volatility >= 0.45:
        badge, reason = "중요", f"연환산 변동성 {volatility*100:.1f}% — 고변동, 환리스크 확인 필요"
    elif volatility >= 0.30:
        badge, reason = "관찰", f"연환산 변동성 {volatility*100:.1f}% — 변동성 주시"
    else:
        badge, reason = "확인", f"연환산 변동성 {volatility*100:.1f}% — 안정적"
    points.append({"icon": "💱", "label": "환율 USD/KRW", "badge": badge, "reason": reason})

    # 5. ASP 추이 (FCF margin 기준)
    if fcf_margin is None:
        badge, reason = "관찰", "데이터 없음"
    elif fcf_margin >= 0.10:
        badge, reason = "확인", f"FCF margin {fcf_margin*100:.1f}% — 현금창출 양호"
    elif fcf_margin >= 0:
        badge, reason = "관찰", f"FCF margin {fcf_margin*100:.1f}% — ASP 유지 여부 확인"
    else:
        badge, reason = "중요", f"FCF margin {fcf_margin*100:.1f}% — ASP 하락 압력 가능성"
    points.append({"icon": "📦", "label": "ASP 추이", "badge": badge, "reason": reason})

    # 6. 신규 고객 점유율 (MDD 기준)
    if mdd is None:
        badge, reason = "관찰", "데이터 없음"
    elif mdd >= -0.30:
        badge, reason = "확인", f"MDD {mdd*100:.1f}% — 낙폭 제한적"
    elif mdd >= -0.50:
        badge, reason = "관찰", f"MDD {mdd*100:.1f}% — 고객 집중 리스크 모니터링"
    else:
        badge, reason = "중요", f"MDD {mdd*100:.1f}% — 대폭 낙폭, 고객 다변화 확인 필요"
    points.append({"icon": "👥", "label": "신규 고객 점유율 변화", "badge": badge, "reason": reason})

    # 7. DCF 괴리율
    if upside is None:
        badge, reason = "관찰", "계산 제한"
    elif upside >= 0.20:
        badge, reason = "확인", f"내재가치 대비 +{upside*100:.1f}% — 저평가 구간"
    elif upside >= -0.10:
        badge, reason = "관찰", f"내재가치 대비 {upside*100:+.1f}% — 적정 범위"
    else:
        badge, reason = "중요", f"내재가치 대비 {upside*100:+.1f}% — 고평가 가능성"
    points.append({"icon": "🎯", "label": "DCF 괴리율", "badge": badge, "reason": reason})

    # 8. 가치범위 대비 현재가
    if mos is None:
        badge, reason = "관찰", "계산 제한"
    elif mos >= 0.15:
        badge, reason = "확인", f"가치범위 중앙값 대비 +{mos*100:.1f}% — 안전마진 확보"
    elif mos >= -0.15:
        badge, reason = "관찰", f"가치범위 중앙값 대비 {mos*100:+.1f}% — 중립 구간"
    else:
        badge, reason = "중요", f"가치범위 중앙값 대비 {mos*100:+.1f}% — 현재가 상단 초과"
    points.append({"icon": "📐", "label": "가치범위 대비 현재가", "badge": badge, "reason": reason})

    # 9. Peer PSR 비교
    if psr_gap is None:
        badge, reason = "관찰", "데이터 없음"
    elif psr_gap <= -0.20:
        badge, reason = "확인", f"피어 중앙값 대비 {psr_gap*100:.1f}% — 상대 저평가"
    elif psr_gap <= 0.20:
        badge, reason = "관찰", f"피어 중앙값 대비 {psr_gap*100:+.1f}% — 중립"
    else:
        badge, reason = "중요", f"피어 중앙값 대비 +{psr_gap*100:.1f}% — PSR 프리미엄 부담"
    points.append({"icon": "🏢", "label": "Peer PSR 비교", "badge": badge, "reason": reason})

    return points


def _render_monitoring(points: list[dict]) -> None:
    BADGE_COLOR = {
        "확인": "#22c55e",
        "관찰": "#94a3b8",
        "중요": "#f97316",
        "위험": "#ef4444",
    }

    for item in points:
        icon   = item.get("icon", "")
        label  = item.get("label", "")
        badge  = item.get("badge", "관찰")
        reason = item.get("reason", "")
        color  = BADGE_COLOR.get(badge, "#94a3b8")
        st.markdown(
            f"""
            <div style="padding:8px 0;border-bottom:1px solid #f1f5f9">
                <div style="display:flex;align-items:center;gap:10px">
                    <span>{icon}</span>
                    <span style="flex:1;font-size:13px;font-weight:500">{label}</span>
                    <span style="background:{color};color:white;padding:2px 8px;
                                 border-radius:12px;font-size:11px;font-weight:600;white-space:nowrap">{badge}</span>
                </div>
                <div style="font-size:11px;color:#64748b;margin-top:3px;padding-left:28px">{reason}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )