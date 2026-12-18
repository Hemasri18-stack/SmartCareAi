
import pandas as pd
from pathlib import Path

DATA_DIR = Path(r"E:\zenith\data")
train = pd.read_csv(DATA_DIR / "train_merged.csv")

print("\n--- ACUITY DISTRIBUTION FOR EACH NEWS2 SCORE ---")

distribution = pd.crosstab(
    train["news2_score"],
    train["triage_acuity"],
    normalize="index"
)

print(distribution.round(3).to_string())

print("\n--- UNIQUE ACUITY LEVELS FOR EACH NEWS2 SCORE ---")

unique_classes = (
    train.groupby("news2_score")["triage_acuity"]
    .nunique()
)

print(unique_classes.to_string())

print("\n--- TARGET CORRELATION WITH NUMERICAL FEATURES ---")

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

correlations = train[numeric_columns + ["triage_acuity"]].corr(
    numeric_only=True
)

print(
    correlations["triage_acuity"]
    .drop("triage_acuity")
    .sort_values()
    .round(3)
)

print("\nNEWS2 AUDIT COMPLETED")
