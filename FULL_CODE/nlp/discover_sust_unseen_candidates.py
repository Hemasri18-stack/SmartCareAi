
import pandas as pd
import re

DATA_PATH = "data/intake_train.csv"

REVIEW_FILES = [
    "FULL_CODE/nlp/reports/altered_sensorium_manual_review.csv",
    "FULL_CODE/nlp/reports/altered_sensorium_unseen_manual_review.csv",
    "FULL_CODE/nlp/reports/altered_sensorium_focused_review_annotated.csv",
]

OUTPUT_PATH = (
    "FULL_CODE/nlp/reports/"
    "sust_unseen_candidates.csv"
)

data = pd.read_csv(DATA_PATH)

excluded_ids = set()

for path in REVIEW_FILES:
    review = pd.read_csv(path)
    excluded_ids.update(review["visit_id"].astype(str))

unseen = data[
    ~data["visit_id"].astype(str).isin(excluded_ids)
].copy()

pattern = r"\bsust\b|सुस्त"

candidates = unseen[
    unseen["chief_complaint"]
    .fillna("")
    .astype(str)
    .str.contains(pattern, case=False, regex=True)
].copy()

candidates[
    ["visit_id", "chief_complaint"]
].to_csv(OUTPUT_PATH, index=False)

print("\nSUST UNSEEN CANDIDATE DISCOVERY")
print("=" * 65)

print("Total intake records:", len(data))
print("Excluded development IDs:", len(excluded_ids))
print("Unseen records:", len(unseen))
print("Records containing sust / सुस्त:", len(candidates))

for _, row in candidates.head(30).iterrows():
    print("\nVisit ID:", row["visit_id"])
    print("Complaint:", row["chief_complaint"])

print("\nSaved to:", OUTPUT_PATH)
