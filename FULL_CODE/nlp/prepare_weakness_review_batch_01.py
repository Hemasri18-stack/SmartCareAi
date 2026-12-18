
import pandas as pd
from pathlib import Path


# Input and output files
BASE_DIR = Path(__file__).parent
INPUT_FILE = BASE_DIR / "reports" / "additional_lethargy_vocabulary_candidates.csv"
OUTPUT_FILE = BASE_DIR / "reports" / "weakness_manual_review_batch_01.csv"


# Load the previously discovered candidates
df = pd.read_csv(INPUT_FILE)

# Retain records whose matched_terms contain the exact word WEAK.
# Exclude NOT_MOVING candidates because they represent a separate concept.
weakness_df = df[
    df["matched_terms"].fillna("").str.contains(
        r"\bWEAK\b",
        case=False,
        regex=True
    )
].copy()

# Select the first 50 records in their existing dataset order.
batch = weakness_df.head(50).copy()

# Add empty columns for manual annotation.
# No labels are assigned automatically.
batch["manual_category"] = ""
batch["reviewer_notes"] = ""

# Save the review batch.
batch.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

# Display the records.
print("\nWEAKNESS MANUAL REVIEW — BATCH 01")
print("=" * 90)

print("Total WEAK candidates:", len(weakness_df))
print("Records in this batch:", len(batch))
print("Output file:", OUTPUT_FILE)

for index, (_, row) in enumerate(batch.iterrows(), start=1):
    print("\n" + "-" * 90)
    print(f"RECORD {index}")
    print("Visit ID:", row["visit_id"])
    print("Complaint:", row["chief_complaint"])

print("\n" + "=" * 90)
print("BATCH 01 PREPARATION COMPLETED")
