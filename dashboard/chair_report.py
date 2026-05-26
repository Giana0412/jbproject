"""
chair_report.py
Chair Agent 최종 보고서 렌더러

렌더링 흐름:
  1. 보고서 파일 탐색 및 캐시 로드
  2. 마크다운 → HTML 변환 (인라인·블록 요소 파서)
  3. CSS 주입 후 Streamlit HTML로 출력

상태 분기:
  - 미선택: 기업/분야 선택 안내
  - 파일 없음: 보고서 미생성 안내
  - 정상: 보고서 본문 렌더링
"""

from __future__ import annotations

import re
from html import escape
from pathlib import Path

import streamlit as st

from dashboard.state import get_chair_report_dir


# ──────────────────────────────────────────────
# 상수 / 토큰
# ──────────────────────────────────────────────

_CSS_PRIMARY        = "#1a56db"
_CSS_BORDER         = "#e5e7eb"
_CSS_BORDER_LIGHT   = "#f3f4f6"
_CSS_BG_LIGHT       = "#f9fafb"
_CSS_BG_SECTION     = "#f3f4f6"
_CSS_BG_TABLE       = "#f9fafb"
_CSS_TEXT_DARK      = "#111827"
_CSS_TEXT_BODY      = "#374151"
_CSS_TEXT_MUTE      = "#6b7280"
_CSS_POS_BG         = "#ecfdf5"
_CSS_POS_TEXT       = "#065f46"
_CSS_POS_BORDER     = "#6ee7b7"
_CSS_NEG_BG         = "#fef2f2"
_CSS_NEG_TEXT       = "#7f1d1d"
_CSS_NEG_BORDER     = "#fca5a5"
_CSS_HOLD_BG        = "#fffbeb"
_CSS_HOLD_TEXT      = "#78350f"
_CSS_HOLD_BORDER    = "#fcd34d"


# ──────────────────────────────────────────────
# 정규식 사전 컴파일
# ──────────────────────────────────────────────

_RE_CODE_FENCE  = re.compile(r"^```\s*([A-Za-z0-9_+.#-]*)\s*$")
_RE_HEADING     = re.compile(r"^(#{1,6})\s+(.+)$")
_RE_ORDERED     = re.compile(r"^(\s*)\d+\.\s+(.+)$")
_RE_UNORDERED   = re.compile(r"^(\s*)[-*]\s+(.+)$")
_RE_INLINE_CODE = re.compile(r"`([^`]+)`")
_RE_BOLD        = re.compile(r"\*\*([^*]+)\*\*")
_RE_ITALIC      = re.compile(r"\*([^*]+)\*")
_RE_LANG_CLEAN  = re.compile(r"[^A-Za-z0-9_+.#-]")
_RE_HR          = re.compile(r"^-{3,}$")
_RE_TABLE_SEP   = re.compile(r":?-{3,}:?")


# ──────────────────────────────────────────────
# 파일 탐색 및 캐시 로드
# ──────────────────────────────────────────────

