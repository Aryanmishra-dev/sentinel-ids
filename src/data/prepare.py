import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

import config


def print_distribution(title: str, series: pd.Series) -> dict[str, int]:
    counts = series.value_counts().to_dict()
    total = int(series.shape[0])
    print(f"\n=== {title} (total={total:,}) ===")
    for label, count in counts.items():
        pct = (count / total * 100) if total else 0.0
        print(f"  {label:<28} {count:>9,} ({pct:5.2f}%)")
    return {str(k): int(v) for k, v in counts.items()}


def load_raw_csvs(raw_dir: Path) -> pd.DataFrame:
    csv_files = sorted(raw_dir.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(
            f"No CSV files found in {raw_dir}. Place CIC-IDS2017 CSVs there first."
        )

    required_cols = config.FEATURE_COLUMNS + [config.LABEL_COLUMN]
    frames = []

    for csv_path in csv_files:
        raw_header = pd.read_csv(csv_path, nrows=0).columns.tolist()
        clean_to_raw = {col.strip(): col for col in raw_header}
        missing = [col for col in required_cols if col not in clean_to_raw]
        if missing:
            raise ValueError(
                f"Missing required columns in {csv_path.name}: {missing}"
            )

        usecols = [clean_to_raw[col] for col in required_cols]
        dtype_map = {clean_to_raw[col]: "float32" for col in config.FEATURE_COLUMNS}
        dtype_map[clean_to_raw[config.LABEL_COLUMN]] = "string"

        print(f"Loading {csv_path.name}...")
        df_part = pd.read_csv(
            csv_path,
            usecols=usecols,
            dtype=dtype_map,
            na_values=["Infinity", "-Infinity", "inf", "-inf", "NaN", "nan", ""],
            low_memory=False,
        )
        df_part.columns = [col.strip() for col in df_part.columns]
        frames.append(df_part)

    return pd.concat(frames, ignore_index=True)


def sample_keeping_rare_classes(
    df: pd.DataFrame, target_rows: int, seed: int
) -> pd.DataFrame:
    if len(df) <= target_rows:
        return df.sample(frac=1.0, random_state=seed).reset_index(drop=True)

    counts = df[config.LABEL_COLUMN].value_counts()
    rare_threshold = target_rows // len(counts)

    rare_classes = counts[counts <= rare_threshold].index.tolist()
    large_classes = counts[counts > rare_threshold].index.tolist()

    rare_df = df[df[config.LABEL_COLUMN].isin(rare_classes)]
    remaining_budget = max(0, target_rows - len(rare_df))

    large_df = df[df[config.LABEL_COLUMN].isin(large_classes)]
    large_total = len(large_df)

    sampled_parts = [rare_df]
    for cls in large_classes:
        cls_df = large_df[large_df[config.LABEL_COLUMN] == cls]
        n_take = int(round(remaining_budget * (len(cls_df) / large_total)))
        n_take = min(len(cls_df), max(1, n_take))
        sampled_parts.append(cls_df.sample(n=n_take, random_state=seed))

    combined = pd.concat(sampled_parts, ignore_index=True)
    return combined.sample(frac=1.0, random_state=seed).reset_index(drop=True)


def main() -> None:
    config.PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    df = load_raw_csvs(config.RAW_DATA_DIR)
    df[config.LABEL_COLUMN] = df[config.LABEL_COLUMN].astype(str).str.strip()

    counts_report: dict[str, dict[str, int]] = {}
    counts_report["raw"] = print_distribution("1. Raw combined", df[config.LABEL_COLUMN])

    # Map labels and drop unmapped / out-of-scope classes
    df[config.LABEL_COLUMN] = df[config.LABEL_COLUMN].map(config.LABEL_MAP)
    unmapped_count = int(df[config.LABEL_COLUMN].isna().sum())
    if unmapped_count > 0:
        print(f"\nDropping {unmapped_count:,} unmapped / out-of-scope rows.")
        df = df.dropna(subset=[config.LABEL_COLUMN]).reset_index(drop=True)
    counts_report["after_label_mapping"] = print_distribution(
        "2. After label mapping", df[config.LABEL_COLUMN]
    )

    # Replace inf with NaN and drop NaN rows
    df[config.FEATURE_COLUMNS] = df[config.FEATURE_COLUMNS].replace(
        [np.inf, -np.inf], np.nan
    )
    before_nan = len(df)
    df = df.dropna(subset=config.FEATURE_COLUMNS + [config.LABEL_COLUMN]).reset_index(
        drop=True
    )
    print(f"\nDropped {before_nan - len(df):,} rows with inf/NaN.")
    counts_report["after_inf_nan_drop"] = print_distribution(
        "3. After inf/NaN drop", df[config.LABEL_COLUMN]
    )

    # Drop duplicates before splitting
    before_dup = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    print(f"\nDropped {before_dup - len(df):,} duplicate rows.")
    counts_report["after_dedup"] = print_distribution(
        "4. After deduplication", df[config.LABEL_COLUMN]
    )

    # Sample to ~250k rows while keeping all rows from rare classes
    df = sample_keeping_rare_classes(
        df, target_rows=config.SAMPLE_TARGET_ROWS, seed=config.RANDOM_SEED
    )
    counts_report["after_sampling"] = print_distribution(
        "5. After sampling (~250k)", df[config.LABEL_COLUMN]
    )

    # Stratified 70 / 15 / 15 split
    train_df, temp_df = train_test_split(
        df,
        test_size=config.VAL_RATIO + config.TEST_RATIO,
        stratify=df[config.LABEL_COLUMN],
        random_state=config.RANDOM_SEED,
    )
    relative_test = config.TEST_RATIO / (config.VAL_RATIO + config.TEST_RATIO)
    val_df, test_df = train_test_split(
        temp_df,
        test_size=relative_test,
        stratify=temp_df[config.LABEL_COLUMN],
        random_state=config.RANDOM_SEED,
    )

    counts_report["train"] = print_distribution("6a. Train (70%)", train_df[config.LABEL_COLUMN])
    counts_report["val"] = print_distribution("6b. Val (15%)", val_df[config.LABEL_COLUMN])
    counts_report["test"] = print_distribution("6c. Test (15%)", test_df[config.LABEL_COLUMN])

    # Save parquet splits and class counts JSON
    train_path = config.PROCESSED_DATA_DIR / "train.parquet"
    val_path = config.PROCESSED_DATA_DIR / "val.parquet"
    test_path = config.PROCESSED_DATA_DIR / "test.parquet"
    counts_path = config.REPORTS_DIR / "class_counts.json"

    train_df.to_parquet(train_path, index=False)
    val_df.to_parquet(val_path, index=False)
    test_df.to_parquet(test_path, index=False)

    with open(counts_path, "w", encoding="utf-8") as f:
        json.dump(counts_report, f, indent=2)

    print(f"\nSaved splits to {config.PROCESSED_DATA_DIR}")
    print(f"Saved class counts to {counts_path}")


if __name__ == "__main__":
    main()
