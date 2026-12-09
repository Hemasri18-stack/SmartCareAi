
import pandas as pd
from pathlib import Path
print("CATEGORICAL AUDIT SCRIPT STARTED")
DATA_DIR = Path(r"E:\zenith\data\processed")

train = pd.read_csv(DATA_DIR / "model_train.csv")
validation = pd.read_csv(DATA_DIR / "model_validation.csv")

# Identify medical history flags.
binary_features = [
    column for column in train.columns
    if column.startswith("hx_")
]

# Define categorical features for the primary baseline.
categorical_features = [
    "sex",
    "language",
    "insurance_type",
    "arrival_mode",
    "arrival_day",
    "transport_origin",
    "pain_location",
    "mental_status_triage",
    "chief_complaint_system"
]

print("\n--- CATEGORICAL FEATURE AUDIT ---")

for column in categorical_features:

    print(f"\n{column}")

    print("Training categories:")
    print(train[column].value_counts(dropna=False))

    train_categories = set(train[column].dropna().unique())
    validation_categories = set(
        validation[column].dropna().unique()
    )

    unseen = validation_categories - train_categories

    print("Validation-only categories:", unseen)

print("\n--- BINARY FEATURE AUDIT ---")

for column in binary_features:

    train_values = set(train[column].dropna().unique())
    validation_values = set(
        validation[column].dropna().unique()
    )

    print(
        column,
        "| Training:", train_values,
        "| Validation:", validation_values
    )

print("\n--- CATEGORICAL MISSING VALUES ---")

print(
    train[categorical_features + binary_features]
    .isnull()
    .sum()
    .sort_values(ascending=False)
)

print("\nCATEGORICAL AUDIT COMPLETED")
