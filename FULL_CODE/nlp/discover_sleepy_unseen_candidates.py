
import pandas as pd
import re

DATA_PATH = "data/intake_train.csv"

REVIEW_PATH = (
    "FULL_CODE/nlp/reports/"
    "altered_sensorium_manual_review.csv"
)

NEW_REVIEW_PATH = (
    "FULL_CODE/nlp/reports/"
    "altered_sensorium_unseen_manual_review.csv"
)

OUTPUT_PATH = (
    "FULL_CODE/nlp/reports/"
    "sleepy_unseen_candidates.csv"
)

# Load intake records
data = pd.read_csv(DATA_PATH)

old_review = pd.read_csv(REVIEW_PATH)
new_review = pd.read_csv(NEW_REVIEW_PATH)

focused_review = pd.read_csv(
    "FULL_CODE/nlp/reports/"
    "altered_sensorium_focused_review_annotated.csv"
)

excluded_ids = set(old_review["visit_id"].astype(str))
excluded_ids.update(new_review["visit_id"].astype(str))
excluded_ids.update(focused_review["visit_id"].astype(str))# Exclude development records
unseen = data[
    ~data["visit_id"].astype(str).isin(excluded_ids)
].copy()

# Search for the exact word "sleepy"
pattern = r"\bsleepy\b"

unseen["complaint_text"] = (
    unseen["chief_complaint"].fillna("").astype(str)
)

candidates = unseen[
    unseen["complaint_text"].str.contains(
        pattern,
        case=False,
        regex=True
    )
].copy()

# Save candidate records for manual review
candidates[
    ["visit_id", "chief_complaint"]
].to_csv(OUTPUT_PATH, index=False)

print("\nSLEEPY UNSEEN CANDIDATE DISCOVERY")
print("=" * 65)

print("Total intake records:", len(data))
print("Excluded development IDs:", len(excluded_ids))
print("Unseen records:", len(unseen))
print("Records containing sleepy:", len(candidates))

print("\nCANDIDATE EXAMPLES")
print("=" * 65)

for _, row in candidates.head(20).iterrows():
    print("\nVisit ID:", row["visit_id"])
    print("Complaint:", row["chief_complaint"])

print("\nSaved to:", OUTPUT_PATH)
