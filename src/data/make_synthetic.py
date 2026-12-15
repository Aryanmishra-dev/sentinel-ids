import json

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

import config

SYNTHETIC_NOTICE = "Synthetic demo data, not real network traffic"

CLASS_COUNTS = {
    "BENIGN": 10_000,
    "DoS": 5_000,
    "DDoS": 5_000,
    "PortScan": 4_000,
    "Brute Force": 3_000,
    "Web Attack": 3_000,
}


def _generate_class_rows(
    cls: str, n: int, rng: np.random.Generator
) -> pd.DataFrame:
    if cls == "PortScan":
        dest_port = rng.integers(1, 65536, size=n)
        flow_dur = rng.uniform(20, 1_500, size=n)
        fwd_pkts = rng.integers(1, 3, size=n)
        bwd_pkts = rng.integers(0, 2, size=n)
        fwd_len_mean = rng.uniform(0, 60, size=n)
        fwd_len_max = fwd_len_mean + rng.uniform(0, 20, size=n)
        fwd_len_std = rng.uniform(0, 15, size=n)
        bwd_len_mean = rng.uniform(0, 40, size=n)
        bwd_len_max = bwd_len_mean + rng.uniform(0, 20, size=n)
        bwd_len_std = rng.uniform(0, 10, size=n)
        syn_cnt = rng.integers(1, 2, size=n)
        psh_cnt = np.zeros(n, dtype=int)
        ack_cnt = rng.integers(0, 2, size=n)
        init_win = rng.choice([1024, 2048, 4096], size=n)
    elif cls == "DDoS":
        dest_port = rng.choice([80, 443], size=n, p=[0.7, 0.3])
        flow_dur = rng.uniform(500, 50_000, size=n)
        fwd_pkts = rng.integers(20, 200, size=n)
        bwd_pkts = rng.integers(0, 10, size=n)
        fwd_len_mean = rng.uniform(40, 180, size=n)
        fwd_len_max = fwd_len_mean + rng.uniform(20, 120, size=n)
        fwd_len_std = rng.uniform(10, 60, size=n)
        bwd_len_mean = rng.uniform(0, 120, size=n)
        bwd_len_max = bwd_len_mean + rng.uniform(0, 100, size=n)
        bwd_len_std = rng.uniform(0, 40, size=n)
        syn_cnt = rng.integers(1, 6, size=n)
        psh_cnt = rng.integers(0, 3, size=n)
        ack_cnt = rng.integers(1, 10, size=n)
        init_win = rng.choice([256, 512, 8192], size=n)
    elif cls == "DoS":
        dest_port = rng.choice([80, 443, 8080], size=n, p=[0.65, 0.25, 0.10])
        flow_dur = rng.uniform(10_000, 500_000, size=n)
        fwd_pkts = rng.integers(10, 120, size=n)
        bwd_pkts = rng.integers(1, 20, size=n)
        fwd_len_mean = rng.uniform(200, 900, size=n)
        fwd_len_max = fwd_len_mean + rng.uniform(100, 600, size=n)
        fwd_len_std = rng.uniform(50, 250, size=n)
        bwd_len_mean = rng.uniform(40, 400, size=n)
        bwd_len_max = bwd_len_mean + rng.uniform(20, 400, size=n)
        bwd_len_std = rng.uniform(10, 150, size=n)
        syn_cnt = rng.integers(1, 3, size=n)
        psh_cnt = rng.integers(1, 6, size=n)
        ack_cnt = rng.integers(2, 15, size=n)
        init_win = rng.choice([8192, 29200, 65535], size=n)
    elif cls == "Brute Force":
        dest_port = rng.choice([21, 22], size=n, p=[0.45, 0.55])
        flow_dur = rng.uniform(5_000, 120_000, size=n)
        fwd_pkts = rng.integers(8, 28, size=n)
        bwd_pkts = rng.integers(6, 24, size=n)
        fwd_len_mean = rng.uniform(40, 140, size=n)
        fwd_len_max = fwd_len_mean + rng.uniform(20, 100, size=n)
        fwd_len_std = rng.uniform(15, 55, size=n)
        bwd_len_mean = rng.uniform(50, 180, size=n)
        bwd_len_max = bwd_len_mean + rng.uniform(30, 160, size=n)
        bwd_len_std = rng.uniform(20, 70, size=n)
        syn_cnt = rng.integers(1, 2, size=n)
        psh_cnt = rng.integers(2, 8, size=n)
        ack_cnt = rng.integers(4, 16, size=n)
        init_win = rng.choice([14600, 29200], size=n)
    elif cls == "Web Attack":
        dest_port = rng.choice([80, 443], size=n, p=[0.6, 0.4])
        flow_dur = rng.uniform(15_000, 350_000, size=n)
        fwd_pkts = rng.integers(6, 35, size=n)
        bwd_pkts = rng.integers(4, 30, size=n)
        fwd_len_mean = rng.uniform(220, 600, size=n)
        fwd_len_max = fwd_len_mean + rng.uniform(120, 500, size=n)
        fwd_len_std = rng.uniform(60, 220, size=n)
        bwd_len_mean = rng.uniform(180, 750, size=n)
        bwd_len_max = bwd_len_mean + rng.uniform(100, 650, size=n)
        bwd_len_std = rng.uniform(50, 240, size=n)
        syn_cnt = rng.integers(1, 2, size=n)
        psh_cnt = rng.integers(1, 5, size=n)
        ack_cnt = rng.integers(3, 14, size=n)
        init_win = rng.choice([8192, 29200, 64240], size=n)
    else:  # BENIGN
        dest_port = rng.choice([53, 80, 443, 22, 8080], size=n, p=[0.2, 0.25, 0.4, 0.05, 0.1])
        flow_dur = rng.uniform(1_000, 1_200_000, size=n)
        fwd_pkts = rng.integers(2, 45, size=n)
        bwd_pkts = rng.integers(1, 45, size=n)
        fwd_len_mean = rng.uniform(35, 350, size=n)
        fwd_len_max = fwd_len_mean + rng.uniform(10, 400, size=n)
        fwd_len_std = rng.uniform(5, 160, size=n)
        bwd_len_mean = rng.uniform(40, 500, size=n)
        bwd_len_max = bwd_len_mean + rng.uniform(10, 600, size=n)
        bwd_len_std = rng.uniform(5, 220, size=n)
        syn_cnt = rng.integers(0, 2, size=n)
        psh_cnt = rng.integers(0, 4, size=n)
        ack_cnt = rng.integers(1, 18, size=n)
        init_win = rng.choice([8192, 16384, 29200, 65535], size=n)

    total_fwd_len = fwd_pkts * fwd_len_mean
    total_bwd_len = bwd_pkts * bwd_len_mean
    dur_sec = np.maximum(flow_dur / 1_000_000.0, 1e-5)
    flow_bytes_s = (total_fwd_len + total_bwd_len) / dur_sec
    flow_pkts_s = (fwd_pkts + bwd_pkts) / dur_sec
    flow_iat_mean = flow_dur / np.maximum(fwd_pkts + bwd_pkts - 1, 1)
    flow_iat_std = flow_iat_mean * rng.uniform(0.15, 0.85, size=n)
    fwd_iat_total = flow_dur * rng.uniform(0.55, 0.99, size=n)

    df = pd.DataFrame(
        {
            "Destination Port": dest_port.astype("float32"),
            "Flow Duration": flow_dur.astype("float32"),
            "Total Fwd Packets": fwd_pkts.astype("float32"),
            "Total Backward Packets": bwd_pkts.astype("float32"),
            "Total Length of Fwd Packets": total_fwd_len.astype("float32"),
            "Fwd Packet Length Max": fwd_len_max.astype("float32"),
            "Fwd Packet Length Mean": fwd_len_mean.astype("float32"),
            "Fwd Packet Length Std": fwd_len_std.astype("float32"),
            "Bwd Packet Length Max": bwd_len_max.astype("float32"),
            "Bwd Packet Length Mean": bwd_len_mean.astype("float32"),
            "Bwd Packet Length Std": bwd_len_std.astype("float32"),
            "Flow Bytes/s": flow_bytes_s.astype("float32"),
            "Flow Packets/s": flow_pkts_s.astype("float32"),
            "Flow IAT Mean": flow_iat_mean.astype("float32"),
            "Flow IAT Std": flow_iat_std.astype("float32"),
            "Fwd IAT Total": fwd_iat_total.astype("float32"),
            "SYN Flag Count": syn_cnt.astype("float32"),
            "PSH Flag Count": psh_cnt.astype("float32"),
            "ACK Flag Count": ack_cnt.astype("float32"),
            "Init_Win_bytes_forward": init_win.astype("float32"),
            config.LABEL_COLUMN: cls,
            "data_source": "synthetic",
        }
    )
    return df


