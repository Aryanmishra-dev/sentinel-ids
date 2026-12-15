import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap

from src.models.predict import load_artifacts, validate_and_prepare_features

matplotlib.use("Agg")

_EXPLAINER = None


def _get_explainer():
    global _EXPLAINER
    if _EXPLAINER is None:
        model, _, _ = load_artifacts()
        _EXPLAINER = shap.TreeExplainer(model)
    return _EXPLAINER


def explain_row(
    row: pd.Series | pd.DataFrame,
    predicted_class: str | None = None,
    top_n: int = 3,
) -> dict:
    """Compute local TreeExplainer SHAP values for one flow on its predicted class."""
    model, encoder, feature_columns = load_artifacts()
    row_df = row.to_frame().T if isinstance(row, pd.Series) else row.iloc[[0]].copy()
    X_one = validate_and_prepare_features(row_df, feature_columns)

    probs = model.predict_proba(X_one)[0]
    if predicted_class is None:
        class_idx = int(np.argmax(probs))
        predicted_class = str(encoder.inverse_transform([class_idx])[0])
    else:
        class_idx = int(encoder.transform([predicted_class])[0])

    explainer = _get_explainer()
    shap_values = explainer.shap_values(X_one)

    if isinstance(shap_values, list):
        class_shap = np.asarray(shap_values[class_idx])[0]
        ev = explainer.expected_value
        base_val = float(ev[class_idx]) if np.ndim(ev) > 0 else float(ev)
    else:
        arr = np.asarray(shap_values)
        if arr.ndim == 3:
            class_shap = arr[0, :, class_idx]
        elif arr.ndim == 2:
            class_shap = arr[0, :]
        else:
            class_shap = arr.ravel()
        ev = explainer.expected_value
        base_val = float(ev[class_idx]) if np.ndim(ev) > 0 else float(ev)

    contrib_df = pd.DataFrame(
        {
            "feature": feature_columns,
            "value": X_one.iloc[0].values.astype(float),
            "shap_value": class_shap.astype(float),
        }
    )

    top_positive = (
        contrib_df[contrib_df["shap_value"] > 0]
        .sort_values("shap_value", ascending=False)
        .head(top_n)
        .to_dict(orient="records")
    )
    top_negative = (
        contrib_df[contrib_df["shap_value"] < 0]
        .sort_values("shap_value", ascending=True)
        .head(top_n)
        .to_dict(orient="records")
    )

    # Plot combined top positive and negative contributors
    plot_df = (
        pd.concat(
            [
                contrib_df[contrib_df["shap_value"] > 0]
                .sort_values("shap_value", ascending=False)
                .head(top_n),
                contrib_df[contrib_df["shap_value"] < 0]
                .sort_values("shap_value", ascending=True)
                .head(top_n),
            ]
        )
        .sort_values("shap_value", ascending=True)
    )

    fig, ax = plt.subplots(figsize=(7, 3.8))
    fig.patch.set_facecolor("#0E1117")
    ax.set_facecolor("#161B22")

    if plot_df.empty:
        ax.text(
            0.5,
            0.5,
            "No non-zero SHAP contributions",
            ha="center",
            va="center",
            color="#FAFAFA",
        )
    else:
        colors = [
            "#FF5C5C" if val > 0 else "#00D4AA" for val in plot_df["shap_value"]
        ]
        labels = [
            f"{row_item['feature']} ({row_item['value']:.2f})"
            for _, row_item in plot_df.iterrows()
        ]
        ax.barh(labels, plot_df["shap_value"], color=colors)
        ax.axvline(0.0, color="#8B949E", linewidth=0.9, linestyle="--")

    ax.set_title(
        f"Local SHAP Explanation — Predicted: {predicted_class}",
        color="#FAFAFA",
        fontsize=11,
    )
    ax.set_xlabel("SHAP value (impact on class log-odds)", color="#FAFAFA")
    ax.tick_params(colors="#FAFAFA", labelsize=9)
    for spine in ax.spines.values():
        spine.set_color("#30363D")
    fig.tight_layout()

    return {
        "predicted_class": predicted_class,
        "base_value": base_val,
        "top_positive": top_positive,
        "top_negative": top_negative,
        "figure": fig,
    }
