from __future__ import annotations

from pathlib import Path
from typing import Any
import json

from .utils import to_float


def _require_openpyxl():
    try:
        import openpyxl  # type: ignore
        from openpyxl import Workbook  # type: ignore
        from openpyxl.chart import BarChart, LineChart, Reference  # type: ignore
        from openpyxl.comments import Comment  # type: ignore
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # type: ignore
        from openpyxl.utils import get_column_letter  # type: ignore
        return openpyxl, Workbook, BarChart, LineChart, Reference, Comment, Alignment, Border, Font, PatternFill, Side, get_column_letter
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("openpyxl is required to generate valuation workbook. Install openpyxl>=3.1.0") from exc


TABS = [
    "00_대시보드",
    "01_사용안내",
    "02_출처맵",
    "03_원천_DART",
    "04_주가_데이터",
    "05_정규재무제표",
    "06_핵심비율",
    "07_WACC",
    "08_FCF_추정",
    "09_DCF_가치평가",
    "10_피어비교",
    "11_ML_보조판단",
    "12_민감도",
    "13_검증체크",
    "14_대시보드_JSON",
    "15_감사추적",
    "16_모델링_설계",
    "17_투자자요약",
]

HEADER_KR: dict[str, str] = {
    "year": "연도",
    "company": "기업명",
    "company_dir": "기업코드",
    "stock_code": "종목코드",
    "market": "시장",
    "is_target": "분석대상",
    "latest_year": "최근연도",
    "date": "일자",
    "open": "시가",
    "high": "고가",
    "low": "저가",
    "close": "종가",
    "adj_close": "수정종가",
    "volume": "거래량",
    "daily_return": "일수익률",
    "drawdown": "드로다운",
    "ma20": "20일선",
    "ma60": "60일선",
    "ma120": "120일선",
    "rolling_vol_20": "20일 변동성",
    "rolling_vol_60": "60일 변동성",
    "return_20d": "20일 수익률",
    "return_60d": "60일 수익률",
    "return_120d": "120일 수익률",
    "distance_to_ma20": "20일선 괴리",
    "distance_to_ma60": "60일선 괴리",
    "distance_to_ma120": "120일선 괴리",
    "rolling_high_52w": "52주 고가",
    "rolling_low_52w": "52주 저가",
    "price_to_52w_high": "52주 고가 대비",
    "price_to_52w_low": "52주 저가 대비",
    "data_quality_note": "데이터 품질 메모",
    "trading_value": "거래대금",
    "trading_value_ma20": "20일 평균 거래대금",
    "turnover_ratio": "거래회전율",
    "latest_volume": "최근 거래량",
    "latest_trading_value": "최근 거래대금",
    "avg_trading_value_20d": "20일 평균 거래대금",
    "avg_volume_20d": "20일 평균 거래량",
    "turnover_latest": "최근 거래회전율",
    "turnover_20d": "20일 평균 거래회전율",
    "source": "출처",
    "ticker": "티커",
    "revenue": "매출액",
    "operating_profit": "영업이익",
    "net_income": "순이익",
    "assets": "자산총계",
    "liabilities": "부채총계",
    "equity": "자본총계",
    "cash": "현금성자산",
    "cfo": "영업현금흐름",
    "capex": "CAPEX",
    "fcf": "FCF",
    "investing_cf": "투자현금흐름",
    "source_account_count": "원천계정수",
    "revenue_growth": "매출성장률",
    "op_growth": "영업이익성장률",
    "asset_growth": "자산성장률",
    "op_margin": "영업이익률",
    "net_margin": "순이익률",
    "roe": "ROE",
    "roa": "ROA",
    "debt_ratio": "부채/자본",
    "liability_to_assets": "부채/자산",
    "equity_ratio": "자본비율",
    "cash_to_assets": "현금/자산",
    "cfo_margin": "CFO margin",
    "capex_to_sales": "CAPEX/매출",
    "fcf_margin": "FCF margin",
    "fcf_conversion": "FCF 전환율",
    "market_cap": "시가총액",
    "shares_outstanding": "발행주식 수",
    "enterprise_value_proxy": "EV proxy",
    "psr": "P/S",
    "per": "PER",
    "pbr": "PBR",
    "ev_sales": "EV/Sales",
    "ev_ebit": "EV/EBIT",
    "p_fcf": "P/FCF",
    "return_1y": "1년 수익률",
    "volatility_annualized": "연환산 변동성",
    "mdd": "MDD",
    "high_52w": "52주 고가",
    "low_52w": "52주 저가",
    "wacc": "WACC",
    "terminal_growth": "영구성장률",
    "enterprise_value": "기업가치(EV)",
    "pv_fcf": "FCF 현재가치",
    "pv_terminal_value": "Terminal 현재가치",
    "discount_factor": "할인계수",
    "metric": "항목",
    "value": "값",
    "note": "비고",
    "severity": "중요도",
    "code": "코드",
    "message": "메시지",
    "step": "단계",
    "status": "상태",
    "factor": "요인",
    "score": "점수",
    "direction": "해석",
    "archetype": "모델 유형",
    "description": "설명",
    "source_pattern": "참조 파일 패턴",
    "source_sheets_observed": "관찰된 시트",
    "recommended_tabs": "권장 시트",
    "required_data_blocks": "필요 데이터",
    "score_keywords": "키워드",
}

