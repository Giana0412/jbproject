"""
risk_tab.py
리스크 탭 – JSON payload 기반 시각적 리스크 분석 구현
이미지(리스크.png) 레이아웃 기준

섹션 구성:
  1. 상단 6개 KPI 카드 (종합 리스크 수준, 하방 압력, 고객 집중 리스크, 업황 민감도, 재무 방어력, 모니터링 우선순위)
  2. 리스크 히트맵 (발생가능성 × 영향도) + 핵심 리스크 설명
  3. 다운사이드 시나리오 분석 + 리스크 노출도 구성 도넛차트
  4. 방어 요인 / 완충 장치
  5. 모니터링 체크리스트 + 이벤트 캘린더
"""

from __future__ import annotations

import math
import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


# ──────────────────────────────────────────────
# 헬퍼 함수
# ──────────────────────────────────────────────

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


def _score_color(score: float) -> str:
    if score >= 70:
        return "#22c55e"
    if score >= 40:
        return "#f59e0b"
    return "#ef4444"


def _risk_level(vol: float, mdd: float) -> tuple[str, str, str]:
    """변동성·MDD 기반 종합 리스크 수준 판단"""
    if vol > 0.55 or mdd < -0.65:
        return "높음", "#ef4444", "⚠"
    if vol > 0.35 or mdd < -0.45:
        return "보통", "#f59e0b", "⬡"
    return "낮음", "#22c55e", "✓"


def _safe_float(v, default: float = 0.0) -> float:
    try:
        if v is None:
            return default
        return float(v)
    except Exception:
        return default


def _clamp(v: float, lo: float = 1.0, hi: float = 3.0) -> float:
    return max(lo, min(hi, v))


def _summary_value(p: dict, key: str, default=None):
    card = p.get("summary_cards", {}).get(key, {})
    if isinstance(card, dict):
        return card.get("value", default)
    return default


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


def _risk_profile(p: dict) -> dict:
    """
    기업별 risk_profile이 JSON에 있으면 그 값을 우선 사용하고,
    없으면 payload의 재무/주가/DCF/WACC 데이터로 리스크 컨텐츠를 자동 생성합니다.
    """
    rp = p.get("risk_profile") or {}
    auto = _auto_risk_profile(p)

    # JSON에 일부만 들어와도 누락 섹션은 자동 생성값으로 보완
    merged = dict(auto)
    for key, value in rp.items():
        if value not in (None, "", []):
            merged[key] = value
    return merged


