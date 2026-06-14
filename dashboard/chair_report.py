"""
보고서 전문 페이지 렌더러.

사이드바에서 선택한 분야/기업을 기준으로 다음 경로의 Markdown 보고서를
그대로 읽어 Streamlit Markdown으로 표시합니다.

data/<sector>/<company_name>/chair/<company_name>_chair_report.md
"""

from __future__ import annotations

import os
import subprocess
import time
from collections import deque
from datetime import datetime
from html import escape
from pathlib import Path

import streamlit as st

from dashboard.state import get_chair_report_dir


PROJECT_ROOT = Path(__file__).resolve().parents[1]
STRUCTURE_PATH = Path(__file__).resolve().with_name("구조.txt")

PIPELINE_COMMAND = """
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
$env:PYTHONPATH="src"

$field = ([char]0xBC18).ToString() + ([char]0xB3C4).ToString() + ([char]0xCCB4).ToString()

$env:PARALLEL_LLM_PROVIDER="gemini"

$env:AUDITOR_PROVIDER="gemini"
$env:AUDITOR_LLM_PROVIDER="gemini"
$env:GEMINI_AUDITOR_MODEL="gemini-3.1-flash-lite"
$env:AUDITOR_GEMINI_MODEL="gemini-3.1-flash-lite"
$env:AUDITOR_LLM_MODEL="gemini-3.1-flash-lite"

$env:CHAIR_LLM_PROVIDER="nvidia"
$env:CHAIR_LLM_BASE_URL="https://integrate.api.nvidia.com/v1"
$env:CHAIR_LLM_MODEL="deepseek-ai/deepseek-v4-pro"

python main.py pipeline `
  --field $field `
  --only 네패스 `
  --max-workers 1 `
  --post-agent-audit-warn-only `
  --with-chair
exit $LASTEXITCODE
""".strip()

STRUCTURE_STEP_KEYS = ("0", "1", "2a", "3a", "3b", "3c", "3d", "4", "5")
PIPELINE_SCRIPT_TO_STRUCTURE_STEP = (
    ("run_deal_role_30.py", "0"),
    ("check_deal_role_30.py", "0"),
    ("run_jb_affiliate_router_30.py", "1"),
    ("check_jb_affiliate_router_30.py", "1"),
    ("run_finance_intake_30.py", "2a"),
    ("check_finance_intake_30.py", "2a"),
    ("run_valuation_intake_30.py", "2a"),
    ("check_valuation_intake_30.py", "2a"),
    ("run_liquidity_intake_30.py", "2a"),
    ("check_liquidity_intake_30.py", "2a"),
    ("run_market_intake_30.py", "2a"),
    ("check_market_intake_30.py", "2a"),
    ("run_macro_intake_30.py", "2a"),
    ("check_macro_intake_30.py", "2a"),
    ("run_risk_intake_30.py", "2a"),
    ("check_risk_intake_30.py", "2a"),
    ("run_credit_collateral_intake_30.py", "2a"),
    ("check_credit_collateral_intake_30.py", "2a"),
    ("run_customer_contract_intake_30.py", "2a"),
    ("check_customer_contract_intake_30.py", "2a"),
    ("run_facility_leasing_intake_30.py", "2a"),
    ("check_facility_leasing_intake_30.py", "2a"),
    ("run_tech_intake_30.py", "2a"),
    ("check_tech_intake_30.py", "2a"),
    ("run_jb_business_intake_30.py", "3b"),
    ("check_jb_business_intake_30.py", "3b"),
    ("run_finance_agent_30.py", "3a"),
    ("check_finance_agent_30.py", "3a"),
    ("run_valuation_agent_30.py", "3a"),
    ("check_valuation_agent_30.py", "3a"),
    ("run_liquidity_agent_30.py", "3a"),
    ("check_liquidity_agent_30.py", "3a"),
    ("run_market_agent_30.py", "3a"),
    ("check_market_agent_30.py", "3a"),
    ("run_macro_agent_30.py", "3a"),
    ("check_macro_agent_30.py", "3a"),
    ("run_risk_agent_30.py", "3a"),
    ("check_risk_agent_30.py", "3a"),
    ("run_credit_collateral_agent_30.py", "3a"),
    ("check_credit_collateral_agent_30.py", "3a"),
    ("run_customer_contract_agent_30.py", "3a"),
    ("check_customer_contract_agent_30.py", "3a"),
    ("run_facility_leasing_agent_30.py", "3a"),
    ("check_facility_leasing_agent_30.py", "3a"),
    ("run_tech_agent_30.py", "3a"),
    ("check_tech_agent_30.py", "3a"),
    ("run_jb_business_agent_30.py", "3c"),
    ("check_jb_business_agent_30.py", "3c"),
    ("run_post_agent_dma_prep.py", "3d"),
    ("run_first_auditor_30.py", "4"),
    ("check_first_auditor_30.py", "4"),
    ("run_chair_30.py", "5"),
    ("check_chair_30.py", "5"),
)


