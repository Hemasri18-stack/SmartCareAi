
import re
import unicodedata
from pathlib import Path

import pandas as pd


# ============================================================
# 1. PATH CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = ROOT / "data" / "intake_train.csv"

OUTPUT_PATH = (
    ROOT
    / "FULL_CODE"
    / "preprocessing"
    / "reports"
    / "normalized_complaints_preview.csv"
)


# ============================================================
# 2. TEXT NORMALIZATION FUNCTION
# ============================================================

def normalize_complaint(text):

    # Handle missing complaint values.
    if pd.isna(text):
        return ""

    # Convert input into a string.
    text = str(text)

    # Apply Unicode normalization.
    text = unicodedata.normalize("NFKC", text)

    # Convert text to lowercase.
    text = text.lower()

    # Replace repeated whitespace with a single space.
    text = re.sub(r"\s+", " ", text)

    # Remove leading and trailing whitespace.
    text = text.strip()

    return text


# ============================================================
# 3. LOAD TRAINING DATA
# ============================================================

print("Loading training dataset...")

df = pd.read_csv(INPUT_PATH)

print("Total records:", len(df))


# ============================================================
# 4. PRESERVE ORIGINAL TEXT
# ============================================================

df["chief_complaint_original"] = df["chief_complaint"]


# ============================================================
# 5. NORMALIZE COMPLAINT TEXT
# ============================================================

print("Normalizing complaint text...")

df["complaint_normalized"] = (
    df["chief_complaint"]
    .apply(normalize_complaint)
)


# ============================================================
# 6. BASIC QUALITY CHECKS
# ============================================================

print("\nNORMALIZATION SUMMARY")
print("=" * 55)

print(
    "Missing original complaints:",
    df["chief_complaint_original"].isna().sum()
)

print(
    "Empty normalized complaints:",
    (df["complaint_normalized"] == "").sum()
)

print(
    "Unique original complaints:",
    df["chief_complaint_original"].nunique()
)

print(
    "Unique normalized complaints:",
    df["complaint_normalized"].nunique()
)


# ============================================================
# 7. SAVE OUTPUT
# ============================================================

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

df[
    [
        "visit_id",
        "chief_complaint_original",
        "complaint_normalized"
    ]
].to_csv(OUTPUT_PATH, index=False)

print("\nNormalization completed.")

print("Saved:", OUTPUT_PATH)


# ============================================================
# 8. DISPLAY SAMPLE COMPARISON
# ============================================================

print("\nORIGINAL VS NORMALIZED TEXT")
print("=" * 75)

print(
    df[
        [
            "chief_complaint_original",
            "complaint_normalized"
        ]
    ].head(10).to_string(index=False)
)