def _print_counts(name: str, series: pd.Series) -> dict[str, int]:
    counts = series.value_counts().to_dict()
    print(f"\n=== {name} (total={len(series):,}) ===")
    for k, v in counts.items():
        print(f"  {k:<16} {v:>7,}")
    return {str(k): int(v) for k, v in counts.items()}


def main() -> None:
    config.PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.SAMPLES_DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(config.RANDOM_SEED)
    parts = [_generate_class_rows(cls, n, rng) for cls, n in CLASS_COUNTS.items()]
    df = pd.concat(parts, ignore_index=True)
    df = df.sample(frac=1.0, random_state=config.RANDOM_SEED).reset_index(drop=True)

    train_df, temp_df = train_test_split(
        df,
        test_size=config.VAL_RATIO + config.TEST_RATIO,
        stratify=df[config.LABEL_COLUMN],
        random_state=config.RANDOM_SEED,
    )
    rel_test = config.TEST_RATIO / (config.VAL_RATIO + config.TEST_RATIO)
    val_df, test_df = train_test_split(
        temp_df,
        test_size=rel_test,
        stratify=temp_df[config.LABEL_COLUMN],
        random_state=config.RANDOM_SEED,
    )

    train_path = config.PROCESSED_DATA_DIR / "train.parquet"
    val_path = config.PROCESSED_DATA_DIR / "val.parquet"
    test_path = config.PROCESSED_DATA_DIR / "test.parquet"

    train_df.to_parquet(train_path, index=False)
    val_df.to_parquet(val_path, index=False)
    test_df.to_parquet(test_path, index=False)

    counts_report = {
        "data_source": "synthetic",
        "notice": SYNTHETIC_NOTICE,
        "full": _print_counts("Synthetic full dataset", df[config.LABEL_COLUMN]),
        "train": _print_counts("train.parquet", train_df[config.LABEL_COLUMN]),
        "val": _print_counts("val.parquet", val_df[config.LABEL_COLUMN]),
        "test": _print_counts("test.parquet", test_df[config.LABEL_COLUMN]),
    }

    with open(config.REPORTS_DIR / "class_counts.json", "w", encoding="utf-8") as f:
        json.dump(counts_report, f, indent=2)

    # Create balanced 500-row demo_flows.csv and demo_flows_unlabeled.csv from test split
    classes = sorted(test_df[config.LABEL_COLUMN].unique().tolist())
    per_class = 500 // len(classes)  # 83 each -> 498, plus 2 extra
    sample_parts = [
        test_df[test_df[config.LABEL_COLUMN] == cls].sample(
            n=per_class, random_state=config.RANDOM_SEED
        )
        for cls in classes
    ]
    demo_df = pd.concat(sample_parts, ignore_index=True)
    if len(demo_df) < 500:
        extra_pool = test_df.drop(demo_df.index, errors="ignore")
        extra = extra_pool.sample(
            n=500 - len(demo_df), random_state=config.RANDOM_SEED
        )
        demo_df = pd.concat([demo_df, extra], ignore_index=True)

    demo_df = demo_df.sample(frac=1.0, random_state=config.RANDOM_SEED).reset_index(
        drop=True
    )

    labeled_path = config.SAMPLES_DATA_DIR / "demo_flows.csv"
    unlabeled_path = config.SAMPLES_DATA_DIR / "demo_flows_unlabeled.csv"

    demo_df[config.FEATURE_COLUMNS + [config.LABEL_COLUMN]].to_csv(
        labeled_path, index=False
    )
    demo_df[config.FEATURE_COLUMNS].to_csv(unlabeled_path, index=False)

    _print_counts("demo_flows.csv", demo_df[config.LABEL_COLUMN])
    print(f"\n=== demo_flows_unlabeled.csv (rows={len(demo_df):,}, cols={len(config.FEATURE_COLUMNS)}) ===")


if __name__ == "__main__":
    main()