def _resolve_report_path(chair_dir: Path, company_name: str) -> Path:
    """선택 기업에 대응하는 Chair 보고서 전문 경로를 반환합니다."""
    return chair_dir / f"{company_name}_chair_report.md"


@st.cache_data(show_spinner=False)
def _load_report_text(report_path: str, modified_time: float) -> str:
    """보고서 파일을 읽어 반환합니다. 수정 시각을 캐시 키에 포함합니다."""
    _ = modified_time
    return Path(report_path).read_text(encoding="utf-8")


def _format_modified_time(report_path: Path | None) -> str:
    if not report_path or not report_path.is_file():
        return "보고서 없음"
    return datetime.fromtimestamp(report_path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")


@st.cache_data(show_spinner=False)
def _load_structure_sections(modified_time: float) -> dict[str, dict[str, str]]:
    _ = modified_time
    if not STRUCTURE_PATH.is_file():
        return {}

    lines = STRUCTURE_PATH.read_text(encoding="utf-8").splitlines()
    candidates: list[tuple[str, str, int]] = []
    for index, line in enumerate(lines):
        stripped = line.strip()
        for key in STRUCTURE_STEP_KEYS:
            prefix = f"{key}. "
            if stripped.startswith(prefix):
                candidates.append((key, stripped, index))
                break

    sections: dict[str, dict[str, str]] = {}
    for pos, (key, title, start) in enumerate(candidates):
        end = candidates[pos + 1][2] if pos + 1 < len(candidates) else len(lines)
        body = "\n".join(lines[start + 1 : end]).strip()
        current = sections.get(key)
        if current is None or len(body) > len(current["body"]):
            sections[key] = {"title": title, "body": body}
    return sections


def _structure_sections() -> dict[str, dict[str, str]]:
    modified_time = STRUCTURE_PATH.stat().st_mtime if STRUCTURE_PATH.is_file() else 0.0
    return _load_structure_sections(modified_time)


def _pipeline_command_line() -> list[str]:
    return [
        "powershell.exe",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-Command",
        PIPELINE_COMMAND,
    ]


def _structure_step_from_pipeline_line(line: str) -> str | None:
    if not line.startswith("[jb-0-3]") or ".py" not in line:
        return None
    lowered = line.lower()
    for script_name, structure_key in PIPELINE_SCRIPT_TO_STRUCTURE_STEP:
        if script_name.lower() in lowered:
            return structure_key
    return None


def _render_pipeline_progress(
    placeholder: st.delta_generator.DeltaGenerator,
    sections: dict[str, dict[str, str]],
    *,
    completed_key: str | None,
    running_key: str | None,
    started_at: float,
    done: bool = False,
    failed: bool = False,
) -> None:
    elapsed = int(time.monotonic() - started_at)
    status = "업데이트 완료" if done else "업데이트 실패" if failed else "업데이트 실행 중"
    tone = "done" if done else "failed" if failed else "running"
    running = sections.get(running_key or "", {})
    completed = sections.get(completed_key or "", {})
    title = completed.get("title") or "아직 완료된 단계가 없습니다"
    body = completed.get("body") or "파이프라인이 시작되었습니다. 첫 단계가 완료되면 이 영역에 구조.txt의 해당 단계 내용이 표시됩니다."
    running_title = running.get("title", "대기 중")

    placeholder.empty()
    with placeholder.container():
        st.markdown(
            f"""
            <main class="pipeline-blank-shell">
                <div class="pipeline-status-row">
                    <span class="pipeline-status {tone}">{escape(status)}</span>
                    <span class="pipeline-elapsed">{elapsed}초 경과</span>
                </div>
                <p class="pipeline-running">현재 실행 단계: {escape(running_title)}</p>
                <h2 class="pipeline-completed-title">최근 완료 단계: {escape(title)}</h2>
            </main>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(f"### {title}\n\n{body}")


def _run_update_pipeline() -> tuple[int, list[str]]:
    sections = _structure_sections()
    progress = st.empty()
    started_at = time.monotonic()
    recent_lines: deque[str] = deque(maxlen=18)
    running_key: str | None = None
    completed_key: str | None = None

    _render_pipeline_progress(
        progress,
        sections,
        completed_key=None,
        running_key=None,
        started_at=started_at,
    )

    env = os.environ.copy()
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    process = subprocess.Popen(
        _pipeline_command_line(),
        cwd=str(PROJECT_ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        creationflags=creationflags,
    )

    assert process.stdout is not None
    for raw_line in process.stdout:
        line = raw_line.rstrip()
        if line:
            recent_lines.append(line)
        next_key = _structure_step_from_pipeline_line(line)
        if not next_key or next_key == running_key:
            continue
        if running_key:
            completed_key = running_key
        running_key = next_key
        _render_pipeline_progress(
            progress,
            sections,
            completed_key=completed_key,
            running_key=running_key,
            started_at=started_at,
        )

    return_code = int(process.wait() or 0)
    if return_code == 0 and running_key:
        completed_key = running_key
    _render_pipeline_progress(
        progress,
        sections,
        completed_key=completed_key,
        running_key=None,
        started_at=started_at,
        done=return_code == 0,
        failed=return_code != 0,
    )
    return return_code, list(recent_lines)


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
                margin: 0;
                padding: 0;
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

            .full-report-modified {
                margin-top: 12px;
                color: #6b7280;
                font-size: 12px;
                line-height: 1.45;
                text-align: right;
                white-space: nowrap;
            }

            .full-report-modified strong {
                color: #111827;
                font-size: 13px;
                font-weight: 700;
            }

            .full-report-update-spacer {
                height: 10px;
            }

            .full-report-header-rule {
                margin: 20px 0 30px;
                border-bottom: 1px solid #e5e7eb;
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

            .pipeline-blank-shell {
                padding-top: 36px;
                background: #ffffff;
            }

            .pipeline-status-row {
                display: flex;
                flex-wrap: wrap;
                align-items: center;
                gap: 10px;
                margin-bottom: 18px;
            }

            .pipeline-status {
                display: inline-flex;
                align-items: center;
                min-height: 30px;
                padding: 0 10px;
                border-radius: 6px;
                border: 1px solid #bfdbfe;
                background: #eff6ff;
                color: #1d4ed8;
                font-size: 13px;
                font-weight: 700;
            }

            .pipeline-status.done {
                border-color: #bbf7d0;
                background: #f0fdf4;
                color: #15803d;
            }

            .pipeline-status.failed {
                border-color: #fecaca;
                background: #fef2f2;
                color: #b91c1c;
            }

            .pipeline-elapsed,
            .pipeline-running {
                color: #6b7280;
                font-size: 13px;
                font-weight: 600;
            }

            .pipeline-running {
                margin: 0 0 10px;
            }

            .pipeline-completed-title {
                margin: 0 0 18px;
                color: #111827;
                font-size: 24px;
                line-height: 1.35;
                font-weight: 700;
                letter-spacing: 0;
            }

            section.main div[data-testid="stButton"] > button[kind="primary"] {
                min-height: 38px;
                border-radius: 6px;
                font-weight: 700;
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

                .full-report-modified {
                    margin-top: 4px;
                    text-align: left;
                    white-space: normal;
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


def _render_header(
    sector_label: str | None,
    company_label: str | None,
    modified_label: str,
    *,
    update_disabled: bool,
) -> bool:
    safe_sector = escape(sector_label or "분야 미선택")
    safe_company = escape(company_label or "기업 미선택")
    safe_modified = escape(modified_label)
    title = f"{safe_company} 보고서 전문" if company_label else "보고서 전문"

    title_col, modified_col, button_col = st.columns([5.2, 1.7, 1.1], gap="small")
    with title_col:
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
    with modified_col:
        st.markdown(
            f"""
            <div class="full-report-modified">
                마지막 수정<br><strong>{safe_modified}</strong>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with button_col:
        st.markdown('<div class="full-report-update-spacer"></div>', unsafe_allow_html=True)
        clicked = st.button(
            "업데이트",
            key="chair_report_update",
            type="primary",
            use_container_width=True,
            disabled=update_disabled,
        )

    st.markdown('<div class="full-report-header-rule"></div>', unsafe_allow_html=True)
    return clicked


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
    report_path = _resolve_report_path(chair_dir, company_name) if chair_dir and company_name else None
    modified_label = _format_modified_time(report_path)

    update_clicked = _render_header(
        selected_sector,
        company_name,
        modified_label,
        update_disabled=not bool(selected_sector and company_name),
    )

    if update_clicked:
        return_code, recent_lines = _run_update_pipeline()
        _load_report_text.clear()
        _load_structure_sections.clear()
        if return_code == 0:
            st.rerun()
        st.error(f"업데이트 파이프라인이 실패했습니다. 종료 코드: {return_code}")
        if recent_lines:
            with st.expander("최근 실행 로그"):
                st.code("\n".join(recent_lines), language="text")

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

    decision_label = "확인 필요"
    try:
        import json
        payload = json.loads((chair_dir / "chair_dashboard_payload.json").read_text(encoding="utf-8"))
        decision_label = payload.get("company_overview_and_overall_opinion", {}).get("decision_label", "확인 필요")
    except Exception:
        pass

    split_marker = f"- 심사 의견: {decision_label}"
    if split_marker in report_text:
        parts = report_text.split(split_marker, 1)
        st.markdown(parts[0] + split_marker)
        _render_feedback_buttons(company_name, decision_label)
        st.markdown(parts[1])
    else:
        st.markdown(report_text)
        _render_feedback_buttons(company_name, decision_label)



def _render_feedback_buttons(company_name: str, decision_label: str) -> None:
    """심사 결론 피드백 버튼 (✅ ❌) — DMA 가중치 사후 업데이트용"""
    st.markdown("---")
    st.markdown("### 심사 결론 피드백")
    st.caption(f"AI 심사 결론: **{decision_label}** — 실제 심사 결과와 일치하나요?")

    col1, col2, col3 = st.columns([1, 1, 4])

    feedback_key = f"feedback_{company_name}"
    current = st.session_state.get(feedback_key)

    with col1:
        if st.button("✅ 맞음", key=f"btn_correct_{company_name}",
                     type="primary" if current == "correct" else "secondary"):
            st.session_state[feedback_key] = "correct"
            _save_feedback(company_name, decision_label, "correct")
            st.rerun()

    with col2:
        if st.button("❌ 틀림", key=f"btn_wrong_{company_name}",
                     type="primary" if current == "wrong" else "secondary"):
            st.session_state[feedback_key] = "wrong"
            _save_feedback(company_name, decision_label, "wrong")
            st.rerun()

    with col3:
        if current == "correct":
            st.success("✅ 정확한 심사로 기록됐습니다. DMA 가중치에 반영됩니다.")
        elif current == "wrong":
            st.error("❌ 오류로 기록됐습니다. DMA 가중치 조정에 활용됩니다.")
        else:
            st.caption("피드백을 입력하면 DMA 가중치 개선에 반영됩니다.")


def _save_feedback(company_name: str, decision_label: str, result: str) -> None:
    """피드백을 CSV에 저장"""
    import csv
    from datetime import datetime
    from pathlib import Path

    out = Path.cwd() / "data" / "반도체" / "_sector_common" / "evaluation" / "user_feedback.csv"
    is_new = not out.exists()

    with open(out, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["as_of", "company", "decision_label", "feedback"])
        if is_new:
            writer.writeheader()
        writer.writerow({
            "as_of":          datetime.now().strftime("%Y-%m-%d"),
            "company":        company_name,
            "decision_label": decision_label,
            "feedback":       result,
        })
