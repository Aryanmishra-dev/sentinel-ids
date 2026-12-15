import pandas as pd

import config


def compute_risk_score(
    predicted_class: str,
    p_max: float,
    f_norm: float = config.SIMULATED_FNORM,
) -> float:
    """Compute risk score R = 100 * (0.45 * P_term + 0.35 * Wattack + 0.20 * Fnorm).

    For BENIGN predictions, P_term uses (1 - Pmax) so high-confidence benign flows
    score Low rather than triggering false alerts.
    """
    w_attack = config.RISK_ATTACK_WEIGHTS.get(predicted_class, 0.0)
    p_term = (1.0 - float(p_max)) if predicted_class == "BENIGN" else float(p_max)

    raw = 100.0 * (
        config.RISK_WEIGHTS["p_max"] * p_term
        + config.RISK_WEIGHTS["w_attack"] * w_attack
        + config.RISK_WEIGHTS["f_norm"] * float(f_norm)
    )
    return round(max(0.0, min(100.0, raw)), 2)


def map_severity(risk_score: float) -> str:
    """Map numeric risk score (0-100) to Low, Medium, High, or Critical."""
    if risk_score < 25.0:
        return "Low"
    if risk_score < 50.0:
        return "Medium"
    if risk_score < 75.0:
        return "High"
    return "Critical"


def score_predictions(
    pred_df: pd.DataFrame, f_norm: float = config.SIMULATED_FNORM
) -> pd.DataFrame:
    """Attach risk_score, severity, w_attack, and simulated f_norm to prediction output."""
    scored = pred_df.copy()
    scored["w_attack"] = scored["predicted_class"].map(
        lambda c: config.RISK_ATTACK_WEIGHTS.get(c, 0.0)
    )
    scored["simulated_fnorm"] = round(float(f_norm), 4)
    scored["risk_score"] = [
        compute_risk_score(cls, pmax, f_norm=f_norm)
        for cls, pmax in zip(scored["predicted_class"], scored["p_max"])
    ]
    scored["severity"] = scored["risk_score"].map(map_severity)
    return scored
