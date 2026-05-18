from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Optional


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "agent_history.db"


CREATE_AGENT_SNAPSHOTS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS agent_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    as_of_date TEXT NOT NULL,
    field TEXT NOT NULL,
    company_dir TEXT NOT NULL,
    company_name TEXT NOT NULL,
    agent TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    payload_hash TEXT,
    source_file TEXT,
    source_mode TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(as_of_date, field, company_dir, agent)
);
"""


CREATE_AGENT_SNAPSHOTS_INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_agent_snapshots_lookup
ON agent_snapshots (as_of_date, field, company_dir, agent);
"""


CREATE_AGENT_RUN_RESULTS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS agent_run_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    as_of_date TEXT NOT NULL,
    field TEXT NOT NULL,
    company_dir TEXT NOT NULL,
    company_name TEXT NOT NULL,
    agent TEXT NOT NULL,
    output_kind TEXT NOT NULL,
    payload_json TEXT,
    content_text TEXT,
    payload_hash TEXT,
    source_mode TEXT,
    metadata_json TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(run_id, as_of_date, field, company_dir, agent, output_kind)
);
"""


CREATE_AGENT_RUN_RESULTS_INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_agent_run_results_lookup
ON agent_run_results (run_id, as_of_date, field, company_dir, agent, output_kind);
"""


CREATE_AGENT_RUN_RESULTS_DATE_INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_agent_run_results_date_lookup
ON agent_run_results (as_of_date, field, company_dir, agent, output_kind);
"""


CREATE_AGENT_HISTORY_EVENTS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS agent_history_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_time TEXT NOT NULL,
    event_type TEXT NOT NULL,
    run_id TEXT,
    as_of_date TEXT,
    field TEXT,
    company_dir TEXT,
    company_name TEXT,
    agent TEXT,
    message TEXT,
    metadata_json TEXT
);
"""


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path else DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_agent_history_db(db_path: str | Path | None = None) -> Path:
    path = Path(db_path) if db_path else DEFAULT_DB_PATH

    with get_connection(path) as conn:
        conn.execute(CREATE_AGENT_SNAPSHOTS_TABLE_SQL)
        conn.execute(CREATE_AGENT_SNAPSHOTS_INDEX_SQL)
        conn.execute(CREATE_AGENT_RUN_RESULTS_TABLE_SQL)
        conn.execute(CREATE_AGENT_RUN_RESULTS_INDEX_SQL)
        conn.execute(CREATE_AGENT_RUN_RESULTS_DATE_INDEX_SQL)
        conn.execute(CREATE_AGENT_HISTORY_EVENTS_TABLE_SQL)
        conn.commit()

    return path


def _json_default(value: Any) -> str:
    if isinstance(value, Path):
        return str(value)
    return str(value)


def _stable_json_dumps(payload: Any) -> str:
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=_json_default,
    )


def _payload_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _loads_json_or_none(value: str | None) -> Any:
    if value in (None, ""):
        return None
    try:
        return json.loads(value)
    except Exception:
        return None


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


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
    db_path: str | Path | None = None,
    overwrite: bool = True,
) -> None:
    """
    특정 날짜 기준의 agent JSON 결과를 SQLite DB에 저장한다.

    중요:
    - source_file은 추적용 경로일 뿐이다.
    - 실제 JSON 본문은 payload_json 컬럼에 함께 저장된다.
    - 이후 history replay는 파일을 다시 읽지 않고 DB payload_json을 직접 사용한다.
    """
    init_agent_history_db(db_path)

    payload_json = _stable_json_dumps(payload)
    payload_hash = _payload_hash(payload_json)

    if overwrite:
        sql = """
        INSERT INTO agent_snapshots (
            as_of_date, field, company_dir, company_name, agent,
            payload_json, payload_hash, source_file, source_mode, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(as_of_date, field, company_dir, agent)
        DO UPDATE SET
            company_name = excluded.company_name,
            payload_json = excluded.payload_json,
            payload_hash = excluded.payload_hash,
            source_file = excluded.source_file,
            source_mode = excluded.source_mode,
            created_at = excluded.created_at;
        """
    else:
        sql = """
        INSERT OR IGNORE INTO agent_snapshots (
            as_of_date, field, company_dir, company_name, agent,
            payload_json, payload_hash, source_file, source_mode, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """

    with get_connection(db_path) as conn:
        conn.execute(
            sql,
            (
                as_of_date,
                field,
                company_dir,
                company_name,
                agent,
                payload_json,
                payload_hash,
                source_file,
                source_mode,
                _now(),
            ),
        )
        conn.commit()


