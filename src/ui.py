import pandas as pd
import streamlit as st

import config
from src.models.predict import load_artifacts


@st.cache_resource
def get_cached_artifacts():
    """Cache the trained model, encoder, and feature list across Streamlit reruns."""
    return load_artifacts()


def inject_dark_css() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2rem;
        }
        div[data-testid="stMetric"] {
            background-color: #161B22;
            border: 1px solid #30363D;
            border-radius: 8px;
            padding: 0.75rem 1rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def build_incident_records(
    raw_df: pd.DataFrame, scored_df: pd.DataFrame
) -> list[dict]:
    """Build DB-ready incident dicts for High and Critical rows."""
    cleaned_cols = {str(c).strip(): c for c in raw_df.columns}
    dest_col = cleaned_cols.get("Destination Port")

    records: list[dict] = []
    for idx, row in scored_df.iterrows():
        if row["severity"] not in config.ALERT_SEVERITIES:
            continue
        dest_port = None
        if dest_col is not None:
            val = raw_df.loc[idx, dest_col]
            if pd.notna(val):
                dest_port = int(val)
        records.append(
            {
                "destination_port": dest_port,
                "predicted_attack": str(row["predicted_class"]),
                "prediction_confidence": float(row["p_max"]),
                "risk_score": float(row["risk_score"]),
                "severity": str(row["severity"]),
                "shap_explanation": None,
                "incident_status": "Open",
            }
        )
    return records
