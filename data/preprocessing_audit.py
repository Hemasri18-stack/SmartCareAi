
import pandas as pd
from pathlib import Path

DATA_DIR = Path(r"E:\zenith\data\processed")

train = pd.read_csv(DATA_DIR / "model_train.csv")
validation = pd.read_csv(DATA_DIR / "model_validation.csv")

# Convert the pain-score sentinel into a missing value.
for dataset in [train, validation]:
    dataset["pain_score"] = dataset["pain_score"].replace(-1, pd.NA)

print("\n--- TRAINING MISSING VALUES ---")

print(
    train.isnull().sum()[train.isnull().sum() > 0]
    .sort_values(ascending=False)
)

print("\n--- VALIDATION MISSING VALUES ---")

print(
    validation.isnull().sum()[validation.isnull().sum() > 0]
    .sort_values(ascending=False)
)

print("\n--- DATA TYPES ---")

print(train.dtypes.value_counts())

print("\n--- PREPROCESSING AUDIT COMPLETED ---")
