
import pandas as pd
from pathlib import Path

# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

INTAKE_PATH = ROOT / "data" / "intake_train.csv"
LABEL_PATH = ROOT / "data" / "train_labels.csv"

OUTPUT_DIR = ROOT / "FULL_CODE" / "nlp" / "reports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ALL_EXAMPLES_PATH = OUTPUT_DIR / "red_flag_complaint_examples.csv"
SUMMARY_PATH = OUTPUT_DIR / "red_flag_complaint_summary.csv"

# ============================================================
# 2. LOAD DATA
# ============================================================

print("Loading intake records...")
intake = pd.read_csv(INTAKE_PATH)

print("Loading training labels...")
labels = pd.read_csv(LABEL_PATH)

print("Intake records:", len(intake))
print("Label records:", len(labels))

# ============================================================
# 3. VALIDATE RECORD ALIGNMENT
# ============================================================

assert intake["visit_id"].is_unique, "Duplicate intake visit IDs."
assert labels["visit_id"].is_unique, "Duplicate label visit IDs."

assert set(intake["visit_id"]) == set(labels["visit_id"]), (
    "Intake and label visit IDs do not match."
)

print("Visit ID validation passed.")

# ============================================================
# 4. MERGE COMPLAINTS WITH LABELS
# ============================================================

data = intake[
    ["visit_id", "chief_complaint"]
].merge(
    labels[
        ["visit_id", "triage_level", "true_emergency", "red_flags"]
    ],
    on="visit_id",
    how="inner",
    validate="one_to_one"
)

# Remove records without red-flag annotations.
data = data[
    data["red_flags"].notna()
    & data["red_flags"].astype(str).str.strip().ne("")
].copy()

# ============================================================
# 5. EXPLODE MULTIPLE RED-FLAG ANNOTATIONS
# ============================================================

data["red_flag_code"] = data["red_flags"].astype(str).str.split(";")

examples = data.explode("red_flag_code").copy()

examples["red_flag_code"] = (
    examples["red_flag_code"].astype(str).str.strip()
)

examples = examples[
    examples["red_flag_code"].ne("")
].copy()

# ============================================================
# 6. VALIDATE EXTRACTED ANNOTATIONS
# ============================================================

print("\nAnnotated visits:", len(data))
print("Individual red-flag annotations:", len(examples))
print("Unique red-flag codes:", examples["red_flag_code"].nunique())

# ============================================================
# 7. SAVE ALL COMPLAINT EXAMPLES
# ============================================================

examples = examples[
    [
        "visit_id",
        "red_flag_code",
        "chief_complaint",
        "triage_level",
        "true_emergency"
    ]
].sort_values(
    ["red_flag_code", "visit_id"]
)

examples.to_csv(ALL_EXAMPLES_PATH, index=False)

# ============================================================
# 8. GENERATE RED-FLAG SUMMARY
# ============================================================

summary = (
    examples.groupby("red_flag_code")
    .agg(
        annotated_visits=("visit_id", "nunique"),
        complaint_examples=("chief_complaint", "count"),
        emergency_visits=("true_emergency", "sum")
    )
    .reset_index()
    .sort_values("annotated_visits", ascending=False)
)

summary.to_csv(SUMMARY_PATH, index=False)

# ============================================================
# 9. DISPLAY SAMPLE COMPLAINTS
# ============================================================

print("\n===== RED-FLAG FREQUENCY =====")
print(summary.to_string(index=False))

print("\n===== SAMPLE COMPLAINTS BY RED-FLAG =====")

for code in summary["red_flag_code"]:

    subset = examples[
        examples["red_flag_code"] == code
    ]

    print(f"\n{code}")
    print("-" * 70)

    for _, row in subset.head(5).iterrows():

        complaint = row["chief_complaint"]

        if pd.isna(complaint):
            complaint = "[Missing complaint]"

        print(
            f"Visit: {row['visit_id']} | "
            f"Triage: {row['triage_level']}"
        )

        print("Complaint:", complaint)

# ============================================================
# 10. COMPLETION
# ============================================================

print("\nExtraction completed successfully.")

print("\nAll complaint examples:")
print(ALL_EXAMPLES_PATH)

print("\nRed-flag summary:")
print(SUMMARY_PATH)
