
import pandas as pd
from pathlib import Path

DATA_DIR = Path(r"E:\zenith\data")

train = pd.read_csv(DATA_DIR / "train_merged.csv")

# Inspect relationships between NEWS2 and its potential components.
features = [
    "news2_score",
    "respiratory_rate",
    "spo2",
    "systolic_bp",
    "heart_rate",
    "temperature_c",
    "mental_status_triage",
    "gcs_total"
]

print("\n--- CORRELATION WITH NEWS2 ---")

numeric_features = [
    "respiratory_rate",
    "spo2",
    "systolic_bp",
    "heart_rate",
    "temperature_c",
    "gcs_total"
]

print(
    train[["news2_score"] + numeric_features]
    .corr(method="spearman")["news2_score"]
    .sort_values(ascending=False)
)

# Check whether NEWS2 is identical for different physiological profiles.
print("\n--- NEWS2 DISTRIBUTION BY MENTAL STATUS ---")

print(
    train.groupby("mental_status_triage")["news2_score"]
    .agg(["mean", "median", "min", "max", "std"])
    .round(2)
)

# Inspect whether identical physiological profiles have different NEWS2 values.
print("\n--- DUPLICATE PHYSIOLOGICAL PROFILES ---")

profile_features = [
    "respiratory_rate",
    "spo2",
    "systolic_bp",
    "heart_rate",
    "temperature_c",
    "gcs_total"
]

profile = train[profile_features + ["news2_score"]]

duplicate_profiles = profile[
    profile.duplicated(subset=profile_features, keep=False)
]

print("Rows belonging to duplicate profiles:", len(duplicate_profiles))

if not duplicate_profiles.empty:
    print(
        duplicate_profiles.groupby(profile_features)["news2_score"]
        .nunique()
        .value_counts()
        .sort_index()
    )

print("\nNEWS2 CONSISTENCY AUDIT COMPLETED")
