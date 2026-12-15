import io
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import config
from src.database.db import (
    clear_all_data,
    get_incident_stats,
    get_incidents,
    init_db,
    insert_many,
    record_scan_run,
    update_status,
)
from src.explainability.shap_explainer import explain_row
from src.models.predict import (
    load_artifacts,
    predict_flows,
    validate_and_prepare_features,
)
from src.security.risk import score_predictions

MAX_UPLOAD_ROWS = 50_000
APP_VERSION = "1.0.0"

_STATE: dict[str, Any] = {
    "model_loaded": False,
    "data_source": "unknown",
    "data_source_notice": "Unknown data source",
    "last_batch_df": None,
}


def _read_data_source_info() -> tuple[str, str]:
    if config.METRICS_PATH.exists():
        with open(config.METRICS_PATH, encoding="utf-8") as f:
            metrics = json.load(f)
        ds = str(metrics.get("data_source", "cicids2017"))
        notice = str(
            metrics.get(
                "data_source_notice",
                "Synthetic demo data, not real network traffic"
                if ds == "synthetic"
                else "CIC-IDS2017 offline dataset",
            )
        )
        return ds, notice
    return "unknown", "Metrics not generated yet"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    try:
        load_artifacts()
        _STATE["model_loaded"] = True
    except FileNotFoundError:
        _STATE["model_loaded"] = False
    ds, notice = _read_data_source_info()
    _STATE["data_source"] = ds
    _STATE["data_source_notice"] = notice
    yield


app = FastAPI(
    title="AI-NTDS API",
    version=APP_VERSION,
    lifespan=lifespan,
)

_extra_origins = [
    o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", *_extra_origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    data_source: str
    data_source_notice: str
    version: str


class PredictedRow(BaseModel):
    row_index: int
    destination_port: int | None
    predicted_attack: str
    confidence: float
    class_probabilities: dict[str, float]
    risk_score: float
    severity: str
    simulated_burst: bool
    burst_factor: str
    features: dict[str, float]


class PredictResponse(BaseModel):
    data_source: str
    data_source_notice: str
    burst_factor: str
    simulated_fnorm: float
    summary: dict[str, Any]
    rows: list[PredictedRow]


class ExplainRequest(BaseModel):
    features: dict[str, float]


class IncidentUpdateRequest(BaseModel):
    incident_status: str = Field(..., min_length=1, max_length=32)


def _format_prediction_rows(
    raw_df: pd.DataFrame, scored_df: pd.DataFrame
) -> tuple[list[PredictedRow], dict[str, Any], int]:
    cleaned_cols = {str(c).strip(): c for c in raw_df.columns}
    dest_col = cleaned_cols.get("Destination Port")
    prob_cols = [c for c in scored_df.columns if c.startswith("prob_")]

    prepared_features = validate_and_prepare_features(raw_df)

    rows_out: list[PredictedRow] = []
    by_attack: dict[str, int] = {}
    by_severity: dict[str, int] = {}
    incident_records: list[dict[str, Any]] = []

    for pos, (idx, row) in enumerate(scored_df.iterrows()):
        pred_cls = str(row["predicted_class"])
        sev = str(row["severity"])
        conf = float(row["p_max"])
        risk = float(row["risk_score"])

        by_attack[pred_cls] = by_attack.get(pred_cls, 0) + 1
        by_severity[sev] = by_severity.get(sev, 0) + 1

        dest_port = None
        if dest_col is not None:
            val = raw_df.loc[idx, dest_col]
            if pd.notna(val):
                dest_port = int(val)

        probs = {
            c.replace("prob_", "", 1): float(row[c]) for c in prob_cols
        }
        feat_dict = {
            col: float(prepared_features.iloc[pos][col])
            if pd.notna(prepared_features.iloc[pos][col])
            else 0.0
            for col in config.FEATURE_COLUMNS
        }

        rows_out.append(
            PredictedRow(
                row_index=pos,
                destination_port=dest_port,
                predicted_attack=pred_cls,
                confidence=conf,
                class_probabilities=probs,
                risk_score=risk,
                severity=sev,
                simulated_burst=True,
                burst_factor="simulated",
                features=feat_dict,
            )
        )

        if sev in config.ALERT_SEVERITIES:
            incident_records.append(
                {
                    "destination_port": dest_port,
                    "predicted_attack": pred_cls,
                    "prediction_confidence": conf,
                    "risk_score": risk,
                    "severity": sev,
                    "shap_explanation": None,
                    "incident_status": "Open",
                }
            )

    saved_count = insert_many(incident_records) if incident_records else 0
    total = len(rows_out)
    benign = by_attack.get("BENIGN", 0)
    malicious = total - benign
    record_scan_run(total, benign, malicious)

    summary = {
        "total_flows": total,
        "benign_count": benign,
        "malicious_count": malicious,
        "by_attack": by_attack,
        "by_severity": by_severity,
        "saved_incidents": saved_count,
    }
    return rows_out, summary, saved_count


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        model_loaded=_STATE["model_loaded"],
        data_source=_STATE["data_source"],
        data_source_notice=_STATE["data_source_notice"],
        version=APP_VERSION,
    )


