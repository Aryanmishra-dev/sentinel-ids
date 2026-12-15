import sqlite3

from src.database.db import get_incidents, init_db, insert_many, update_status


def test_init_db_creates_table_and_indexes(tmp_path):
    db_path = tmp_path / "incidents.db"
    init_db(db_path)

    with sqlite3.connect(str(db_path)) as conn:
        indexes = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index';"
            ).fetchall()
        }
    assert {
        "idx_incidents_timestamp",
        "idx_incidents_severity",
        "idx_incidents_predicted_attack",
    }.issubset(indexes)


def test_insert_many_filters_severity_and_stores_null_ips(tmp_path):
    db_path = tmp_path / "incidents.db"
    records = [
        {
            "destination_port": 80,
            "predicted_attack": "BENIGN",
            "prediction_confidence": 0.99,
            "risk_score": 6.45,
            "severity": "Low",
        },
        {
            "destination_port": 22,
            "predicted_attack": "PortScan",
            "prediction_confidence": 0.65,
            "risk_score": 48.0,
            "severity": "Medium",
        },
        {
            "destination_port": 80,
            "predicted_attack": "DoS",
            "prediction_confidence": 0.96,
            "risk_score": 84.2,
            "severity": "Critical",
        },
        {
            "destination_port": 21,
            "predicted_attack": "Brute Force",
            "prediction_confidence": 0.85,
            "risk_score": 70.5,
            "severity": "High",
        },
    ]

    inserted = insert_many(records, db_path=db_path)
    assert inserted == 2

    rows = get_incidents(db_path=db_path)
    assert len(rows) == 2
    for row in rows:
        assert row["severity"] in {"High", "Critical"}
        assert row["source_ip"] is None
        assert row["destination_ip"] is None
        assert row["source_port"] is None


def test_get_incidents_filters_and_update_status(tmp_path):
    db_path = tmp_path / "incidents.db"
    insert_many(
        [
            {
                "destination_port": 80,
                "predicted_attack": "DoS",
                "prediction_confidence": 0.95,
                "risk_score": 83.75,
                "severity": "Critical",
            },
            {
                "destination_port": 443,
                "predicted_attack": "Web Attack",
                "prediction_confidence": 0.80,
                "risk_score": 68.25,
                "severity": "High",
            },
        ],
        db_path=db_path,
    )

    crit = get_incidents(severity="Critical", db_path=db_path)
    assert len(crit) == 1
    assert crit[0]["predicted_attack"] == "DoS"

    web = get_incidents(predicted_attack="Web Attack", db_path=db_path)
    assert len(web) == 1
    inc_id = web[0]["incident_id"]

    assert update_status(inc_id, "Investigating", db_path=db_path) is True
    assert update_status(999999, "Closed", db_path=db_path) is False

    updated = get_incidents(incident_status="Investigating", db_path=db_path)
    assert len(updated) == 1
    assert updated[0]["incident_id"] == inc_id
