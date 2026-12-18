
from pathlib import Path
import pandas as pd


# =====================================================
# 1. PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parents[1]

INTAKE_FILE = PROJECT_DIR / "data" / "intake_train.csv"
LABEL_FILE = PROJECT_DIR / "data" / "train_labels.csv"

DEVELOPMENT_FILE = (
    BASE_DIR / "reports" /
    "altered_sensorium_manual_review.csv"
)

OUTPUT_FILE = (
    BASE_DIR / "reports" /
    "independent_sensorium_review_candidates.csv"
)


# =====================================================
# 2. CONFIGURATION
# =====================================================

RANDOM_SEED = 42

# Initial review sample, not a statistically powered sample.
SAMPLE_SIZE = 200


# =====================================================
# 3. LOAD DATA
# =====================================================

print("Loading datasets...")

intake = pd.read_csv(INTAKE_FILE)

labels = pd.read_csv(LABEL_FILE)

development = pd.read_csv(DEVELOPMENT_FILE)


# =====================================================
# 4. VALIDATE AND MERGE
# =====================================================

data = intake.merge(
    labels,
    on="visit_id",
    how="inner",
    validate="one_to_one"
)

development_ids = set(
    development["visit_id"].dropna()
)

data = data[
    ~data["visit_id"].isin(development_ids)
].copy()

print("Remaining records:", len(data))


# =====================================================
# 5. STRATIFIED SAMPLING
# =====================================================

data["sampling_group"] = data["true_emergency"].map({
    1: "Emergency",
    0: "Non-emergency"
})

group_counts = data["sampling_group"].value_counts()

print("\nAvailable group counts:")
print(group_counts.to_string())

sampled_groups = []

for group_name, group in data.groupby("sampling_group"):

    sample_count = min(
        SAMPLE_SIZE // 2,
        len(group)
    )

    sampled = group.sample(
        n=sample_count,
        random_state=RANDOM_SEED
    )

    sampled_groups.append(sampled)


sample = pd.concat(
    sampled_groups,
    ignore_index=True
)


# =====================================================
# 6. PREPARE BLINDED REVIEW TEMPLATE
# =====================================================

review = sample[
    [
        "visit_id",
        "chief_complaint",
        "age_years",
        "sex"
    ]
].copy()

review["review_concept"] = ""

review["review_temporality"] = ""

review["evidence_phrase"] = ""

review["review_confidence"] = ""

review["review_notes"] = ""


# =====================================================
# 7. SAVE
# =====================================================

review.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("\n========== SAMPLE SUMMARY ==========")

print("Selected records:", len(review))

print(
    sample["sampling_group"]
    .value_counts()
    .to_string()
)

print("\nReview template saved:")
print(OUTPUT_FILE)

print(
    "\nDo not expose model predictions or existing labels "
    "to the reviewer during initial annotation."
)
