
import pandas as pd
from pathlib import Path

DATA_DIR = Path(r"E:\zenith\data")

train = pd.read_csv(DATA_DIR / "train_merged.csv")

print("\n--- POSSIBLE NEWS2 INPUTS ---")

candidate_features = [
    "respiratory_rate",
    "spo2",
    "systolic_bp",
    "heart_rate",
    "temperature_c",
    "gcs_total",
    "mental_status_triage",
    "news2_score"
]

# 1. Inspect numerical and categorical columns separately
for column in candidate_features:

    if column not in train.columns:
        continue

    print(f"\n--- {column} ---")
    print("Data type:", train[column].dtype)
    print("Unique values:", train[column].nunique())

    if pd.api.types.is_numeric_dtype(train[column]):

        print(train[column].describe().round(2))

    else:

        print("Category frequencies:")
        print(train[column].value_counts(dropna=False))

# 2. NEWS2 by mental status
print("\n--- NEWS2 BY MENTAL STATUS ---")

print(
    train.groupby("mental_status_triage")["news2_score"]
    .agg(["count", "mean", "median", "min", "max"])
    .round(2)
)

# 3. NEWS2 against numerical vital signs
print("\n--- NEWS2 BY NUMERICAL FEATURES ---")

numeric_features = [
    "respiratory_rate",
    "spo2",
    "systolic_bp",
    "heart_rate",
    "temperature_c",
    "gcs_total"
]

for column in numeric_features:

    print(f"\n--- {column} ---")

    print(
        train.groupby("triage_acuity")[column]
        .agg(["count", "mean", "median"])
        .round(2)
    )

# 4. NEWS2 against acuity
print("\n--- NEWS2 BY ACUITY ---")

print(
    train.groupby("triage_acuity")["news2_score"]
    .agg(["count", "mean", "median", "min", "max"])
    .round(2)
)

print("\nCOMPONENT AUDIT COMPLETED")
