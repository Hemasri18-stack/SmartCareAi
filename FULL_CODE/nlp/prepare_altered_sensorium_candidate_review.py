import pandas as pd
from pathlib import Path

BASE_DIR = Path("FULL_CODE/nlp/reports")

INPUT_PATH = BASE_DIR / "altered_sensorium_candidate_discovery.csv"

OUTPUT_PATH = BASE_DIR / "altered_sensorium_candidate_manual_review.csv"

print("Loading candidate discovery dataset...")

df = pd.read_csv(INPUT_PATH)

print("Total candidates:", len(df))

# Add columns for manual clinical review.
df["review_decision"] = ""
df["clinical_concept"] = ""
df["evidence_phrase"] = ""
df["negation_status"] = ""
df["review_notes"] = ""

# Preserve the original candidate information.
df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

print("\n========== REVIEW TEMPLATE CREATED ==========")
print("Total records:", len(df))
print("Output:", OUTPUT_PATH)

print("\nColumns available for manual review:")
print([
    "review_decision",
    "clinical_concept",
    "evidence_phrase",
    "negation_status",
    "review_notes"
])