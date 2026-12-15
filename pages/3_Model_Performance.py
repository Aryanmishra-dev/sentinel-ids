import json

import pandas as pd
import streamlit as st

import config
from src.ui import inject_dark_css

st.set_page_config(
    page_title="Model Performance | AI-NTDS", page_icon="📊", layout="wide"
)
inject_dark_css()

st.title("Model Performance")

if not config.METRICS_PATH.exists():
    st.warning(
        f"Metrics file not found at `{config.METRICS_PATH}`. "
        "Run `python -m src.models.train` first."
    )
    st.stop()

with open(config.METRICS_PATH, encoding="utf-8") as f:
    metrics = json.load(f)

st.warning(
    metrics.get(
        "note",
        "Evaluated on a random stratified split of CIC-IDS2017; "
        "random splits yield optimistic scores compared to unseen-day traffic.",
    )
)

test_m = metrics["test"]
val_m = metrics["validation"]

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Test Accuracy", f"{test_m['accuracy']:.4f}")
c2.metric("Test Macro F1", f"{test_m['macro_f1']:.4f}")
c3.metric("Test Weighted F1", f"{test_m['weighted_f1']:.4f}")
c4.metric("Benign FPR", f"{test_m['benign_fpr']:.3%}")
c5.metric(
    "Latency / 1k Flows",
    f"{metrics['inference_latency_ms_per_1k_flows']:.2f} ms",
)

st.subheader("Validation vs Test Summary")
summary_df = pd.DataFrame(
    [
        {
            "Split": "Validation",
            "Accuracy": round(val_m["accuracy"], 4),
            "Macro F1": round(val_m["macro_f1"], 4),
            "Weighted F1": round(val_m["weighted_f1"], 4),
            "Benign FPR": f"{val_m['benign_fpr']:.3%}",
        },
        {
            "Split": "Test",
            "Accuracy": round(test_m["accuracy"], 4),
            "Macro F1": round(test_m["macro_f1"], 4),
            "Weighted F1": round(test_m["weighted_f1"], 4),
            "Benign FPR": f"{test_m['benign_fpr']:.3%}",
        },
    ]
)
st.dataframe(summary_df, use_container_width=True, hide_index=True)

st.subheader("Per-Class Test Report")
per_class_rows = []
for cls_name, vals in test_m["per_class"].items():
    per_class_rows.append(
        {
            "Class": cls_name,
            "Precision": round(vals["precision"], 4),
            "Recall": round(vals["recall"], 4),
            "F1-Score": round(vals["f1-score"], 4),
            "Support": int(vals["support"]),
        }
    )
st.dataframe(pd.DataFrame(per_class_rows), use_container_width=True, hide_index=True)

st.subheader("Test Set Confusion Matrix")
if config.CONFUSION_MATRIX_PATH.exists():
    st.image(str(config.CONFUSION_MATRIX_PATH), use_container_width=False)
else:
    st.info("Confusion matrix image not found.")
