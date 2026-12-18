
import pandas as pd
from pathlib import Path

# ==========================================
# PHASE 2: DATASET INTEGRATION
# ==========================================

# 1. Define data directory
DATA_DIR = Path(r"E:\zenith\data")

# 2. Load datasets
train = pd.read_csv(DATA_DIR / "train.csv")
test = pd.read_csv(DATA_DIR / "test.csv")

complaints = pd.read_csv(
    DATA_DIR / "chief_complaints.csv"
)

history = pd.read_csv(
    DATA_DIR / "patient_history.csv"
)

# 3. Check overlapping column names
print("OVERLAPPING COLUMNS")

print(
    "Train and complaints:",
    set(train.columns) & set(complaints.columns)
)

print(
    "Train and history:",
    set(train.columns) & set(history.columns)
)

# 4. Merge training dataset
train_merged = train.merge(
    complaints,
    on="patient_id",
    how="left",
    validate="one_to_one",
    suffixes=("", "_complaint")
)

train_merged = train_merged.merge(
    history,
    on="patient_id",
    how="left",
    validate="one_to_one",
    suffixes=("", "_history")
)

# 5. Merge testing dataset
test_merged = test.merge(
    complaints,
    on="patient_id",
    how="left",
    validate="one_to_one",
    suffixes=("", "_complaint")
)

test_merged = test_merged.merge(
    history,
    on="patient_id",
    how="left",
    validate="one_to_one",
    suffixes=("", "_history")
)

# 6. Verify merged datasets
print("\nMERGED DATASET SUMMARY")

print("Original training shape:", train.shape)
print("Merged training shape:", train_merged.shape)

print("Original testing shape:", test.shape)
print("Merged testing shape:", test_merged.shape)

# 7. Verify patient IDs and missing values
print("\nTRAINING DATA VALIDATION")

print(
    "Duplicate IDs:",
    train_merged["patient_id"].duplicated().sum()
)

print(
    "Missing values:",
    train_merged.isnull().sum().sum()
)

print("\nTESTING DATA VALIDATION")

print(
    "Duplicate IDs:",
    test_merged["patient_id"].duplicated().sum()
)

print(
    "Missing values:",
    test_merged.isnull().sum().sum()
)

# 8. Save merged datasets
train_merged.to_csv(
    DATA_DIR / "train_merged.csv",
    index=False
)

test_merged.to_csv(
    DATA_DIR / "test_merged.csv",
    index=False
)

print("\nDATASET INTEGRATION COMPLETED")
