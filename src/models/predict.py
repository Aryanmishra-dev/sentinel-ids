import joblib
import numpy as np
import pandas as pd

import config

_MODEL = None
_ENCODER = None
_FEATURE_COLUMNS = None


def load_artifacts():
    """Lazy-load and cache the trained LightGBM model, label encoder, and feature list."""
    global _MODEL, _ENCODER, _FEATURE_COLUMNS
    if _MODEL is not None and _ENCODER is not None and _FEATURE_COLUMNS is not None:
        return _MODEL, _ENCODER, _FEATURE_COLUMNS

    feature_list_path = config.MODELS_DIR / "feature_columns.joblib"
    for path in (config.MODEL_PATH, config.ENCODER_PATH, feature_list_path):
        if not path.exists():
            raise FileNotFoundError(
                f"Required model artifact not found: {path}. Run `python -m src.models.train` first."
            )

    _MODEL = joblib.load(config.MODEL_PATH)
    _ENCODER = joblib.load(config.ENCODER_PATH)
    _FEATURE_COLUMNS = joblib.load(feature_list_path)
    return _MODEL, _ENCODER, _FEATURE_COLUMNS


def validate_and_prepare_features(
    df: pd.DataFrame, feature_columns: list[str] | None = None
) -> pd.DataFrame:
    """Strip column whitespace, verify all required features exist, and cast to float32."""
    expected = feature_columns or config.FEATURE_COLUMNS
    cleaned = df.copy()
    cleaned.columns = [str(c).strip() for c in cleaned.columns]

    missing = [col for col in expected if col not in cleaned.columns]
    if missing:
        raise ValueError(f"Missing required feature columns: {missing}")

    X = cleaned[expected].apply(pd.to_numeric, errors="coerce")
    X = X.replace([np.inf, -np.inf], np.nan).astype("float32")
    return X


def predict_flows(df: pd.DataFrame) -> pd.DataFrame:
    """Run batch inference and return predicted class, Pmax, and per-class probabilities."""
    model, encoder, feature_columns = load_artifacts()
    X = validate_and_prepare_features(df, feature_columns)

    probs = model.predict_proba(X)
    pred_indices = np.argmax(probs, axis=1)
    pred_classes = encoder.inverse_transform(pred_indices)
    p_max = np.max(probs, axis=1)

    result = pd.DataFrame(index=df.index)
    result["predicted_class"] = pred_classes
    result["p_max"] = np.round(p_max.astype(float), 4)

    for idx, cls_name in enumerate(encoder.classes_):
        result[f"prob_{cls_name}"] = np.round(probs[:, idx].astype(float), 4)

    return result
