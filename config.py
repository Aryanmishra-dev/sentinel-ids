from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
SAMPLES_DATA_DIR = DATA_DIR / "samples"
MODELS_DIR = BASE_DIR / "models"
REPORTS_DIR = BASE_DIR / "reports"
DB_PATH = BASE_DIR / "incidents.db"

MODEL_PATH = MODELS_DIR / "lgbm_ntds.joblib"
ENCODER_PATH = MODELS_DIR / "label_encoder.joblib"
METRICS_PATH = REPORTS_DIR / "metrics.json"
CONFUSION_MATRIX_PATH = REPORTS_DIR / "confusion_matrix.png"

# Reproducibility & sampling
RANDOM_SEED = 42
SAMPLE_TARGET_ROWS = 250_000
TRAIN_RATIO = 0.70
VAL_RATIO = 0.15
TEST_RATIO = 0.15

# Label mapping: CIC-IDS2017 raw labels -> 6 target classes
TARGET_CLASSES = [
    "BENIGN",
    "DoS",
    "DDoS",
    "PortScan",
    "Brute Force",
    "Web Attack",
]

DROP_LABELS = {
    "Bot",
    "Infiltration",
    "Heartbleed",
}

LABEL_MAP = {
    "BENIGN": "BENIGN",
    "DoS Hulk": "DoS",
    "DoS GoldenEye": "DoS",
    "DoS slowloris": "DoS",
    "DoS Slowhttptest": "DoS",
    "DDoS": "DDoS",
    "PortScan": "PortScan",
    "FTP-Patator": "Brute Force",
    "SSH-Patator": "Brute Force",
    # CIC-IDS2017 MachineLearningCVE CSVs use replacement/en-dash characters in Web Attack labels
    "Web Attack \ufffd Brute Force": "Web Attack",
    "Web Attack \ufffd XSS": "Web Attack",
    "Web Attack \ufffd Sql Injection": "Web Attack",
    "Web Attack \u2013 Brute Force": "Web Attack",
    "Web Attack \u2013 XSS": "Web Attack",
    "Web Attack \u2013 Sql Injection": "Web Attack",
    "Web Attack - Brute Force": "Web Attack",
    "Web Attack - XSS": "Web Attack",
    "Web Attack - Sql Injection": "Web Attack",
}

# Exact 20 network flow features (after stripping whitespace from column names)
FEATURE_COLUMNS = [
    "Destination Port",
    "Flow Duration",
    "Total Fwd Packets",
    "Total Backward Packets",
    "Total Length of Fwd Packets",
    "Fwd Packet Length Max",
    "Fwd Packet Length Mean",
    "Fwd Packet Length Std",
    "Bwd Packet Length Max",
    "Bwd Packet Length Mean",
    "Bwd Packet Length Std",
    "Flow Bytes/s",
    "Flow Packets/s",
    "Flow IAT Mean",
    "Flow IAT Std",
    "Fwd IAT Total",
    "SYN Flag Count",
    "PSH Flag Count",
    "ACK Flag Count",
    "Init_Win_bytes_forward",
]

LABEL_COLUMN = "Label"

# LightGBM training configuration
LGBM_PARAMS = {
    "objective": "multiclass",
    "class_weight": "balanced",
    "n_estimators": 300,
    "learning_rate": 0.08,
    "num_leaves": 63,
    "random_state": RANDOM_SEED,
    "n_jobs": -1,
    "verbose": -1,
}

# Risk scoring constants: R = 100 * (0.45 * Pmax + 0.35 * Wattack + 0.20 * Fnorm)
RISK_WEIGHTS = {
    "p_max": 0.45,
    "w_attack": 0.35,
    "f_norm": 0.20,
}

RISK_ATTACK_WEIGHTS = {
    "BENIGN": 0.0,
    "PortScan": 0.45,
    "Brute Force": 0.75,
    "Web Attack": 0.75,
    "DDoS": 1.0,
    "DoS": 1.0,
}

# Simulated burst factor (dataset has no source IPs): Fnorm = min(1, count / 50)
SIMULATED_BURST_COUNT = 15
SIMULATED_FNORM = min(1.0, SIMULATED_BURST_COUNT / 50.0)

SEVERITY_BINS = [
    (0.0, 25.0, "Low"),
    (25.0, 50.0, "Medium"),
    (50.0, 75.0, "High"),
    (75.0, 100.01, "Critical"),
]

ALERT_SEVERITIES = {"High", "Critical"}
