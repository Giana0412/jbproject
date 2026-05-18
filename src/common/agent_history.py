from __future__ import annotations

"""
AlphaProve historical storage facade.

기본 방향은 Google Sheets를 history backend로 사용하는 것입니다.
기존 SQLite agent_history.db는 GitHub 50MB 제한 문제 때문에 더 이상 권장하지 않습니다.
다만 기존 import 호환을 위해 같은 함수명(save_agent_snapshot/load_agent_snapshot/list_agent_snapshots)을 유지합니다.

권장 환경변수:
    ALPHAPROVE_HISTORY_BACKEND=sheets
    ALPHAPROVE_HISTORY_SPREADSHEET_ID=<spreadsheet id>
    ALPHAPROVE_GOOGLE_SERVICE_ACCOUNT_FILE=<service_account.json path>

SQLite fallback은 명시적으로 ALPHAPROVE_HISTORY_BACKEND=sqlite일 때만 사용합니다.
"""

import os
from pathlib import Path
from typing import Any, Optional


SHEETS_BACKEND_VALUES = {"sheets", "google_sheets", "gsheets", "google"}
SQLITE_BACKEND_VALUES = {"sqlite", "db", "local_db"}


def _backend() -> str:
    raw = os.getenv("ALPHAPROVE_HISTORY_BACKEND", "").strip().lower()
    if raw:
        return raw
    # 스프레드시트 ID가 있으면 명시 backend가 없어도 Google Sheets로 간주합니다.
    if os.getenv("ALPHAPROVE_HISTORY_SPREADSHEET_ID") or os.getenv("GOOGLE_SHEETS_HISTORY_SPREADSHEET_ID"):
        return "sheets"
    # 과거 코드 호환용 fallback. 신규 작업에서는 sheets를 설정하세요.
    return "sqlite"


def using_google_sheets_history() -> bool:
    return _backend() in SHEETS_BACKEND_VALUES


def history_source_label() -> str:
    if using_google_sheets_history():
        return "Google Sheets"
    return "data/agent_history.db"


def init_agent_history_db(*args: Any, **kwargs: Any) -> Any:
    """호환용 이름입니다. Sheets backend에서는 워크시트와 헤더를 준비합니다."""
    if using_google_sheets_history():
        from common.google_sheets_history import ensure_history_sheets, get_spreadsheet_id

        ensure_history_sheets(kwargs.get("spreadsheet_id"))
        return get_spreadsheet_id(kwargs.get("spreadsheet_id"))

    from common.agent_history_sqlite import init_agent_history_db as _sqlite_init

    return _sqlite_init(*args, **kwargs)


def save_agent_snapshot(
    *,
    as_of_date: str,
    field: str,
    company_dir: str,
    company_name: str,
    agent: str,
    payload: dict[str, Any],
    source_file: str | None = None,
    source_mode: str = "archived_from_json",
    overwrite: bool = True,
    db_path: str | Path | None = None,
    spreadsheet_id: str | None = None,
) -> Any:
    if using_google_sheets_history():
        from common.google_sheets_history import save_agent_snapshot as _save_sheets

        return _save_sheets(
            as_of_date=as_of_date,
            field=field,
            company_dir=company_dir,
            company_name=company_name,
            agent=agent,
            payload=payload,
            source_file=source_file,
            source_mode=source_mode,
            overwrite=overwrite,
            spreadsheet_id=spreadsheet_id,
        )

    from common.agent_history_sqlite import save_agent_snapshot as _save_sqlite

    return _save_sqlite(
        as_of_date=as_of_date,
        field=field,
        company_dir=company_dir,
        company_name=company_name,
        agent=agent,
        payload=payload,
        source_file=source_file,
        source_mode=source_mode,
        overwrite=overwrite,
        db_path=db_path,
    )


