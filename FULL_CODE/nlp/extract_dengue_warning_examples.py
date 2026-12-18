
import pandas as pd
from pathlib import Path

# ============================================================
# 1. CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(r"E:\smartcare\H1_OPD_Triage_Assistant")

INTAKE_PATH = PROJECT_ROOT / "data" / "intake_train.csv"
LABEL_PATH = PROJECT_ROOT / "data" / "train_labels.csv"

OUTPUT_DIR = PROJECT_ROOT / "FULL_CODE" / "nlp" / "reports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_PATH = OUTPUT_DIR / "dengue_warning_examples.csv"

# ============================================================
# 2. LOAD DATA
# ============================================================

print("Loading intake and label datasets...")

intake = pd.read_csv(INTAKE_PATH)
labels = pd.read_csv(LABEL_PATH)

print("Intake records:", len(intake))
print("Label records:", len(labels))

# ============================================================
# 3. IDENTIFY DENGUE-WARNING RECORDS
# ============================================================

labels["red_flags"] = labels["red_flags"].fillna("")

mask = labels["red_flags"].apply(
    lambda value: "RF_DENGUE_WARNING" in [
        flag.strip() for flag in value.split(";")
    ]
)

dengue_labels = labels.loc[mask].copy()

print("\nDengue-warning records:", len(dengue_labels))

# ============================================================
# 4. JOIN WITH PATIENT INTAKE
# ============================================================

examples = dengue_labels.merge(
    intake,
    on="visit_id",
    how="left",
    validate="one_to_one"
)

# ============================================================
# 5. VALIDATE EXTRACTION
# ============================================================

print("\nMissing intake records:",
      examples["chief_complaint"].isna().sum())

print("Unique visits:", examples["visit_id"].nunique())

# ============================================================
# 6. SAVE EXAMPLES
# ============================================================

examples.to_csv(
    OUTPUT_PATH,
    index=False,
    encoding="utf-8-sig"
)

# ============================================================
# 7. DISPLAY EXAMPLES
# ============================================================

print("\n========== DENGUE WARNING EXAMPLES ==========")

for index, row in enumerate(
    examples.itertuples(index=False), start=1
):
    print(f"\n{index}. {row.visit_id}")
    print("Age (years):", row.age_years)
    print("Red flags:", row.red_flags)
    print("Complaint:", row.chief_complaint)

print("\n========== EXTRACTION COMPLETED ==========")
print("Total examples:", len(examples))
print("Saved:", OUTPUT_PATH)