PCT_KEYS = {
    "revenue_growth", "op_growth", "asset_growth", "op_margin", "net_margin", "roe", "roa", "debt_ratio",
    "liability_to_assets", "equity_ratio", "cash_to_assets", "cfo_margin", "capex_to_sales", "fcf_margin",
    "fcf_conversion", "daily_return", "drawdown", "return_1y", "volatility_annualized", "mdd", "wacc",
    "terminal_growth", "terminal_growth_rate", "revenue_growth", "discount_factor", "score", "upside_downside_pct",
    "rolling_vol_20", "rolling_vol_60", "return_20d", "return_60d", "return_120d",
    "distance_to_ma20", "distance_to_ma60", "distance_to_ma120", "price_to_52w_high", "price_to_52w_low",
    "turnover_ratio", "turnover_latest", "turnover_20d",
}
MULTIPLE_KEYS = {"psr", "per", "pbr", "ev_sales", "ev_ebit", "p_fcf"}
COUNT_KEYS = {"volume", "shares_outstanding", "source_account_count", "price_rows", "peer_count", "latest_volume", "avg_volume_20d"}


def _cell_display(v: Any) -> Any:
    if isinstance(v, (dict, list, tuple)):
        return json.dumps(v, ensure_ascii=False)
    if v is None or v == "":
        return "확인 제한"
    return v


def _is_number(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _number_format_for_key(key: str) -> str:
    if key in PCT_KEYS or key.endswith("_pct") or "margin" in key or "ratio" in key or "growth" in key:
        return '0.0%;[Red](0.0%);-'
    if key in MULTIPLE_KEYS:
        return '0.0x;[Red](0.0x);-'
    if key in COUNT_KEYS:
        return '#,##0;[Red](#,##0);-'
    if key in {"latest_close", "implied_price", "open", "high", "low", "close", "adj_close", "ma20", "ma60", "ma120", "high_52w", "low_52w", "rolling_high_52w", "rolling_low_52w", "market_cap", "trading_value", "trading_value_ma20", "latest_trading_value", "avg_trading_value_20d"}:
        return '#,##0;[Red](#,##0);-'
    return '#,##0;[Red](#,##0);-'


def _translate_headers(headers: list[str]) -> list[str]:
    return [HEADER_KR.get(h, h) for h in headers]


def _apply_base_style(wb, ws):
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A2"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_format.defaultRowHeight = 20
    for col in range(1, 24):
        ws.column_dimensions[wb._ap_get_col_letter(col)].width = 15


def _title(ws, text: str, subtitle: str | None = None, end_col: int = 8):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=end_col)
    c = ws.cell(1, 1, text)
    c.fill = ws.parent._ap_styles["title_fill"]
    c.font = ws.parent._ap_styles["title_font"]
    c.alignment = ws.parent._ap_styles["title_align"]
    ws.row_dimensions[1].height = 30
    if subtitle:
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=end_col)
        c2 = ws.cell(2, 1, subtitle)
        c2.fill = ws.parent._ap_styles["subtitle_fill"]
        c2.font = ws.parent._ap_styles["subtitle_font"]
        c2.alignment = ws.parent._ap_styles["left"]
        ws.row_dimensions[2].height = 28


def _section(ws, row: int, text: str, end_col: int = 8) -> int:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=end_col)
    c = ws.cell(row, 1, text)
    c.fill = ws.parent._ap_styles["section_fill"]
    c.font = ws.parent._ap_styles["section_font"]
    c.alignment = ws.parent._ap_styles["left"]
    ws.row_dimensions[row].height = 23
    return row + 1


def _write_table(ws, start_row: int, start_col: int, rows: list[dict[str, Any]], title: str | None = None, max_rows: int | None = None) -> int:
    if title:
        start_row = _section(ws, start_row, title, end_col=max(6, start_col + 5))
    rows = rows or []
    if max_rows is not None:
        rows = rows[:max_rows]
    headers: list[str] = []
    for r in rows:
        for k in r:
            if k not in headers:
                headers.append(k)
    if not headers:
        headers = ["status", "message"]
        rows = [{"status": "INFO", "message": "표시할 원천 행이 없습니다."}]
    display_headers = _translate_headers(headers)
    for c_idx, h in enumerate(display_headers, start_col):
        cell = ws.cell(start_row, c_idx, h)
        cell.fill = ws.parent._ap_styles["header_fill"]
        cell.font = ws.parent._ap_styles["header_font"]
        cell.alignment = ws.parent._ap_styles["center"]
        cell.border = ws.parent._ap_styles["thin_border"]
    for r_idx, row in enumerate(rows, start_row + 1):
        shade = ws.parent._ap_styles["row_fill_1"] if (r_idx - start_row) % 2 else ws.parent._ap_styles["row_fill_2"]
        for c_idx, h in enumerate(headers, start_col):
            value = _cell_display(row.get(h))
            cell = ws.cell(r_idx, c_idx, value)
            cell.fill = shade
            cell.border = ws.parent._ap_styles["thin_border"]
            cell.alignment = ws.parent._ap_styles["left"]
            if _is_number(value):
                cell.number_format = _number_format_for_key(h)
                cell.alignment = ws.parent._ap_styles["right"]
    # Reasonable widths by content type.
    for offset, h in enumerate(headers, start_col):
        width = 14
        if h in {"message", "diagnostics", "raw", "description", "source_pattern", "source_sheets_observed", "recommended_tabs", "required_data_blocks", "score_keywords", "note", "data_quality_note"}:
            width = 40
        elif h in {"company", "account_nm", "metric", "factor"}:
            width = 22
        elif h in {"date", "ticker", "stock_code", "market"}:
            width = 13
        ws.column_dimensions[ws.parent._ap_get_col_letter(offset)].width = width
    try:
        end_col = ws.parent._ap_get_col_letter(start_col + len(headers) - 1)
        ws.auto_filter.ref = f"{ws.parent._ap_get_col_letter(start_col)}{start_row}:{end_col}{start_row + len(rows)}"
    except Exception:
        pass
    return start_row + len(rows) + 3


