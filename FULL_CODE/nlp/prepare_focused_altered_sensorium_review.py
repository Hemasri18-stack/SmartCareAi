import pandas as pd
from pathlib import Path

BASE = Path("FULL_CODE/nlp/reports")

INPUT = BASE / "altered_sensorium_candidate_manual_review.csv"

OUTPUT = BASE / "altered_sensorium_focused_review.csv"

df = pd.read_csv(INPUT)

noise = {
    "chakkar",
    "chakkarrr",
    "neend",
    "नींद"
}

def get_remaining_indicators(value):

    indicators = str(value).split(";")

    return [
        item.strip()
        for item in indicators
        if item.strip() and item.strip() not in noise
    ]

df["remaining_indicators"] = (
    df["matched_indicators"].apply(get_remaining_indicators)
)

focused = df[
    df["remaining_indicators"].apply(len) > 0
].copy()

focused["review_decision"] = ""
focused["clinical_concept"] = ""
focused["evidence_phrase"] = ""
focused["negation_status"] = ""
focused["review_notes"] = ""

focused.drop(
    columns=["remaining_indicators"],
    inplace=True
)

focused.to_csv(
    OUTPUT,
    index=False,
    encoding="utf-8-sig"
)

print("========== FOCUSED REVIEW ==========")
print("Original candidates:", len(df))
print("Focused candidates:", len(focused))
print("Excluded by noisy indicators only:", len(df) - len(focused))
print("Saved:", OUTPUT)