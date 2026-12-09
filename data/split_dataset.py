
import pandas as pd
from pathlib import Path

from sklearn.model_selection import train_test_split

# 1. Define directories.
DATA_DIR = Path(r"E:\zenith\data")
OUTPUT_DIR = DATA_DIR / "processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# 2. Load the merged labelled dataset.
data = pd.read_csv(DATA_DIR / "train_merged.csv")

# 3. Remove the confirmed duplicate feature.
data = data.drop(
    columns=["chief_complaint_system_complaint"],
    errors="ignore"
)

# 4. Separate the target.
y = data["triage_acuity"]

# 5. Create stratified training and validation sets.
train_data, validation_data = train_test_split(
    data,
    test_size=0.20,
    random_state=42,
    stratify=y
)

# 6. Save both datasets.
train_data.to_csv(
    OUTPUT_DIR / "model_train.csv",
    index=False
)

validation_data.to_csv(
    OUTPUT_DIR / "model_validation.csv",
    index=False
)

# 7. Display dataset dimensions.
print("\n--- DATASET DIMENSIONS ---")
print("Training:", train_data.shape)
print("Validation:", validation_data.shape)

# 8. Compare class distributions.
print("\n--- TRAINING CLASS DISTRIBUTION ---")
print(
    train_data["triage_acuity"]
    .value_counts(normalize=True)
    .sort_index()
    .mul(100)
    .round(2)
)

print("\n--- VALIDATION CLASS DISTRIBUTION ---")
print(
    validation_data["triage_acuity"]
    .value_counts(normalize=True)
    .sort_index()
    .mul(100)
    .round(2)
)

# 9. Verify that no patient occurs in both sets.
overlap = set(train_data["patient_id"]) & set(
    validation_data["patient_id"]
)

print("\nPatient ID overlap:", len(overlap))

print("\nDATASET SPLITTING COMPLETED")
