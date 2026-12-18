
import pandas as pd

from pathlib import Path
from sklearn.model_selection import train_test_split

DATA_DIR = Path(r"E:\zenith\data")
OUTPUT_DIR = DATA_DIR / "final_experiment"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Load the original labelled dataset
data = pd.read_csv(DATA_DIR / "train_merged.csv")

# Separate features and target
y = data["triage_acuity"]

# First split: 60% training, 40% remaining
train_data, remaining_data = train_test_split(
    data,
    test_size=0.40,
    random_state=42,
    stratify=y
)

# Second split: divide remaining data equally
development_data, final_test_data = train_test_split(
    remaining_data,
    test_size=0.50,
    random_state=42,
    stratify=remaining_data["triage_acuity"]
)

# Save all three datasets
train_data.to_csv(
    OUTPUT_DIR / "final_train.csv",
    index=False
)

development_data.to_csv(
    OUTPUT_DIR / "policy_development.csv",
    index=False
)

final_test_data.to_csv(
    OUTPUT_DIR / "final_test.csv",
    index=False
)

# Verify dimensions
print("\n===== FINAL EXPERIMENT SPLIT =====")

for name, dataset in [
    ("Training", train_data),
    ("Policy Development", development_data),
    ("Final Test", final_test_data)
]:

    print(f"\n{name}")
    print("Shape:", dataset.shape)

    print(
        "Class distribution (%):"
    )

    print(
        (
            dataset["triage_acuity"]
            .value_counts(normalize=True)
            .sort_index() * 100
        ).round(2)
    )

# Verify patient separation
train_ids = set(train_data["patient_id"])
dev_ids = set(development_data["patient_id"])
test_ids = set(final_test_data["patient_id"])

print("\n===== PATIENT OVERLAP CHECK =====")

print("Train vs Development:", len(train_ids & dev_ids))
print("Train vs Final Test:", len(train_ids & test_ids))
print("Development vs Final Test:", len(dev_ids & test_ids))

print("\nFINAL SPLIT COMPLETED")