def _write_kv(ws, row: int, key: str, value: Any, note: str = "", *, input_cell: bool = False, formula_cell: bool = False) -> None:
    ws.cell(row, 1, key)
    ws.cell(row, 2, value)
    ws.cell(row, 3, note or "-")
    for c in range(1, 4):
        ws.cell(row, c).border = ws.parent._ap_styles["thin_border"]
        ws.cell(row, c).alignment = ws.parent._ap_styles["left"]
    ws.cell(row, 1).font = ws.parent._ap_styles["bold_font"]
    if input_cell:
        ws.cell(row, 2).fill = ws.parent._ap_styles["input_fill"]
        ws.cell(row, 2).font = ws.parent._ap_styles["input_font"]
    if formula_cell:
        ws.cell(row, 2).font = ws.parent._ap_styles["formula_font"]
    if isinstance(value, float) or (isinstance(value, str) and value.startswith("=")):
        if any(token in key for token in ["율", "WACC", "Beta", "비중", "수익률", "괴리"]):
            ws.cell(row, 2).number_format = '0.0%;[Red](0.0%);-'
        else:
            ws.cell(row, 2).number_format = '#,##0;[Red](#,##0);-'


def _fmt_pct(v: Any) -> str:
    try:
        if v is None:
            return "확인 제한"
        return f"{float(v) * 100:.1f}%"
    except Exception:
        return "확인 제한"


def _fmt_krw_eok(v: Any) -> str:
    try:
        if v is None:
            return "확인 제한"
        return f"{float(v) / 100_000_000:,.1f}억원"
    except Exception:
        return "확인 제한"


def _fmt_price(v: Any) -> str:
    try:
        if v is None:
            return "확인 제한"
        return f"{float(v):,.0f}원"
    except Exception:
        return "확인 제한"


def _dashboard_card(ws, row: int, col: int, title: str, value: str, note: str = ""):
    ws.merge_cells(start_row=row, start_column=col, end_row=row, end_column=col + 1)
    ws.merge_cells(start_row=row + 1, start_column=col, end_row=row + 1, end_column=col + 1)
    ws.merge_cells(start_row=row + 2, start_column=col, end_row=row + 2, end_column=col + 1)
    ws.cell(row, col, title).fill = ws.parent._ap_styles["card_title_fill"]
    ws.cell(row, col).font = ws.parent._ap_styles["card_title_font"]
    ws.cell(row + 1, col, value).fill = ws.parent._ap_styles["card_fill"]
    ws.cell(row + 1, col).font = ws.parent._ap_styles["card_value_font"]
    ws.cell(row + 2, col, note or "-").fill = ws.parent._ap_styles["card_fill"]
    ws.cell(row + 2, col).font = ws.parent._ap_styles["small_font"]
    for rr in range(row, row + 3):
        for cc in range(col, col + 2):
            ws.cell(rr, cc).border = ws.parent._ap_styles["medium_border"]
            ws.cell(rr, cc).alignment = ws.parent._ap_styles["center"]



def _make_price_sheet(wb, context: Any) -> None:
    ws = wb["04_주가_데이터"]
    price_rows = list(getattr(context, "price_history", []) or [])
    price_summary = getattr(context, "price_summary", {}) or {}
    _title(ws, "주가 데이터·기술적 지표", "Valuation Agent 전용 주가 intake: 종가·이동평균·수익률·MDD·롤링 변동성", end_col=12)
    summary_rows = [
        {"항목": "데이터 행 수", "값": len(price_rows) or price_summary.get("price_rows"), "비고": "valuation_price_history.csv 기준"},
        {"항목": "수집 시작일", "값": price_summary.get("price_start") or (price_rows[0].get("date") if price_rows else None), "비고": "가격 데이터 시작"},
        {"항목": "수집 종료일", "값": price_summary.get("price_end") or (price_rows[-1].get("date") if price_rows else None), "비고": "가격 데이터 종료"},
        {"항목": "현재가", "값": price_summary.get("latest_close") or (price_rows[-1].get("close") if price_rows else None), "비고": "최근 종가"},
        {"항목": "1년 수익률", "값": price_summary.get("return_1y"), "비고": "최근 약 1년"},
        {"항목": "연환산 변동성", "값": price_summary.get("volatility_annualized"), "비고": "일수익률 × √252"},
        {"항목": "MDD", "값": price_summary.get("mdd"), "비고": "기간 중 최대 낙폭"},
        {"항목": "52주 고가", "값": price_summary.get("high_52w"), "비고": "최근 252거래일"},
        {"항목": "52주 저가", "값": price_summary.get("low_52w"), "비고": "최근 252거래일"},
        {"항목": "발행주식 수", "값": price_summary.get("shares_outstanding"), "비고": "DART stockTotqySttus"},
        {"항목": "시가총액", "값": price_summary.get("market_cap"), "비고": "현재가 × 발행주식 수"},
        {"항목": "최근 거래량", "값": price_summary.get("latest_volume"), "비고": "최근 거래일"},
        {"항목": "최근 거래대금", "값": price_summary.get("latest_trading_value"), "비고": "종가 × 거래량"},
        {"항목": "20일 평균 거래대금", "값": price_summary.get("avg_trading_value_20d"), "비고": "유동성 proxy"},
        {"항목": "최근 거래회전율", "값": price_summary.get("turnover_latest"), "비고": "거래량 / 발행주식 수"},
    ]
    _write_table(ws, 4, 1, summary_rows, title="주가 요약")
    start_row = 17
    # 최근 700거래일을 우선 표시하되, 데이터가 없으면 품질 메모를 남깁니다.
    display_rows = price_rows[-700:] if price_rows else []
    _write_table(ws, start_row, 1, display_rows, title="최근 주가 원천 데이터", max_rows=700)
    # Add chart only when enough data exists. Uses columns after translated headers: date=A, close=E, MA20=J, MA60=K, MA120=L.
    try:
        if len(display_rows) >= 30:
            LineChart = wb._ap_LineChart
            Reference = wb._ap_Reference
            chart = LineChart()
            chart.title = "종가·이동평균 추이"
            chart.y_axis.title = "원"
            chart.x_axis.title = "일자"
            header_row = start_row + 1
            data_start = header_row
            data_end = header_row + len(display_rows)
            data = Reference(ws, min_col=5, max_col=5, min_row=data_start, max_row=data_end)
            cats = Reference(ws, min_col=1, min_row=data_start + 1, max_row=data_end)
            chart.add_data(data, titles_from_data=True)
            chart.set_categories(cats)
            chart.height = 8
            chart.width = 18
            ws.add_chart(chart, "Q4")
    except Exception:
        pass

