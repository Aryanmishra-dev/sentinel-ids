import time

import pandas as pd
import streamlit as st

import config
from src.database.db import insert_many
from src.models.predict import predict_flows
from src.security.risk import score_predictions
from src.ui import build_incident_records, get_cached_artifacts, inject_dark_css

st.set_page_config(
    page_title="Simulated Replay | AI-NTDS", page_icon="▶️", layout="wide"
)
inject_dark_css()

st.title("Simulated Replay")
st.warning(
    "Simulated replay of dataset records, not live capture. "
    f"Uses fixed simulated burst factor Fnorm = {config.SIMULATED_FNORM:.2f}."
)

try:
    with st.spinner("Loading model..."):
        get_cached_artifacts()
except FileNotFoundError as exc:
    st.error(str(exc))
    st.stop()

sample_files = sorted(config.SAMPLES_DATA_DIR.glob("*.csv"))
if not sample_files:
    st.info(
        "No sample CSVs found in data/samples/. "
        "Run `python -m src.data.make_sample` first."
    )
    st.stop()

selected_file = st.selectbox(
    "Sample CSV",
    options=sample_files,
    format_func=lambda p: p.name,
)

c1, c2 = st.columns(2)
batch_size = c1.slider("Batch size (flows)", min_value=10, max_value=100, value=25, step=5)
delay_sec = c2.slider("Batch interval (seconds)", min_value=0.1, max_value=2.0, value=0.4, step=0.1)

# Initialize session state
if "replay_running" not in st.session_state:
    st.session_state.replay_running = False
if "replay_offset" not in st.session_state:
    st.session_state.replay_offset = 0
if "replay_history" not in st.session_state:
    st.session_state.replay_history = pd.DataFrame()
if "replay_file" not in st.session_state:
    st.session_state.replay_file = selected_file.name

if st.session_state.replay_file != selected_file.name:
    st.session_state.replay_file = selected_file.name
    st.session_state.replay_running = False
    st.session_state.replay_offset = 0
    st.session_state.replay_history = pd.DataFrame()

try:
    sample_df = pd.read_csv(selected_file)
except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as exc:
    st.error(f"Invalid sample CSV `{selected_file.name}`: {exc}")
    st.stop()

if sample_df.empty:
    st.warning(f"Sample CSV `{selected_file.name}` has 0 rows.")
    st.stop()

sample_df.columns = [str(c).strip() for c in sample_df.columns]
total_rows = len(sample_df)

b1, b2, b3 = st.columns(3)
if b1.button("Start / Resume", type="primary"):
    st.session_state.replay_running = True
if b2.button("Pause"):
    st.session_state.replay_running = False
if b3.button("Reset"):
    st.session_state.replay_running = False
    st.session_state.replay_offset = 0
    st.session_state.replay_history = pd.DataFrame()

if st.session_state.replay_running and st.session_state.replay_offset < total_rows:
    start_idx = st.session_state.replay_offset
    end_idx = min(start_idx + batch_size, total_rows)
    batch_raw = sample_df.iloc[start_idx:end_idx]

    try:
        preds = predict_flows(batch_raw)
        scored = score_predictions(preds)
    except ValueError as exc:
        st.session_state.replay_running = False
        st.error(f"Schema validation error in sample CSV: {exc}")
        st.stop()

    batch_view = pd.concat(
        [
            batch_raw[["Destination Port"]] if "Destination Port" in batch_raw.columns else pd.DataFrame(index=batch_raw.index),
            scored[["predicted_class", "p_max", "risk_score", "severity", "simulated_fnorm"]],
        ],
        axis=1,
    )
    insert_many(build_incident_records(batch_raw, scored))

    st.session_state.replay_history = pd.concat(
        [batch_view, st.session_state.replay_history], ignore_index=False
    )
    st.session_state.replay_offset = end_idx

    if end_idx >= total_rows:
        st.session_state.replay_running = False

history = st.session_state.replay_history
replayed = st.session_state.replay_offset
attacks = int((history["predicted_class"] != "BENIGN").sum()) if not history.empty else 0
alerts = int(history["severity"].isin(config.ALERT_SEVERITIES).sum()) if not history.empty else 0

m1, m2, m3, m4 = st.columns(4)
m1.metric("Replayed Flows", f"{replayed:,} / {total_rows:,}")
m2.metric("Attacks Detected", f"{attacks:,}")
m3.metric("High / Critical Alerts", f"{alerts:,}")
m4.metric("Simulated Burst Factor", f"{config.SIMULATED_FNORM:.2f}")

st.progress(replayed / total_rows if total_rows else 0.0)

st.subheader("High / Critical Incident Feed (Newest First)")
if history.empty:
    st.info("Click **Start / Resume** to begin simulated playback.")
else:
    feed = history[history["severity"].isin(config.ALERT_SEVERITIES)]
    if feed.empty:
        st.write("No High/Critical incidents in replayed flows so far.")
    else:
        st.dataframe(feed.head(50), use_container_width=True, height=320)

if st.session_state.replay_running and st.session_state.replay_offset < total_rows:
    time.sleep(delay_sec)
    st.rerun()
