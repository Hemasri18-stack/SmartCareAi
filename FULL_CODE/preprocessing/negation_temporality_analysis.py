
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
    / "reports" / "negation_temporality_examples.csv"
)


# Diagnostic expressions.
NEGATION_PATTERNS = [
    r"\bno\b",
    r"\bnot\b",
    r"\bdenies\b",
    r"\bwithout\b",
    r"\bnahi\b",
    r"\bnahi hai\b",
    r"\bnhi\b",
    r"\bmat\b",
]

PAST_PATTERNS = [
    r"\blast month\b",
    r"\blast week\b",
    r"\byesterday\b",
    r"\bpreviously\b",
    r"\bpehle\b",
    r"\btha\b",
    r"\bthi\b",
]

CURRENT_PATTERNS = [
    r"\bnow\b",
    r"\bcurrently\b",
    r"\babhi\b",
    r"\braha hai\b",
    r"\brahi hai\b",
    r"\bho raha hai\b",
    r"\bho rahi hai\b",
]


def find_patterns(text, patterns):

    matches = []

    for pattern in patterns:

        if re.search(pattern, text):
            matches.append(pattern)

    return matches


df = pd.read_csv(INPUT_PATH)

df["complaint"] = (
    df["complaint_normalized"]
    .fillna("")
    .astype(str)
)

df["negation_patterns"] = df["complaint"].apply(
    lambda x: find_patterns(x, NEGATION_PATTERNS)
)

df["past_patterns"] = df["complaint"].apply(
    lambda x: find_patterns(x, PAST_PATTERNS)
)

df["current_patterns"] = df["complaint"].apply(
    lambda x: find_patterns(x, CURRENT_PATTERNS)
)

df["has_negation_marker"] = df["negation_patterns"].apply(bool)
df["has_past_marker"] = df["past_patterns"].apply(bool)
df["has_current_marker"] = df["current_patterns"].apply(bool)


print("\nNEGATION AND TEMPORALITY DIAGNOSTIC")
print("=" * 60)

print("Total complaints:", len(df))

print(
    "Complaints with possible negation markers:",
    df["has_negation_marker"].sum()
)

print(
    "Complaints with possible past markers:",
    df["has_past_marker"].sum()
)

print(
    "Complaints with possible current markers:",
    df["has_current_marker"].sum()
)

print("\nNEGATION EXAMPLES")

print(
    df.loc[
        df["has_negation_marker"],
        ["complaint", "negation_patterns"]
    ].head(15).to_string(index=False)
)

print("\nPAST-TIME EXAMPLES")

print(
    df.loc[
        df["has_past_marker"],
        ["complaint", "past_patterns"]
    ].head(15).to_string(index=False)
)

print("\nCURRENT-TIME EXAMPLES")

print(
    df.loc[
        df["has_current_marker"],
        ["complaint", "current_patterns"]
    ].head(15).to_string(index=False)
)


df.to_csv(OUTPUT_PATH, index=False)

print("\nSaved:", OUTPUT_PATH)