def _add_charts(wb, ws, normalized_rows: int, projection_rows: int, peer_rows: int):
    BarChart = wb._ap_BarChart
    LineChart = wb._ap_LineChart
    Reference = wb._ap_Reference
    if normalized_rows >= 2:
        chart = BarChart()
        chart.title = "매출·영업이익·FCF 추이"
        chart.y_axis.title = "KRW"
        chart.x_axis.title = "연도"
        data = Reference(ws, min_col=2, max_col=4, min_row=23, max_row=23 + normalized_rows)
        cats = Reference(ws, min_col=1, min_row=24, max_row=23 + normalized_rows)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)
        chart.height = 7
        chart.width = 14
        ws.add_chart(chart, "A34")
    if projection_rows >= 2:
        chart = LineChart()
        chart.title = "FCF Projection"
        chart.y_axis.title = "KRW"
        chart.x_axis.title = "연도"
        data = Reference(ws, min_col=6, max_col=7, min_row=23, max_row=23 + projection_rows)
        cats = Reference(ws, min_col=5, min_row=24, max_row=23 + projection_rows)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)
        chart.height = 7
        chart.width = 14
        ws.add_chart(chart, "I34")
    if peer_rows >= 2:
        chart = BarChart()
        chart.title = "Peer P/S 비교"
        chart.y_axis.title = "배수"
        data = Reference(ws, min_col=10, max_col=10, min_row=23, max_row=23 + peer_rows)
        cats = Reference(ws, min_col=9, min_row=24, max_row=23 + peer_rows)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)
        chart.height = 7
        chart.width = 13
        ws.add_chart(chart, "Q34")


