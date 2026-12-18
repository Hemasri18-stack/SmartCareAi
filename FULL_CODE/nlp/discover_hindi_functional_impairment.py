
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
    / "hindi_functional_impairment_candidates.csv"
)


PATTERNS = {

    "NOT_ABLE": (
        r"\bnahi\s+(?:ho\s+)?pa(?:a|ay|raha|rahi)\b"
    ),

    "CANNOT_DO": (
        r"\b(?:nahi\s+kar\s+pa|"
        r"nahi\s+kar\s+paa|"
        r"nahi\s+kar\s+raha)\b"
    ),

    "CANNOT_WALK": (
        r"\b(?:chal\s+nahi\s+pa|"
        r"chal\s+nahi\s+paa|"
        r"chal\s+nahi\s+pa\s+raha)\b"
    ),

    "CANNOT_STAND": (
        r"\b(?:khada\s+nahi\s+ho\s+pa|"
        r"khadi\s+nahi\s+ho\s+pa|"
        r"khade\s+nahi\s+ho\s+pa)\b"
    ),

    "CANNOT_GET_UP": (
        r"\b(?:uth\s+nahi\s+pa|"
        r"uth\s+nahi\s+paa|"
        r"uth\s+nahi\s+pa\s+raha)\b"
    ),

    "TOO_WEAK": (
        r"\b(?:bahut|bohot|itna)\s+"
        r"(?:zyada\s+)?weak(?:ness)?\b"
    ),

    "NO_STRENGTH": (
        r"\b(?:taqat\s+nahi|"
        r"bilkul\s+taqat\s+nahi|"
        r"jaan\s+nahi)\b"
    ),

}


def normalize_text(text):

    return str(text).casefold().strip()


df = pd.read_csv(INPUT_FILE)

weak_records = df[
    df["matched_terms"].str.contains(
        r"\bWEAK\b",
        na=False
    )
].copy()


results = []

counts = {
    name: 0
    for name in PATTERNS
}


for _, row in weak_records.iterrows():

    complaint = normalize_text(
        row["chief_complaint"]
    )

    matched = []

    for name, pattern in PATTERNS.items():

        if re.search(pattern, complaint):

            matched.append(name)

            counts[name] += 1

    if matched:

        results.append({

            "visit_id": row["visit_id"],

            "chief_complaint": row["chief_complaint"],

            "matched_patterns": "; ".join(matched)

        })


result_df = pd.DataFrame(results)

result_df.to_csv(
    OUTPUT_FILE,
    index=False
)


print("\nROMAN HINDI FUNCTIONAL IMPAIRMENT DISCOVERY")
print("=" * 75)

print("Total weakness records:", len(weak_records))

print("Candidate records:", len(result_df))

print("\nPATTERN COUNTS")
print("-" * 75)

for name, count in counts.items():

    print(f"{name:25s}: {count}")


print("\nCANDIDATE COMPLAINTS")
print("=" * 75)

for _, row in result_df.iterrows():

    print("\nVisit ID:", row["visit_id"])

    print("Matched:", row["matched_patterns"])

    print("Complaint:", row["chief_complaint"])


print("\nSaved report:")
print(OUTPUT_FILE)
