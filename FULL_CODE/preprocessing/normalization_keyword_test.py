
import re
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = (
    ROOT / "FULL_CODE" / "preprocessing"
    / "reports" / "repeated_character_experiment.csv"
)

OUTPUT_PATH = (
    ROOT / "FULL_CODE" / "preprocessing"
    / "reports" / "normalization_keyword_comparison.csv"
)


# Small diagnostic vocabulary.
# These are examples, not the complete clinical rule set.
KEYWORDS = [
    "fever",
    "temperature",
    "breathing",
    "saans",
    "pain",
    "dard",
    "vomiting",
    "ulti",
    "urine",
    "peshab",
    "bleeding",
    "bleeding",
    "chest",
    "seizure",
    "fits",
    "diarrhoea",
    "dast"
]


def count_matches(text):

    if pd.isna(text):
        return 0

    text = str(text)

    count = 0

    for keyword in KEYWORDS:

        pattern = r"\b" + re.escape(keyword) + r"\b"

        if re.search(pattern, text):
            count += 1

    return count


df = pd.read_csv(INPUT_PATH)

df["matches_before"] = (
    df["complaint_normalized"]
    .apply(count_matches)
)

df["matches_after"] = (
    df["complaint_reduced_repeats"]
    .apply(count_matches)
)

df["match_difference"] = (
    df["matches_after"] - df["matches_before"]
)


print("\nKEYWORD RECOGNITION COMPARISON")
print("=" * 60)

print("Total records:", len(df))

print(
    "Records with increased keyword matches:",
    (df["match_difference"] > 0).sum()
)

print(
    "Records with decreased keyword matches:",
    (df["match_difference"] < 0).sum()
)

print(
    "Records with unchanged keyword matches:",
    (df["match_difference"] == 0).sum()
)

print(
    "Total matches before:",
    df["matches_before"].sum()
)

print(
    "Total matches after:",
    df["matches_after"].sum()
)


print("\nEXAMPLES WHERE MATCHES IMPROVED")

print(
    df.loc[
        df["match_difference"] > 0,
        [
            "complaint_normalized",
            "complaint_reduced_repeats",
            "matches_before",
            "matches_after"
        ]
    ].head(15).to_string(index=False)
)


df.to_csv(OUTPUT_PATH, index=False)

print("\nSaved:", OUTPUT_PATH)