def _make_dashboard(wb, company: str, normalized: list[dict[str, Any]], dcf: dict[str, Any], wacc: dict[str, Any], peer: dict[str, Any], ml: dict[str, Any], validation: dict[str, Any], price_summary: dict[str, Any] | None = None, price_history: list[dict[str, Any]] | None = None):
    ws = wb["00_대시보드"]
    _title(ws, f"{company} 독립 가치평가 대시보드", "DCF · WACC · Peer Comps · 주가/민감도 · ML 보조판단 · 검증체크 자동 생성", end_col=12)
    price_summary = price_summary or {}
    price_history = price_history or []
    _dashboard_card(ws, 4, 1, "WACC", _fmt_pct(wacc.get("wacc")), "시장가중/장부가중 혼합")
    _dashboard_card(ws, 4, 3, "DCF 기업가치", _fmt_krw_eok(dcf.get("enterprise_value")), "EV 기준")
    _dashboard_card(ws, 4, 5, "DCF 지분가치", _fmt_krw_eok(dcf.get("equity_value")), "EV + 현금 - 부채 proxy")
    _dashboard_card(ws, 4, 7, "내재주가", _fmt_price(dcf.get("implied_price")), "발행주식 수 기준")
    _dashboard_card(ws, 4, 9, "괴리율", _fmt_pct(dcf.get("upside_downside_pct")), "현재가 대비")
    _dashboard_card(ws, 4, 11, "검증 상태", str(validation.get("status") or "확인 제한"), str(ml.get("label_kr") or ml.get("label") or "ML 확인 제한"))
    _dashboard_card(ws, 7, 1, "현재가", _fmt_price(price_summary.get("latest_close") or dcf.get("latest_close")), "주가 intake")
    _dashboard_card(ws, 7, 3, "1년 수익률", _fmt_pct(price_summary.get("return_1y")), "최근 약 1년")
    _dashboard_card(ws, 7, 5, "MDD", _fmt_pct(price_summary.get("mdd")), "최대 낙폭")
    _dashboard_card(ws, 7, 7, "변동성", _fmt_pct(price_summary.get("volatility_annualized")), "연환산")
    _dashboard_card(ws, 7, 9, "주가 행 수", f"{len(price_history) or price_summary.get('price_rows') or 0:,}행", "차트/대시보드 원천")
    _dashboard_card(ws, 7, 11, "52주 범위", f"{_fmt_price(price_summary.get('low_52w'))}~{_fmt_price(price_summary.get('high_52w'))}", "저가~고가")
    _dashboard_card(ws, 10, 1, "시가총액", _fmt_krw_eok(price_summary.get("market_cap")), "현재가×발행주식 수")
    _dashboard_card(ws, 10, 3, "발행주식 수", f"{float(price_summary.get('shares_outstanding') or 0):,.0f}주" if price_summary.get('shares_outstanding') is not None else "확인 제한", "DART stockTotqySttus")
    _dashboard_card(ws, 10, 5, "20일 평균 거래대금", _fmt_krw_eok(price_summary.get("avg_trading_value_20d")), "유동성 proxy")
    _dashboard_card(ws, 10, 7, "최근 거래회전율", _fmt_pct(price_summary.get("turnover_latest")), "거래량/주식 수")
    _dashboard_card(ws, 10, 9, "ML 보조점수", f"{float(ml.get('composite_score') or 0):.1f}/100" if ml.get('composite_score') is not None else "확인 제한", str(ml.get("label_kr") or ml.get("label") or "보조판단"))
    _dashboard_card(ws, 10, 11, "Peer 수", f"{len(peer.get('peer_rows') or []):,}개", "상대가치 비교")

    row = _section(ws, 15, "핵심 해석", end_col=12)
    interpretation = [
        ["데이터 독립성", "finance_agent 산출물을 읽지 않고 valuation/intake 원천 데이터만 사용"],
        ["모델 구조", "업로드한 파이낸셜 모델링 파일의 구조를 DCF/WACC/Peer/Scenario/Dashboard 코드로 반영"],
        ["활용 방식", "Chair 최종의견 가중합에는 미반영, 보조 가치평가 및 대시보드 다운로드 산출물로 활용"],
        ["주의", "DART·주가·발행주식 수가 부족한 항목은 검증체크 시트에서 경고로 표시"],
    ]
    for r_idx, row_values in enumerate(interpretation, row):
        ws.cell(r_idx, 1, row_values[0]).font = ws.parent._ap_styles["bold_font"]
        ws.cell(r_idx, 2, row_values[1])
        ws.merge_cells(start_row=r_idx, start_column=2, end_row=r_idx, end_column=12)
        for c in range(1, 13):
            ws.cell(r_idx, c).fill = ws.parent._ap_styles["row_fill_1"]
            ws.cell(r_idx, c).border = ws.parent._ap_styles["thin_border"]
            ws.cell(r_idx, c).alignment = ws.parent._ap_styles["left"]

    # Data blocks for charts below dashboard cards.
    start = 26
    hist_headers = ["연도", "매출액", "영업이익", "FCF"]
    for c, h in enumerate(hist_headers, 1):
        ws.cell(start, c, h).fill = ws.parent._ap_styles["header_fill"]
        ws.cell(start, c).font = ws.parent._ap_styles["header_font"]
    for idx, r in enumerate(normalized, start + 1):
        ws.cell(idx, 1, r.get("year"))
        ws.cell(idx, 2, r.get("revenue"))
        ws.cell(idx, 3, r.get("operating_profit"))
        ws.cell(idx, 4, r.get("fcf"))
        for c in range(2, 5):
            ws.cell(idx, c).number_format = '#,##0;[Red](#,##0);-'
    projection = dcf.get("projection") or []
    proj_headers = ["연도", "매출액 추정", "FCF 추정", "PV FCF"]
    for c, h in enumerate(proj_headers, 5):
        ws.cell(start, c, h).fill = ws.parent._ap_styles["header_fill"]
        ws.cell(start, c).font = ws.parent._ap_styles["header_font"]
    for idx, r in enumerate(projection, start + 1):
        ws.cell(idx, 5, r.get("year"))
        ws.cell(idx, 6, r.get("revenue"))
        ws.cell(idx, 7, r.get("fcf"))
        ws.cell(idx, 8, r.get("pv_fcf"))
        for c in range(6, 9):
            ws.cell(idx, c).number_format = '#,##0;[Red](#,##0);-'
    peer_rows = peer.get("peer_rows") or []
    peer_headers = ["기업", "P/S", "PER", "PBR"]
    for c, h in enumerate(peer_headers, 9):
        ws.cell(start, c, h).fill = ws.parent._ap_styles["header_fill"]
        ws.cell(start, c).font = ws.parent._ap_styles["header_font"]
    for idx, r in enumerate(peer_rows, start + 1):
        ws.cell(idx, 9, r.get("company"))
        ws.cell(idx, 10, r.get("psr"))
        ws.cell(idx, 11, r.get("per"))
        ws.cell(idx, 12, r.get("pbr"))
        for c in range(10, 13):
            ws.cell(idx, c).number_format = '0.0x;[Red](0.0x);-'

    _add_charts(wb, ws, len(normalized), len(projection), len(peer_rows))
    for col in range(1, 13):
        ws.column_dimensions[wb._ap_get_col_letter(col)].width = 15
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["D"].width = 18
    ws.column_dimensions["F"].width = 18
    ws.column_dimensions["H"].width = 18



