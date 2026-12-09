
import pandas as pd
from pathlib import Path

# 1. Load all datasets
DATA_DIR = Path(r"E:\zenith\data")

train = pd.read_csv(DATA_DIR / "train.csv")
test = pd.read_csv(DATA_DIR / "test.csv")
complaints = pd.read_csv(DATA_DIR / "chief_complaints.csv")
history = pd.read_csv(DATA_DIR / "patient_history.csv")

# 2. Store datasets in a dictionary
datasets = {
    "Train": train,
    "Test": test,
    "Complaints": complaints,
    "History": history
}

# 3. Check patient_id uniqueness
print("\nPATIENT ID UNIQUENESS")

for name, df in datasets.items():

    print(f"\n{name}")

    print("Total records:", len(df))

    print(
        "Unique patient IDs:",
        df["patient_id"].nunique()
    )

    print(
        "Duplicate patient IDs:",
        df["patient_id"].duplicated().sum()
    )

    print(
        "Missing patient IDs:",
        df["patient_id"].isnull().sum()
    )


# 4. Check whether supplementary files
# contain all train and test patient IDs

main_ids = set(train["patient_id"]) | set(test["patient_id"])

complaint_ids = set(complaints["patient_id"])
history_ids = set(history["patient_id"])

print("\nSUPPLEMENTARY DATA COVERAGE")

print(
    "Patients missing complaints:",
    len(main_ids - complaint_ids)
)

print(
    "Patients missing history:",
    len(main_ids - history_ids)
)

print(
    "Extra complaint IDs:",
    len(complaint_ids - main_ids)
)

print(
    "Extra history IDs:",
    len(history_ids - main_ids)
)

# 5. Check train-test patient overlap
train_ids = set(train["patient_id"])
test_ids = set(test["patient_id"])

print("\nTRAIN-TEST ID OVERLAP")

print("Overlapping patient IDs:", len(train_ids & test_ids))
