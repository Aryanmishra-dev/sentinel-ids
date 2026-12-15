import pandas as pd
import pytest

import config
from src.models.predict import validate_and_prepare_features
from src.security.risk import compute_risk_score, map_severity


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (24.9, "Low"),
        (25.0, "Medium"),
        (49.9, "Medium"),
        (50.0, "High"),
        (74.9, "High"),
        (75.0, "Critical"),
    ],
)
def test_severity_boundaries(score: float, expected: str):
    assert map_severity(score) == expected


def test_benign_scores_low():
    score = compute_risk_score("BENIGN", p_max=0.98)
    assert map_severity(score) == "Low"
    assert score < 25.0


def test_dos_high_pmax_scores_critical():
    score = compute_risk_score("DoS", p_max=0.95)
    assert map_severity(score) == "Critical"
    assert score >= 75.0


def test_missing_features_raise_clear_error():
    incomplete_cols = config.FEATURE_COLUMNS[:-2]
    df = pd.DataFrame([{col: 1.0 for col in incomplete_cols}])
    with pytest.raises(ValueError, match="Missing required feature columns"):
        validate_and_prepare_features(df)
