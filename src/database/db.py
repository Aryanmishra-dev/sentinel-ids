import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import config

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS incidents (
    incident_id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    source_ip TEXT,
    destination_ip TEXT,
    source_port INTEGER,
    destination_port INTEGER,
    predicted_attack TEXT NOT NULL,
    prediction_confidence REAL NOT NULL,
    risk_score REAL NOT NULL,
    severity TEXT NOT NULL,
    shap_explanation TEXT,
    incident_status TEXT NOT NULL DEFAULT 'Open'
);
"""

_CREATE_SCAN_RUNS_SQL = """
CREATE TABLE IF NOT EXISTS scan_runs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    total_flows INTEGER NOT NULL,
    benign_count INTEGER NOT NULL,
    malicious_count INTEGER NOT NULL
);
"""

_CREATE_INDEXES_SQL = [
    "CREATE INDEX IF NOT EXISTS idx_incidents_timestamp ON incidents(timestamp);",
    "CREATE INDEX IF NOT EXISTS idx_incidents_severity ON incidents(severity);",
    "CREATE INDEX IF NOT EXISTS idx_incidents_predicted_attack ON incidents(predicted_attack);",
]

_INSERT_SQL = """
INSERT INTO incidents (
    timestamp,
    source_ip,
    destination_ip,
    source_port,
    destination_port,
    predicted_attack,
    prediction_confidence,
    risk_score,
    severity,
    shap_explanation,
    incident_status
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
"""


def _connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path | None = None) -> None:
    """Create the incidents table and indexes if they do not exist."""
    target = db_path or config.DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    with _connect(target) as conn:
        conn.execute(_CREATE_TABLE_SQL)
        conn.execute(_CREATE_SCAN_RUNS_SQL)
        for stmt in _CREATE_INDEXES_SQL:
            conn.execute(stmt)
        conn.commit()


def insert_many(records: list[dict], db_path: Path | None = None) -> int:
    """Insert High and Critical incidents using parameterized queries.

    Dataset flows lack IPs/source ports, so those fields are stored as NULL.
    """
    target = db_path or config.DB_PATH
    init_db(target)
    now_iso = datetime.now(timezone.utc).isoformat()
    rows = []
    for rec in records:
        if rec.get("severity") not in config.ALERT_SEVERITIES:
            continue
        dest_port = rec.get("destination_port")
        rows.append(
            (
                rec.get("timestamp") or now_iso,
                None,  # source_ip is not available in CIC-IDS2017 CSVs
                None,  # destination_ip is not available in CIC-IDS2017 CSVs
                None,  # source_port is not available in CIC-IDS2017 CSVs
                int(dest_port) if dest_port is not None else None,
                str(rec["predicted_attack"]),
                float(rec["prediction_confidence"]),
                float(rec["risk_score"]),
                str(rec["severity"]),
                rec.get("shap_explanation"),
                str(rec.get("incident_status") or "Open"),
            )
        )

    if not rows:
        return 0

    with _connect(target) as conn:
        conn.executemany(_INSERT_SQL, rows)
        conn.commit()
    return len(rows)


def get_incidents(
    severity: str | None = None,
    predicted_attack: str | None = None,
    incident_status: str | None = None,
    limit: int = 500,
    offset: int = 0,
    db_path: Path | None = None,
) -> list[dict]:
    """Query incidents with optional parameterized filters."""
    target = db_path or config.DB_PATH
    init_db(target)
    clauses: list[str] = []
    params: list[object] = []

    if severity is not None:
        clauses.append("severity = ?")
        params.append(severity)
    if predicted_attack is not None:
        clauses.append("predicted_attack = ?")
        params.append(predicted_attack)
    if incident_status is not None:
        clauses.append("incident_status = ?")
        params.append(incident_status)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = (
        f"SELECT * FROM incidents {where_sql} "
        "ORDER BY timestamp DESC, incident_id DESC LIMIT ? OFFSET ?;"
    )
    params.extend([int(limit), int(offset)])

    with _connect(target) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def record_scan_run(
    total_flows: int,
    benign_count: int,
    malicious_count: int,
    db_path: Path | None = None,
) -> None:
    """Record aggregate flow counts from a detection or replay batch."""
    target = db_path or config.DB_PATH
    init_db(target)
    now_iso = datetime.now(timezone.utc).isoformat()
    with _connect(target) as conn:
        conn.execute(
            "INSERT INTO scan_runs (timestamp, total_flows, benign_count, malicious_count) VALUES (?, ?, ?, ?);",
            (now_iso, int(total_flows), int(benign_count), int(malicious_count)),
        )
        conn.commit()


def clear_all_data(db_path: Path | None = None) -> None:
    """Reset incidents and scan_runs tables to empty state."""
    target = db_path or config.DB_PATH
    init_db(target)
    with _connect(target) as conn:
        conn.execute("DELETE FROM incidents;")
        conn.execute("DELETE FROM scan_runs;")
        conn.commit()


def get_incident_stats(db_path: Path | None = None) -> dict:
    """Return aggregate incident and analyzed flow counts from SQLite."""
    target = db_path or config.DB_PATH
    init_db(target)
    with _connect(target) as conn:
        total = conn.execute("SELECT COUNT(*) FROM incidents;").fetchone()[0]
        scan_row = conn.execute(
            "SELECT COALESCE(SUM(total_flows), 0), COALESCE(SUM(benign_count), 0), COALESCE(SUM(malicious_count), 0) FROM scan_runs;"
        ).fetchone()
        by_attack = {
            row[0]: row[1]
            for row in conn.execute(
                "SELECT predicted_attack, COUNT(*) FROM incidents GROUP BY predicted_attack;"
            ).fetchall()
        }
        by_severity = {
            row[0]: row[1]
            for row in conn.execute(
                "SELECT severity, COUNT(*) FROM incidents GROUP BY severity;"
            ).fetchall()
        }
    return {
        "total_incidents": int(total),
        "analyzed_flows": int(scan_row[0]),
        "benign_flows": int(scan_row[1]),
        "malicious_flows": int(scan_row[2]),
        "by_attack": by_attack,
        "by_severity": by_severity,
    }


def update_status(
    incident_id: int, new_status: str, db_path: Path | None = None
) -> bool:
    """Update incident_status for a given incident_id."""
    target = db_path or config.DB_PATH
    init_db(target)
    with _connect(target) as conn:
        cursor = conn.execute(
            "UPDATE incidents SET incident_status = ? WHERE incident_id = ?;",
            (str(new_status), int(incident_id)),
        )
        conn.commit()
        return cursor.rowcount > 0