def _resolve_report_path(chair_dir: Path) -> Path | None:
    """디렉터리에서 가장 최근 수정된 *_chair_report.md 파일을 반환합니다."""
    candidates = sorted(
        chair_dir.glob("*_chair_report.md"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return candidates[0] if candidates else None


@st.cache_data(show_spinner=False)
def _load_report_text(report_path: str, modified_time: float) -> str:
    """보고서 파일을 읽어 텍스트로 반환합니다. (수정 시각 기반 캐시 무효화)"""
    _ = modified_time  # 캐시 키로만 사용
    return Path(report_path).read_text(encoding="utf-8")


# ──────────────────────────────────────────────
# 인라인 마크다운 변환기
# ──────────────────────────────────────────────

def _escape_and_inline(text: str) -> str:
    """HTML 이스케이프 후 인라인 Markdown(코드·굵게·기울임)을 변환합니다."""
    text = escape(text)
    text = _RE_INLINE_CODE.sub(r"<code>\1</code>", text)
    text = _RE_BOLD.sub(r"<strong>\1</strong>", text)
    text = _RE_ITALIC.sub(r"<em>\1</em>", text)
    return text


def _lang_class(language: str) -> str:
    """코드 블록 언어를 안전한 CSS 클래스 문자열로 변환합니다."""
    clean = _RE_LANG_CLEAN.sub("", language.strip())
    return f' class="language-{escape(clean)}"' if clean else ""


# ──────────────────────────────────────────────
# 테이블 파서
# ──────────────────────────────────────────────

def _is_separator_row(line: str) -> bool:
    """GFM 테이블 구분자 행(---|:---:|...)인지 확인합니다."""
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return bool(cells) and all(_RE_TABLE_SEP.fullmatch(c) for c in cells)


def _split_row(line: str) -> list[str]:
    """테이블 행을 셀 리스트로 분리합니다."""
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _flush_table(html: list[str], table_lines: list[str]) -> None:
    """누적된 테이블 라인을 <table> HTML로 변환해 html 리스트에 추가합니다."""
    if len(table_lines) < 2 or not _is_separator_row(table_lines[1]):
        # 구분자 없으면 일반 단락으로 폴백
        for line in table_lines:
            html.append(f"<p>{_escape_and_inline(line.strip())}</p>")
        return

    headers = _split_row(table_lines[0])
    data_rows = [_split_row(line) for line in table_lines[2:]]

    html.append('<div class="cr-table-wrap"><table class="cr-table">')
    html.append("<thead><tr>")
    for h in headers:
        html.append(f"<th>{_escape_and_inline(h)}</th>")
    html.append("</tr></thead>")

    if data_rows:
        html.append("<tbody>")
        for row in data_rows:
            html.append("<tr>")
            for col_idx in range(len(headers)):
                cell = row[col_idx] if col_idx < len(row) else ""
                html.append(f"<td>{_escape_and_inline(cell)}</td>")
            html.append("</tr>")
        html.append("</tbody>")

    html.append("</table></div>")


# ──────────────────────────────────────────────
# 블록 마크다운 → HTML 변환기
# ──────────────────────────────────────────────

def _markdown_to_html(markdown: str) -> str:
    """마크다운 문자열을 보고서용 HTML로 변환합니다."""
    html: list[str] = []

    # ── 코드 블록 상태
    in_code: bool = False
    code_lang: str = ""
    code_lines: list[str] = []

    # ── 테이블 버퍼
    table_lines: list[str] = []

    # ── 중첩 리스트 스택
    list_stack: list[tuple[int, str]] = []
    li_open: bool = False

    # ── 헬퍼: 리스트 스택 전부 닫기

    def close_all_lists() -> None:
        nonlocal li_open
        while list_stack:
            if li_open:
                html.append("</li>")
                li_open = False
            _, kind = list_stack.pop()
            html.append(f"</{kind}>")

    # ── 헬퍼: 중첩 리스트 깊이 조정

    def emit_list_item(indent: int, kind: str, content: str) -> None:
        nonlocal li_open

        if list_stack:
            top_indent, top_kind = list_stack[-1]

            if indent > top_indent:
                html.append(f'<{kind} class="cr-list">')
                list_stack.append((indent, kind))
                li_open = False

            elif indent < top_indent:
                while list_stack and list_stack[-1][0] > indent:
                    if li_open:
                        html.append("</li>")
                        li_open = False
                    _, k = list_stack.pop()
                    html.append(f"</{k}>")
                if li_open:
                    html.append("</li>")
                    li_open = False

            else:
                if li_open:
                    html.append("</li>")
                    li_open = False

        else:
            html.append(f'<{kind} class="cr-list">')
            list_stack.append((indent, kind))

        html.append(f"<li>{content}")
        li_open = True

    # ── 헬퍼: 테이블 플러시

    def flush_table() -> None:
        nonlocal table_lines
        if table_lines:
            close_all_lists()
            _flush_table(html, table_lines)
            table_lines = []

    # ── 본 파싱 루프

    for raw in markdown.splitlines():
        line = raw.rstrip()
        stripped = line.strip()

        # 1) 코드 펜스
        fence_match = _RE_CODE_FENCE.match(stripped)
        if fence_match:
            flush_table()
            if in_code:
                html.append(
                    f"<pre><code{_lang_class(code_lang)}>"
                    + escape("\n".join(code_lines))
                    + "</code></pre>"
                )
                code_lines, code_lang, in_code = [], "", False
            else:
                close_all_lists()
                code_lang = fence_match.group(1) or ""
                in_code = True
            continue

        # 2) 코드 블록 내부
        if in_code:
            code_lines.append(line)
            continue

        # 3) 테이블 행
        if stripped.startswith("|") and "|" in stripped:
            table_lines.append(stripped)
            continue

        flush_table()

        # 4) 빈 행
        if not stripped:
            close_all_lists()
            continue

        # 5) 수평선
        if _RE_HR.fullmatch(stripped):
            close_all_lists()
            html.append("<hr>")
            continue

        # 6) 제목
        heading = _RE_HEADING.match(stripped)
        if heading:
            close_all_lists()
            level = min(len(heading.group(1)), 6)
            html.append(f"<h{level}>{_escape_and_inline(heading.group(2))}</h{level}>")
            continue

        # 7) 인용
        if stripped.startswith(">"):
            close_all_lists()
            quote_text = stripped.lstrip(">").strip()
            html.append(f"<blockquote>{_escape_and_inline(quote_text)}</blockquote>")
            continue

        # 8) 목록 항목
        ordered   = _RE_ORDERED.match(line)
        unordered = _RE_UNORDERED.match(line)
        if ordered or unordered:
            m      = ordered or unordered
            kind   = "ol" if ordered else "ul"
            indent = len(m.group(1))
            parts  = m.group(2).split(" / ")
            for part in parts:
                emit_list_item(indent, kind, _escape_and_inline(part))
            continue

        # 9) 일반 단락
        close_all_lists()
        html.append(f"<p>{_escape_and_inline(stripped)}</p>")

    # ── 루프 종료 후 잔여 상태 정리
    flush_table()
    close_all_lists()

    if in_code:
        html.append(
            f"<pre><code{_lang_class(code_lang)}>"
            + escape("\n".join(code_lines))
            + "</code></pre>"
        )

    return "\n".join(html)


# ──────────────────────────────────────────────
# CSS 주입
# ──────────────────────────────────────────────

def _inject_css() -> None:
    """Chair 보고서 전용 CSS를 Streamlit에 주입합니다."""
    st.markdown(
        f"""
        <style>
            /* ── 레이아웃 쉘 ── */
            .main-shell {{
                max-width: 780px;
                margin: 0 auto;
                padding: 0 0 40px;
                font-family: -apple-system, "Pretendard", "Apple SD Gothic Neo", sans-serif;
            }}

            /* ── 보고서 헤더 ── */
            .cr-header {{
                display: flex;
                justify-content: space-between;
                align-items: flex-start;
                padding-bottom: 20px;
                margin-bottom: 24px;
                border-bottom: 1px solid {_CSS_BORDER};
            }}
            .page-title {{
                font-size: 22px;
                font-weight: 700;
                color: {_CSS_TEXT_DARK};
                margin: 0 0 4px;
                letter-spacing: -0.3px;
            }}
            .page-copy {{
                font-size: 13px;
                color: {_CSS_TEXT_MUTE};
                margin: 0;
            }}

            /* ── 배지 필 ── */
            .selection-row {{
                display: flex;
                flex-wrap: wrap;
                gap: 6px;
                margin-top: 8px;
            }}
            .cr-pills {{
                justify-content: flex-end;
                margin-top: 0;
            }}
            .selection-pill {{
                font-size: 11px;
                font-weight: 500;
                padding: 3px 10px;
                border-radius: 20px;
                border: 1px solid {_CSS_BORDER};
                color: {_CSS_TEXT_MUTE};
                background: {_CSS_BG_LIGHT};
                white-space: nowrap;
            }}

            /* ── 최종 의견 카드 ── */
            .cr-verdict-card {{
                display: flex;
                align-items: flex-start;
                gap: 14px;
                background: {_CSS_BG_LIGHT};
                border: 1px solid {_CSS_BORDER};
                border-radius: 14px;
                padding: 16px 20px;
                margin-bottom: 28px;
            }}
            .cr-verdict-badge {{
                display: inline-flex;
                align-items: center;
                justify-content: center;
                font-size: 13px;
                font-weight: 700;
                padding: 6px 16px;
                border-radius: 20px;
                white-space: nowrap;
                flex-shrink: 0;
            }}
            .cr-verdict-badge.hold {{
                background: {_CSS_HOLD_BG};
                color: {_CSS_HOLD_TEXT};
                border: 1px solid {_CSS_HOLD_BORDER};
            }}
            .cr-verdict-badge.buy {{
                background: {_CSS_POS_BG};
                color: {_CSS_POS_TEXT};
                border: 1px solid {_CSS_POS_BORDER};
            }}
            .cr-verdict-badge.sell {{
                background: {_CSS_NEG_BG};
                color: {_CSS_NEG_TEXT};
                border: 1px solid {_CSS_NEG_BORDER};
            }}
            .cr-verdict-text {{
                font-size: 14px;
                color: {_CSS_TEXT_BODY};
                line-height: 1.7;
                margin: 4px 0 0;
            }}
            .cr-verdict-text strong {{
                color: {_CSS_TEXT_DARK};
                font-weight: 600;
            }}

            /* ── 섹션 제목 ── */
            .cr-body h1 {{
                font-size: 20px;
                font-weight: 700;
                color: {_CSS_TEXT_DARK};
                margin: 32px 0 14px;
                letter-spacing: -0.3px;
                padding-bottom: 8px;
                border-bottom: 2px solid {_CSS_PRIMARY};
                display: inline-block;
            }}
            .cr-body h2 {{
                font-size: 16px;
                font-weight: 700;
                color: {_CSS_TEXT_DARK};
                margin: 28px 0 12px;
                padding-left: 10px;
                border-left: 3px solid {_CSS_PRIMARY};
            }}
            .cr-body h3 {{
                font-size: 14px;
                font-weight: 600;
                color: {_CSS_TEXT_MUTE};
                margin: 20px 0 8px;
                text-transform: uppercase;
                letter-spacing: 0.06em;
            }}

            /* ── 본문 단락 ── */
            .cr-body {{
                line-height: 1.85;
            }}
            .cr-body p {{
                font-size: 14px;
                color: {_CSS_TEXT_BODY};
                margin: 0 0 14px;
            }}

            /* ── 신호 방향 카드 그리드 ── */
            .cr-signal-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
                gap: 10px;
                margin: 14px 0 20px;
            }}
            .cr-signal-card {{
                background: #fff;
                border: 1px solid {_CSS_BORDER};
                border-radius: 12px;
                padding: 12px 14px;
            }}
            .cr-signal-title {{
                font-size: 11px;
                font-weight: 600;
                color: {_CSS_TEXT_MUTE};
                text-transform: uppercase;
                letter-spacing: 0.06em;
                margin: 0 0 6px;
            }}
            .cr-signal-dir {{
                display: flex;
                align-items: center;
                gap: 6px;
                font-size: 13px;
                font-weight: 600;
            }}
            .cr-signal-dir .cr-dot {{
                width: 7px;
                height: 7px;
                border-radius: 50%;
                flex-shrink: 0;
            }}
            .cr-signal-dir.pos {{ color: {_CSS_POS_TEXT}; }}
            .cr-signal-dir.pos .cr-dot {{ background: #10b981; }}
            .cr-signal-dir.neg {{ color: {_CSS_NEG_TEXT}; }}
            .cr-signal-dir.neg .cr-dot {{ background: #ef4444; }}

            /* ── 인용 블록 ── */
            .cr-body blockquote {{
                margin: 16px 0;
                padding: 12px 16px;
                border-left: 3px solid {_CSS_PRIMARY};
                border-radius: 0 10px 10px 0;
                background: {_CSS_BG_LIGHT};
                color: {_CSS_TEXT_BODY};
                font-size: 14px;
                line-height: 1.7;
            }}

            /* ── 테이블 래퍼 ── */
            .cr-table-wrap {{
                overflow-x: auto;
                margin: 14px 0 20px;
                border: 1px solid {_CSS_BORDER};
                border-radius: 12px;
            }}
            .cr-table {{
                width: 100%;
                border-collapse: collapse;
                background: #fff;
                font-size: 13px;
            }}
            .cr-table th {{
                padding: 10px 14px;
                background: {_CSS_BG_TABLE};
                color: {_CSS_TEXT_DARK};
                text-align: left;
                font-weight: 700;
                font-size: 12px;
                border-bottom: 1px solid {_CSS_BORDER};
                white-space: nowrap;
            }}
            .cr-table td {{
                padding: 10px 14px;
                color: {_CSS_TEXT_BODY};
                border-bottom: 1px solid {_CSS_BORDER_LIGHT};
                vertical-align: top;
            }}
            .cr-table tr:last-child td {{ border-bottom: 0; }}
            .cr-table tr:hover td {{ background: {_CSS_BG_LIGHT}; }}

            /* ── 목록 ── */
            .cr-list {{
                padding-left: 0;
                margin: 0 0 16px;
                list-style: none;
            }}
            .cr-list li {{
                font-size: 14px;
                color: {_CSS_TEXT_BODY};
                padding: 7px 0 7px 18px;
                border-bottom: 1px solid {_CSS_BORDER_LIGHT};
                position: relative;
                line-height: 1.7;
            }}
            .cr-list li:last-child {{ border-bottom: none; }}
            .cr-list li::before {{
                content: '';
                position: absolute;
                left: 0;
                top: 14px;
                width: 5px;
                height: 5px;
                border-radius: 50%;
                background: {_CSS_BORDER};
            }}
            .cr-list li strong {{
                color: {_CSS_TEXT_DARK};
                font-weight: 600;
            }}
            .cr-list .cr-list {{
                margin-top: 6px;
                margin-bottom: 0;
                padding-left: 14px;
            }}
            .cr-list .cr-list li::before {{
                background: transparent;
                border: 1.5px solid {_CSS_BORDER};
            }}

            /* ── 안내 문구 ── */
            .cr-notice {{
                font-size: 12px;
                color: {_CSS_TEXT_MUTE};
                background: {_CSS_BG_LIGHT};
                border: 1px solid {_CSS_BORDER};
                border-radius: 8px;
                padding: 10px 14px;
                margin-top: 24px;
                line-height: 1.6;
            }}

            /* ── 빈 상태 ── */
            .cr-empty {{
                text-align: center;
                padding: 60px 0;
                font-size: 14px;
                color: {_CSS_TEXT_MUTE};
            }}

            /* ── 구분선 ── */
            .cr-body hr {{
                border: 0;
                border-top: 1px solid {_CSS_BORDER};
                margin: 24px 0;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ──────────────────────────────────────────────
# 상태별 렌더링 함수
# ──────────────────────────────────────────────

def _render_empty_state(sector_label: str) -> None:
    st.markdown(
        f"""
        <main class="main-shell">
            <div class="selection-row">
                <span class="selection-pill">{sector_label or "분야 미선택"}</span>
            </div>
            <h1 class="page-title">Chair 보고서</h1>
            <p class="page-copy">기업을 선택하면 Chair Agent 최종 보고서가 표시됩니다.</p>
        </main>
        """,
        unsafe_allow_html=True,
    )


def _render_not_found(sector_label: str, company_label: str) -> None:
    st.markdown(
        f"""
        <main class="main-shell">
            <div class="cr-header">
                <div>
                    <h1 class="page-title">{company_label}</h1>
                    <p class="page-copy">Chair Agent 최종 보고서</p>
                </div>
                <div class="selection-row cr-pills">
                    <span class="selection-pill">{sector_label}</span>
                    <span class="selection-pill">{company_label}</span>
                </div>
            </div>
            <div class="cr-empty">Chair 보고서 파일을 찾을 수 없습니다.</div>
        </main>
        """,
        unsafe_allow_html=True,
    )


def _verdict_class(text: str) -> str:
    if any(k in text for k in ("매수", "buy", "BUY")):
        return "buy"
    if any(k in text for k in ("매도", "sell", "SELL")):
        return "sell"
    return "hold"


_RE_SIGNAL_BLOCK = re.compile(
    r"(?:재무|시장|기술|가치평가|이슈|거시)[^\n]*(?:양\(\+\)|음\(-\)|양\+|음-|우호|부담)[^\n]*",
    re.MULTILINE,
)
_RE_VERDICT_LINE = re.compile(
    r"^(?:최종\s*의견|final\s*opinion|verdict)[^\n]*$",
    re.IGNORECASE | re.MULTILINE,
)
_DOMAIN_LABELS: dict[str, str] = {
    "재무": "재무 분석",
    "시장": "시장 분석",
    "기술": "기술 분석",
    "가치평가": "가치평가",
    "이슈": "이슈 분석",
    "거시": "거시경제",
}


def _signal_direction(text: str) -> tuple[str, str]:
    if any(k in text for k in ("양(+)", "양+", "우호")):
        return ("우호 (양+)", "pos")
    return ("부담 (음−)", "neg")


def _build_verdict_html(verdict_label: str, one_liner: str) -> str:
    cls = _verdict_class(verdict_label)
    return (
        f'<div class="cr-verdict-card">'
        f'<span class="cr-verdict-badge {cls}">{escape(verdict_label)}</span>'
        f'<p class="cr-verdict-text">{_escape_and_inline(one_liner)}</p>'
        f'</div>'
    )


def _build_signal_grid(report_text: str) -> str:
    cards: list[str] = []
    for domain, label in _DOMAIN_LABELS.items():
        pattern = re.compile(
            rf"{domain}[^\n]*(?:양\(\+\)|음\(-\)|양\+|음-|우호|부담)[^\n]*",
            re.MULTILINE,
        )
        match = pattern.search(report_text)
        if match:
            direction, cls = _signal_direction(match.group())
            cards.append(
                f'<div class="cr-signal-card">'
                f'<p class="cr-signal-title">{label}</p>'
                f'<div class="cr-signal-dir {cls}">'
                f'<span class="cr-dot"></span>{direction}</div>'
                f'</div>'
            )
    if not cards:
        return ""
    return (
        '<p style="font-size:11px;font-weight:600;color:#6b7280;'
        'letter-spacing:0.06em;text-transform:uppercase;margin:24px 0 10px;">'
        '영역별 방향성 신호</p>'
        f'<div class="cr-signal-grid">{"".join(cards)}</div>'
    )


# ──────────────────────────────────────────────
# [수정] 최종 의견 추출 함수 (별도 분리)
# ──────────────────────────────────────────────

# 최종 의견 키워드 패턴: "매수 / 보유 / 매도" 단어를 줄 어디서든 감지
_RE_VERDICT_KEYWORD = re.compile(r"(?<![가-힣A-Za-z])(매수|보유|매도)(?![가-힣A-Za-z])")

# 최종 의견 섹션 헤더 패턴: "최종 의견", "최종의견" 등이 포함된 줄
_RE_VERDICT_SECTION = re.compile(
    r"(?:최종\s*의견|최종\s*판단|final\s*opinion|verdict)",
    re.IGNORECASE,
)

# 한 줄 결론 패턴
_RE_ONE_LINER = re.compile(r"\*{0,2}한\s*줄\s*결론\s*[:：]\*{0,2}\s*(.+)")


def _extract_verdict(report_text: str) -> tuple[str, str]:
    """
    보고서 텍스트에서 최종 의견(매수/보유/매도)과 한 줄 결론을 추출합니다.

    탐색 우선순위:
      1. "최종 의견" 섹션 헤더 근처 줄에서 키워드 탐색
      2. 전체 텍스트에서 키워드가 포함된 첫 번째 줄 탐색
      3. 둘 다 없으면 기본값 "보유" 반환

    Returns:
        (verdict_label, one_liner)
    """
    lines = report_text.splitlines()
    verdict_label = ""
    one_liner = ""

    # ── 1단계: "최종 의견" 섹션 헤더를 찾고 그 근방(±5줄)에서 키워드 탐색
    for i, ln in enumerate(lines):
        if _RE_VERDICT_SECTION.search(ln):
            # 헤더 줄 자체 포함 + 이후 5줄 범위 탐색
            search_range = lines[i : i + 6]
            for sub_ln in search_range:
                m = _RE_VERDICT_KEYWORD.search(sub_ln.strip())
                if m:
                    verdict_label = m.group(1)
                    break
            if verdict_label:
                # 한 줄 결론 탐색: 키워드 발견 위치 이후 6줄
                kw_idx = i + next(
                    (j for j, sl in enumerate(search_range) if _RE_VERDICT_KEYWORD.search(sl)),
                    0,
                )
                for j in range(kw_idx + 1, min(kw_idx + 7, len(lines))):
                    candidate = lines[j].strip()
                    if not candidate:
                        continue
                    ol_match = _RE_ONE_LINER.search(candidate)
                    if ol_match:
                        one_liner = ol_match.group(1).strip()
                    elif one_liner == "":
                        one_liner = candidate
                    break
                break

    # ── 2단계: 섹션 헤더 없이 키워드 단독 줄 탐색 (기존 방식 보완)
    if not verdict_label:
        for i, ln in enumerate(lines):
            stripped = ln.strip()
            # 마크다운 기호 제거 후 키워드만 남는 줄
            cleaned = re.sub(r"[#*`>\-]", "", stripped).strip()
            m = _RE_VERDICT_KEYWORD.fullmatch(cleaned)
            if m:
                verdict_label = m.group(1)
                for j in range(i + 1, min(i + 7, len(lines))):
                    candidate = lines[j].strip()
                    if not candidate:
                        continue
                    ol_match = _RE_ONE_LINER.search(candidate)
                    if ol_match:
                        one_liner = ol_match.group(1).strip()
                    elif one_liner == "":
                        one_liner = candidate
                    break
                break

    # ── 3단계: 전체 텍스트에서 키워드가 포함된 첫 줄 탐색 (최후 수단)
    if not verdict_label:
        for i, ln in enumerate(lines):
            m = _RE_VERDICT_KEYWORD.search(ln.strip())
            if m:
                verdict_label = m.group(1)
                for j in range(i + 1, min(i + 7, len(lines))):
                    candidate = lines[j].strip()
                    if not candidate:
                        continue
                    ol_match = _RE_ONE_LINER.search(candidate)
                    if ol_match:
                        one_liner = ol_match.group(1).strip()
                    elif one_liner == "":
                        one_liner = candidate
                    break
                break

    # ── 기본값
    if not verdict_label:
        verdict_label = "보유"

    return verdict_label, one_liner


def _render_report_body(sector_label: str, company_label: str, report_text: str, report_html: str) -> None:
    """변환된 HTML을 보고서 레이아웃으로 렌더링합니다."""

    verdict_label, one_liner = _extract_verdict(report_text)

    if one_liner:
        verdict_html = _build_verdict_html(verdict_label, one_liner)
    else:
        verdict_html = (
            f'<div class="cr-verdict-card">'
            f'<span class="cr-verdict-badge {_verdict_class(verdict_label)}">{escape(verdict_label)}</span>'
            f'</div>'
        )

    signal_html = _build_signal_grid(report_text)

    st.markdown(
        f"""
        <main class="main-shell">
            <div class="cr-header">
                <div>
                    <h1 class="page-title">{company_label}</h1>
                    <p class="page-copy">Chair Agent 종합 투자 보고서</p>
                </div>
                <div class="selection-row cr-pills">
                    <span class="selection-pill">{sector_label}</span>
                    <span class="selection-pill">{company_label}</span>
                </div>
            </div>
            {verdict_html}
            {signal_html}
            <section class="cr-body">{report_html}</section>
            <div class="cr-notice">
                양수·음수 같은 원천 신호는 내부 계산용이며, 투자자용 보고서에서는
                <strong>우호·중립·부담</strong>의 의미로 해석합니다.
                본 보고서는 투자 참고용이며, 최종 투자 판단은 본인 책임입니다.
            </div>
        </main>
        """,
        unsafe_allow_html=True,
    )


# ──────────────────────────────────────────────
# 메인 렌더러
# ──────────────────────────────────────────────

def render_chair_report() -> None:
    """
    Chair 보고서 탭 메인 렌더링.

    session_state에서 selected_sector / company_name을 읽어
    상태(미선택 → 파일 없음 → 정상)에 따라 적절한 뷰를 출력합니다.
    """
    _inject_css()

    selected_sector = st.session_state.get("selected_sector")
    company_name    = st.session_state.get("company_name")
    chair_dir       = get_chair_report_dir()

    sector_label  = escape(selected_sector or "")
    company_label = escape(company_name    or "")

    if not (chair_dir and selected_sector and company_name):
        _render_empty_state(sector_label)
        return

    report_path = _resolve_report_path(chair_dir)
    if report_path is None:
        _render_not_found(sector_label, company_label)
        return

    report_text = _load_report_text(str(report_path), report_path.stat().st_mtime)
    report_html = _markdown_to_html(report_text)
    _render_report_body(sector_label, company_label, report_text, report_html)