import streamlit as st

import config
from src.ui import inject_dark_css

st.set_page_config(
    page_title="AI-NTDS | Network Intrusion Detection",
    page_icon="🛡️",
    layout="wide",
)
inject_dark_css()

st.title("AI-NTDS — AI-Driven Network Intrusion Detection")
st.caption("College Demo Prototype · LightGBM on CIC-IDS2017 Flow Features")

col1, col2, col3 = st.columns(3)
col1.metric("Target Classes", len(config.TARGET_CLASSES))
col2.metric("Flow Features", len(config.FEATURE_COLUMNS))
col3.metric("Simulated Burst Factor (Fnorm)", f"{config.SIMULATED_FNORM:.2f}")

st.info(
    "Use the sidebar to open **Detect** (CSV upload & on-demand SHAP), "
    "**Simulated Replay** (batch playback of dataset samples), or "
    "**Model Performance** (evaluation metrics & confusion matrix)."
)

st.caption(
    "Note: This is a prototype demo. Risk scores use a fixed simulated burst factor "
    f"(Fnorm = {config.SIMULATED_FNORM:.2f}) because CIC-IDS2017 CSVs lack source IPs."
)
