import json
import time

import joblib
import lightgbm as lgb
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.preprocessing import LabelEncoder

import config

matplotlib.use("Agg")


def evaluate_split(
    name: str,
    model: lgb.LGBMClassifier,
    X: pd.DataFrame,
    y_true: np.ndarray,
    class_names: list[str],
) -> dict:
    y_pred = model.predict(X)
    acc = float(accuracy_score(y_true, y_pred))
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    weighted_f1 = float(f1_score(y_true, y_pred, average="weighted", zero_division=0))

    report = classification_report(
        y_true,
        y_pred,
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )
    cm = confusion_matrix(y_true, y_pred)

    benign_idx = class_names.index("BENIGN")
    benign_total = int(cm[benign_idx].sum())
    benign_fp = int(benign_total - cm[benign_idx, benign_idx])
    benign_fpr = float(benign_fp / benign_total) if benign_total > 0 else 0.0

    print(f"\n=== {name} Evaluation ===")
    print(f"  Accuracy:           {acc:.4f}")
    print(f"  Macro F1:           {macro_f1:.4f}")
    print(f"  Weighted F1:        {weighted_f1:.4f}")
    print(f"  Benign FPR:         {benign_fpr:.4%} ({benign_fp:,} / {benign_total:,})")
    print("\n  Per-class Precision / Recall / F1:")
    for cls in class_names:
        m = report[cls]
        print(
            f"    {cls:<14} P={m['precision']:.4f}  R={m['recall']:.4f}  "
            f"F1={m['f1-score']:.4f}  (n={int(m['support']):,})"
        )

    print("\n  Confusion Matrix (rows=true, cols=pred):")
    cm_df = pd.DataFrame(cm, index=class_names, columns=class_names)
    print(cm_df.to_string())

    return {
        "accuracy": acc,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
        "benign_fpr": benign_fpr,
        "benign_fp_count": benign_fp,
        "benign_total": benign_total,
        "per_class": {cls: report[cls] for cls in class_names},
        "confusion_matrix": cm.tolist(),
    }


def save_confusion_matrix_png(
    cm: np.ndarray, class_names: list[str], out_path
) -> None:
    fig, ax = plt.subplots(figsize=(8, 6))
    im = ax.imshow(cm, interpolation="nearest", cmap="Blues")
    ax.figure.colorbar(im, ax=ax)

    ax.set(
        xticks=np.arange(len(class_names)),
        yticks=np.arange(len(class_names)),
        xticklabels=class_names,
        yticklabels=class_names,
        ylabel="True Label",
        xlabel="Predicted Label",
        title="Test Set Confusion Matrix (LightGBM)",
    )
    plt.setp(ax.get_xticklabels(), rotation=35, ha="right", rotation_mode="anchor")

    thresh = cm.max() / 2.0 if cm.size else 0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(
                j,
                i,
                f"{cm[i, j]:,}",
                ha="center",
                va="center",
                color="white" if cm[i, j] > thresh else "black",
                fontsize=9,
            )

    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    train_df = pd.read_parquet(config.PROCESSED_DATA_DIR / "train.parquet")
    val_df = pd.read_parquet(config.PROCESSED_DATA_DIR / "val.parquet")
    test_df = pd.read_parquet(config.PROCESSED_DATA_DIR / "test.parquet")

    data_source = (
        str(train_df["data_source"].iloc[0])
        if "data_source" in train_df.columns and not train_df.empty
        else "cicids2017"
    )
    data_source_notice = (
        "Synthetic demo data, not real network traffic"
        if data_source == "synthetic"
        else "CIC-IDS2017 offline dataset"
    )

    X_train = train_df[config.FEATURE_COLUMNS]
    X_val = val_df[config.FEATURE_COLUMNS]
    X_test = test_df[config.FEATURE_COLUMNS]

    encoder = LabelEncoder()
    y_train = encoder.fit_transform(train_df[config.LABEL_COLUMN])
    y_val = encoder.transform(val_df[config.LABEL_COLUMN])
    y_test = encoder.transform(test_df[config.LABEL_COLUMN])
    class_names = encoder.classes_.tolist()

    print(
        f"Training LightGBM on {len(X_train):,} rows, "
        f"{len(config.FEATURE_COLUMNS)} features, {len(class_names)} classes..."
    )
    model = lgb.LGBMClassifier(**config.LGBM_PARAMS)
    model.fit(
        X_train,
        y_train,
        eval_set=[(X_val, y_val)],
        callbacks=[lgb.early_stopping(stopping_rounds=30, verbose=False)],
    )
    print(f"Best iteration: {model.best_iteration_}")

    val_metrics = evaluate_split("Validation", model, X_val, y_val, class_names)
    test_metrics = evaluate_split("Test", model, X_test, y_test, class_names)

    # Measure inference latency (predict_proba) per 1,000 flows on test set
    start = time.perf_counter()
    _ = model.predict_proba(X_test)
    elapsed_sec = time.perf_counter() - start
    latency_ms_per_1k = (elapsed_sec / len(X_test)) * 1000.0 * 1000.0
    print(
        f"\nInference latency (predict_proba): "
        f"{latency_ms_per_1k:.2f} ms per 1,000 flows "
        f"({elapsed_sec:.3f}s for {len(X_test):,} flows)"
    )

    # Save artifacts
    feature_list_path = config.MODELS_DIR / "feature_columns.joblib"
    joblib.dump(model, config.MODEL_PATH)
    joblib.dump(encoder, config.ENCODER_PATH)
    joblib.dump(config.FEATURE_COLUMNS, feature_list_path)

    metrics_payload = {
        "model": "LGBMClassifier",
        "data_source": data_source,
        "data_source_notice": data_source_notice,
        "best_iteration": int(model.best_iteration_),
        "classes": class_names,
        "features": config.FEATURE_COLUMNS,
        "split_sizes": {
            "train": int(len(X_train)),
            "val": int(len(X_val)),
            "test": int(len(X_test)),
        },
        "inference_latency_ms_per_1k_flows": round(latency_ms_per_1k, 3),
        "validation": val_metrics,
        "test": test_metrics,
        "note": (
            "Evaluated on a random stratified split of CIC-IDS2017; "
            "random splits yield optimistic metrics compared to unseen-day or live traffic."
        ),
    }
    with open(config.METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=2)

    save_confusion_matrix_png(
        np.array(test_metrics["confusion_matrix"]),
        class_names,
        config.CONFUSION_MATRIX_PATH,
    )

    print(f"\nSaved model to {config.MODEL_PATH}")
    print(f"Saved encoder to {config.ENCODER_PATH}")
    print(f"Saved feature list to {feature_list_path}")
    print(f"Saved metrics to {config.METRICS_PATH}")
    print(f"Saved confusion matrix to {config.CONFUSION_MATRIX_PATH}")


if __name__ == "__main__":
    main()
