
from pathlib import Path
import pandas as pd


# =====================================================
# 1. PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parents[1]

INTAKE_FILE = PROJECT_DIR / "data" / "intake_train.csv"
LABEL_FILE = PROJECT_DIR / "data" / "train_labels.csv"

ANNOTATION_FILE = BASE_DIR / "reports" / "altered_sensorium_manual_review.csv"

OUTPUT_FILE = BASE_DIR / "reports" / "unseen_emergency_complaints.csv"


# =====================================================
# 2. LOAD DATA
# =====================================================

print("Loading datasets...")

intake = pd.read_csv(INTAKE_FILE)
labels = pd.read_csv(LABEL_FILE)
development = pd.read_csv(ANNOTATION_FILE)

data = intake.merge(
    labels,
    on="visit_id",
    how="inner",
    validate="one_to_one"
)

development_ids = set(development["visit_id"])

unseen = data[
    ~data["visit_id"].isin(development_ids)
].copy()


# =====================================================
# 3. FILTER EMERGENCY CASES
# =====================================================

emergency = unseen[
    unseen["true_emergency"] == 1
].copy()

print("\nUnseen emergency complaints:", len(emergency))


# =====================================================
# 4. FILTER EXISTING RED-FLAG ANNOTATIONS
# =====================================================

altered = emergency[
    emergency["red_flags"]
    .fillna("")
    .str.contains(
        "RF_ALTERED_SENSORIUM",
        regex=False
    )
].copy()

other_red_flags = emergency[
    ~emergency["red_flags"]
    .fillna("")
    .str.contains(
        "RF_ALTERED_SENSORIUM",
        regex=False
    )
].copy()


# =====================================================
# 5. DISPLAY DISTRIBUTION
# =====================================================

print("\n========== SUMMARY ==========")

print("Unseen emergencies:", len(emergency))

print(
    "Unseen records annotated with RF_ALTERED_SENSORIUM:",
    len(altered)
)

print(
    "Other unseen emergency records:",
    len(other_red_flags)
)


# =====================================================
# 6. SAVE CANDIDATE COMPLAINTS
# =====================================================

columns = [
    "visit_id",
    "chief_complaint",
    "triage_level",
    "true_emergency",
    "red_flags"
]

altered[columns].to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("\nSaved:")
print(OUTPUT_FILE)


# =====================================================
# 7. DISPLAY EXAMPLES
# =====================================================

print("\n========== UNSEEN ALTERED-SENSORIUM CASES ==========")

if len(altered):

    print(
        altered[columns].to_string(index=False)
    )

else:

    print(
        "No unseen records have this specific red-flag annotation."
    )
