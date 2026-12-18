
import pandas as pd
from pathlib import Path


BASE_DIR = Path("FULL_CODE/nlp")

INPUT_FILE = (
    BASE_DIR
    / "reports"
    / "additional_lethargy_vocabulary_candidates.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "reports"
    / "weakness_manual_review_batch_03.csv"
)


# Load candidate records
df = pd.read_csv(INPUT_FILE)

# Keep only records whose matched term is exactly WEAK
weakness_df = df[
    df["matched_terms"]
    .fillna("")
    .str.strip()
    .str.fullmatch("WEAK", case=False)
].copy()

# Select records 101–150 in source order
batch = weakness_df.iloc[100:150].copy()

# Add empty manual annotation columns
batch["manual_category"] = ""
batch["reviewer_notes"] = ""

# Save the batch
batch.to_csv(OUTPUT_FILE, index=False)

print("\nWEAKNESS MANUAL REVIEW — BATCH 03")
print("=" * 85)

print("Total WEAK candidates:", len(weakness_df))
print("Records in this batch:", len(batch))
print("Output file:", OUTPUT_FILE.resolve())

for index, row in batch.iterrows():

    record_number = index + 1

    print("\n" + "-" * 85)
    print("RECORD", record_number)
    print("Visit ID:", row["visit_id"])
    print("Complaint:", row["chief_complaint"])

print("\n" + "=" * 85)
print("BATCH 03 PREPARATION COMPLETED")