def _make_investor_summary(wb, company: str, normalized: list[dict[str, Any]], dcf: dict[str, Any], wacc: dict[str, Any], peer: dict[str, Any], ml: dict[str, Any], validation: dict[str, Any], price_summary: dict[str, Any] | None = None) -> None:
    """One-page Korean investor view for dashboard/download use."""
    ws = wb["17_투자자요약"]
    price_summary = price_summary or {}
    latest = normalized[-1] if normalized else {}
    _title(ws, f"{company} 투자자용 요약", "Valuation Agent 단독 산출: 재무 원천·주가·DCF·Peer·ML 보조판단을 한 장으로 요약", end_col=10)
    rows = [
        {"구분": "데이터 상태", "핵심값": validation.get("status"), "해석": "PASS이면 workbook/dashboard용 주요 입력값이 준비된 상태"},
        {"구분": "현재가", "핵심값": price_summary.get("latest_close") or dcf.get("latest_close"), "해석": "주가 intake 기준 최근 종가"},
        {"구분": "시가총액", "핵심값": price_summary.get("market_cap"), "해석": "현재가 × 발행주식 수"},
        {"구분": "최근 매출액", "핵심값": latest.get("revenue"), "해석": "DART 기반 정규화 재무제표"},
        {"구분": "최근 영업이익률", "핵심값": latest.get("op_margin"), "해석": "영업이익 / 매출액"},
        {"구분": "최근 FCF margin", "핵심값": latest.get("fcf_margin"), "해석": "FCF / 매출액"},
        {"구분": "WACC", "핵심값": wacc.get("wacc"), "해석": "DCF 할인율"},
        {"구분": "DCF 기업가치", "핵심값": dcf.get("enterprise_value"), "해석": "명시기간 FCF + Terminal Value 현재가치"},
        {"구분": "DCF 내재주가", "핵심값": dcf.get("implied_price"), "해석": "지분가치 / 발행주식 수"},
        {"구분": "현재가 대비 괴리율", "핵심값": dcf.get("upside_downside_pct"), "해석": "내재주가 / 현재가 - 1"},
        {"구분": "1년 수익률", "핵심값": price_summary.get("return_1y"), "해석": "최근 약 1년 주가 변화"},
        {"구분": "MDD", "핵심값": price_summary.get("mdd"), "해석": "수집 기간 중 최대 낙폭"},
        {"구분": "20일 평균 거래대금", "핵심값": price_summary.get("avg_trading_value_20d"), "해석": "거래 유동성 proxy"},
        {"구분": "ML 보조 품질점수", "핵심값": ml.get("composite_score"), "해석": ml.get("label_kr") or ml.get("label")},
        {"구분": "Peer 비교대상", "핵심값": len(peer.get("peer_rows") or []), "해석": "반도체 5개 focal universe"},
    ]
    _write_table(ws, 4, 1, rows, title="투자자 핵심 요약")
    notes = [
        {"체크포인트": "가중합 반영", "내용": "기존 Chair 5개 에이전트 가중합에는 미반영. 보조 가치평가·다운로드 산출물로 사용"},
        {"체크포인트": "Finance와 중복 방지", "내용": "finance_agent 산출물을 읽지 않고 valuation/intake 산출물만 사용"},
        {"체크포인트": "대시보드 연결", "내용": "dashboard_payload.json과 workbook 시트를 그대로 Streamlit/React 다운로드 영역에 연결 가능"},
        {"체크포인트": "해석 주의", "내용": "DCF는 가정 민감도가 크므로 WACC·성장률·FCF margin 민감도 시트와 함께 확인"},
    ]
    _write_table(ws, 22, 1, notes, title="활용 체크포인트")
    for col in range(1, 11):
        ws.column_dimensions[wb._ap_get_col_letter(col)].width = 18
    ws.column_dimensions["C"].width = 45