def load_agent_snapshot(
    *,
    as_of_date: str,
    field: str,
    company_dir: str,
    agent: str,
    db_path: str | Path | None = None,
) -> Optional[dict[str, Any]]:
    """
    특정 날짜/기업/agent의 JSON payload를 DB에서 불러온다.
    없으면 None을 반환한다.
    """
    init_agent_history_db(db_path)

    sql = """
    SELECT payload_json
    FROM agent_snapshots
    WHERE as_of_date = ?
      AND field = ?
      AND company_dir = ?
      AND agent = ?
    LIMIT 1;
    """

    with get_connection(db_path) as conn:
        row = conn.execute(sql, (as_of_date, field, company_dir, agent)).fetchone()

    if row is None:
        return None

    payload = json.loads(row["payload_json"])
    if isinstance(payload, dict):
        return payload
    return {"_wrapped_non_dict_payload": True, "payload": payload}


def list_agent_snapshots(
    *,
    as_of_date: str | None = None,
    field: str | None = None,
    company_dir: str | None = None,
    agent: str | None = None,
    include_payload_size: bool = True,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """
    저장된 snapshot 목록을 확인한다.
    payload_json 전체는 제외하고 메타데이터만 반환한다.
    """
    init_agent_history_db(db_path)

    conditions = []
    params: list[Any] = []

    if as_of_date:
        conditions.append("as_of_date = ?")
        params.append(as_of_date)
    if field:
        conditions.append("field = ?")
        params.append(field)
    if company_dir:
        conditions.append("company_dir = ?")
        params.append(company_dir)
    if agent:
        conditions.append("agent = ?")
        params.append(agent)

    where_sql = ""
    if conditions:
        where_sql = "WHERE " + " AND ".join(conditions)

    payload_expr = "LENGTH(payload_json) AS payload_bytes," if include_payload_size else ""

    sql = f"""
    SELECT
        id,
        as_of_date,
        field,
        company_dir,
        company_name,
        agent,
        payload_hash,
        {payload_expr}
        source_file,
        source_mode,
        created_at
    FROM agent_snapshots
    {where_sql}
    ORDER BY as_of_date, field, company_dir, agent;
    """

    with get_connection(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()

    return [dict(row) for row in rows]


def get_snapshot_matrix(
    *,
    as_of_date: str,
    field: str,
    company_dirs: list[str] | None = None,
    agents: list[str] | None = None,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """기업×agent별 snapshot 존재 여부를 빠르게 점검한다."""
    init_agent_history_db(db_path)

    conditions = ["as_of_date = ?", "field = ?"]
    params: list[Any] = [as_of_date, field]

    if company_dirs:
        placeholders = ",".join("?" for _ in company_dirs)
        conditions.append(f"company_dir IN ({placeholders})")
        params.extend(company_dirs)
    if agents:
        placeholders = ",".join("?" for _ in agents)
        conditions.append(f"agent IN ({placeholders})")
        params.extend(agents)

    sql = f"""
    SELECT as_of_date, field, company_dir, company_name, agent,
           payload_hash, LENGTH(payload_json) AS payload_bytes,
           source_file, source_mode, created_at
    FROM agent_snapshots
    WHERE {' AND '.join(conditions)}
    ORDER BY company_dir, agent;
    """

    with get_connection(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()

    return [dict(row) for row in rows]


def save_agent_run_result(
    *,
    run_id: str,
    as_of_date: str,
    field: str,
    company_dir: str,
    company_name: str,
    agent: str,
    output_kind: str,
    payload: Any | None = None,
    content_text: str | None = None,
    source_mode: str = "db_only_output",
    metadata: dict[str, Any] | None = None,
    db_path: str | Path | None = None,
    overwrite: bool = True,
) -> None:
    """
    agent 실행 결과 산출물을 DB에 저장한다.

    예:
    - output_kind='chair_json'      -> payload_json에 전체 Chair JSON 저장
    - output_kind='chair_report_md' -> content_text에 Markdown 보고서 저장
    """
    init_agent_history_db(db_path)

    payload_json = _stable_json_dumps(payload) if payload is not None else None
    metadata_json = _stable_json_dumps(metadata or {})
    hash_source = payload_json if payload_json is not None else (content_text or "")
    payload_hash = _payload_hash(hash_source)

    if overwrite:
        sql = """
        INSERT INTO agent_run_results (
            run_id, as_of_date, field, company_dir, company_name, agent,
            output_kind, payload_json, content_text, payload_hash,
            source_mode, metadata_json, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(run_id, as_of_date, field, company_dir, agent, output_kind)
        DO UPDATE SET
            company_name = excluded.company_name,
            payload_json = excluded.payload_json,
            content_text = excluded.content_text,
            payload_hash = excluded.payload_hash,
            source_mode = excluded.source_mode,
            metadata_json = excluded.metadata_json,
            created_at = excluded.created_at;
        """
    else:
        sql = """
        INSERT OR IGNORE INTO agent_run_results (
            run_id, as_of_date, field, company_dir, company_name, agent,
            output_kind, payload_json, content_text, payload_hash,
            source_mode, metadata_json, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """

    with get_connection(db_path) as conn:
        conn.execute(
            sql,
            (
                run_id,
                as_of_date,
                field,
                company_dir,
                company_name,
                agent,
                output_kind,
                payload_json,
                content_text,
                payload_hash,
                source_mode,
                metadata_json,
                _now(),
            ),
        )
        conn.commit()


def load_agent_run_result(
    *,
    run_id: str,
    as_of_date: str,
    field: str,
    company_dir: str,
    agent: str,
    output_kind: str,
    db_path: str | Path | None = None,
) -> dict[str, Any] | None:
    init_agent_history_db(db_path)

    sql = """
    SELECT *
    FROM agent_run_results
    WHERE run_id = ?
      AND as_of_date = ?
      AND field = ?
      AND company_dir = ?
      AND agent = ?
      AND output_kind = ?
    LIMIT 1;
    """

    with get_connection(db_path) as conn:
        row = conn.execute(sql, (run_id, as_of_date, field, company_dir, agent, output_kind)).fetchone()

    if row is None:
        return None

    item = dict(row)
    item["payload"] = _loads_json_or_none(item.get("payload_json"))
    item["metadata"] = _loads_json_or_none(item.get("metadata_json")) or {}
    return item


def list_agent_run_results(
    *,
    run_id: str | None = None,
    as_of_date: str | None = None,
    field: str | None = None,
    company_dir: str | None = None,
    agent: str | None = None,
    output_kind: str | None = None,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    init_agent_history_db(db_path)

    conditions = []
    params: list[Any] = []

    if run_id:
        conditions.append("run_id = ?")
        params.append(run_id)
    if as_of_date:
        conditions.append("as_of_date = ?")
        params.append(as_of_date)
    if field:
        conditions.append("field = ?")
        params.append(field)
    if company_dir:
        conditions.append("company_dir = ?")
        params.append(company_dir)
    if agent:
        conditions.append("agent = ?")
        params.append(agent)
    if output_kind:
        conditions.append("output_kind = ?")
        params.append(output_kind)

    where_sql = ""
    if conditions:
        where_sql = "WHERE " + " AND ".join(conditions)

    sql = f"""
    SELECT
        id, run_id, as_of_date, field, company_dir, company_name,
        agent, output_kind, payload_hash,
        LENGTH(payload_json) AS payload_bytes,
        LENGTH(content_text) AS content_chars,
        source_mode, metadata_json, created_at
    FROM agent_run_results
    {where_sql}
    ORDER BY created_at, field, company_dir, agent, output_kind;
    """

    with get_connection(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()

    result = []
    for row in rows:
        item = dict(row)
        item["metadata"] = _loads_json_or_none(item.pop("metadata_json", None)) or {}
        result.append(item)
    return result


def log_agent_history_event(
    *,
    event_type: str,
    message: str,
    run_id: str | None = None,
    as_of_date: str | None = None,
    field: str | None = None,
    company_dir: str | None = None,
    company_name: str | None = None,
    agent: str | None = None,
    metadata: dict[str, Any] | None = None,
    db_path: str | Path | None = None,
) -> None:
    init_agent_history_db(db_path)

    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO agent_history_events (
                event_time, event_type, run_id, as_of_date, field,
                company_dir, company_name, agent, message, metadata_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                _now(),
                event_type,
                run_id,
                as_of_date,
                field,
                company_dir,
                company_name,
                agent,
                message,
                _stable_json_dumps(metadata or {}),
            ),
        )
        conn.commit()


def extract_chair_result_row(payload: dict[str, Any], *, fallback: dict[str, Any] | None = None) -> dict[str, Any]:
    """Chair JSON payload에서 CSV용 핵심값을 추출한다."""
    fallback = fallback or {}

    def deep_find(obj: Any, keys: set[str], depth: int = 8) -> Any:
        if depth < 0:
            return None
        if isinstance(obj, dict):
            for k, v in obj.items():
                nk = str(k or "").strip().lower().replace("-", "_").replace(" ", "_")
                if nk in keys and v not in (None, "", [], {}):
                    return v
            for v in obj.values():
                found = deep_find(v, keys, depth - 1)
                if found not in (None, "", [], {}):
                    return found
        elif isinstance(obj, list):
            for item in obj[:80]:
                found = deep_find(item, keys, depth - 1)
                if found not in (None, "", [], {}):
                    return found
        return None

    auditor_result = payload.get("auditor_result") if isinstance(payload, dict) else {}
    if not isinstance(auditor_result, dict):
        auditor_result = {}

    failed_agents = auditor_result.get("failed_agents")
    if isinstance(failed_agents, list):
        failed_agents_text = ",".join(str(x) for x in failed_agents)
    elif failed_agents is None:
        failed_agents_text = ""
    else:
        failed_agents_text = str(failed_agents)

    report = str(payload.get("chair_report") or "") if isinstance(payload, dict) else ""

    return {
        "company": payload.get("company") or fallback.get("company") or fallback.get("company_name") or "",
        "company_dir": payload.get("company_dir") or fallback.get("company_dir") or "",
        "final_recommendation": payload.get("opinion") or deep_find(payload, {"final_recommendation", "recommendation", "final_opinion"}) or "",
        "weighted_signal": deep_find(payload, {"weighted_signal", "chair_weighted_signal", "final_weighted_signal"}) or "",
        "auditor_passed": auditor_result.get("passed", ""),
        "failed_agents": failed_agents_text,
        "min_actual_match": auditor_result.get("min_actual_match", ""),
        "avg_actual_match": auditor_result.get("avg_actual_match", ""),
        "threshold": auditor_result.get("threshold", ""),
        "chair_report_chars": len(report),
    }


# ---------------------------------------------------------------------------
# Auditor -> Chair handoff packet helpers
# ---------------------------------------------------------------------------
AUDITOR_CHAIR_PACKET_OUTPUT_KIND = "auditor_chair_packet_json"


def save_auditor_chair_packet_result(
    *,
    run_id: str,
    as_of_date: str,
    field: str,
    company_dir: str,
    company_name: str,
    packet: dict[str, Any],
    source_mode: str = "auditor_chair_packet_db_only_output",
    metadata: dict[str, Any] | None = None,
    db_path: str | Path | None = None,
    overwrite: bool = True,
) -> None:
    """
    First Auditor가 Chair에 넘기는 auditor_chair_packet.json 상당의 payload를 DB에 저장한다.

    의도:
    - 1년치 일자별 replay를 돌릴 때 각 일자/기업의 Chair 입력 패킷을 파일로 남기지 않는다.
    - 대신 agent_run_results 테이블에 output_kind='auditor_chair_packet_json'으로 저장한다.
    - 나중에는 DB에서 이 패킷을 직접 읽어 Chair/성과평가/CSV export에 재사용한다.
    """
    save_agent_run_result(
        run_id=run_id,
        as_of_date=as_of_date,
        field=field,
        company_dir=company_dir,
        company_name=company_name,
        agent="auditor",
        output_kind=AUDITOR_CHAIR_PACKET_OUTPUT_KIND,
        payload=packet,
        content_text=None,
        source_mode=source_mode,
        metadata=metadata or {},
        db_path=db_path,
        overwrite=overwrite,
    )


def load_auditor_chair_packet_result(
    *,
    run_id: str,
    as_of_date: str,
    field: str,
    company_dir: str,
    db_path: str | Path | None = None,
) -> dict[str, Any] | None:
    """저장된 auditor_chair_packet_json payload를 DB에서 불러온다."""
    item = load_agent_run_result(
        run_id=run_id,
        as_of_date=as_of_date,
        field=field,
        company_dir=company_dir,
        agent="auditor",
        output_kind=AUDITOR_CHAIR_PACKET_OUTPUT_KIND,
        db_path=db_path,
    )
    if not item:
        return None
    payload = item.get("payload")
    return payload if isinstance(payload, dict) else None


def list_auditor_chair_packet_results(
    *,
    run_id: str | None = None,
    as_of_date: str | None = None,
    field: str | None = None,
    company_dir: str | None = None,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """DB에 저장된 auditor_chair_packet_json 목록을 메타데이터 중심으로 확인한다."""
    return list_agent_run_results(
        run_id=run_id,
        as_of_date=as_of_date,
        field=field,
        company_dir=company_dir,
        agent="auditor",
        output_kind=AUDITOR_CHAIR_PACKET_OUTPUT_KIND,
        db_path=db_path,
    )


def extract_auditor_chair_packet_row(
    packet: dict[str, Any],
    *,
    fallback: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """auditor_chair_packet_json payload에서 CSV 요약용 값을 추출한다."""
    fallback = fallback or {}
    if not isinstance(packet, dict):
        packet = {}

    packets = packet.get("packets")
    if not isinstance(packets, list):
        packets = packet.get("compact_packets")
    if not isinstance(packets, list):
        packets = []

    agents = []
    signals = []
    recommendations = []
    for item in packets:
        if not isinstance(item, dict):
            continue
        agent = item.get("agent") or item.get("agent_name") or item.get("source_agent")
        if agent:
            agents.append(str(agent))
        sig = item.get("auditor_signal")
        if sig not in (None, ""):
            signals.append(str(sig))
        rec = item.get("auditor_recommendation") or item.get("recommendation")
        if rec not in (None, ""):
            recommendations.append(str(rec))

    qd = packet.get("quantitative_decision")
    if not isinstance(qd, dict):
        qd = {}

    auditor_result = packet.get("auditor_result")
    if not isinstance(auditor_result, dict):
        auditor_result = {}

    failed_agents = auditor_result.get("failed_agents") or packet.get("failed_agents") or []
    if isinstance(failed_agents, list):
        failed_agents_text = ",".join(str(x) for x in failed_agents)
    else:
        failed_agents_text = str(failed_agents or "")

    return {
        "company": packet.get("company") or fallback.get("company") or fallback.get("company_name") or "",
        "company_dir": packet.get("company_dir") or fallback.get("company_dir") or "",
        "packet_agent_count": len(packets),
        "packet_agents": ",".join(agents),
        "packet_signals": ",".join(signals),
        "packet_recommendations": ",".join(recommendations),
        "auditor_final_recommendation": qd.get("auditor_recommendation") or qd.get("recommendation") or "",
        "auditor_weighted_signal": qd.get("weighted_signal") or qd.get("auditor_weighted_signal") or "",
        "auditor_passed": auditor_result.get("passed", packet.get("passed", "")),
        "failed_agents": failed_agents_text,
        "packet_created_at": packet.get("created_at") or fallback.get("created_at") or "",
    }
