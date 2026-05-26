"""
단독 실행 테스트:
    streamlit run valuation_tab.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


# ──────────────────────────────────────────────────────────
# 포매팅 헬퍼
# ──────────────────────────────────────────────────────────

def _pct(v, digits: int = 1) -> str:
    try:
        return f"{float(v) * 100:.{digits}f}%"
    except Exception:
        return "–"

def _krw_억(v) -> str:
    try:
        return f"{round(float(v) / 1e8):,}억원"
    except Exception:
        return "–"

def _won(v) -> str:
    try:
        return f"{int(round(float(v))):,}원"
    except Exception:
        return "–"

def _tip_label(label: str, tip: str) -> str:
    """라벨 옆에 '!' 뱃지 툴팁을 붙여 반환합니다."""
    return (
        f'<span style="display:inline-flex;align-items:center;gap:4px">'
        f'<span>{label}</span>'
        f'<span title="{tip}" style="'
        f"cursor:help;color:#94a3b8;font-size:10px;"
        f"border:1px solid #cbd5e1;border-radius:50%;"
        f"width:14px;height:14px;"
        f"display:inline-flex;align-items:center;justify-content:center;"
        f'font-weight:700">!</span>'
        f"</span>"
    )


def _score_color(score: float) -> str:
    if score >= 70:
        return "#27ae60"
    if score >= 50:
        return "#f39c12"
    return "#e74c3c"



# ──────────────────────────────────────────────────────────
# 다운로드 헬퍼
# ──────────────────────────────────────────────────────────

def _json_bytes(p: dict, keys: list[str]) -> bytes:
    """payload에서 지정 키만 추출해 JSON bytes로 반환."""
    subset = {k: p[k] for k in keys if k in p}
    return json.dumps(subset, ensure_ascii=False, indent=2).encode("utf-8")


def _safe_float(v, default: float = 0.0) -> float:
    try:
        return float(v)
    except Exception:
        return default


def _to_excel_bytes(sheets: dict[str, list[dict]]) -> bytes:
    """sheets = {"시트명": [{"컬럼": 값, ...}, ...]} → xlsx bytes."""
    import io
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    header_fill = PatternFill("solid", fgColor="17213A")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    alt_fill = PatternFill("solid", fgColor="F8FAFF")
    border_side = Side(style="thin", color="E2E8F0")
    cell_border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)
    center = Alignment(horizontal="center", vertical="center")
    left = Alignment(horizontal="left", vertical="center", wrap_text=True)

    for sheet_name, rows in sheets.items():
        ws = wb.create_sheet(title=str(sheet_name)[:31])
        if not rows:
            ws.append(["데이터 없음"])
            continue

        headers = list(rows[0].keys())
        ws.append(headers)
        for ci, _ in enumerate(headers, 1):
            cell = ws.cell(row=1, column=ci)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = center
            cell.border = cell_border

        for ri, row in enumerate(rows, 2):
            fill = alt_fill if ri % 2 == 0 else None
            for ci, h in enumerate(headers, 1):
                cell = ws.cell(row=ri, column=ci, value=row.get(h, ""))
                cell.border = cell_border
                cell.alignment = left
                if fill:
                    cell.fill = fill

        for ci in range(1, len(headers) + 1):
            col_letter = get_column_letter(ci)
            max_len = max(len(str(ws.cell(r, ci).value or "")) for r in range(1, ws.max_row + 1))
            ws.column_dimensions[col_letter].width = min(max(max_len + 3, 10), 45)
        ws.row_dimensions[1].height = 20
        ws.freeze_panes = "A2"

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _render_download_buttons(p: dict) -> None:
    """밸류에이션 탭 상단 다운로드 버튼."""
    company = p.get("company") or "기업"
    sc = p.get("summary_cards", {})
    av = p.get("advanced_valuation", {})
    dcf = p.get("dcf", {})
    wacc_d = p.get("wacc", {})
    ff = av.get("football_field", {})
    rdcf = av.get("reverse_dcf", {})
    oe = av.get("owner_earnings", {})
    mim = av.get("market_implied_multiples", {}) or p.get("market_implied_multiples", {})
    ms = av.get("market_snapshot", {})
    pc = p.get("peer_comps", {})

    xl_summary = [
        {"항목": "현재가", "값": _won(sc.get("latest_close", {}).get("value") or dcf.get("latest_close"))},
        {"항목": "DCF 적정가", "값": _won(sc.get("implied_price", {}).get("value") or dcf.get("implied_price"))},
        {"항목": "DCF 상승여력", "값": _pct(sc.get("upside_downside_pct", {}).get("value") or dcf.get("upside_downside_pct"), 2)},
        {"항목": "가치범위 하단", "값": _won(ff.get("low_price"))},
        {"항목": "가치범위 중앙값", "값": _won(ff.get("base_price") or sc.get("valuation_range_base_price", {}).get("value"))},
        {"항목": "가치범위 상단", "값": _won(ff.get("high_price"))},
        {"항목": "가치범위 안전마진", "값": _pct(ff.get("margin_of_safety_pct") or sc.get("valuation_range_margin", {}).get("value"), 2)},
        {"항목": "종합 가치평가 점수", "값": f"{_safe_float(av.get('advanced_valuation_score') or sc.get('advanced_valuation_score', {}).get('value')):.2f}점"},
        {"항목": "신뢰도", "값": av.get("confidence_grade_kr", "")},
    ]

    xl_methods = []
    for m in av.get("valuation_methods", []) or []:
        xl_methods.append({
            "방법론": m.get("method_kr", ""),
            "신뢰도": m.get("reliability_kr", ""),
            "하단(원)": round(_safe_float(m.get("low_implied_price"))),
            "기준(원)": round(_safe_float(m.get("base_implied_price"))),
            "상단(원)": round(_safe_float(m.get("high_implied_price"))),
            "현재가대비": _pct(m.get("upside_downside_pct"), 2),
            "판단": m.get("interpretation_kr", "") or m.get("verdict_kr", ""),
            "출처": m.get("source", ""),
        })

    xl_wacc = [
        {"항목": "무위험수익률(Rf)", "값": _pct(wacc_d.get("risk_free_rate"), 2)},
        {"항목": "시장위험프리미엄(MRP)", "값": _pct(wacc_d.get("market_risk_premium"), 2)},
        {"항목": "베타", "값": f"{_safe_float(wacc_d.get('beta')):.2f}"},
        {"항목": "자기자본비용(Ke)", "값": _pct(wacc_d.get("cost_of_equity"), 2)},
        {"항목": "세전부채비용", "값": _pct(wacc_d.get("pre_tax_cost_of_debt"), 2)},
        {"항목": "세후부채비용(Kd)", "값": _pct(wacc_d.get("after_tax_cost_of_debt"), 2)},
        {"항목": "자기자본 비중", "값": _pct(wacc_d.get("equity_weight"), 2)},
        {"항목": "부채 비중", "값": _pct(wacc_d.get("debt_weight"), 2)},
        {"항목": "WACC", "값": _pct(wacc_d.get("wacc") or dcf.get("wacc"), 2)},
    ]

    xl_dcf = [
        {"항목": "기준연도", "값": dcf.get("base_year", "")},
        {"항목": "기준매출(억원)", "값": round(_safe_float(dcf.get("base_revenue")) / 1e8)},
        {"항목": "매출성장률 가정", "값": _pct(dcf.get("assumed_revenue_growth"), 2)},
        {"항목": "영업이익률 가정", "값": _pct(dcf.get("assumed_op_margin"), 2)},
        {"항목": "FCF Margin 가정", "값": _pct(dcf.get("assumed_fcf_margin"), 2)},
        {"항목": "영구성장률", "값": _pct(dcf.get("terminal_growth_rate"), 2)},
        {"항목": "예측연수", "값": dcf.get("projection_years", "")},
        {"항목": "PV FCF(억원)", "값": round(_safe_float(dcf.get("pv_fcf")) / 1e8)},
        {"항목": "PV Terminal(억원)", "값": round(_safe_float(dcf.get("pv_terminal_value")) / 1e8)},
        {"항목": "기업가치 EV(억원)", "값": round(_safe_float(dcf.get("enterprise_value")) / 1e8)},
        {"항목": "현금성자산(억원)", "값": round(_safe_float(dcf.get("cash")) / 1e8)},
        {"항목": "부채 Proxy(억원)", "값": round(_safe_float(dcf.get("debt_proxy_liabilities")) / 1e8)},
        {"항목": "지분가치(억원)", "값": round(_safe_float(dcf.get("equity_value")) / 1e8)},
        {"항목": "발행주식수", "값": int(_safe_float(dcf.get("shares_outstanding")))},
        {"항목": "DCF 내재주가(원)", "값": round(_safe_float(dcf.get("implied_price")))},
    ]

    xl_reverse = [
        {"항목": "현재가(원)", "값": round(_safe_float(rdcf.get("current_price")))},
        {"항목": "시장내재 EV(억원)", "값": round(_safe_float(rdcf.get("market_implied_enterprise_value")) / 1e8)},
        {"항목": "모델 EV(억원)", "값": round(_safe_float(rdcf.get("model_enterprise_value")) / 1e8)},
        {"항목": "시장 vs 모델 EV 괴리율", "값": _pct(rdcf.get("market_vs_model_ev_gap_pct"), 2)},
        {"항목": "요구 FCF Yield", "값": _pct(rdcf.get("required_fcf_yield_on_ev"), 2)},
        {"항목": "역산 영구성장률", "값": _pct(rdcf.get("implied_terminal_growth_rate"), 2)},
        {"항목": "사용 WACC", "값": _pct(rdcf.get("wacc_used"), 2)},
    ]

    xl_owner = [
        {"항목": "오너 이익", "값": round(_safe_float(oe.get("owner_earnings")) / 1e8), "단위": "억원"},
        {"항목": "오너 이익 수익률", "값": _pct(oe.get("owner_earnings_yield"), 2), "단위": ""},
        {"항목": "오너이익 주당가치", "값": round(_safe_float(oe.get("owner_earnings_value_per_share"))), "단위": "원"},
        {"항목": "EPV 주당가치", "값": round(_safe_float(oe.get("epv_price"))), "단위": "원"},
        {"항목": "EPS", "값": round(_safe_float(oe.get("eps"))), "단위": "원"},
        {"항목": "BPS", "값": round(_safe_float(oe.get("bps"))), "단위": "원"},
        {"항목": "Graham Number", "값": round(_safe_float(oe.get("graham_number"))), "단위": "원"},
    ]

    xl_multiples = [
        {"지표": "P/S", "대상기업": f"{_safe_float(sc.get('target_psr', {}).get('value') or pc.get('target_psr')):.2f}x", "피어 중앙값/시장": f"{_safe_float(sc.get('median_psr', {}).get('value') or pc.get('median_psr')):.2f}x"},
        {"지표": "PER", "대상기업": f"{_safe_float(ms.get('per_auto') or mim.get('per_market')):.2f}x", "피어 중앙값/시장": f"{_safe_float(pc.get('median_per')):.2f}x"},
        {"지표": "P/B", "대상기업": f"{_safe_float(ms.get('pbr_auto') or mim.get('pbr_market')):.2f}x", "피어 중앙값/시장": f"{_safe_float(pc.get('median_pbr')):.2f}x"},
        {"지표": "P/FCF", "대상기업": f"{_safe_float(mim.get('p_fcf_market')):.2f}x", "피어 중앙값/시장": f"{_safe_float(pc.get('median_p_fcf')):.2f}x"},
        {"지표": "EV/Sales", "대상기업": f"{_safe_float(mim.get('ev_sales_market')):.2f}x", "피어 중앙값/시장": f"{_safe_float(pc.get('median_ev_sales')):.2f}x"},
        {"지표": "EV/EBIT", "대상기업": f"{_safe_float(mim.get('ev_ebit_market')):.2f}x", "피어 중앙값/시장": f"{_safe_float(pc.get('median_ev_ebit')):.2f}x"},
    ]

    xl_diag = [
        {"진단항목": d.get("진단항목", ""), "상태": d.get("상태", ""), "근거값": str(d.get("근거값", "")), "해석": d.get("해석", "")}
        for d in av.get("valuation_quality_diagnostics", []) or []
    ]

    valuation_xlsx = _to_excel_bytes({
        "밸류에이션요약": xl_summary,
        "방법론별적정가": xl_methods,
        "DCF가정및산출": xl_dcf,
        "WACC구성": xl_wacc,
        "역산DCF": xl_reverse,
        "오너이익EPV": xl_owner,
        "시장내재배수": xl_multiples,
        "품질진단": xl_diag,
    })
    valuation_json = _json_bytes(p, [
        "summary_cards", "dcf", "wacc", "advanced_valuation",
        "valuation_scorecard", "ml_overlay", "peer_comps", "market_implied_multiples",
    ])

    col_title, col_xlsx, col_json = st.columns([5, 1.15, 1.0])
    with col_title:
        st.markdown(
            "<div style='padding-top:6px;font-size:17px;font-weight:700;color:#17213a'>📊 밸류에이션</div>",
            unsafe_allow_html=True,
        )
    with col_xlsx:
        st.download_button(
            label="⬇ 밸류 엑셀",
            data=valuation_xlsx,
            file_name=f"{company}_밸류에이션.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"dl_valuation_xlsx_{company}",
            use_container_width=True,
        )
    with col_json:
        st.download_button(
            label="⬇ JSON",
            data=valuation_json,
            file_name=f"{company}_밸류에이션.json",
            mime="application/json",
            key=f"dl_valuation_json_{company}",
            use_container_width=True,
        )


def _source_footer(sources: list) -> None:
    """탭 하단 데이터 출처 박스. sources = [(파일명, 시트/키, 설명), ...]"""
    rows_html = "".join(
        f"<tr>"
        f"<td style='padding:5px 10px;font-size:11px;color:#475569;font-weight:600'>{f}</td>"
        f"<td style='padding:5px 10px;font-size:11px;color:#6366f1'>{sheet}</td>"
        f"<td style='padding:5px 10px;font-size:11px;color:#64748b'>{desc}</td>"
        f"</tr>"
        for f, sheet, desc in sources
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


# ──────────────────────────────────────────────────────────
# DCF 재계산 헬퍼
# ──────────────────────────────────────────────────────────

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
        rev *= 1 + rev_growth
        pv  += rev * fcf_margin / (1 + wacc) ** t
    tv    = rev * fcf_margin * (1 + tgr) / (wacc - tgr)
    pv_tv = tv / (1 + wacc) ** years
    return max((pv + pv_tv + cash - debt) / shares, 0.0)


# ──────────────────────────────────────────────────────────
# 섹션 1: 상단 KPI 카드
# ──────────────────────────────────────────────────────────

def _render_top_kpi(p: dict) -> None:
    sc   = p.get("summary_cards", {})
    av   = p.get("advanced_valuation", {})
    ff   = av.get("football_field", {})
    dcf  = p.get("dcf", {})

    latest_close  = float(sc.get("latest_close",  {}).get("value", 0) or 0)
    implied_price = float(sc.get("implied_price",  {}).get("value", 0) or 0)
    upside        = float(sc.get("upside_downside_pct", {}).get("value", 0) or 0)
    range_base    = float(sc.get("valuation_range_base_price", {}).get("value", 0) or 0)
    range_margin  = float(sc.get("valuation_range_margin", {}).get("value", 0) or 0)
    adv_score     = float(av.get("advanced_valuation_score", 0) or
                          sc.get("advanced_valuation_score", {}).get("value", 0) or 0)

    upside_color = "#27ae60" if upside >= 0 else "#e74c3c"
    score_color  = _score_color(adv_score)

    # 종합 가치평가 레이블 — football_field 범위 기준
    ff_low  = float(ff.get("low_price",  0) or 0)
    ff_high = float(ff.get("high_price", 0) or 0)
    vsc     = p.get("valuation_scorecard", {})
    ff_label = vsc.get("label_kr", "") or sc.get("valuation_scorecard_label", {}).get("value", "")
    if not ff_label:
        if ff_high > 0 and latest_close < ff_low:
            ff_label = "소폭 저평가"
        elif ff_high > 0 and latest_close > ff_high:
            ff_label = "고평가"
        else:
            ff_label = "적정"

    # 레이블별 색상
    if "저평가" in ff_label:
        lbl_color = "#27ae60"
    elif "고평가" in ff_label:
        lbl_color = "#e74c3c"
    else:
        lbl_color = "#3b82f6"

    margin_color = "#27ae60" if range_margin >= 0 else "#e74c3c"

    # 날짜: price_summary.price_end → 없으면 market_snapshot.fetched_at_kst
    _price_end = (
        p.get("price_summary", {}).get("price_end", "")
        or p.get("advanced_valuation", {}).get("market_snapshot", {}).get("fetched_at_kst", "")
    )
    _date_sub = f"({_price_end} 종가)" if _price_end else "(최근 종가)"

    cols = st.columns(6)
    cards = [
        (_tip_label("현재가",          "최근 거래일 종가 기준 주가입니다."),
         _won(latest_close),  _date_sub,         "#17213a"),
        (_tip_label("DCF 적정가",      "할인현금흐름(DCF) 모델로 산출한 기준 시나리오의 내재 주가입니다."),
         _won(implied_price), "(기준 시나리오)", "#17213a"),
        (_tip_label("상승여력",        "DCF 적정가 대비 현재가의 괴리율입니다. 양수면 저평가, 음수면 고평가를 의미합니다."),
         f"{upside*100:+.1f}%", "(적정가 대비)", upside_color),
        (_tip_label("가치범위 중앙값", "여러 가치평가 방법(DCF·Peer·오너이익 등)의 적정가 범위 중앙값입니다."),
         _won(range_base),    "(가치 범위 기준)", "#17213a"),
        (_tip_label("종합 가치평가",   "Football Field 가치 범위 기준으로 현재 주가의 위치를 판단한 종합 레이블입니다."),
         ff_label,            "(적정가 대비)",   lbl_color),
        (_tip_label("밸류 부담도",     "DCF·Peer·역산DCF 등 복합 지표를 종합해 산출한 밸류에이션 위험 점수입니다. 높을수록 고평가 부담이 큽니다."),
         f"{adv_score:.1f}점", "(위험도 기준)",  score_color),
    ]
    for col, (label, value, sub, color) in zip(cols, cards):
        with col:
            st.markdown(
                f"""
                <div style="background:#f8fafc;border-radius:10px;padding:14px 10px;
                            text-align:center;border:1px solid #e2e8f0;min-height:95px">
                    <div style="font-size:11px;color:#64748b;margin-bottom:4px">{label}</div>
                    <div style="font-size:18px;font-weight:700;color:{color}">{value}</div>
                    <div style="font-size:11px;color:#94a3b8;margin-top:2px">{sub}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