def create_workbook(
    path: Path,
    *,
    company: str,
    company_dir: str,
    context: Any,
    normalized_financials: list[dict[str, Any]],
    wacc: dict[str, Any],
    dcf: dict[str, Any],
    peer: dict[str, Any],
    ml: dict[str, Any],
    sensitivity: list[dict[str, Any]],
    validation: dict[str, Any],
    dashboard_payload: dict[str, Any],
) -> Path:
    openpyxl, Workbook, BarChart, LineChart, Reference, Comment, Alignment, Border, Font, PatternFill, Side, get_column_letter = _require_openpyxl()
    wb = Workbook()
    wb.remove(wb.active)
    wb._ap_BarChart = BarChart
    wb._ap_LineChart = LineChart
    wb._ap_Reference = Reference
    wb._ap_get_col_letter = get_column_letter
    thin = Side(style="thin", color="D9E2EC")
    medium = Side(style="medium", color="9FB3C8")
    wb._ap_styles = {
        "title_fill": PatternFill("solid", fgColor="0B1F33"),
        "subtitle_fill": PatternFill("solid", fgColor="E6EEF8"),
        "section_fill": PatternFill("solid", fgColor="1F4E78"),
        "header_fill": PatternFill("solid", fgColor="24476B"),
        "row_fill_1": PatternFill("solid", fgColor="FFFFFF"),
        "row_fill_2": PatternFill("solid", fgColor="F8FAFC"),
        "input_fill": PatternFill("solid", fgColor="FFF2CC"),
        "card_title_fill": PatternFill("solid", fgColor="0B1F33"),
        "card_fill": PatternFill("solid", fgColor="F3F6FA"),
        "title_font": Font(color="FFFFFF", bold=True, size=16),
        "subtitle_font": Font(color="0B1F33", size=10),
        "section_font": Font(color="FFFFFF", bold=True),
        "header_font": Font(color="FFFFFF", bold=True),
        "card_title_font": Font(color="FFFFFF", bold=True, size=10),
        "card_value_font": Font(color="0B1F33", bold=True, size=13),
        "bold_font": Font(bold=True, color="0B1F33"),
        "input_font": Font(color="0000FF"),
        "formula_font": Font(color="000000"),
        "small_font": Font(color="475569", size=9),
        "center": Alignment(horizontal="center", vertical="center", wrap_text=True),
        "left": Alignment(horizontal="left", vertical="center", wrap_text=True),
        "right": Alignment(horizontal="right", vertical="center", wrap_text=True),
        "title_align": Alignment(horizontal="center", vertical="center"),
        "thin_border": Border(left=thin, right=thin, top=thin, bottom=thin),
        "medium_border": Border(left=medium, right=medium, top=medium, bottom=medium),
    }
    for tab in TABS:
        ws = wb.create_sheet(tab)
        _apply_base_style(wb, ws)

    _make_dashboard(wb, company, normalized_financials, dcf, wacc, peer, ml, validation, getattr(context, "price_summary", {}) or {}, getattr(context, "price_history", []) or [])
    _make_investor_summary(wb, company, normalized_financials, dcf, wacc, peer, ml, validation, getattr(context, "price_summary", {}) or {})

    ws = wb["01_사용안내"]
    _title(ws, f"{company} Valuation Agent Workbook", "독립 데이터 intake → 모델링 → 검증 → 대시보드 export", end_col=8)
    readme_rows = [
        {"항목": "목적", "내용": "DART/주가/발행주식 수/피어 데이터를 intake하여 WACC·DCF·Peer·ML overlay·대시보드 payload를 자동 생성"},
        {"항목": "Finance Agent와 관계", "내용": "finance_agent 산출물을 읽지 않음. valuation/intake 폴더의 자체 데이터만 사용"},
        {"항목": "모델링 구조", "내용": "업로드한 파이낸셜 모델링 파일의 sheet archetype을 코드화하여 workbook 구조로 반영"},
        {"항목": "단위", "내용": "원천 데이터는 KRW actuals, 요약 표시는 억원/원/배수/비율 형식"},
        {"항목": "색상 규칙", "내용": "노란색/파란 글씨는 조정 가능한 입력값, 검은 글씨는 공식, 진한 남색은 섹션/헤더"},
    ]
    _write_table(ws, 4, 1, readme_rows, title="사용 안내")

    row_sm = _write_table(wb["02_출처맵"], 1, 1, [context.source_map] if isinstance(context.source_map, dict) else [], title="데이터 출처 맵")
    _write_table(wb["02_출처맵"], row_sm, 1, getattr(context, "share_count", []) or [], title="발행주식 수 intake")
    _write_table(wb["03_원천_DART"], 1, 1, getattr(context, "raw_accounts", []) or context.financials, title="DART 원천 계정", max_rows=1500)
    _make_price_sheet(wb, context)
    _write_table(wb["05_정규재무제표"], 1, 1, normalized_financials, title="정규화 재무제표")

    ratio_rows: list[dict[str, Any]] = []
    for r in normalized_financials:
        ratio_rows.append({
            "year": r.get("year"),
            "revenue_growth": r.get("revenue_growth"),
            "op_growth": r.get("op_growth"),
            "op_margin": r.get("op_margin"),
            "net_margin": r.get("net_margin"),
            "roe": r.get("roe"),
            "roa": r.get("roa"),
            "debt_ratio": r.get("debt_ratio"),
            "equity_ratio": r.get("equity_ratio"),
            "cfo_margin": r.get("cfo_margin"),
            "fcf_margin": r.get("fcf_margin"),
            "fcf_conversion": r.get("fcf_conversion"),
        })
    _write_table(wb["06_핵심비율"], 1, 1, ratio_rows, title="수익성·안정성·현금흐름 핵심비율")

    ws = wb["07_WACC"]
    _title(ws, "WACC 산정", "노란 셀은 사용자가 시나리오별로 조정 가능한 입력값입니다.", end_col=6)
    start = 4
    _write_kv(ws, start, "무위험수익률", wacc.get("risk_free_rate"), "valuation_assumptions.json 또는 기본값", input_cell=True); start += 1
    _write_kv(ws, start, "Beta", wacc.get("beta"), "주가 변동성 proxy 또는 사용자 가정", input_cell=True); start += 1
    _write_kv(ws, start, "시장위험프리미엄", wacc.get("market_risk_premium"), "사용자 조정 가능", input_cell=True); start += 1
    _write_kv(ws, start, "자기자본비용", "=B4+B5*B6", "공식: Rf + Beta × MRP", formula_cell=True); start += 1
    _write_kv(ws, start, "세전 차입비용", wacc.get("pre_tax_cost_of_debt"), "사용자 조정 가능", input_cell=True); start += 1
    _write_kv(ws, start, "법인세율", wacc.get("tax_rate"), "사용자 조정 가능", input_cell=True); start += 1
    _write_kv(ws, start, "세후 차입비용", "=B8*(1-B9)", "공식", formula_cell=True); start += 1
    _write_kv(ws, start, "자기자본 비중", wacc.get("equity_weight"), "시장가치/장부가치 기반", input_cell=True); start += 1
    _write_kv(ws, start, "부채 비중", wacc.get("debt_weight"), "부채 proxy 기반", input_cell=True); start += 1
    _write_kv(ws, start, "WACC", "=B11*B7+B12*B10", "공식: E/V×Ke + D/V×Kd(1-T)", formula_cell=True); start += 1
    _write_kv(ws, start, "사용한 시가총액", wacc.get("market_cap_used_for_equity_weight"), "발행주식 수 intake 가능 시 반영"); start += 1
    _write_kv(ws, start, "부채 proxy", wacc.get("debt_proxy_liabilities"), "상세 차입금 데이터 전까지 부채총계 보수 proxy")
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 55

    projection = dcf.get("projection") or []
    _write_table(wb["08_FCF_추정"], 1, 1, projection, title="FCF Projection")

    ws = wb["09_DCF_가치평가"]
    _title(ws, "DCF 가치평가", "명시적 FCF + Terminal Value + 현금 - 부채 proxy", end_col=5)
    dcf_rows = [
        {"metric": "기준연도", "value": dcf.get("base_year"), "note": "최근 정규화 재무제표 연도"},
        {"metric": "기준 매출액", "value": dcf.get("base_revenue"), "note": "DART 기반"},
        {"metric": "매출 CAGR", "value": dcf.get("historical_revenue_cagr"), "note": "과거 재무제표 기반"},
        {"metric": "추정 매출성장률", "value": dcf.get("assumed_revenue_growth"), "note": "최근 추세를 보수적으로 bounded"},
        {"metric": "추정 FCF margin", "value": dcf.get("assumed_fcf_margin"), "note": "최근 3년 평균 기반"},
        {"metric": "WACC", "value": dcf.get("wacc"), "note": "07_WACC 참조"},
        {"metric": "영구성장률", "value": dcf.get("terminal_growth_rate"), "note": "valuation_assumptions.json"},
        {"metric": "FCF 현재가치", "value": dcf.get("pv_fcf"), "note": "명시적 기간 FCF 할인"},
        {"metric": "Terminal Value", "value": dcf.get("terminal_value"), "note": "Gordon Growth"},
        {"metric": "Terminal 현재가치", "value": dcf.get("pv_terminal_value"), "note": "Terminal Value 할인"},
        {"metric": "기업가치(EV)", "value": dcf.get("enterprise_value"), "note": "PV FCF + PV Terminal"},
        {"metric": "지분가치", "value": dcf.get("equity_value"), "note": "EV + 현금 - 부채 proxy"},
        {"metric": "발행주식 수", "value": dcf.get("shares_outstanding"), "note": "DART stockTotqySttus 또는 확인 제한"},
        {"metric": "현재가", "value": dcf.get("latest_close"), "note": "주가 intake"},
        {"metric": "DCF 내재주가", "value": dcf.get("implied_price"), "note": "지분가치 / 발행주식 수"},
        {"metric": "현재가 대비 괴리율", "value": dcf.get("upside_downside_pct"), "note": "내재주가 / 현재가 - 1"},
    ]
    _write_table(ws, 4, 1, dcf_rows, title="DCF 결과 요약")

    _write_table(wb["10_피어비교"], 1, 1, peer.get("peer_rows") or [], title="Peer Comps / 상대가치")

    ws = wb["11_ML_보조판단"]
    row = _write_table(ws, 1, 1, ml.get("factors") or [], title="ML 보조판단 요인")
    summary_rows = [
        {"항목": "방법", "값": ml.get("method_kr") or ml.get("method")},
        {"항목": "종합점수", "값": ml.get("composite_score")},
        {"항목": "라벨", "값": ml.get("label_kr") or ml.get("label")},
        {"항목": "클러스터", "값": ml.get("kmeans_peer_cluster")},
        {"항목": "주의", "값": ml.get("note_kr") or ml.get("note")},
    ]
    _write_table(ws, row, 1, summary_rows, title="ML Overlay Summary")

    _write_table(wb["12_민감도"], 1, 1, sensitivity, title="WACC × 영구성장률 민감도")
    _write_table(wb["13_검증체크"], 1, 1, validation.get("issues") or [], title="검증 체크")
    _write_table(wb["14_대시보드_JSON"], 1, 1, [{"payload_key": k, "value": str(v)[:32760]} for k, v in dashboard_payload.items()], title="Dashboard Payload Export")
    _write_table(wb["15_감사추적"], 1, 1, validation.get("audit_trail") or [], title="Audit Trail")
    _write_table(wb["16_모델링_설계"], 1, 1, context.template_catalog or [], title="업로드 파이낸셜 모델링 파일에서 추출한 설계 archetype")

    # Global finishing touches.
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if cell.value is None:
                    continue
                cell.alignment = ws.parent._ap_styles["left"] if cell.column == 1 else ws.parent._ap_styles["left"]
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    cell.font = ws.parent._ap_styles["formula_font"]
        # Keep rows readable.
        for r in range(1, ws.max_row + 1):
            ws.row_dimensions[r].height = max(ws.row_dimensions[r].height or 20, 20)

    # Source comments for key assumption cells.
    try:
        wb["07_WACC"]["B4"].comment = Comment("Source: valuation/intake/valuation_assumptions.json", "AlphaProve")
        wb["09_DCF_가치평가"]["B18"].comment = Comment("Source: DART share-count intake where available", "AlphaProve")
    except Exception:
        pass

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path
