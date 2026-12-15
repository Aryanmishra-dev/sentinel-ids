import pandas as pd
import streamlit as st

import config
from src.database.db import insert_many
from src.explainability.shap_explainer import explain_row
from src.models.predict import predict_flows
from src.security.risk import score_predictions
from src.ui import build_incident_records, get_cached_artifacts, inject_dark_css

st.set_page_config(page_title="Detect | AI-NTDS", page_icon="🔍", layout="wide")
inject_dark_css()

st.title("Detect — Batch Flow Inspection")
st.caption(
    f"Simulated burst factor (Fnorm): {config.SIMULATED_FNORM:.2f} "
    "(fixed config constant; dataset has no source IPs)."
)

try:
    with st.spinner("Loading model..."):
        get_cached_artifacts()
except FileNotFoundError as exc:
    st.error(str(exc))
    st.stop()

uploaded = st.file_uploader("Upload a network flow CSV", type=["csv"])
if uploaded is None:
    st.info("Upload a CSV with the 20 CIC-IDS2017 flow features to run detection.")
    st.stop()

try:
    raw_df = pd.read_csv(uploaded)
except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as exc:
    st.error(f"Invalid or unreadable CSV file: {exc}")
    st.stop()
except Exception as exc:
    st.error(f"Could not read uploaded file: {exc}")
    st.stop()

if raw_df.empty:
    st.warning("Uploaded CSV contains 0 rows. Please upload a non-empty flow CSV.")
    st.stop()

try:
    raw_df.columns = [str(c).strip() for c in raw_df.columns]
    with st.spinner(f"Running inference on {len(raw_df):,} flows..."):
        preds = predict_flows(raw_df)
        scored = score_predictions(preds)
except ValueError as exc:
    st.error(f"Schema validation error: {exc}")
    st.stop()
except Exception as exc:
    st.error(f"Failed to process CSV: {exc}")
    st.stop()

display_df = pd.concat(
    [
        raw_df[["Destination Port"]] if "Destination Port" in raw_df.columns else pd.DataFrame(index=raw_df.index),
        scored[["predicted_class", "p_max", "risk_score", "severity", "simulated_fnorm"]],
    ],
    axis=1,
)

n_total = len(display_df)
n_attacks = int((display_df["predicted_class"] != "BENIGN").sum())
n_alerts = int(display_df["severity"].isin(config.ALERT_SEVERITIES).sum())

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Flows", f"{n_total:,}")
m2.metric("Detected Attacks", f"{n_attacks:,}")
m3.metric("High / Critical Alerts", f"{n_alerts:,}")
m4.metric("Simulated Burst Factor", f"{config.SIMULATED_FNORM:.2f}")

st.subheader("Prediction Results")
st.dataframe(display_df, use_container_width=True, height=340)

c1, c2 = st.columns(2)
with c1:
    st.download_button(
        label="Export Results CSV",
        data=display_df.to_csv(index=False).encode("utf-8"),
        file_name="ai_ntds_predictions.csv",
        mime="text/csv",
    )
with c2:
    if st.button("Save High/Critical Incidents to DB", disabled=(n_alerts == 0)):
        records = build_incident_records(raw_df, scored)
        saved = insert_many(records)
        st.success(f"Saved {saved} High/Critical incident(s) to incidents.db.")

st.divider()
st.subheader("On-Demand Local SHAP Explanation")
selected_idx = st.number_input(
    "Select row index to explain",
    min_value=0,
    max_value=max(0, n_total - 1),
    value=0,
    step=1,
)

if st.button("Explain Selected Flow (SHAP)"):
    row_series = raw_df.iloc[int(selected_idx)]
    pred_cls = str(scored.iloc[int(selected_idx)]["predicted_class"])
    try:
        with st.spinner("Computing TreeExplainer SHAP values..."):
            exp = explain_row(row_series, predicted_class=pred_cls)
        st.write(
            f"**Row {int(selected_idx)}** · Predicted: `{exp['predicted_class']}` "
            f"· Base value: `{exp['base_value']:.4f}`"
        )
        st.pyplot(exp["figure"], clear_figure=True)

        col_pos, col_neg = st.columns(2)
        with col_pos:
            st.markdown("**Top Positive Contributors (push toward class)**")
            st.dataframe(pd.DataFrame(exp["top_positive"]), use_container_width=True)
        with col_neg:
            st.markdown("**Top Negative Contributors (push away from class)**")
            st.dataframe(pd.DataFrame(exp["top_negative"]), use_container_width=True)
    except Exception as exc:
        st.error(f"Could not compute SHAP explanation for row {int(selected_idx)}: {exc}")
