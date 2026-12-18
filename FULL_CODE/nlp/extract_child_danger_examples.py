
from pathlib import Path
import pandas as pd

# Paths
ROOT = Path(__file__).resolve().parents[2]

INTAKE_FILE = ROOT / "data" / "intake_train.csv"
LABEL_FILE = ROOT / "data" / "train_labels.csv"

OUTPUT_DIR = Path(__file__).resolve().parent / "reports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "child_danger_examples.csv"

CODE = "RF_CHILD_DANGER_SIGNS"

print("Loading training data...")

intake = pd.read_csv(INTAKE_FILE)
labels = pd.read_csv(LABEL_FILE)

# Find records carrying the target red-flag code.
mask = labels["red_flags"].fillna("").astype(str).str.contains(
    CODE,
    regex=False
)

target_labels = labels.loc[mask].copy()

# Join complaints and patient information.
examples = target_labels.merge(
    intake,
    on="visit_id",
    how="left",
    validate="one_to_one"
)

# Retain useful columns.
columns = [
    "visit_id",
    "age_years",
    "age_months",
    "sex",
    "chief_complaint",
    "triage_level",
    "true_emergency",
    "red_flags"
]

examples = examples[columns]

examples.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("\n========== EXTRACTION SUMMARY ==========")
print("Target code:", CODE)
print("Extracted examples:", len(examples))
print("Missing complaints:", examples["chief_complaint"].isna().sum())
print("Unique visit IDs:", examples["visit_id"].nunique())
print("\nTriage distribution:")
print(examples["triage_level"].value_counts().sort_index())

print("\nSaved:", OUTPUT_FILE)