# ──────────────────────────────────────────────────────────
# 섹션 2: Football Field — 현재가 vs 적정가
# 수정: x축 범위를 low~high 전체로 확장, 마커 3개 명확히 표시
# ──────────────────────────────────────────────────────────

def _render_football_field(p: dict) -> None:
    av  = p.get("advanced_valuation", {})
    ff  = av.get("football_field", {})
    sc  = p.get("summary_cards", {})
    dcf = p.get("dcf", {})

    low     = float(ff.get("low_price",  0) or 0)
    base_ff = float(ff.get("base_price", 0) or 0)
    high    = float(ff.get("high_price", 0) or 0)
    curr    = float(ff.get("current_price", 0) or
                    sc.get("latest_close", {}).get("value", 0) or 0)
    dcf_px  = float(sc.get("implied_price", {}).get("value", 0) or
                    dcf.get("implied_price", 0) or 0)
    peer_px = float(sc.get("valuation_range_base_price", {}).get("value", 0) or base_ff)

    if not (low and high and low < high):
        st.info("Football Field 데이터가 없습니다.")
        return

    # 현재가가 범위 밖일 때 축을 확장해 반드시 표시
    all_vals = [v for v in [low, high, curr, dcf_px, peer_px] if v > 0]
    span     = high - low
    pad      = span * 0.15
    x_min    = min(all_vals) - pad
    x_max    = max(all_vals) + pad

    curr_out_left  = curr > 0 and curr < low
    curr_out_right = curr > 0 and curr > high

    fig = go.Figure()

    # 저평가 구간 (low ~ peer_px)
    fig.add_shape(type="rect",
        x0=low, x1=min(peer_px, high), y0=0.15, y1=0.85,
        fillcolor="#dbeafe", line=dict(width=0), layer="below")

    # 적정 구간 (peer_px ~ high)
    if peer_px < high:
        fig.add_shape(type="rect",
            x0=peer_px, x1=high, y0=0.15, y1=0.85,
            fillcolor="#dcfce7", line=dict(width=0), layer="below")

    # 고평가 구간 표시 — 현재가가 오른쪽 밖일 때 범위 밖 영역 음영
    if curr_out_right:
        fig.add_shape(type="rect",
            x0=high, x1=x_max, y0=0.15, y1=0.85,
            fillcolor="#fee2e2", line=dict(width=0), layer="below")
    if curr_out_left:
        fig.add_shape(type="rect",
            x0=x_min, x1=low, y0=0.15, y1=0.85,
            fillcolor="#dcfce7", line=dict(width=0), layer="below")

    # 범위 경계선
    for bx in [low, high]:
        fig.add_shape(type="line",
            x0=bx, x1=bx, y0=0.1, y1=0.9,
            line=dict(color="#cbd5e1", width=1, dash="dot"))

    # 마커: DCF 적정가 / Peer 기준가 / 현재가
    markers = [
        (dcf_px,  "#3b82f6", f"DCF 적정가<br>{_won(dcf_px)}"),
        (peer_px, "#6366f1", f"Peer 기준가<br>{_won(peer_px)}"),
        (curr,    "#ef4444", f"현재가<br>{_won(curr)}"),
    ]
    for x, color, label in markers:
        if x <= 0:
            continue
        fig.add_shape(type="line",
            x0=x, x1=x, y0=0.1, y1=0.9,
            line=dict(color=color, width=2.5))
        fig.add_annotation(
            x=x, y=0.97, text=label,
            showarrow=False, font=dict(size=9, color=color),
            yref="paper", align="center",
            bgcolor="rgba(255,255,255,0.88)",
            borderpad=2,
        )

    # 현재가 범위 이탈 시 화살표 + 안내 문구
    if curr_out_right:
        fig.add_annotation(
            x=x_max * 0.98, y=0.5,
            text=f"◀ 현재가 {_won(curr)}<br>가치범위 상단 초과",
            showarrow=False, font=dict(size=9, color="#ef4444"),
            yref="paper", align="right",
            bgcolor="rgba(255,255,255,0.88)", borderpad=3,
        )
    if curr_out_left:
        fig.add_annotation(
            x=x_min, y=0.5,
            text=f"현재가 {_won(curr)} ▶<br>가치범위 하단 미달",
            showarrow=False, font=dict(size=9, color="#22c55e"),
            yref="paper", align="left",
            bgcolor="rgba(255,255,255,0.88)", borderpad=3,
        )

    # 하단 범위값 레이블
    fig.add_annotation(x=low,  y=-0.2, text=f"하단 {_won(low)}",
        showarrow=False, font=dict(size=9, color="#6b7280"), yref="paper")
    fig.add_annotation(x=high, y=-0.2, text=f"상단 {_won(high)}",
        showarrow=False, font=dict(size=9, color="#6b7280"), yref="paper")

    fig.update_layout(
        height=170,
        margin=dict(l=20, r=20, t=60, b=38),
        xaxis=dict(
            range=[x_min, x_max],
            showgrid=False, zeroline=False, showticklabels=False,
        ),
        yaxis=dict(visible=False, range=[-0.4, 1.15]),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
    )

    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    # 구간 레이블 행 — 현재가 위치에 따라 동적 강조
    c1, c2, c3 = st.columns(3)
    _ul = lambda active: "font-weight:700;text-decoration:underline" if active else "font-weight:600"
    c1.markdown(f'<div style="text-align:center;font-size:12px;color:#3b82f6;{_ul(curr_out_left)}">저평가 구간</div>', unsafe_allow_html=True)
    c2.markdown(f'<div style="text-align:center;font-size:12px;color:#6366f1;{_ul(not curr_out_left and not curr_out_right and curr > 0)}">적정 구간</div>', unsafe_allow_html=True)
    c3.markdown(f'<div style="text-align:center;font-size:12px;color:#ef4444;{_ul(curr_out_right)}">고평가 구간</div>', unsafe_allow_html=True)

    # 현재가 위치 설명 + 안전마진
    mos       = float(ff.get("margin_of_safety_pct", 0) or 0)
    mos_color = "#27ae60" if mos > 0 else "#e74c3c"
    if curr_out_right:
        pos_text = f"⚠️ 현재가({_won(curr)})가 가치 범위 <b>상단({_won(high)})을 초과</b>합니다."
        pos_color = "#fef2f2"
    elif curr_out_left:
        pos_text = f"✅ 현재가({_won(curr)})가 가치 범위 <b>하단({_won(low)}) 미만</b>으로, 매력적인 구간입니다."
        pos_color = "#f0fdf4"
    else:
        pos_text = f"현재가({_won(curr)})가 가치 범위({_won(low)}~{_won(high)}) <b>내</b>에 있습니다."
        pos_color = "#f8faff"

    st.markdown(
        f"""
        <div style="margin-top:8px;padding:10px 14px;border-radius:8px;
                    background:{pos_color};border:1px solid #e2e8f0;font-size:13px">
            {pos_text}&nbsp;&nbsp;
            안전마진: <b style="color:{mos_color}">{mos*100:.1f}%</b>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ──────────────────────────────────────────────────────────
# 섹션 3: 가치평가 방법별 결과 + Peer 비교
# 수정: 해석 컬럼 채우기, 회사명 동적 처리
# ──────────────────────────────────────────────────────────

def _render_methods_table(p: dict) -> None:
    av      = p.get("advanced_valuation", {})
    methods = av.get("valuation_methods", [])
    sc      = p.get("summary_cards", {})
    curr    = float(sc.get("latest_close", {}).get("value", 0) or 0)

    if not methods:
        st.info("가치평가 방법 데이터가 없습니다.")
        return

    col_left, col_right = st.columns([1, 1], gap="large")

    with col_left:
        st.markdown("**가치평가 방법별 결과**")
        rows = []
        for m in methods:
            base_px = float(m.get("base_implied_price", 0) or 0)

            # 해석 — JSON 필드 우선, 없으면 현재가 대비 상승여력으로 자동 판단
            verdict = (
                m.get("verdict_kr", "")
                or m.get("label_kr", "")
                or m.get("interpretation_kr", "")
            )
            if not verdict and curr and base_px:
                gap = (base_px / curr - 1) * 100
                if gap > 15:
                    verdict = "저평가"
                elif gap > 5:
                    verdict = "소폭 저평가"
                elif gap < -15:
                    verdict = "고평가"
                elif gap < -5:
                    verdict = "소폭 고평가"
                else:
                    verdict = "적정"

            rows.append({
                "평가 방법":       m.get("method_kr", ""),
                "적정가 (1주당)":  _won(base_px),
                "해석":            verdict,
            })

        df_m = pd.DataFrame(rows)

        def _color_verdict(val: str):
            if "저평가" in val:
                return "color: #27ae60; font-weight:600"
            if "고평가" in val:
                return "color: #e74c3c; font-weight:600"
            if "적정" in val:
                return "color: #3b82f6"
            return "color: #64748b"

        st.dataframe(
            df_m.style.map(_color_verdict, subset=["해석"]),
            use_container_width=True,
            hide_index=True,
        )

    with col_right:
        st.markdown("**Peer 밸류에이션 비교**")
        _render_peer_multiples_mini(p)


def _render_peer_multiples_mini(p: dict) -> None:
    sc  = p.get("summary_cards", {})
    av  = p.get("advanced_valuation", {})
    mim = p.get("market_implied_multiples", {})
    ms  = av.get("market_snapshot", {})
    pc  = p.get("peer_comps", {})

    # 대상 기업명 동적 처리
    company_name = p.get("company", "") or ms.get("company", "") or "대상기업"

    target_psr = float(sc.get("target_psr", {}).get("value", 0) or 0)
    median_psr = float(sc.get("median_psr", {}).get("value", 0) or 0)
    per_tgt    = float(ms.get("per_auto",  0) or mim.get("per_market",  0) or 0)
    pbr_tgt    = float(ms.get("pbr_auto",  0) or mim.get("pbr_market",  0) or 0)
    median_per = float(pc.get("median_per") or 0)
    median_pbr = float(pc.get("median_pbr") or 0)

    metrics = [
        ("P/S", target_psr, median_psr),
        ("PER", per_tgt,    median_per),
        ("P/B", pbr_tgt,    median_pbr),
    ]

    fig = go.Figure()
    labels = [m[0] for m in metrics]

    fig.add_bar(
        name=company_name,
        y=labels, x=[m[1] for m in metrics],
        orientation="h", marker_color="#3b82f6",
        text=[f"{m[1]:.1f}배" for m in metrics],
        textposition="outside",
    )
    fig.add_bar(
        name="동종 평균",
        y=labels, x=[m[2] for m in metrics],
        orientation="h", marker_color="#cbd5e1",
        text=[f"{m[2]:.1f}배" for m in metrics],
        textposition="outside",
    )

    fig.update_layout(
        barmode="group",
        height=200,
        margin=dict(l=10, r=65, t=30, b=10),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(tickfont=dict(size=12)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", y=1.18, x=0, font=dict(size=11)),
        font=dict(size=11),
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    psr_gap   = (target_psr / median_psr - 1) * 100 if median_psr else 0
    gap_color = "#27ae60" if psr_gap < 0 else "#e74c3c"

    # 해설 텍스트: JSON method_note_kr 우선 → 없으면 데이터 기반으로 동적 생성
    _peer_note = pc.get("method_note_kr", "")
    if not _peer_note:
        per_gap_val = (per_tgt / median_per - 1) * 100 if (per_tgt and median_per) else None
        if per_gap_val is not None and psr_gap:
            if per_gap_val <= 0 and psr_gap > 0:
                _peer_note = f"PER 기준 부담은 제한적이나 P/S 기준 프리미엄({psr_gap:+.1f}%)이 존재합니다."
            elif per_gap_val > 0 and psr_gap > 0:
                _peer_note = f"PER·P/S 모두 동종 평균 대비 프리미엄 구간입니다."
            elif per_gap_val <= 0 and psr_gap <= 0:
                _peer_note = f"PER·P/S 모두 동종 평균 대비 할인 구간입니다."
            else:
                _peer_note = f"PER 부담({per_gap_val:+.1f}%) 대비 P/S는 낮은 수준입니다."
        else:
            _peer_note = "Peer 멀티플 데이터를 확인 중입니다."

    st.markdown(
        f"""
        <div style="font-size:12px;padding:8px 12px;background:#f8faff;
                    border-radius:8px;border:1px solid #e2e8f0">
            {_peer_note}
            &nbsp; P/S 갭: <b style="color:{gap_color}">{psr_gap:+.1f}%</b>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ──────────────────────────────────────────────────────────
# 섹션 4: 역산 DCF + 민감도 시나리오
# ──────────────────────────────────────────────────────────

def _render_reverse_dcf_and_sensitivity(p: dict) -> None:
    av   = p.get("advanced_valuation", {})
    rdcf = av.get("reverse_dcf", {})
    sc   = p.get("summary_cards", {})
    dcf  = p.get("dcf", {})

    col_rdcf, col_sens = st.columns([1, 1], gap="large")

    # ── 역산 DCF ──────────────────────────────────
    with col_rdcf:
        st.markdown("**역산 DCF**")
        impl_tg    = float(
            rdcf.get("implied_terminal_growth_rate")
            or sc.get("reverse_dcf_growth", {}).get("value")
            or 0
        )
        model_grow = float(dcf.get("terminal_growth_rate") or 0)
        interp     = rdcf.get("interpretation_kr", "")

        st.markdown(
            f"""
            <div style="border:1px solid #e2e8f0;border-radius:10px;
                        padding:16px;background:#fff;min-height:140px">
                <div style="font-size:12px;color:#64748b;margin-bottom:6px">
                    현재 주가에 내재된 성장률
                </div>
                <div style="font-size:34px;font-weight:700;color:#3b82f6">
                    {impl_tg*100:.1f}%
                </div>
                <div style="font-size:12px;color:#94a3b8;margin-top:4px">
                    기준 성장률 가정 <b>{model_grow*100:.1f}%</b>
                </div>
                <div style="font-size:12px;color:#64748b;margin-top:8px">
                    {interp or "현재 주가가 요구하는 FCF yield와 영구성장률을 역산해 DCF 가정의 현실성을 점검합니다."}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ── 민감도 시나리오 ───────────────────────────
    with col_sens:
        st.markdown("**민감도 요약 (DCF 기준)**")

        latest     = float(dcf.get("latest_close", 0) or sc.get("latest_close", {}).get("value", 0) or 0)
        base_wacc  = float(dcf.get("wacc") or 0)
        base_tgr   = float(dcf.get("terminal_growth_rate") or 0)
        base_rev   = float(dcf.get("base_revenue", 0) or 0)
        fcf_margin = float(dcf.get("assumed_fcf_margin") or 0)
        rev_growth = float(dcf.get("assumed_revenue_growth") or 0)
        cash       = float(dcf.get("cash", 0) or 0)
        debt       = float(dcf.get("debt_proxy_liabilities", 0) or 0)
        shares     = float(dcf.get("shares_outstanding", 1) or 1)

        # 기준 적정가: JSON 사전계산값 (Excel 로직과 완전 일치)
        base_implied = float(
            dcf.get("implied_price")
            or sc.get("implied_price", {}).get("value", 0)
            or 0
        )

        # 민감도 델타: JSON sensitivity_scenarios 우선 → 없으면 기본값
        _sens = p.get("sensitivity_scenarios", {})
        _cons = _sens.get("conservative", {})
        _opti = _sens.get("optimistic",   {})
        _dw_c = float(_cons.get("wacc_delta",       0.01))
        _dg_c = float(_cons.get("tgr_delta",       -0.01))
        _dm_c = float(_cons.get("fcf_margin_delta", -0.05))
        _dw_o = float(_opti.get("wacc_delta",       -0.01))
        _dg_o = float(_opti.get("tgr_delta",         0.01))
        _dm_o = float(_opti.get("fcf_margin_delta",  0.03))

        # 보수/낙관은 기준 대비 _calc_price 델타로 추정
        # (_calc_price는 Excel과 절대값이 다르지만 델타 방향은 유효)
        base_calc  = _calc_price(base_rev, rev_growth, fcf_margin,        base_wacc,        base_tgr,        cash, debt, shares)
        cons_calc  = _calc_price(base_rev, rev_growth, fcf_margin + _dm_c, base_wacc + _dw_c, base_tgr + _dg_c, cash, debt, shares)
        opti_calc  = _calc_price(base_rev, rev_growth, fcf_margin + _dm_o, base_wacc + _dw_o, base_tgr + _dg_o, cash, debt, shares)

        # 기준 재계산값이 0이 아닐 때만 델타 적용, 아니면 그냥 재계산값 표시
        if base_calc > 0 and base_implied > 0:
            cons_px = base_implied + (cons_calc - base_calc)
            opti_px = base_implied + (opti_calc - base_calc)
        else:
            cons_px = cons_calc
            opti_px = opti_calc

        scenarios = [
            ("보수", "#ef4444", base_wacc + _dw_c, base_tgr + _dg_c, fcf_margin + _dm_c, cons_px),
            ("기준", "#3b82f6", base_wacc,          base_tgr,          fcf_margin,          base_implied),
            ("낙관", "#22c55e", base_wacc + _dw_o,  base_tgr + _dg_o,  fcf_margin + _dm_o,  opti_px),
        ]

        for name, color, w, g, m, px in scenarios:
            ud     = (px / latest - 1) * 100 if (latest and px and px == px) else 0
            sign   = "▲" if ud > 0 else "▼"
            border = "2px solid " + color if name == "기준" else "1px solid #e2e8f0"
            bg     = "#eff6ff" if name == "기준" else "#f8fafc"
            note   = "JSON 기준값" if name == "기준" else f"기준 대비 {px - base_implied:+,.0f}원"
            st.markdown(
                f"""<div style="border:{border};border-radius:10px;padding:10px 14px;
                            margin-bottom:8px;background:{bg}">
                    <div style="display:flex;justify-content:space-between;align-items:center">
                        <span style="font-weight:700;color:{color};font-size:13px">{name}</span>
                        <span style="font-size:17px;font-weight:700;color:{color}">{_won(px)}</span>
                    </div>
                    <div style="font-size:11px;color:#64748b;margin-top:3px">
                        상승여력 {sign}{abs(ud):.1f}%&nbsp;|&nbsp;WACC {w*100:.1f}%·성장 {g*100:.1f}%·FCF {m*100:.1f}%
                        &nbsp;<span style="color:#94a3b8">({note})</span>
                    </div>
                </div>""",
                unsafe_allow_html=True,
            )


# ──────────────────────────────────────────────────────────
# 섹션 5: WACC 구성 + FCF 추정 테이블
# ──────────────────────────────────────────────────────────

def _render_wacc_and_fcf(p: dict) -> None:
    wacc_d   = p.get("wacc", {})
    dcf      = p.get("dcf", {})
    fcf_proj = p.get("chart_series", {}).get("fcf_projection", [])

    col_wacc, col_fcf = st.columns([1, 1.2], gap="large")

    with col_wacc:
        st.markdown("**WACC 구성**")
        wacc_items = [
            (_tip_label("WACC",              "가중평균자본비용. 자기자본비용과 타인자본비용을 비중에 따라 가중평균한 할인율입니다."),
             wacc_d.get("wacc"),                   "percent"),
            (_tip_label("자기자본비용",       "CAPM 기준. 무위험수익률 + 베타 × 시장위험프리미엄으로 산출합니다."),
             wacc_d.get("cost_of_equity"),         "percent"),
            (_tip_label("타인자본비용(세후)", "차입금 이자율에 (1 - 법인세율)을 곱한 세후 부채비용입니다."),
             wacc_d.get("after_tax_cost_of_debt"), "percent"),
            (_tip_label("베타",              "시장 대비 주가 변동성. 1보다 크면 시장보다 더 크게 움직이는 고위험 주식입니다."),
             wacc_d.get("beta"),                   "num"),
            (_tip_label("무위험수익률",      "국채 수익률 등 리스크 없이 얻을 수 있는 기준 수익률입니다."),
             wacc_d.get("risk_free_rate"),         "percent"),
            (_tip_label("자기자본 비중",     "총자본(자기자본 + 부채) 중 자기자본이 차지하는 비율입니다."),
             wacc_d.get("equity_weight"),          "percent"),
            (_tip_label("타인자본 비중",     "총자본(자기자본 + 부채) 중 부채가 차지하는 비율입니다."),
             wacc_d.get("debt_weight"),            "percent"),
        ]
        for label, val, fmt in wacc_items:
            if val is None:
                continue
            try:
                v = float(val)
            except Exception:
                continue
            display = f"{v*100:.2f}%" if fmt == "percent" else f"{v:.2f}"
            st.markdown(
                f"""
                <div style="display:flex;justify-content:space-between;
                            padding:5px 0;border-bottom:1px solid #f1f5f9;font-size:13px">
                    <span style="color:#64748b">{label}</span>
                    <span style="font-weight:600;color:#17213a">{display}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("**DCF 주요 가정**")
        for label, val in [
            (_tip_label("매출 성장률 가정",  "DCF 모델에서 가정한 연간 매출 성장률입니다."),
             dcf.get("assumed_revenue_growth")),
            (_tip_label("영업이익률 가정",   "DCF 모델에서 사용한 EBIT 기준 영업이익률 가정치입니다."),
             dcf.get("assumed_op_margin")),
            (_tip_label("FCF Margin 가정",   "매출액 대비 잉여현금흐름(FCF) 비율 가정치입니다. 현금창출 효율을 나타냅니다."),
             dcf.get("assumed_fcf_margin")),
            (_tip_label("영구성장률 (TGR)", "5년 이후 영구적으로 성장한다고 가정하는 터미널 성장률(Terminal Growth Rate)입니다."),
             dcf.get("terminal_growth_rate")),
        ]:
            if val is None:
                continue
            st.markdown(
                f"""
                <div style="display:flex;justify-content:space-between;
                            padding:5px 0;border-bottom:1px solid #f1f5f9;font-size:13px">
                    <span style="color:#64748b">{label}</span>
                    <span style="font-weight:600;color:#17213a">{_pct(val)}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with col_fcf:
        st.markdown("**FCF 추정 (5개년)**")
        if fcf_proj:
            df_fcf = pd.DataFrame(fcf_proj)
            disp   = df_fcf.copy()
            for c in ["revenue", "fcf", "pv_fcf"]:
                if c in disp.columns:
                    disp[c] = disp[c].apply(lambda x: f"{round(float(x)/1e8):,}억원")
            col_map = {"year": "연도", "revenue": "추정 매출액",
                       "fcf": "추정 FCF", "pv_fcf": "FCF 현재가치"}
            disp = disp[[c for c in col_map if c in disp.columns]]
            disp.rename(columns=col_map, inplace=True)
            st.dataframe(disp, use_container_width=True, hide_index=True)
        else:
            st.info("FCF 추정 데이터가 없습니다.")

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("**DCF 기업가치 구성**")
        for label, val in [
            (_tip_label("PV (FCF 5년)",         "향후 5년간 잉여현금흐름(FCF)을 WACC로 할인한 현재가치 합계입니다."),
             dcf.get("pv_fcf")),
            (_tip_label("PV (Terminal Value)",   "5년 이후 영구 현금흐름을 고든 성장 모형으로 산출한 터미널 가치의 현재가치입니다."),
             dcf.get("pv_terminal_value")),
            (_tip_label("DCF 기업가치 (EV)",    "PV(FCF) + PV(Terminal Value)의 합으로 산출한 기업 전체 가치입니다."),
             dcf.get("enterprise_value")),
            (_tip_label("현금 (+)",             "현금 및 현금성 자산. EV에 가산해 지분가치를 산출합니다."),
             dcf.get("cash")),
            (_tip_label("부채 Proxy (-)",       "금융부채 또는 총부채 프록시. EV에서 차감해 지분가치를 산출합니다."),
             dcf.get("debt_proxy_liabilities")),
            (_tip_label("DCF 지분가치",         "EV + 현금 - 부채로 산출한 주주에게 귀속되는 가치입니다."),
             dcf.get("equity_value")),
            (_tip_label("DCF 내재주가",         "DCF 지분가치를 발행주식수로 나눈 주당 내재가치입니다."),
             dcf.get("implied_price")),
        ]:
            if val is None:
                continue
            try:
                v = float(val)
            except Exception:
                continue
            is_share = "주가" in label
            display  = _won(v) if is_share else _krw_억(v)
            weight   = "700" if ("지분가치" in label or "내재주가" in label) else "400"
            st.markdown(
                f"""
                <div style="display:flex;justify-content:space-between;
                            padding:5px 0;border-bottom:1px solid #f1f5f9;font-size:13px">
                    <span style="color:#64748b">{label}</span>
                    <span style="font-weight:{weight};color:#17213a">{display}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )


# ──────────────────────────────────────────────────────────
# 섹션 6: 오너이익 · EPV · Graham Number (expander)
# ──────────────────────────────────────────────────────────

def _render_owner_earnings(p: dict) -> None:
    av = p.get("advanced_valuation", {})
    oe = av.get("owner_earnings", {})
    sc = p.get("summary_cards", {})

    oe_price = float(
        oe.get("owner_earnings_value_per_share")
        or sc.get("owner_earnings_price", {}).get("value", 0)
        or 0
    )
    epv    = float(oe.get("epv_price",     0) or 0)
    graham = float(oe.get("graham_number", 0) or 0)
    eps    = float(oe.get("eps",           0) or 0)
    note   = oe.get("method_note_kr", "")

    _oe_items = [
        (_tip_label("오너이익 주당가치", "순이익 + 감가상각 - 유지보수 설비투자로 산출한 버핏식 오너이익을 주당으로 환산한 가치입니다."),
         _won(oe_price)),
        (_tip_label("EPV 주당가치",      "현재 이익이 영구적으로 지속된다고 가정할 때의 수익가치(Earnings Power Value)입니다."),
         _won(epv)),
        (_tip_label("Graham Number",     "√(22.5 × EPS × BPS) 공식으로 산출한 그레이엄의 보수적 적정가 기준입니다."),
         _won(graham)),
        (_tip_label("EPS",               "주당순이익(Earnings Per Share). 당기순이익을 발행주식수로 나눈 값입니다."),
         _won(eps)),
    ]
    cols = st.columns(4)
    for col, (label, val) in zip(cols, _oe_items):
        with col:
            st.markdown(
                f"""
                <div style="background:#f8fafc;border-radius:8px;padding:12px 10px;
                            border:1px solid #e2e8f0;text-align:center">
                    <div style="font-size:11px;color:#64748b;margin-bottom:4px">{label}</div>
                    <div style="font-size:16px;font-weight:700;color:#17213a">{val}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    if note:
        st.caption(note)


# ──────────────────────────────────────────────────────────
# 섹션 7: 투자판단 해석 + 종합점수
# 수정: 판단 텍스트를 JSON 데이터 기준으로 정확하게 생성
# ──────────────────────────────────────────────────────────

def _render_investment_verdict(p: dict) -> None:
    """
    투자자가 바로 이해할 수 있도록 점수 나열 대신
    DCF·Peer·밸류 부담을 문장형 해석으로 요약합니다.
    """
    av  = p.get("advanced_valuation", {})
    vsc = p.get("valuation_scorecard", {})
    ml  = p.get("ml_overlay", {})
    sc  = p.get("summary_cards", {})
    dcf = p.get("dcf", {})
    ff  = av.get("football_field", {})
    pc  = p.get("peer_comps", {})
    ms  = av.get("market_snapshot", {})
    mim = p.get("market_implied_multiples", {})

    latest = float(
        sc.get("latest_close", {}).get("value", 0)
        or dcf.get("latest_close", 0)
        or ff.get("current_price", 0)
        or 0
    )
    implied = float(
        sc.get("implied_price", {}).get("value", 0)
        or dcf.get("implied_price", 0)
        or 0
    )
    upside = float(
        sc.get("upside_downside_pct", {}).get("value", 0)
        or dcf.get("upside_downside_pct", 0)
        or ((implied / latest - 1) if latest and implied else 0)
    )

    target_psr = float(sc.get("target_psr", {}).get("value", 0) or pc.get("target_psr", 0) or 0)
    median_psr = float(sc.get("median_psr", {}).get("value", 0) or pc.get("median_psr", 0) or 0)
    psr_gap = (target_psr / median_psr - 1) * 100 if target_psr and median_psr else None

    per_tgt = float(ms.get("per_auto", 0) or mim.get("per_market", 0) or 0)
    median_per = float(pc.get("median_per", 0) or 0)
    per_gap = (per_tgt / median_per - 1) * 100 if per_tgt and median_per else None

    ff_low = float(ff.get("low_price", 0) or 0)
    ff_high = float(ff.get("high_price", 0) or 0)
    vsc_label = vsc.get("label_kr", "") or sc.get("valuation_scorecard_label", {}).get("value", "")
    narrative = vsc.get("narrative_kr", "")

    adv_score = float(av.get("advanced_valuation_score", 0) or sc.get("advanced_valuation_score", {}).get("value", 0) or 0)
    scorecard_score = float(vsc.get("score", 0) or sc.get("valuation_scorecard", {}).get("value", 0) or 0)
    ml_score = float(ml.get("composite_score", 0) or sc.get("ml_composite_score", {}).get("value", 0) or 0)

    # 핵심 판단 라벨
    if vsc_label:
        final_label = vsc_label
    elif ff_low and ff_high and latest:
        if latest < ff_low:
            final_label = "소폭 저평가"
        elif latest > ff_high:
            final_label = "고평가"
        else:
            final_label = "적정"
    elif upside > 0.15:
        final_label = "저평가"
    elif upside > 0.03:
        final_label = "소폭 저평가"
    elif upside < -0.15:
        final_label = "고평가"
    elif upside < -0.03:
        final_label = "소폭 고평가"
    else:
        final_label = "적정"

    if "저평가" in final_label:
        label_color = "#16a34a"
        label_bg = "#ecfdf3"
        label_border = "#bbf7d0"
    elif "고평가" in final_label:
        label_color = "#dc2626"
        label_bg = "#fef2f2"
        label_border = "#fecaca"
    else:
        label_color = "#2563eb"
        label_bg = "#eff6ff"
        label_border = "#bfdbfe"

    # 투자자용 해석 문장 생성
    bullets: list[str] = []

    if implied and latest:
        if upside >= 0:
            bullets.append(f"DCF 기준 적정가는 {_won(implied)}으로, 현재가 대비 약 {upside*100:.1f}% 상승여력이 있습니다.")
        else:
            bullets.append(f"DCF 기준 적정가는 {_won(implied)}으로, 현재가 대비 약 {abs(upside)*100:.1f}% 낮아 가격 부담이 있습니다.")

    if per_gap is not None:
        if per_gap <= -5:
            bullets.append(f"PER 기준으로는 동종기업 평균보다 약 {abs(per_gap):.1f}% 낮아 과도한 고평가로 보기는 어렵습니다.")
        elif per_gap >= 5:
            bullets.append(f"PER 기준으로는 동종기업 평균보다 약 {per_gap:.1f}% 높아 이익 대비 밸류 부담이 있습니다.")
        else:
            bullets.append("PER 기준으로는 동종기업 평균과 비슷한 수준입니다.")

    if psr_gap is not None:
        if psr_gap >= 10:
            bullets.append(f"P/S 기준으로는 동종기업 평균보다 약 {psr_gap:.1f}% 높아 매출 성장 둔화 시 부담이 커질 수 있습니다.")
        elif psr_gap <= -10:
            bullets.append(f"P/S 기준으로는 동종기업 평균보다 약 {abs(psr_gap):.1f}% 낮아 매출 대비 가격 부담은 제한적입니다.")
        else:
            bullets.append("P/S 기준으로는 동종기업 평균과 큰 차이가 없습니다.")

    if ff_low and ff_high and latest:
        bullets.append(f"가치 범위({_won(ff_low)}~{_won(ff_high)}) 기준으로 현재 주가는 '{final_label}' 구간에 있습니다.")

    if not bullets:
        bullets.append(narrative or "현재 주가는 내재가치와 상대가치를 함께 확인하며 판단할 필요가 있습니다.")

    # 종합 한 줄 결론
    if narrative:
        summary_text = narrative
    elif "저평가" in final_label:
        summary_text = f"종합 해석: 실적 유지 시 정당화 가능한 {final_label} 구간"
    elif "고평가" in final_label:
        summary_text = f"종합 해석: 현재 가격은 부담이 있는 {final_label} 구간"
    else:
        summary_text = "종합 해석: 현재 주가는 적정가와 크게 벌어지지 않은 중립 구간"

    bullet_html = "".join(
        f"""
        <li style="display:flex;gap:8px;margin:7px 0;line-height:1.55;">
            <span style="color:#2563eb;font-size:14px;line-height:1.55;">•</span>
            <span>{item}</span>
        </li>
        """
        for item in bullets[:5]
    )

    st.markdown(
        f"""
        <ul style="list-style:none;padding:0;margin:0;color:#334155;font-size:13px;">
            {bullet_html}
        </ul>
        """,
        unsafe_allow_html=True,
    )


# ──────────────────────────────────────────────────────────
# 메인 렌더 함수
# ──────────────────────────────────────────────────────────

def render_valuation_tab(p: dict) -> None:
    """
    밸류에이션 탭 전체 렌더링.

    Parameters
    ----------
    p : dict
        *_dashboard_payload.json 을 json.load() 한 딕셔너리
    """
    _render_download_buttons(p)

    st.markdown("<div style='margin-top:12px'></div>", unsafe_allow_html=True)
    _render_top_kpi(p)

    st.markdown("<div style='margin-top:16px'></div>", unsafe_allow_html=True)
    st.markdown("### 현재가 vs 적정가 (가치 범위)")
    _render_football_field(p)

    st.divider()

    st.markdown("### 가치평가 방법별 결과")
    _render_methods_table(p)

    st.divider()

    st.markdown("### 역산 DCF  &  민감도 요약")
    _render_reverse_dcf_and_sensitivity(p)

    st.divider()

    with st.expander("💡 오너 이익 · EPV · Graham Number", expanded=False):
        _render_owner_earnings(p)

    st.divider()

    st.markdown("### 투자판단 해석")
    _render_investment_verdict(p)

    _source_footer([
        ("*_dashboard_payload.json", "dcf", "WACC·내재주가·매출/FCF 가정값"),
        ("*_dashboard_payload.json", "advanced_valuation.football_field", "가치범위 보수/기준/낙관 시나리오"),
        ("*_dashboard_payload.json", "advanced_valuation.valuation_methods", "DCF·P/S·P/B·PER·EV 멀티플별 적정가"),
        ("*_dashboard_payload.json", "advanced_valuation.reverse_dcf", "역산 DCF 내재 영구성장률"),
        ("*_dashboard_payload.json", "advanced_valuation.owner_earnings", "오너이익·EPV·Graham Number"),
        ("*_dashboard_payload.json", "wacc", "WACC 구성요소 및 자본구조 가정"),
        ("*_valuation_workbook.xlsx", "09_DCF_가치평가", "DCF 모델 원천"),
        ("*_valuation_workbook.xlsx", "10_피어비교", "Peer 멀티플 비교 원천"),
    ])


# ──────────────────────────────────────────────────────────
# 단독 실행 테스트
# ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    st.set_page_config(page_title="밸류에이션 탭 테스트", layout="wide")
    st.title("밸류에이션 탭 — 단독 테스트")

    uploaded = st.sidebar.file_uploader("dashboard_payload.json 업로드", type="json")
    _matches = sorted(Path(__file__).parent.glob("*_dashboard_payload.json"))
    default_path = _matches[0] if _matches else None

    if uploaded:
        payload = json.load(uploaded)
        st.sidebar.success(f"로드 완료: {uploaded.name}")
    elif default_path and default_path.exists():
        with open(default_path, encoding="utf-8") as f:
            payload = json.load(f)
        st.sidebar.info(f"기본 파일 사용: {default_path.name}")
    else:
        st.warning("JSON 파일을 사이드바에서 업로드하거나, 같은 폴더에 *_dashboard_payload.json 파일을 두세요.")
        st.stop()

    render_valuation_tab(payload)