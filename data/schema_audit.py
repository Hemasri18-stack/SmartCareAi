
import pandas as pd
from pathlib import Path

DATA_DIR = Path(r"E:\zenith\data")

train = pd.read_csv(DATA_DIR / "train_merged.csv")
test = pd.read_csv(DATA_DIR / "test_merged.csv")

print("=" * 60)
print("TRAINING DATASET: COMPLETE COLUMN INFORMATION")
print("=" * 60)

for column in train.columns:
    print(
        f"{column:35} "
        f"{str(train[column].dtype):12} "
        f"Missing: {train[column].isna().sum():6}"
    )

print("\n" + "=" * 60)
print("TESTING DATASET: COMPLETE COLUMN INFORMATION")
print("=" * 60)

for column in test.columns:
    print(
        f"{column:35} "
        f"{str(test[column].dtype):12} "
        f"Missing: {test[column].isna().sum():6}"
    )

print("\n" + "=" * 60)
print("DUPLICATED COLUMN NAMES")
print("=" * 60)

print("Train:", train.columns[train.columns.duplicated()].tolist())
print("Test:", test.columns[test.columns.duplicated()].tolist())

print("\n" + "=" * 60)
print("CHIEF COMPLAINT SYSTEM COMPARISON")
print("=" * 60)

if "chief_complaint_system_complaint" in train.columns:
    comparison = (
        train["chief_complaint_system"]
        == train["chief_complaint_system_complaint"]
    )

    print("Matching values:", comparison.sum())
    print("Different values:", (~comparison).sum())
    print("Missing in original:", train["chief_complaint_system"].isna().sum())
    print("Missing in supplementary:",
          train["chief_complaint_system_complaint"].isna().sum())

print("\n" + "=" * 60)
print("TARGET VALIDATION")
print("=" * 60)

print("Training target exists:", "triage_acuity" in train.columns)
print("Testing target exists:", "triage_acuity" in test.columns)

if "triage_acuity" in train.columns:
    print("\nTarget distribution:")
    print(train["triage_acuity"].value_counts().sort_index())
