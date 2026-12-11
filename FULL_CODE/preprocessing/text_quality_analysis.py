
import re
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = (
    ROOT
    / "FULL_CODE"
    / "preprocessing"
    / "reports"
    / "normalized_complaints_preview.csv"
)

REPORT_DIR = (
    ROOT
    / "FULL_CODE"
    / "preprocessing"
    / "reports"
)


df = pd.read_csv(INPUT_PATH)

text = df["complaint_normalized"].fillna("")


# 1. Complaint length
df["character_count"] = text.str.len()
df["word_count"] = text.str.split().str.len()


# 2. Repeated character sequences
def has_repeated_characters(value):
    return bool(re.search(r"(.)\1{2,}", value))


df["has_repeated_characters"] = (
    text.apply(has_repeated_characters)
)


# 3. Detect Latin and Devanagari characters
def contains_latin(value):
    return bool(re.search(r"[a-zA-Z]", value))


def contains_devanagari(value):
    return bool(re.search(r"[\u0900-\u097F]", value))


df["contains_latin"] = text.apply(contains_latin)
df["contains_devanagari"] = text.apply(contains_devanagari)


# 4. Basic statistics
print("\nTEXT QUALITY SUMMARY")
print("=" * 55)

print("Total records:", len(df))
print("Empty complaints:", (text.str.strip() == "").sum())

print(
    "Complaints with repeated characters:",
    df["has_repeated_characters"].sum()
)

print("Latin-script complaints:", df["contains_latin"].sum())

print(
    "Devanagari-script complaints:",
    df["contains_devanagari"].sum()
)

print(
    "Complaints containing both scripts:",
    (
        df["contains_latin"]
        & df["contains_devanagari"]
    ).sum()
)

print("\nCHARACTER COUNT")
print(df["character_count"].describe())

print("\nWORD COUNT")
print(df["word_count"].describe())


# 5. Save repeated-character examples
repeated_examples = df.loc[
    df["has_repeated_characters"],
    [
        "visit_id",
        "complaint_normalized",
        "character_count",
        "word_count"
    ]
]

repeated_examples.to_csv(
    REPORT_DIR / "repeated_character_examples.csv",
    index=False
)


# 6. Save unusually short complaints
short_examples = df.loc[
    (df["word_count"] <= 2)
    & (df["word_count"] > 0),
    [
        "visit_id",
        "complaint_normalized",
        "word_count"
    ]
]

short_examples.to_csv(
    REPORT_DIR / "short_complaint_examples.csv",
    index=False
)


print("\nReports saved:")
print("repeated_character_examples.csv")
print("short_complaint_examples.csv")