def _auto_risk_profile(p: dict) -> dict:
    company = p.get("company", "해당 기업")
    peer_group = _summary_value(p, "reference_peer_group", "비교군")

    ps = p.get("price_summary", {})
    lf = p.get("latest_financials", {})
    dcf = p.get("dcf", {})
    wacc = p.get("wacc", {})

    vol = _safe_float(ps.get("volatility_annualized"))
    mdd = _safe_float(ps.get("mdd"))
    beta = _safe_float(wacc.get("beta"), 1.0)
    wacc_rate = _safe_float(wacc.get("wacc"))
    upside = _safe_float(dcf.get("upside_downside_pct"))
    rev_g = _safe_float(lf.get("revenue_growth"))
    op_g = _safe_float(lf.get("op_growth"))
    op_m = _safe_float(lf.get("op_margin"))
    fcf_m = _safe_float(lf.get("fcf_margin"))
    debt_r = _safe_float(lf.get("debt_ratio"))
    cfo_m = _safe_float(lf.get("cfo_margin"))
    capex_sales = _safe_float(lf.get("capex_to_sales"))
    psr_gap = _safe_float(_summary_value(p, "psr_gap", 0))
    market_fcf_yield = _safe_float(_summary_value(p, "market_fcf_yield", 0))

    risks = []

    if beta >= 1.5:
        risks.append({"name": "시장 민감도 확대", "prob": _clamp(1.2 + beta * 0.75), "impact": 2.6, "color": "#ef4444", "size": 22})
    elif beta >= 1.1:
        risks.append({"name": "시장 민감도", "prob": 2.0, "impact": 2.2, "color": "#f97316", "size": 18})

    if vol >= 0.45 or mdd <= -0.45:
        risks.append({"name": "주가 변동성 및 하방폭", "prob": _clamp(1.0 + vol * 3.2), "impact": _clamp(1.2 + abs(mdd) * 2.5), "color": "#ef4444", "size": 22})

    if upside <= -0.35:
        risks.append({"name": "DCF 기준 하방 압력", "prob": _clamp(1.5 + abs(upside) * 1.5), "impact": _clamp(1.6 + abs(upside) * 1.7), "color": "#ef4444", "size": 21})
    elif upside < 0:
        risks.append({"name": "밸류에이션 부담", "prob": 2.0, "impact": 2.0, "color": "#f59e0b", "size": 17})

    if wacc_rate >= 0.12:
        risks.append({"name": "할인율 부담", "prob": _clamp(1.3 + wacc_rate * 8), "impact": 2.3, "color": "#f97316", "size": 18})

    if rev_g < 0:
        risks.append({"name": "매출 성장 둔화", "prob": _clamp(1.8 + abs(rev_g) * 4), "impact": 2.4, "color": "#f97316", "size": 18})
    elif rev_g > 0.2 and op_g < rev_g:
        risks.append({"name": "성장 대비 수익성 민감도", "prob": 1.8, "impact": 1.9, "color": "#f59e0b", "size": 15})

    if fcf_m < 0.05 or cfo_m < 0.08:
        risks.append({"name": "현금흐름 방어력 약화", "prob": 2.3, "impact": 2.4, "color": "#ef4444", "size": 19})

    if debt_r > 1.0:
        risks.append({"name": "재무 레버리지 부담", "prob": _clamp(1.3 + debt_r), "impact": 2.5, "color": "#ef4444", "size": 19})
    elif debt_r > 0.5:
        risks.append({"name": "부채비율 관리 필요", "prob": 1.8, "impact": 1.8, "color": "#f59e0b", "size": 15})

    if capex_sales > 0.12:
        risks.append({"name": "CAPEX 집행 부담", "prob": _clamp(1.2 + capex_sales * 8), "impact": 2.1, "color": "#3b82f6", "size": 16})

    if not risks:
        risks.append({"name": "실적 변동성 점검", "prob": 1.6, "impact": 1.7, "color": "#3b82f6", "size": 15})

    risks = sorted(risks, key=lambda x: x["prob"] * x["impact"], reverse=True)[:7]

    core_items = []
    if beta >= 1.5:
        core_items.append({"icon": "📈", "color": "#ef4444", "text": f"베타가 {beta:.2f}로 높아 시장 변동성 확대 시 주가 민감도가 커질 수 있습니다."})
    if vol >= 0.45 or mdd <= -0.45:
        core_items.append({"icon": "📉", "color": "#ef4444", "text": f"연환산 변동성 {_pct(vol)} 및 MDD {_pct(mdd)}를 감안하면 단기 하방 변동성 관리가 필요합니다."})
    if upside < 0:
        core_items.append({"icon": "💸", "color": "#f97316", "text": f"DCF 내재가 기준 현재가 대비 괴리율이 {_pct(upside)}로 나타나 밸류에이션 하방 압력을 점검해야 합니다."})
    if wacc_rate >= 0.12:
        core_items.append({"icon": "🧮", "color": "#f59e0b", "text": f"WACC가 {_pct(wacc_rate)} 수준이라 할인율 변화에 따른 적정가 민감도가 큽니다."})
    if fcf_m >= 0.15 and op_m >= 0.15:
        core_items.append({"icon": "🛡", "color": "#22c55e", "text": f"영업이익률 {_pct(op_m)}와 FCF 마진 {_pct(fcf_m)}는 일부 완충 요인입니다."})
    if not core_items:
        core_items.append({"icon": "📋", "color": "#3b82f6", "text": f"{company}의 핵심 리스크는 실적, 현금흐름, 밸류에이션 지표의 동시 점검이 필요합니다."})

    checklist = [
        {"icon": "📉", "label": _tip_label("주가 변동성/MDD", "연환산 변동성과 최대낙폭(MDD)을 기준으로 단기 하방 리스크를 점검합니다."), "status": "주의" if (vol >= 0.45 or mdd <= -0.45) else "관찰"},
        {"icon": "🧮", "label": _tip_label("WACC 및 베타 변화", "할인율(WACC)과 시장 민감도(베타)의 변화는 DCF 적정가에 직접 영향을 미치므로 정기 점검이 필요합니다."), "status": "주의" if beta >= 1.5 or wacc_rate >= 0.12 else "관찰"},
        {"icon": "💸", "label": _tip_label("DCF 괴리율", "현재가와 DCF 내재가치의 차이(%)입니다. 괴리율이 클수록 밸류에이션 하방 조정 압력이 커집니다."), "status": "주의" if upside <= -0.35 else "관찰"},
        {"icon": "📊", "label": _tip_label("매출/영업이익 성장률", "매출과 영업이익의 전년 대비 증가율입니다. 성장 둔화는 밸류에이션 재평가의 주요 트리거가 됩니다."), "status": "양호" if rev_g > 0.1 and op_g > 0 else "관찰"},
        {"icon": "💵", "label": _tip_label("FCF 및 CFO 마진", "잉여현금흐름(FCF) 및 영업현금흐름(CFO)의 매출 대비 비율입니다. 낮을수록 실질 현금창출력이 부족한 신호입니다."), "status": "양호" if fcf_m >= 0.15 and cfo_m >= 0.15 else "관찰"},
        {"icon": "🏦", "label": _tip_label("부채비율/재무 안정성", "총부채 대비 자기자본 비율입니다. 높을수록 금리 상승·경기 악화 시 재무적 취약성이 커집니다."), "status": "양호" if debt_r < 0.5 else "관찰"},
    ]

    latest_year = int(_safe_float(lf.get("year"), 0)) or "최근"
    events = [
        {"label": "다음 실적 업데이트", "date": f"{latest_year} 이후", "desc": "매출, 영업이익률, FCF 갱신 확인", "icon": "📊"},
        {"label": "밸류에이션 재점검", "date": "모델 갱신 시", "desc": "WACC, DCF 괴리율, 내재주가 민감도 확인", "icon": "🧮"},
        {"label": "주가 리스크 점검", "date": "월간", "desc": "MDD, 변동성, 거래대금 변화 확인", "icon": "📉"},
        {"label": "비교군 멀티플 점검", "date": "분기", "desc": f"{peer_group} 기준 P/S, P/B, FCF Yield 비교", "icon": "🧭"},
        {"label": "재무 방어력 점검", "date": "분기", "desc": "현금, 부채비율, CFO/FCF 흐름 확인", "icon": "🛡"},
    ]

    exposure = [
        {"label": "시장/베타", "value": min(35, max(10, beta * 15)), "color": "#ef4444"},
        {"label": "주가 변동성", "value": min(30, max(10, vol * 45)), "color": "#f97316"},
        {"label": "밸류에이션", "value": min(30, max(10, abs(upside) * 35)), "color": "#f59e0b"},
        {"label": "수익성/현금흐름", "value": min(25, max(8, (1 - min(op_m, 0.3)) * 22)), "color": "#3b82f6"},
        {"label": "재무구조", "value": min(20, max(5, debt_r * 20)), "color": "#8b5cf6"},
    ]
    total = sum(x["value"] for x in exposure) or 1
    for x in exposure:
        x["value"] = x["value"] / total * 100

    interpretation = "핵심 해석: 정량 지표 기반으로 변동성·할인율·밸류에이션 민감도 관리가 중요"

    return {
        "heatmap_risks": risks,
        "core_risk_descriptions": core_items,
        "monitoring_checklist": checklist,
        "event_calendar": events,
        "exposure_breakdown": exposure,
        "interpretation": interpretation,
    }




