
import re
import unicodedata
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = ROOT / "data" / "intake_train.csv"
REPORT_DIR = ROOT / "FULL_CODE" / "nlp" / "reports"

OLD_REVIEW = REPORT_DIR / "altered_sensorium_manual_review.csv"
NEW_REVIEW = REPORT_DIR / "altered_sensorium_unseen_manual_review.csv"

OUTPUT_PATH = REPORT_DIR / "sleepy_unseen_candidates.csv"

# 1. Load intake data
df = pd.read_csv(DATA_PATH, dtype=str).fillna("")

# 2. Validate required columns
required = {"visit_id", "chief_complaint"}

if not required.issubset(df.columns):
    raise ValueError("Required columns are missing from intake data.")

# 3. Load previously reviewed development IDs
old_review = pd.read_csv(OLD_REVIEW, dtype=str).fillna("")
new_review = pd.read_csv(NEW_REVIEW, dtype=str).fillna("")

development_ids = set(old_review["visit_id"]) | set(new_review["visit_id"])

# 4. Exclude development records
unseen = df[~df["visit_id"].isin(development_ids)].copy()

# 5. Normalize text for searching
def normalize_text(text):
    text = unicodedata.normalize("NFKC", str(text))
    return text.casefold()

unseen["normalized_complaint"] = (
    unseen["chief_complaint"].map(normalize_text)
)

# 6. Search explicit drowsiness-related English terms
pattern = r"\b(?:sleepy|sleepiness|drowsy|drowsiness)\b"

matches = unseen[
    unseen["normalized_complaint"].str.contains(
        pattern,
        regex=True,
        na=False
    )
].copy()

# 7. Save candidate records
matches[
    ["visit_id", "chief_complaint"]
].to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

# 8. Display results
print("\nUNSEEN DROWSINESS CANDIDATE DISCOVERY")
print("=" * 65)

print("Total intake records:", len(df))
print("Development records excluded:", len(development_ids))
print("Unseen records:", len(unseen))
print("Matching complaints:", len(matches))

print("\nTERM FREQUENCY")
print("-" * 65)

for term in ["sleepy", "sleepiness", "drowsy", "drowsiness"]:
    count = matches["normalized_complaint"].str.contains(
        rf"\b{term}\b",
        regex=True,
        na=False
    ).sum()

    print(f"{term}: {count}")

print("\nOUTPUT FILE")
print(OUTPUT_PATH)
