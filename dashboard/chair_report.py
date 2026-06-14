"""
보고서 전문 페이지 렌더러.

사이드바에서 선택한 분야/기업을 기준으로 다음 경로의 Markdown 보고서를
그대로 읽어 Streamlit Markdown으로 표시합니다.

data/<sector>/<company_name>/chair/<company_name>_chair_report.md
"""

from __future__ import annotations

from html import escape
from pathlib import Path

import streamlit as st

from dashboard.state import get_chair_report_dir


def _resolve_report_path(chair_dir: Path, company_name: str) -> Path:
    """선택 기업에 대응하는 Chair 보고서 전문 경로를 반환합니다."""
    return chair_dir / f"{company_name}_chair_report.md"


@st.cache_data(show_spinner=False)
def _load_report_text(report_path: str, modified_time: float) -> str:
    """보고서 파일을 읽어 반환합니다. 수정 시각을 캐시 키에 포함합니다."""
    _ = modified_time
    return Path(report_path).read_text(encoding="utf-8")


def _inject_css() -> None:
    """보고서 전문 페이지용 최소 스타일을 주입합니다."""
    st.markdown(
        """
        <style>
            .stApp {
                background: #ffffff;
            }

            [data-testid="stAppViewContainer"] {
                background: #ffffff;
            }

            section.main > div.block-container {
                max-width: 920px;
                padding: 42px 48px 72px;
            }

            .full-report-header {
                margin: 0 0 30px;
                padding: 0 0 22px;
                border-bottom: 1px solid #e5e7eb;
            }

            .full-report-kicker {
                margin: 0 0 8px;
                color: #6b7280;
                font-size: 13px;
                font-weight: 600;
            }

            .full-report-title {
                margin: 0;
                color: #111827;
                font-size: 28px;
                font-weight: 700;
                line-height: 1.3;
                letter-spacing: 0;
            }

            .full-report-meta {
                display: flex;
                flex-wrap: wrap;
                gap: 8px;
                margin-top: 14px;
            }

            .full-report-pill {
                display: inline-flex;
                align-items: center;
                min-height: 28px;
                padding: 4px 10px;
                border: 1px solid #e5e7eb;
                border-radius: 6px;
                color: #4b5563;
                background: #ffffff;
                font-size: 12px;
                line-height: 1.4;
            }

            .full-report-empty {
                margin-top: 36px;
                padding: 28px 0;
                color: #6b7280;
                font-size: 15px;
                line-height: 1.7;
            }

            .full-report-path {
                display: block;
                margin-top: 10px;
                color: #6b7280;
                font-size: 12px;
                word-break: break-all;
            }

            section.main div[data-testid="stMarkdownContainer"] {
                color: #1f2937;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Pretendard",
                    "Apple SD Gothic Neo", "Noto Sans KR", sans-serif;
                line-height: 1.78;
            }

            section.main div[data-testid="stMarkdownContainer"] h1,
            section.main div[data-testid="stMarkdownContainer"] h2,
            section.main div[data-testid="stMarkdownContainer"] h3,
            section.main div[data-testid="stMarkdownContainer"] h4 {
                color: #111827;
                letter-spacing: 0;
                line-height: 1.35;
            }

            section.main div[data-testid="stMarkdownContainer"] h1 {
                margin: 34px 0 18px;
                padding-bottom: 12px;
                border-bottom: 1px solid #e5e7eb;
                font-size: 26px;
                font-weight: 700;
            }

            section.main div[data-testid="stMarkdownContainer"] h2 {
                margin: 32px 0 14px;
                font-size: 21px;
                font-weight: 700;
            }

            section.main div[data-testid="stMarkdownContainer"] h3 {
                margin: 26px 0 12px;
                font-size: 17px;
                font-weight: 700;
            }

            section.main div[data-testid="stMarkdownContainer"] h4 {
                margin: 22px 0 10px;
                font-size: 15px;
                font-weight: 700;
            }

            section.main div[data-testid="stMarkdownContainer"] p,
            section.main div[data-testid="stMarkdownContainer"] li {
                font-size: 15px;
                color: #1f2937;
            }

            section.main div[data-testid="stMarkdownContainer"] p {
                margin: 0 0 14px;
            }

            section.main div[data-testid="stMarkdownContainer"] ul,
            section.main div[data-testid="stMarkdownContainer"] ol {
                margin: 0 0 18px;
                padding-left: 24px;
            }

            section.main div[data-testid="stMarkdownContainer"] li {
                margin-bottom: 7px;
            }

            section.main div[data-testid="stMarkdownContainer"] blockquote {
                margin: 20px 0;
                padding: 2px 0 2px 16px;
                border-left: 3px solid #d1d5db;
                color: #4b5563;
                background: transparent;
            }

            section.main div[data-testid="stMarkdownContainer"] hr {
                margin: 30px 0;
                border: 0;
                border-top: 1px solid #e5e7eb;
            }

            section.main div[data-testid="stMarkdownContainer"] code {
                border-radius: 4px;
                padding: 2px 5px;
                background: #f3f4f6;
                color: #111827;
                font-size: 0.92em;
            }

            section.main div[data-testid="stMarkdownContainer"] pre {
                border: 1px solid #e5e7eb;
                border-radius: 6px;
                background: #f9fafb;
            }

            section.main div[data-testid="stMarkdownContainer"] table {
                width: 100%;
                margin: 18px 0 24px;
                border-collapse: collapse;
                font-size: 14px;
            }

            section.main div[data-testid="stMarkdownContainer"] th,
            section.main div[data-testid="stMarkdownContainer"] td {
                padding: 10px 12px;
                border-bottom: 1px solid #e5e7eb;
                vertical-align: top;
            }

            section.main div[data-testid="stMarkdownContainer"] th {
                color: #111827;
                background: #f9fafb;
                font-weight: 700;
                text-align: left;
            }

            section.main div[data-testid="stMarkdownContainer"] a {
                color: #1d4ed8;
                text-decoration: none;
            }

            section.main div[data-testid="stMarkdownContainer"] a:hover {
                text-decoration: underline;
            }

            @media (max-width: 768px) {
                section.main > div.block-container {
                    padding: 28px 20px 56px;
                }

                .full-report-title {
                    font-size: 24px;
                }

                section.main div[data-testid="stMarkdownContainer"] h1 {
                    font-size: 23px;
                }

                section.main div[data-testid="stMarkdownContainer"] h2 {
                    font-size: 19px;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_header(sector_label: str | None, company_label: str | None) -> None:
    safe_sector = escape(sector_label or "분야 미선택")
    safe_company = escape(company_label or "기업 미선택")
    title = f"{safe_company} 보고서 전문" if company_label else "보고서 전문"

    st.markdown(
        f"""
        <header class="full-report-header">
            <p class="full-report-kicker">보고서 전문</p>
            <h1 class="full-report-title">{title}</h1>
            <div class="full-report-meta">
                <span class="full-report-pill">{safe_sector}</span>
                <span class="full-report-pill">{safe_company}</span>
            </div>
        </header>
        """,
        unsafe_allow_html=True,
    )


def _render_empty_state() -> None:
    st.markdown(
        """
        <div class="full-report-empty">
            사이드바에서 분야와 기업을 선택하면 보고서 전문이 표시됩니다.
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_not_found(report_path: Path) -> None:
    safe_path = escape(str(report_path))
    st.markdown(
        f"""
        <div class="full-report-empty">
            선택한 기업의 보고서 파일을 찾을 수 없습니다.
            <code class="full-report-path">{safe_path}</code>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_empty_file(report_path: Path) -> None:
    safe_path = escape(str(report_path))
    st.markdown(
        f"""
        <div class="full-report-empty">
            보고서 파일이 비어 있습니다.
            <code class="full-report-path">{safe_path}</code>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_chair_report() -> None:
    """보고서 전문 페이지를 렌더링합니다."""
    _inject_css()

    selected_sector = st.session_state.get("selected_sector")
    company_name = st.session_state.get("company_name")
    chair_dir = get_chair_report_dir()

    _render_header(selected_sector, company_name)

    if not (selected_sector and company_name and chair_dir):
        _render_empty_state()
        return

    report_path = _resolve_report_path(chair_dir, company_name)
    if not report_path.is_file():
        _render_not_found(report_path)
        return

    report_text = _load_report_text(str(report_path), report_path.stat().st_mtime)
    if not report_text.strip():
        _render_empty_file(report_path)
        return

    st.markdown(report_text)
