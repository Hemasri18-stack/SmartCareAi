
import re
from pathlib import Path

import pandas as pd


CURRENT_DIR = Path(__file__).resolve().parent

INPUT_FILE = (
    CURRENT_DIR
    / "reports"
    / "additional_lethargy_vocabulary_candidates.csv"
)

OUTPUT_FILE = (
    CURRENT_DIR
    / "reports"
    / "weakness_context_audit.csv"
)


# Contextual expressions requiring manual review.
CONTEXT_PATTERNS = {

    "UNABLE_TO_STAND": (
        r"\b(?:cannot|can't|unable to|could not|"
        r"couldn't)\s+(?:stand|get up)\b"
    ),

    "UNABLE_TO_WALK": (
        r"\b(?:cannot|can't|unable to|could not|"
        r"couldn't)\s+walk\b"
    ),

    "UNABLE_TO_MOVE": (
        r"\b(?:cannot|can't|unable to|could not|"
        r"couldn't)\s+move\b"
    ),

    "CANNOT_PERFORM_ACTIVITY": (
        r"\b(?:cannot|can't|unable to|could not|"
        r"couldn't)\s+(?:do|perform|manage)\s+"
        r"(?:normal|daily|usual|routine)\s+"
        r"(?:activities|work|tasks)\b"
    ),

    "BEDBOUND": (
        r"\b(?:bedridden|bedbound|confined to bed)\b"
    ),

    "TOO_WEAK_TO": (
        r"\btoo weak to\b"
    ),

    "NEEDS_SUPPORT": (
        r"\b(?:needs help|needs assistance|"
        r"requires assistance)\s+"
        r"(?:to\s+)?(?:stand|walk|get up)\b"
    ),

    "CANNOT_FEED_SELF": (
        r"\b(?:cannot|can't|unable to)\s+"
        r"(?:feed|eat)\s+(?:myself|himself|herself)\b"
    ),
}


def normalize_text(text):

    return str(text).casefold().strip()


# Load candidate records.
df = pd.read_csv(INPUT_FILE)

# Retain only records containing WEAK.
weak_records = df[
    df["matched_terms"].str.contains(
        r"\bWEAK\b",
        na=False,
        regex=True
    )
].copy()

print("\nWEAKNESS CONTEXT AUDIT")
print("=" * 75)

print("Weakness records:", len(weak_records))


# Search contextual expressions.
results = []

pattern_counts = {
    name: 0
    for name in CONTEXT_PATTERNS
}

for _, row in weak_records.iterrows():

    complaint = normalize_text(
        row["chief_complaint"]
    )

    matched_contexts = []

    for name, pattern in CONTEXT_PATTERNS.items():

        if re.search(pattern, complaint):

            matched_contexts.append(name)

            pattern_counts[name] += 1

    if matched_contexts:

        results.append({

            "visit_id": row["visit_id"],

            "chief_complaint": row["chief_complaint"],

            "matched_contexts": "; ".join(
                matched_contexts
            ),

        })


# Save contextual candidates.
result_df = pd.DataFrame(results)

result_df.to_csv(
    OUTPUT_FILE,
    index=False
)


# Display summary.
print("\nCONTEXTUAL MATCH SUMMARY")
print("-" * 75)

print("Records with contextual matches:", len(result_df))

print("Records without contextual matches:",
      len(weak_records) - len(result_df))

print("\nMATCH COUNTS")
print("-" * 75)

for name, count in pattern_counts.items():

    print(f"{name:28s}: {count}")


# Display all contextual candidates.
print("\nCONTEXTUAL CANDIDATE RECORDS")
print("=" * 75)

for _, row in result_df.iterrows():

    print("\nVisit ID:", row["visit_id"])

    print("Matched contexts:", row["matched_contexts"])

    print("Complaint:", row["chief_complaint"])


print("\nSaved report:")
print(OUTPUT_FILE)
