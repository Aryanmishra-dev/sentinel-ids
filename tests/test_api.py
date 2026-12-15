import pandas as pd
import pytest
from fastapi.testclient import TestClient

import config
from backend.main import app


@pytest.fixture
def api_client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test_incidents.db")
    with TestClient(app) as client:
        yield client


def test_health(api_client):
    res = api_client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["model_loaded"] is True
    assert body["data_source"] in {"synthetic", "cicids2017"}


def test_metrics(api_client):
    res = api_client.get("/api/metrics")
    assert res.status_code == 200
    body = res.json()
    assert "test" in body
    assert "data_source" in body


def test_predict_valid_csv_and_incidents(api_client):
    sample_path = config.SAMPLES_DATA_DIR / "demo_flows_unlabeled.csv"
    df = pd.read_csv(sample_path).head(25)
    csv_bytes = df.to_csv(index=False).encode("utf-8")

    res = api_client.post(
        "/api/predict",
        files={"file": ("test.csv", csv_bytes, "text/csv")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["burst_factor"] == "simulated"
    assert len(body["rows"]) == 25
    assert body["rows"][0]["burst_factor"] == "simulated"

    # Incidents should be persisted for High/Critical rows
    inc_res = api_client.get("/api/incidents")
    assert inc_res.status_code == 200
    incidents = inc_res.json()["incidents"]
    if incidents:
        inc_id = incidents[0]["incident_id"]
        patch_res = api_client.patch(
            f"/api/incidents/{inc_id}",
            json={"incident_status": "Investigating"},
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["incident_status"] == "Investigating"


def test_predict_missing_column_returns_422(api_client):
    df = pd.read_csv(config.SAMPLES_DATA_DIR / "demo_flows_unlabeled.csv").head(5)
    df = df.drop(columns=["Destination Port"])
    res = api_client.post(
        "/api/predict",
        files={"file": ("bad.csv", df.to_csv(index=False).encode("utf-8"), "text/csv")},
    )
    assert res.status_code == 422
    assert "Destination Port" in res.json()["detail"]


def test_predict_empty_file_returns_422(api_client):
    res = api_client.post(
        "/api/predict",
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert res.status_code == 422


def test_explain_post_and_get(api_client):
    df = pd.read_csv(config.SAMPLES_DATA_DIR / "demo_flows_unlabeled.csv").head(2)
    features = {col: float(df.iloc[0][col]) for col in config.FEATURE_COLUMNS}

    post_res = api_client.post("/api/explain", json={"features": features})
    assert post_res.status_code == 200
    body = post_res.json()
    assert "predicted_class" in body
    assert "top_positive" in body
    assert "top_negative" in body

    get_res = api_client.get("/api/explain/0")
    assert get_res.status_code == 200
    assert get_res.json()["predicted_class"] == body["predicted_class"]
