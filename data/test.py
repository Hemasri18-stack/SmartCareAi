
import pandas as pd
from pathlib import Path

# Dataset directory
DATA_DIR = Path(r"E:\zenith\data")

# Load the four available CSV files
train = pd.read_csv(DATA_DIR / "train.csv")
test = pd.read_csv(DATA_DIR / "test.csv")
complaints = pd.read_csv(DATA_DIR / "chief_complaints.csv")
history = pd.read_csv(DATA_DIR / "patient_history.csv")

# Display dataset information
datasets = {
    "Training": train,
    "Testing": test,
    "Complaints": complaints,
    "History": history
}

for name, df in datasets.items():
    print(f"\n{name} Dataset")
    print("Shape:", df.shape)
    print("Duplicate rows:", df.duplicated().sum())

print("\nAll datasets loaded successfully!")

# ==========================================
# PHASE 1.1: DATASET STRUCTURE INSPECTION
# ==========================================

datasets = {
    "Training": train,
    "Testing": test,
    "Complaints": complaints,
    "History": history
}

for name, df in datasets.items():

    print(f"\n{'=' * 50}")
    print(f"{name.upper()} DATASET")
    print(f"{'=' * 50}")

    print("\nColumn Names:")
    print(df.columns.tolist())

    print("\nData Types:")
    print(df.dtypes)

    print("\nDataset Information:")
    df.info()

# ==========================================
# PHASE 1.2: TARGET DISTRIBUTION
# ==========================================

print("\nTARGET CLASS DISTRIBUTION")

# Number of records in each acuity class
class_counts = train["triage_acuity"].value_counts().sort_index()

print("\nClass Counts:")
print(class_counts)

# Percentage of records in each class
class_percentages = (
    train["triage_acuity"]
    .value_counts(normalize=True)
    .sort_index() * 100
)

print("\nClass Percentages:")
print(class_percentages.round(2))

# Visualise class distribution
import matplotlib.pyplot as plt

class_counts.plot(kind="bar", figsize=(8, 5))

plt.title("Distribution of Triage Acuity Classes")
plt.xlabel("Triage Acuity")
plt.ylabel("Number of Patients")
plt.xticks(rotation=0)
plt.tight_layout()
plt.show()


# ==========================================
# PHASE 1.3: MISSING VALUE ANALYSIS
# ==========================================

print("\nMISSING VALUE ANALYSIS")

missing_count = train.isnull().sum()

missing_percentage = (
    train.isnull().mean() * 100
)

missing_summary = pd.DataFrame({
    "Missing_Count": missing_count,
    "Missing_Percentage": missing_percentage
})

missing_summary = missing_summary[
    missing_summary["Missing_Count"] > 0
].sort_values(
    by="Missing_Percentage",
    ascending=False
)

print(missing_summary.round(2))


# Pain score uses -1 as a missing-value indicator
print("\nPAIN SCORE ANALYSIS")

print("Records with pain_score = -1:",
      (train["pain_score"] == -1).sum())

print("Records with pain_score = -1 (%):",
      round((train["pain_score"] == -1).mean() * 100, 2))