@app.post("/api/predict", response_model=PredictResponse)
async def predict_csv(file: UploadFile = File(...)) -> PredictResponse:
    if not _STATE["model_loaded"]:
        raise HTTPException(status_code=503, detail="Model is not loaded.")

    content = await file.read()
    if not content or not content.strip():
        raise HTTPException(status_code=422, detail="Uploaded CSV file is empty.")

    try:
        raw_df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:
        raise HTTPException(
            status_code=422, detail=f"Failed to parse CSV file: {exc}"
        ) from exc

    if raw_df.empty:
        raise HTTPException(status_code=422, detail="Uploaded CSV contains 0 rows.")

    if len(raw_df) > MAX_UPLOAD_ROWS:
        raise HTTPException(
            status_code=422,
            detail=f"Upload exceeds maximum limit of {MAX_UPLOAD_ROWS:,} rows.",
        )

    raw_df.columns = [str(c).strip() for c in raw_df.columns]
    try:
        preds = predict_flows(raw_df)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    scored = score_predictions(preds)
    _STATE["last_batch_df"] = raw_df
    rows_out, summary, _ = _format_prediction_rows(raw_df, scored)

    return PredictResponse(
        data_source=_STATE["data_source"],
        data_source_notice=_STATE["data_source_notice"],
        burst_factor="simulated",
        simulated_fnorm=config.SIMULATED_FNORM,
        summary=summary,
        rows=rows_out,
    )


@app.get("/api/metrics")
def get_metrics() -> dict[str, Any]:
    if not config.METRICS_PATH.exists():
        raise HTTPException(
            status_code=404, detail="metrics.json not found. Train model first."
        )
    with open(config.METRICS_PATH, encoding="utf-8") as f:
        data = json.load(f)
    return data


@app.get("/api/samples")
def list_samples() -> dict[str, Any]:
    samples: list[dict[str, Any]] = []
    if config.SAMPLES_DATA_DIR.exists():
        for p in sorted(config.SAMPLES_DATA_DIR.glob("*.csv")):
            with open(p, encoding="utf-8") as f:
                row_count = max(0, sum(1 for _ in f) - 1)
            samples.append({"name": p.name, "row_count": row_count})
    return {
        "data_source": _STATE["data_source"],
        "data_source_notice": _STATE["data_source_notice"],
        "samples": samples,
    }