def load_agent_snapshot(
    *,
    as_of_date: str,
    field: str,
    company_dir: str,
    agent: str,
    db_path: str | Path | None = None,
    spreadsheet_id: str | None = None,
) -> Optional[dict[str, Any]]:
    if using_google_sheets_history():
        from common.google_sheets_history import load_agent_snapshot as _load_sheets

        return _load_sheets(
            as_of_date=as_of_date,
            field=field,
            company_dir=company_dir,
            agent=agent,
            spreadsheet_id=spreadsheet_id,
        )

    from common.agent_history_sqlite import load_agent_snapshot as _load_sqlite

    return _load_sqlite(
        as_of_date=as_of_date,
        field=field,
        company_dir=company_dir,
        agent=agent,
        db_path=db_path,
    )


def list_agent_snapshots(
    *,
    as_of_date: str | None = None,
    field: str | None = None,
    company_dir: str | None = None,
    agent: str | None = None,
    db_path: str | Path | None = None,
    spreadsheet_id: str | None = None,
) -> list[dict[str, Any]]:
    if using_google_sheets_history():
        from common.google_sheets_history import list_agent_snapshots as _list_sheets

        return _list_sheets(
            as_of_date=as_of_date,
            field=field,
            company_dir=company_dir,
            agent=agent,
            spreadsheet_id=spreadsheet_id,
        )

    from common.agent_history_sqlite import list_agent_snapshots as _list_sqlite

    return _list_sqlite(
        as_of_date=as_of_date,
        field=field,
        company_dir=company_dir,
        agent=agent,
        db_path=db_path,
    )


def save_run_result(
    *,
    run_id: str,
    as_of_date: str,
    field: str,
    company_dir: str,
    company_name: str,
    agent: str,
    output_kind: str,
    payload: Any,
    spreadsheet_id: str | None = None,
    **kwargs: Any,
) -> Any:
    """Chair/Auditor 결과 JSON·MD를 Google Sheets에 저장합니다.

    SQLite fallback은 의도적으로 구현하지 않습니다. 방법 2에서는 결과를 로컬 DB가 아니라 Sheets에 저장합니다.
    """
    if using_google_sheets_history():
        from common.google_sheets_history import save_run_result as _save_sheets_result

        return _save_sheets_result(
            run_id=run_id,
            as_of_date=as_of_date,
            field=field,
            company_dir=company_dir,
            company_name=company_name,
            agent=agent,
            output_kind=output_kind,
            payload=payload,
            spreadsheet_id=spreadsheet_id,
            **kwargs,
        )

    raise RuntimeError(
        "save_run_result는 Google Sheets backend에서만 지원합니다. "
        "ALPHAPROVE_HISTORY_BACKEND=sheets 를 설정하세요."
    )


def list_run_results(
    *,
    run_id: str | None = None,
    as_of_date: str | None = None,
    field: str | None = None,
    company_dir: str | None = None,
    agent: str | None = None,
    output_kind: str | None = None,
    spreadsheet_id: str | None = None,
    include_payload: bool = False,
    **kwargs: Any,
) -> list[dict[str, Any]]:
    if using_google_sheets_history():
        from common.google_sheets_history import list_run_results as _list_sheets_results

        return _list_sheets_results(
            run_id=run_id,
            as_of_date=as_of_date,
            field=field,
            company_dir=company_dir,
            agent=agent,
            output_kind=output_kind,
            spreadsheet_id=spreadsheet_id,
            include_payload=include_payload,
            **kwargs,
        )

    raise RuntimeError(
        "list_run_results는 Google Sheets backend에서만 지원합니다. "
        "ALPHAPROVE_HISTORY_BACKEND=sheets 를 설정하세요."
    )


def load_run_result_payload(*, record_key: str, spreadsheet_id: str | None = None) -> Any:
    if using_google_sheets_history():
        from common.google_sheets_history import load_run_result_payload as _load_sheets_result_payload

        return _load_sheets_result_payload(record_key=record_key, spreadsheet_id=spreadsheet_id)

    raise RuntimeError(
        "load_run_result_payload는 Google Sheets backend에서만 지원합니다. "
        "ALPHAPROVE_HISTORY_BACKEND=sheets 를 설정하세요."
    )
