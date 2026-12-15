import pandas as pd

import config


def main(n_rows: int = 500) -> None:
    test_path = config.PROCESSED_DATA_DIR / "test.parquet"
    if not test_path.exists():
        raise FileNotFoundError(
            f"{test_path} not found. Run `python -m src.data.prepare` first."
        )

    config.SAMPLES_DATA_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(test_path)

    classes = sorted(df[config.LABEL_COLUMN].unique().tolist())
    per_class = max(1, n_rows // len(classes))

    parts = []
    for cls in classes:
        cls_df = df[df[config.LABEL_COLUMN] == cls]
        take = min(len(cls_df), per_class)
        parts.append(cls_df.sample(n=take, random_state=config.RANDOM_SEED))

    sample_df = pd.concat(parts, ignore_index=True)
    if len(sample_df) < n_rows:
        remaining = n_rows - len(sample_df)
        pool = df.drop(sample_df.index, errors="ignore")
        if len(pool) > 0:
            extra = pool.sample(
                n=min(remaining, len(pool)), random_state=config.RANDOM_SEED
            )
            sample_df = pd.concat([sample_df, extra], ignore_index=True)

    sample_df = sample_df.sample(frac=1.0, random_state=config.RANDOM_SEED).reset_index(
        drop=True
    )

    out_path = config.SAMPLES_DATA_DIR / "cicids2017_sample_500.csv"
    sample_df.to_csv(out_path, index=False)
    print(f"Saved {len(sample_df)} balanced sample rows to {out_path}")
    print(sample_df[config.LABEL_COLUMN].value_counts().to_string())


if __name__ == "__main__":
    main()
