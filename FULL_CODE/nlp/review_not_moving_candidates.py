
import pandas as pd
from pathlib import Path


CURRENT_DIR = Path(__file__).resolve().parent

INPUT_FILE = (
    CURRENT_DIR
    / "reports"
    / "additional_lethargy_vocabulary_candidates.csv"
)

df = pd.read_csv(INPUT_FILE)

candidates = df[
    df["matched_terms"].str.contains(
        "NOT_MOVING",
        na=False
    )
]

print("\nNOT MOVING CANDIDATE REVIEW")
print("=" * 75)

print("Total candidates:", len(candidates))

for _, row in candidates.iterrows():

    print("\nVisit ID:", row["visit_id"])

    print("Complaint:", row["chief_complaint"])

    print("Matched terms:", row["matched_terms"])