@app.get("/api/samples/{name}/batch")
def get_sample_batch(
    name: str,
    offset: int = Query(0, ge=0),
    size: int = Query(25, ge=1, le=500),
) -> dict[str, Any]:
    if not _STATE["model_loaded"]:
        raise HTTPException(status_code=503, detail="Model is not loaded.")

    safe_name = Path(name).name
    sample_path = config.SAMPLES_DATA_DIR / safe_name
    if not sample_path.exists() or safe_name != name:
        raise HTTPException(status_code=404, detail=f"Sample '{name}' not found.")

    df = pd.read_csv(sample_path)
    df.columns = [str(c).strip() for c in df.columns]
    total_rows = len(df)
    batch_df = df.iloc[offset : offset + size]

    if batch_df.empty:
        return {
            "sample": safe_name,
            "offset": offset,
            "size": size,
            "total_rows": total_rows,
            "has_more": False,
            "data_source": _STATE["data_source"],
            "data_source_notice": _STATE["data_source_notice"],
            "burst_factor": "simulated",
            "simulated_fnorm": config.SIMULATED_FNORM,
            "summary": {
                "total_flows": 0,
                "benign_count": 0,
                "malicious_count": 0,
                "by_attack": {},
                "by_severity": {},
                "saved_incidents": 0,
            },
            "rows": [],
        }

    preds = predict_flows(batch_df)
    scored = score_predictions(preds)
    _STATE["last_batch_df"] = df
    rows_out, summary, _ = _format_prediction_rows(batch_df, scored)

    return {
        "sample": safe_name,
        "offset": offset,
        "size": size,
        "total_rows": total_rows,
        "has_more": (offset + len(batch_df)) < total_rows,
        "data_source": _STATE["data_source"],
        "data_source_notice": _STATE["data_source_notice"],
        "burst_factor": "simulated",
        "simulated_fnorm": config.SIMULATED_FNORM,
        "summary": summary,
        "rows": [r.model_dump() for r in rows_out],
    }


def _explain_series(row_series: pd.Series) -> dict[str, Any]:
    try:
        res = explain_row(row_series)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        plt.close("all")

    return {
        "predicted_class": res["predicted_class"],
        "base_value": res["base_value"],
        "top_positive": res["top_positive"],
        "top_negative": res["top_negative"],
    }


@app.post("/api/explain")
def explain_post(payload: ExplainRequest) -> dict[str, Any]:
    if not _STATE["model_loaded"]:
        raise HTTPException(status_code=503, detail="Model is not loaded.")
    return _explain_series(pd.Series(payload.features))


@app.get("/api/explain/{row_id}")
def explain_get(row_id: int) -> dict[str, Any]:
    if not _STATE["model_loaded"]:
        raise HTTPException(status_code=503, detail="Model is not loaded.")

    df = _STATE.get("last_batch_df")
    if df is None:
        fallback = config.SAMPLES_DATA_DIR / "demo_flows_unlabeled.csv"
        if not fallback.exists():
            raise HTTPException(status_code=404, detail="No dataset loaded to explain.")
        df = pd.read_csv(fallback)
        df.columns = [str(c).strip() for c in df.columns]

    if row_id < 0 or row_id >= len(df):
        raise HTTPException(status_code=404, detail=f"row_id {row_id} out of range.")

    return _explain_series(df.iloc[row_id])


@app.get("/api/incidents")
def list_incidents(
    severity: str | None = None,
    attack: str | None = None,
    status: str | None = None,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    items = get_incidents(
        severity=severity,
        predicted_attack=attack,
        incident_status=status,
        limit=limit,
        offset=offset,
    )
    return {
        "count": len(items),
        "incidents": items,
        "burst_factor": "simulated",
    }


@app.patch("/api/incidents/{incident_id}")
def patch_incident_status(
    incident_id: int, payload: IncidentUpdateRequest
) -> dict[str, Any]:
    updated = update_status(incident_id, payload.incident_status)
    if not updated:
        raise HTTPException(
            status_code=404, detail=f"Incident {incident_id} not found."
        )
    return {
        "incident_id": incident_id,
        "incident_status": payload.incident_status,
    }


@app.get("/api/stats")
def stats() -> dict[str, Any]:
    db_stats = get_incident_stats()
    recent = get_incidents(limit=10)
    return {
        "data_source": _STATE["data_source"],
        "data_source_notice": _STATE["data_source_notice"],
        "burst_factor": "simulated",
        **db_stats,
        "recent_incidents": recent,
    }


@app.post("/api/reset")
def reset_demo_data() -> dict[str, Any]:
    clear_all_data()
    return {"status": "reset", "total_incidents": 0, "analyzed_flows": 0}
