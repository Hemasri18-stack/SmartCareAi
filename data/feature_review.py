
import pandas as pd
from pathlib import Path

DATA_DIR = Path(r"E:\zenith\data")

train = pd.read_csv(DATA_DIR / "train_merged.csv")

# 1. Check categorical feature cardinality
print("\n--- CATEGORICAL FEATURE CARDINALITY ---")

categorical_columns = [
    "site_id",
    "triage_nurse_id",
    "arrival_mode",
    "arrival_day",
    "shift",
    "sex",
    "language",
    "chief_complaint_system",
    "disposition"
]

for column in categorical_columns:
    print(
        f"{column:30} "
        f"Unique values: {train[column].nunique()}"
    )

# 2. Investigate pain score sentinel
print("\n--- PAIN SCORE ANALYSIS ---")

print(
    "Pain score -1 count:",
    (train["pain_score"] == -1).sum()
)

print("\nPain score -1 by acuity:")

print(
    pd.crosstab(
        train["triage_acuity"],
        train["pain_score"] == -1,
        normalize="index"
    ).round(3)
)

# 3. Investigate NEWS2 against target
print("\n--- NEWS2 SCORE BY ACUITY ---")

print(
    train.groupby("triage_acuity")["news2_score"]
    .agg(["count", "mean", "median", "min", "max"])
    .round(2)
)

# 4. Investigate hospital and nurse associations
print("\n--- SITE DISTRIBUTION BY ACUITY ---")

print(
    pd.crosstab(
        train["site_id"],
        train["triage_acuity"],
        normalize="index"
    ).round(3)
)

print("\n--- NURSE DISTRIBUTION BY ACUITY ---")

print(
    pd.crosstab(
        train["triage_nurse_id"],
        train["triage_acuity"],
        normalize="index"
    ).round(3)
)

# 5. Inspect numerical feature ranges
print("\n--- NUMERICAL FEATURE RANGES ---")

numeric_columns = [
    "age",
    "systolic_bp",
    "diastolic_bp",
    "heart_rate",
    "respiratory_rate",
    "temperature_c",
    "spo2",
    "gcs_total",
    "pain_score",
    "mean_arterial_pressure",
    "pulse_pressure",
    "shock_index",
    "news2_score"
]

print(
    train[numeric_columns]
    .describe()
    .round(2)
)

print("\nFEATURE REVIEW COMPLETED")
