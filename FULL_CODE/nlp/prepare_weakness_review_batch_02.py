
import pandas as pd
from pathlib import Path


BASE_DIR = Path(__file__).parent

INPUT_FILE = (
    BASE_DIR
    / "reports"
    / "additional_lethargy_vocabulary_candidates.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "reports"
    / "weakness_manual_review_batch_02.csv"
)


df = pd.read_csv(INPUT_FILE)

# Select only WEAK candidates.
weakness_df = df[
    df["matched_terms"].fillna("").str.contains(
        r"\bWEAK\b",
        case=False,
        regex=True
    )
].copy()

# Select records 51–100.
batch = weakness_df.iloc[50:100].copy()

# Empty columns for manual annotation.
batch["manual_category"] = ""
batch["reviewer_notes"] = ""

batch.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("\nWEAKNESS MANUAL REVIEW — BATCH 02")
print("=" * 90)

print("Total WEAK candidates:", len(weakness_df))
print("Records in this batch:", len(batch))
print("Output file:", OUTPUT_FILE)

for index, (_, row) in enumerate(batch.iterrows(), start=51):
    print("\n" + "-" * 90)
    print(f"RECORD {index}")
    print("Visit ID:", row["visit_id"])
    print("Complaint:", row["chief_complaint"])

print("\n" + "=" * 90)
print("BATCH 02 PREPARATION COMPLETED")