# ──────────────────────────────────────────────
# 다운로드 / 데이터 출처 헬퍼
# ──────────────────────────────────────────────

def _json_bytes(p: dict, keys: list[str]) -> bytes:
    """payload에서 리스크 탭에 필요한 키만 추출해 JSON bytes로 반환합니다."""
    subset = {k: p[k] for k in keys if k in p}
    return json.dumps(subset, ensure_ascii=False, indent=2).encode("utf-8")


def _to_excel_bytes(sheets: dict[str, list[dict]]) -> bytes:
    """sheets = {시트명: [{컬럼: 값}]} 형태를 xlsx bytes로 변환합니다."""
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
        for ci in range(1, len(headers) + 1):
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
            ws.column_dimensions[col_letter].width = min(max(max_len + 3, 10), 48)
        ws.freeze_panes = "A2"

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _render_download_buttons(p: dict) -> None:
    """리스크 탭 상단 다운로드 버튼."""
    company = p.get("company") or p.get("advanced_valuation", {}).get("market_snapshot", {}).get("company") or "기업"

    st.markdown(
        """
        <style>
        div.stDownloadButton > button {
            border: 1px solid #dbe2ea;
            border-radius: 12px;
            background: #ffffff;
            color: #17213A;
            font-size: 15px;
            font-weight: 600;
            padding: 10px 18px;
            height: 46px;
            transition: all 0.15s ease;
            box-shadow: 0 1px 2px rgba(0,0,0,0.04);
        }

        div.stDownloadButton > button:hover {
            border-color: #b8c2cc;
            background: #f8fafc;
            transform: translateY(-1px);
        }

        div.stDownloadButton > button:focus {
            outline: none;
            box-shadow: 0 0 0 0.15rem rgba(59,130,246,.15);
        }

        div.stDownloadButton > button p {
            font-size: 15px;
            font-weight: 600;
            color: #17213A;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    ps = p.get("price_summary", {})
    lf = p.get("latest_financials", {})
    dcf = p.get("dcf", {})
    wacc_d = p.get("wacc", {})
    rp = _risk_profile(p)

    vol = _safe_float(ps.get("volatility_annualized"))
    mdd = _safe_float(ps.get("mdd"))
    risk_label, _, _ = _risk_level(vol, mdd)
    upside = _safe_float(dcf.get("upside_downside_pct"))

    summary_rows = [
        {"항목": "종합 리스크 수준", "값": risk_label},
        {"항목": "연환산 변동성", "값": _pct(vol, 2)},
        {"항목": "MDD", "값": _pct(mdd, 2)},
        {"항목": "DCF 괴리율", "값": _pct(upside, 2)},
        {"항목": "베타", "값": f"{_safe_float(wacc_d.get('beta'), 1.0):.2f}"},
        {"항목": "WACC", "값": _pct(wacc_d.get("wacc"), 2)},
        {"항목": "부채비율", "값": _pct(lf.get("debt_ratio"), 2)},
        {"항목": "영업이익률", "값": _pct(lf.get("op_margin"), 2)},
        {"항목": "FCF 마진", "값": _pct(lf.get("fcf_margin"), 2)},
        {"항목": "현금", "값": _krw_억(dcf.get("cash") or lf.get("cash"))},
    ]

    heatmap_rows = []
    for r in rp.get("heatmap_risks", []) or []:
        heatmap_rows.append({
            "리스크": r.get("name", ""),
            "발생가능성": round(_safe_float(r.get("prob")), 2),
            "영향도": round(_safe_float(r.get("impact")), 2),
            "버블크기": r.get("size", ""),
        })

    core_rows = [{"구분": "핵심 리스크", "내용": x.get("text", "")} for x in rp.get("core_risk_descriptions", []) or []]
    checklist_rows = []
    for x in rp.get("monitoring_checklist", []) or []:
        checklist_rows.append({
            "항목": str(x.get("label", "")).replace("<span", "<span"),
            "상태": x.get("status", ""),
        })

    event_rows = []
    for x in rp.get("event_calendar", []) or []:
        event_rows.append({"이벤트": x.get("label", ""), "시점": x.get("date", ""), "설명": x.get("desc", "")})

    exposure_rows = []
    for x in rp.get("exposure_breakdown", []) or []:
        exposure_rows.append({"리스크 축": x.get("label", ""), "비중": round(_safe_float(x.get("value")), 2)})

    sheets = {
        "01_요약": summary_rows,
        "02_리스크히트맵": heatmap_rows,
        "03_핵심리스크": core_rows,
        "04_노출도": exposure_rows,
        "05_모니터링": checklist_rows,
        "06_이벤트": event_rows,
    }

    excel_bytes = _to_excel_bytes(sheets)
    json_bytes = _json_bytes(p, [
        "company", "summary_cards", "price_summary", "latest_financials", "dcf", "wacc",
        "risk_profile", "advanced_valuation", "valuation_scorecard", "ml_overlay",
    ])

    _, _, _, col_xlsx, col_json = st.columns([3.2, 1.2, 1.2, 1, 1])

    with col_xlsx:
        st.download_button(
            "⬇ 리스크 엑셀",
            data=excel_bytes,
            file_name=f"{company}_리스크.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    with col_json:
        st.download_button(
            "⬇ JSON",
            data=json_bytes,
            file_name=f"{company}_리스크.json",
            mime="application/json",
            use_container_width=True,
        )


def _render_data_sources() -> None:
    """리스크 탭 우측 하단 데이터 출처 표."""
    rows = [
        {"파일": "*_dashboard_payload.json", "시트 / 키": "price_summary", "사용 데이터": "변동성·MDD·수익률·거래대금"},
        {"파일": "*_dashboard_payload.json", "시트 / 키": "latest_financials", "사용 데이터": "부채비율·영업이익률·FCF·CFO"},
        {"파일": "*_dashboard_payload.json", "시트 / 키": "dcf", "사용 데이터": "현재가 대비 괴리율·현금·부채"},
        {"파일": "*_dashboard_payload.json", "시트 / 키": "wacc", "사용 데이터": "WACC·베타·자본비중"},
        {"파일": "*_dashboard_payload.json", "시트 / 키": "risk_profile", "사용 데이터": "사용자 정의 리스크 항목·노출도·체크리스트"},
        {"파일": "자동 생성", "시트 / 키": "_auto_risk_profile", "사용 데이터": "risk_profile 누락 시 정량 지표 기반 보완"},
    ]
    df = pd.DataFrame(rows)
    st.markdown("<div style='margin-top:20px'></div>", unsafe_allow_html=True)
    st.markdown("📂 **데이터 출처**")
    st.dataframe(df, use_container_width=True, hide_index=True)


# ──────────────────────────────────────────────
# 섹션 1: 상단 KPI 카드 6개
# ──────────────────────────────────────────────

def _render_kpi_cards(p: dict) -> None:
    ps  = p.get("price_summary", {})
    lf  = p.get("latest_financials", {})
    sc  = p.get("summary_cards", {})
    ml  = p.get("ml_overlay", {})
    av  = p.get("advanced_valuation", {})
    vsc = p.get("valuation_scorecard", {})

    vol = float(ps.get("volatility_annualized", 0))
    mdd = float(ps.get("mdd", 0))
    debt_ratio  = float(lf.get("debt_ratio", 0))
    fcf_margin  = float(lf.get("fcf_margin", 0))
    op_margin   = float(lf.get("op_margin", 0))

    risk_label, risk_color, risk_icon = _risk_level(vol, mdd)

    # 하방 압력: DCF 괴리율 기준
    upside = float(p.get("dcf", {}).get("upside_downside_pct", 0))
    down_label = "중상" if upside < -0.4 else "중간" if upside < 0 else "낮음"
    down_color = "#ef4444" if upside < -0.4 else "#f59e0b" if upside < 0 else "#22c55e"
    down_desc  = "유의할 하방 압력" if upside < -0.4 else "제한적 하방" if upside < 0 else "상향 여력"

    # 고객 집중 리스크 (PSR 기반 proxy)
    psr_pct = float(ml.get("psr_overlay", {}).get("psr_peer_percentile_lower_better", 50))
    cust_label = "높음" if psr_pct < 20 else "보통" if psr_pct < 60 else "낮음"
    cust_color = "#ef4444" if psr_pct < 20 else "#f59e0b" if psr_pct < 60 else "#22c55e"

    # 업황 민감도 (베타 기반)
    beta = float(p.get("wacc", {}).get("beta", 1.0))
    sens_label = "높음" if beta > 1.5 else "중간" if beta > 1.0 else "낮음"
    sens_color = "#ef4444" if beta > 1.5 else "#f59e0b" if beta > 1.0 else "#22c55e"
    sens_desc  = f"사이클 영향 {'높음' if beta > 1.5 else '중간'}"

    # 재무 방어력 (FCF Margin + 영업이익률 기반)
    defense_score = (fcf_margin + op_margin) / 2
    def_label = "양호" if defense_score > 0.15 else "보통" if defense_score > 0.08 else "미흡"
    def_color = "#22c55e" if defense_score > 0.15 else "#f59e0b" if defense_score > 0.08 else "#ef4444"

    # 모니터링 우선순위 (valuation_quality_diagnostics 기반)
    diag = av.get("valuation_quality_diagnostics", [])
    warn_count = sum(1 for d in diag if d.get("상태") in ("보수적", "주의"))
    mon_label = f"{warn_count + 3}개"
    mon_desc  = "집중 모니터링 필요" if warn_count >= 2 else "일반 모니터링"

    cards = [
        {
            "title": _tip_label("종합 리스크 수준", "연환산 변동성과 MDD(최대낙폭)를 기반으로 산출한 종합 리스크 등급입니다."),
            "value": risk_label,
            "desc": f"({risk_label} 수준의 리스크)",
            "color": risk_color,
            "icon": "🛡",
            "icon_bg": "#fff7ed",
        },
        {
            "title": _tip_label("하방 압력", "DCF 내재가 대비 현재가의 괴리율 기준입니다. 현재가가 적정가보다 높을수록 하방 압력이 커집니다."),
            "value": down_label,
            "desc": f"({down_desc})",
            "color": down_color,
            "icon": "📉",
            "icon_bg": "#fef2f2",
        },
        {
            "title": _tip_label("고객 집중 리스크", "P/S Peer 백분위 기반 프록시입니다. 매출 집중도가 높을수록 특정 고객 이탈 시 충격이 커질 수 있습니다."),
            "value": cust_label,
            "desc": "(상위 고객 비중 높음)" if cust_label == "높음" else "(분산된 고객 구조)",
            "color": cust_color,
            "icon": "👥",
            "icon_bg": "#fef2f2",
        },
        {
            "title": _tip_label("업황 민감도", "베타(β) 기반입니다. 베타가 1보다 높으면 시장 변동에 더 민감하게 반응하는 경기민감주 특성을 가집니다."),
            "value": sens_label,
            "desc": f"({sens_desc})",
            "color": "#a855f7",
            "icon": "⚙",
            "icon_bg": "#faf5ff",
        },
        {
            "title": _tip_label("재무 방어력", "FCF 마진과 영업이익률의 평균으로 산출합니다. 높을수록 불황 시 자체 현금으로 방어할 수 있는 여력이 큽니다."),
            "value": def_label,
            "desc": "(재무 완충력 양호)" if def_label == "양호" else "(추가 개선 필요)",
            "color": "#3b82f6",
            "icon": "💰",
            "icon_bg": "#eff6ff",
        },
        {
            "title": _tip_label("모니터링 우선순위", "가치평가 진단 항목 중 '보수적' 또는 '주의' 상태의 개수를 기준으로 산출한 점검 필요 항목 수입니다."),
            "value": mon_label,
            "desc": f"({mon_desc})",
            "color": "#64748b",
            "icon": "📋",
            "icon_bg": "#f8fafc",
        },
    ]

    cols = st.columns(6)
    for col, card in zip(cols, cards):
        with col:
            st.markdown(
                f"""
                <div style="border:1px solid #e2e8f0;border-radius:12px;padding:14px 10px;
                            background:#fff;text-align:center;height:120px;display:flex;
                            flex-direction:column;align-items:center;justify-content:center;gap:4px">
                    <div style="font-size:22px;width:38px;height:38px;border-radius:50%;
                                background:{card['icon_bg']};display:flex;align-items:center;
                                justify-content:center;margin-bottom:2px">{card['icon']}</div>
                    <div style="font-size:11px;color:#64748b;font-weight:500">{card['title']}</div>
                    <div style="font-size:20px;font-weight:800;color:{card['color']};line-height:1.1">{card['value']}</div>
                    <div style="font-size:11px;color:#94a3b8">{card['desc']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


# ──────────────────────────────────────────────
# 섹션 2: 리스크 히트맵 + 핵심 리스크 설명
# ──────────────────────────────────────────────

def _build_risk_heatmap(p: dict) -> go.Figure:
    """발생가능성 × 영향도 산점도형 리스크 히트맵"""

    lf  = p.get("latest_financials", {})
    ps  = p.get("price_summary", {})
    dcf = p.get("dcf", {})
    wacc_d = p.get("wacc", {})

    vol     = float(ps.get("volatility_annualized", 0))
    mdd     = float(ps.get("mdd", 0))
    upside  = float(dcf.get("upside_downside_pct", 0))
    beta    = float(wacc_d.get("beta", 1.0))
    debt_r  = float(lf.get("debt_ratio", 0))
    fcf_m   = float(lf.get("fcf_margin", 0))
    rev_g   = float(lf.get("revenue_growth", 0))

    # JSON risk_profile 우선, 없으면 payload 기반 자동 생성
    risks = _risk_profile(p).get("heatmap_risks", [])


    fig = go.Figure()

    # 배경 색상 구간 (3×3 그리드)
    zone_colors = {
        (1, 1): "#f0fdf4",  # 낮음-낮음 → 녹
        (1, 2): "#fefce8",
        (1, 3): "#fff7ed",
        (2, 1): "#fefce8",
        (2, 2): "#fff7ed",
        (2, 3): "#fef2f2",
        (3, 1): "#fff7ed",
        (3, 2): "#fef2f2",
        (3, 3): "#fef2f2",  # 높음-높음 → 적
    }
    for (px_, py_), bg in zone_colors.items():
        fig.add_shape(
            type="rect",
            x0=px_ - 1, x1=px_,
            y0=py_ - 1, y1=py_,
            fillcolor=bg,
            line=dict(color="#e2e8f0", width=0.5),
            layer="below",
        )

    for r in risks:
        # jitter for overlap
        jx = (hash(r["name"]) % 20 - 10) * 0.015
        jy = (hash(r["name"][::-1]) % 20 - 10) * 0.015
        fig.add_trace(go.Scatter(
            x=[r["prob"] + jx],
            y=[r["impact"] + jy],
            mode="markers+text",
            marker=dict(size=r["size"], color=r["color"], opacity=0.85,
                        line=dict(color="#fff", width=1.5)),
            text=[r["name"]],
            textposition="top center",
            textfont=dict(size=9, color="#374151"),
            name=r["name"],
            showlegend=False,
            hovertemplate=f"<b>{r['name']}</b><br>발생가능성: {r['prob']:.1f}<br>영향도: {r['impact']:.1f}<extra></extra>",
        ))

    fig.update_layout(
        height=320,
        margin=dict(l=40, r=20, t=20, b=40),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(
            title="발생 가능성",
            range=[0, 3],
            tickvals=[0.5, 1.5, 2.5],
            ticktext=["낮음", "중간", "높음"],
            tickfont=dict(size=10),
            showgrid=False,
            zeroline=False,
        ),
        yaxis=dict(
            title="영향도",
            range=[0, 3],
            tickvals=[0.5, 1.5, 2.5],
            ticktext=["낮음", "중간", "높음"],
            tickfont=dict(size=10),
            showgrid=False,
            zeroline=False,
        ),
        font=dict(size=10),
    )
    return fig


def _render_core_risk_desc(p: dict) -> None:
    """핵심 리스크 설명 목록 (이미지 오른쪽 패널)"""

    lf   = p.get("latest_financials", {})
    dcf  = p.get("dcf", {})
    wacc_d = p.get("wacc", {})
    av   = p.get("advanced_valuation", {})

    beta    = float(wacc_d.get("beta", 1.0))
    fcf_m   = float(lf.get("fcf_margin", 0))
    op_m    = float(lf.get("op_margin", 0))
    rev_g   = float(lf.get("revenue_growth", 0))

    items = _risk_profile(p).get("core_risk_descriptions", [])


    for item in items:
        st.markdown(
            f"""
            <div style="display:flex;align-items:flex-start;gap:10px;padding:8px 0;
                        border-bottom:1px solid #f1f5f9">
                <span style="font-size:16px;width:24px;text-align:center;flex-shrink:0">{item['icon']}</span>
                <span style="font-size:12px;color:#374151;line-height:1.5">{item['text']}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 핵심 해석 박스
    interpretation = _risk_profile(p).get("interpretation", "핵심 해석: 주요 리스크 지표의 변화 추이를 함께 점검해야 합니다.")
    st.markdown(
        f"""
        <div style="margin-top:12px;padding:10px 14px;border-radius:8px;
                    background:#eff6ff;border-left:3px solid #3b82f6">
            <span style="font-size:12px;color:#1d4ed8;font-weight:600">
                {interpretation}
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ──────────────────────────────────────────────
# 섹션 3: 다운사이드 시나리오 + 리스크 노출도 도넛
# ──────────────────────────────────────────────

def _render_downside_scenarios(p: dict) -> None:
    """다운사이드 시나리오 분석 테이블"""
    lf  = p.get("latest_financials", {})
    dcf = p.get("dcf", {})

    rev_g  = float(dcf.get("assumed_revenue_growth", 0))
    op_m   = float(lf.get("op_margin", 0))
    net_m  = float(lf.get("net_margin", 0))

    SCENARIOS = [
        ("경미",  "#22c55e", rev_g * 100 * 0.4,  op_m * 100 * 0.6,  net_m * 100 * 0.6,  "관리 가능"),
        ("기준",  "#f59e0b", rev_g * 100 * 0.65, op_m * 100 * 0.77, net_m * 100 * 0.77, "중립"),
        ("심화",  "#ef4444", rev_g * 100 * 1.0,  op_m * 100 * 1.0,  net_m * 100 * 1.0,  "주의"),
    ]

    # 헤더
    st.markdown(
        f"""
        <div style="display:grid;grid-template-columns:80px 1fr 1fr 1fr 80px;
                    gap:4px;padding:6px 0;border-bottom:2px solid #e2e8f0;
                    font-size:11px;font-weight:700;color:#64748b;margin-bottom:4px">
            <div></div>
            <div style="text-align:center">{_tip_label("매출 영향", "해당 시나리오에서 예상되는 매출 성장률의 변동 범위입니다.")}</div>
            <div style="text-align:center">{_tip_label("영업이익 영향", "매출 변화에 따른 영업이익률 변동 예상 범위입니다.")}</div>
            <div style="text-align:center">{_tip_label("적정가 영향", "DCF 적정가에 미치는 예상 하방 영향도입니다.")}</div>
            <div style="text-align:center">판단</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for name, color, rev_impact, op_impact, adj_impact, verdict in SCENARIOS:
        verdict_bg = "#f0fdf4" if verdict == "관리 가능" else "#fff7ed" if verdict == "중립" else "#fef2f2"
        verdict_color = "#16a34a" if verdict == "관리 가능" else "#d97706" if verdict == "중립" else "#dc2626"

        st.markdown(
            f"""
            <div style="display:grid;grid-template-columns:80px 1fr 1fr 1fr 80px;
                        gap:4px;padding:8px 4px;border-bottom:1px solid #f1f5f9;align-items:center">
                <div style="font-weight:700;color:{color};font-size:13px">{name}</div>
                <div style="text-align:center;font-size:12px;color:#374151">
                    {rev_impact:+.0f}% ~ {rev_impact*0.5:+.0f}%
                </div>
                <div style="text-align:center;font-size:12px;color:#374151">
                    {op_impact*1.2:+.0f}% ~ {op_impact*0.8:+.0f}%
                </div>
                <div style="text-align:center;font-size:12px;color:#374151">
                    {adj_impact*1.5:+.0f}% 이상
                </div>
                <div style="text-align:center">
                    <span style="padding:2px 8px;border-radius:10px;font-size:11px;
                                 font-weight:700;background:{verdict_bg};color:{verdict_color}">
                        {verdict}
                    </span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _build_exposure_donut(p: dict) -> go.Figure:
    """리스크 노출도 구성 도넛 차트"""
    ps  = p.get("price_summary", {})
    lf  = p.get("latest_financials", {})
    wacc_d = p.get("wacc", {})

    vol  = float(ps.get("volatility_annualized", 0))
    beta = float(wacc_d.get("beta", 1.0))

    # risk_profile 우선, 없으면 payload 기반 자동 생성
    exposure = _risk_profile(p).get("exposure_breakdown", [])
    labels = [x.get("label", "리스크") for x in exposure]
    values = [float(x.get("value", 0)) for x in exposure]
    colors = [x.get("color", "#64748b") for x in exposure]

    if not labels or not any(values):
        labels = ["시장/베타", "주가 변동성", "밸류에이션", "수익성/현금흐름", "재무구조"]
        values = [20, 20, 20, 20, 20]
        colors = ["#ef4444", "#f97316", "#f59e0b", "#3b82f6", "#8b5cf6"]


    fig = go.Figure(go.Pie(
        labels=labels,
        values=values,
        hole=0.55,
        marker=dict(colors=colors, line=dict(color="#fff", width=2)),
        textinfo="percent",
        textfont=dict(size=10),
        hovertemplate="%{label}: %{value:.0f}%<extra></extra>",
    ))

    fig.update_layout(
        height=260,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        showlegend=True,
        legend=dict(
            orientation="v",
            x=1.0, y=0.5,
            xanchor="left",
            yanchor="middle",
            font=dict(size=10),
            itemsizing="constant",
        ),
    )
    return fig


# ──────────────────────────────────────────────
# 섹션 4: 방어 요인 / 완충 장치
# ──────────────────────────────────────────────

def _render_defense_factors(p: dict) -> None:
    """방어 요인 카드 2×2 그리드"""
    lf   = p.get("latest_financials", {})
    ps   = p.get("price_summary", {})
    dcf  = p.get("dcf", {})

    op_m   = float(lf.get("op_margin", 0))
    fcf_m  = float(lf.get("fcf_margin", 0))
    cash   = float(dcf.get("cash", 0))
    capex  = float(lf.get("capex", 0))
    cfo    = float(lf.get("cfo", 0))

    factors = [
        {
            "icon": "📊",
            "title": _tip_label("높은 영업이익률", "매출 대비 영업이익 비율입니다. 높을수록 원가·비용 통제력이 강하고 불황 시 흑자 유지 가능성이 높습니다."),
            "sub": f"{op_m*100:.1f}% 영업이익률",
            "desc": "건전한 재무구조의 수익성 유지",
            "color": "#22c55e",
            "bg": "#f0fdf4",
        },
        {
            "icon": "💵",
            "title": _tip_label("순현금/양호한 유동성", "보유 현금 및 현금성 자산입니다. 충분한 현금은 투자 여력과 위기 대응력을 높여주는 핵심 완충재입니다."),
            "sub": f"현금 {round(cash/1e8):,}억원 보유",
            "desc": "충분한 유동성 확보",
            "color": "#3b82f6",
            "bg": "#eff6ff",
        },
        {
            "icon": "📦",
            "title": _tip_label("제품 포트폴리오 확장", "응용 제품·시장 다각화로 특정 수요 부진 시 다른 부문이 상쇄할 수 있어 매출 변동성을 낮추는 요인입니다."),
            "sub": "다양한 응용처로 수요 변동성 완화",
            "desc": "단일 제품 의존도 축소",
            "color": "#f59e0b",
            "bg": "#fefce8",
        },
        {
            "icon": "🏭",
            "title": _tip_label("CAPEX 대비 높은 현금창출", "영업현금흐름(CFO)이 설비투자(CAPEX)를 충분히 커버하는 수준입니다. FCF가 플러스면 외부 자금 없이 성장을 유지할 수 있습니다."),
            "sub": f"FCF {fcf_m*100:.1f}% / CFO {round(cfo/1e8):,}억원",
            "desc": "운영 현금흐름이 투자 집행을 안정적으로 뒷받침",
            "color": "#22c55e",
            "bg": "#f0fdf4",
        },
    ]

    col1, col2 = st.columns(2)
    for i, factor in enumerate(factors):
        col = col1 if i % 2 == 0 else col2
        with col:
            st.markdown(
                f"""
                <div style="border:1px solid #e2e8f0;border-radius:10px;padding:14px;
                            background:{factor['bg']};margin-bottom:10px">
                    <div style="display:flex;align-items:center;gap:8px;margin-bottom:6px">
                        <span style="font-size:18px">{factor['icon']}</span>
                        <span style="font-weight:700;font-size:13px;color:{factor['color']}">{factor['title']}</span>
                    </div>
                    <div style="font-size:12px;font-weight:600;color:#374151;margin-bottom:2px">{factor['sub']}</div>
                    <div style="font-size:11px;color:#64748b">{factor['desc']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


# ──────────────────────────────────────────────
# 섹션 5: 모니터링 체크리스트 + 이벤트 캘린더
# ──────────────────────────────────────────────

def _render_monitoring_checklist(p: dict) -> None:
    """모니터링 체크리스트"""
    lf  = p.get("latest_financials", {})
    ps  = p.get("price_summary", {})
    av  = p.get("advanced_valuation", {})

    fcf_m    = float(lf.get("fcf_margin", 0))
    mdd      = float(ps.get("mdd", 0))
    op_m     = float(lf.get("op_margin", 0))
    rev_g    = float(lf.get("revenue_growth", 0))

    STATUS_ICON = {"주의": "🔴", "관찰": "🟡", "양호": "🟢"}
    STATUS_COLOR = {"주의": "#ef4444", "관찰": "#f59e0b", "양호": "#22c55e"}

    items = _risk_profile(p).get("monitoring_checklist", [])


    for item in items:
        status = item["status"]
        st.markdown(
            f"""
            <div style="display:flex;align-items:center;gap:10px;padding:8px 4px;
                        border-bottom:1px solid #f1f5f9">
                <span style="font-size:15px;width:22px">{item['icon']}</span>
                <span style="flex:1;font-size:12px;color:#374151">{item['label']}</span>
                <span style="font-size:14px">{STATUS_ICON[status]}</span>
                <span style="font-size:11px;font-weight:600;color:{STATUS_COLOR[status]};
                             width:36px;text-align:right">{status}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _render_event_calendar(p: dict) -> None:
    """이벤트 캘린더 타임라인"""

    events = _risk_profile(p).get("event_calendar", [])


    items_html = ""
    for ev in events:
        items_html += f"""
        <div style="flex:1;text-align:center;position:relative;z-index:1">
            <div style="width:40px;height:40px;border-radius:50%;background:#f1f5f9;
                        border:2px solid #cbd5e1;display:flex;align-items:center;
                        justify-content:center;margin:0 auto 8px;font-size:16px">
                {ev['icon']}
            </div>
            <div style="font-size:10px;font-weight:700;color:#374151;margin-bottom:4px">
                {ev['label']}
            </div>
            <div style="font-size:9px;color:#3b82f6;font-weight:600;margin-bottom:4px">
                {ev['date']}
            </div>
            <div style="font-size:9px;color:#94a3b8;line-height:1.4">
                {ev['desc']}
            </div>
        </div>
        """

    html = f"""
    <div style="position:relative;width:100%;padding-top:4px">
        <div style="position:absolute;top:24px;left:10%;right:10%;
                    height:2px;background:#e2e8f0;z-index:0"></div>
        <div style="display:flex;gap:18px;align-items:flex-start;position:relative;z-index:1">
            {items_html}
        </div>
    </div>
    """

    if hasattr(st, "html"):
        st.html(html)
    else:
        st.markdown(html, unsafe_allow_html=True)


# ──────────────────────────────────────────────
# 메인 렌더러
# ──────────────────────────────────────────────

def render_risk_tab(p: dict) -> None:
    """
    리스크 탭 메인 렌더링
    - payload dict 를 인자로 받아 전체 리스크 뷰를 구성합니다.
    """
    ps  = p.get("price_summary", {})
    lf  = p.get("latest_financials", {})

    _render_download_buttons(p)
    st.markdown("<div style='margin-top:12px'></div>", unsafe_allow_html=True)

    # ── 1. 상단 KPI 카드
    _render_kpi_cards(p)

    st.markdown("<div style='margin-top:20px'></div>", unsafe_allow_html=True)

    # ── 2. 리스크 히트맵 + 핵심 설명
    col_heat, col_desc = st.columns([1.3, 1], gap="large")

    with col_heat:
        st.markdown(
            f"**{_tip_label('리스크 히트맵', '발생가능성(X축)과 영향도(Y축)를 기준으로 주요 리스크 항목을 시각화합니다. 오른쪽 위일수록 우선 관리가 필요한 고위험 리스크입니다.')}**",
            unsafe_allow_html=True,
        )
        fig_heat = _build_risk_heatmap(p)
        st.plotly_chart(fig_heat, use_container_width=True, config={"displayModeBar": False})

    with col_desc:
        st.markdown(
            f"**{_tip_label('핵심 리스크 설명', '히트맵 상 주요 리스크 항목에 대한 정량 데이터 기반의 핵심 해석입니다.')}**",
            unsafe_allow_html=True,
        )
        _render_core_risk_desc(p)

    st.markdown("<div style='margin-top:20px'></div>", unsafe_allow_html=True)

    # ── 3. 다운사이드 시나리오 + 리스크 노출도 도넛 + 방어 요인
    col_down, col_donut, col_def = st.columns([1.1, 0.9, 1], gap="large")

    with col_down:
        st.markdown(
            f"**{_tip_label('다운사이드 시나리오 분석', '경미·기준·심화 3가지 시나리오에서 매출·영업이익·적정가에 미치는 하방 영향도를 정량화한 표입니다.')}**",
            unsafe_allow_html=True,
        )
        _render_downside_scenarios(p)

    with col_donut:
        st.markdown(
            f"**{_tip_label('리스크 노출도 구성', '시장/베타·변동성·밸류에이션·수익성·재무구조 5개 축으로 분해한 리스크 비중입니다. 넓은 영역일수록 해당 리스크 노출이 높습니다.')}**",
            unsafe_allow_html=True,
        )
        fig_donut = _build_exposure_donut(p)
        st.plotly_chart(fig_donut, use_container_width=True, config={"displayModeBar": False})

    with col_def:
        st.markdown(
            f"**{_tip_label('방어 요인 / 완충 장치', '리스크를 상쇄할 수 있는 기업의 강점 요인입니다. 영업이익률·현금·포트폴리오 다각화·FCF 등을 기준으로 평가합니다.')}**",
            unsafe_allow_html=True,
        )
        _render_defense_factors(p)

    st.markdown("<div style='margin-top:20px'></div>", unsafe_allow_html=True)

    # ── 4. 모니터링 체크리스트 + 이벤트 캘린더
    col_check, col_cal = st.columns([1, 1.6], gap="large")

    with col_check:
        st.markdown(
            f"**{_tip_label('모니터링 체크리스트', '주요 리스크 지표별 현재 상태를 양호·관찰·주의로 구분해 표시합니다. 주의 항목이 많을수록 긴밀한 모니터링이 필요합니다.')}**",
            unsafe_allow_html=True,
        )
        _render_monitoring_checklist(p)

    with col_cal:
        st.markdown(
            f"**{_tip_label('이벤트 캘린더', '실적 발표·밸류에이션 재점검·주가 리스크 점검 등 주기별로 확인해야 할 핵심 이벤트 일정입니다.')}**",
            unsafe_allow_html=True,
        )
        _render_event_calendar(p)

    # ── 5. 하단 투자자 메모
    vol = float(ps.get("volatility_annualized", 0))
    mdd = float(ps.get("mdd", 0))
    st.markdown("<div style='margin-top:20px'></div>", unsafe_allow_html=True)
    st.markdown(
        f"""
        <div style="padding:12px 16px;border-radius:8px;background:#f8fafc;
                    border:1px solid #e2e8f0;border-left:4px solid #3b82f6">
            <span style="font-size:12px;color:#374151">
                <b>ℹ 투자자 메모:</b>&nbsp;
                리스크 탭은 '무엇이 실적과 주가에 가장 큰 하방 압력을 줄 수 있는가'를 빠르게 확인하는 용도입니다.
                현재 연환산 변동성 <b>{vol*100:.1f}%</b> · MDD <b>{mdd*100:.1f}%</b>를 감안하여
                포지션 규모 및 모니터링 주기를 조정하시기 바랍니다.
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _render_data_sources()