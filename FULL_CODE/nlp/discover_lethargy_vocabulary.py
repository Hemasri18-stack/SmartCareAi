
import re
import unicodedata
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# 1. File paths
# --------------------------------------------------

CURRENT_DIR = Path(__file__).resolve().parent

INPUT_FILE = (
    CURRENT_DIR
    / "reports"
    / "altered_sensorium_unseen_audit.csv"
)

REVIEWED_FILE = (
    CURRENT_DIR
    / "reports"
    / "lethargy_manual_annotation_template.csv"
)

OUTPUT_FILE = (
    CURRENT_DIR
    / "reports"
    / "additional_lethargy_vocabulary_candidates.csv"
)


# --------------------------------------------------
# 2. Candidate vocabulary for discovery
# --------------------------------------------------

DISCOVERY_PATTERNS = {

    "ROMAN_HINDI_SUST": r"\bsust\b",

    "DEVANAGARI_SUST": r"सुस्त",

    "DULL": r"\bdull\b",

    "SLEEPY": r"\bsleepy\b",

    "LETHARGY": r"\bletharg(?:y|ic)\b",

    "DROWSY": r"\bdrowsy\b",

    "LISTLESS": r"\blistless\b",

    "INACTIVE": r"\binactive\b",

    "LESS_ACTIVE": r"\bless\s+active\b",

    "NOT_ACTIVE": r"\bnot\s+active\b",

    "LOW_ENERGY": r"\blow\s+energy\b",

    "WEAK": r"\bweak(?:ness)?\b",

    "TIRED": r"\btired\b",

    "SLUGGISH": r"\bsluggish\b",

    "NOT_PLAYING": r"\bnot\s+playing\b",

    "LESS_PLAYFUL": r"\bless\s+playful\b",

    "NOT_MOVING": r"\bnot\s+moving\b",

    "REDUCED_MOVEMENT": r"\breduced\s+movement\b",
}


# --------------------------------------------------
# 3. Text normalization
# --------------------------------------------------

def normalize_text(text):

    text = unicodedata.normalize("NFKC", str(text))

    text = text.casefold()

    text = re.sub(r"\s+", " ", text)

    return text.strip()


# --------------------------------------------------
# 4. Load source dataset
# --------------------------------------------------

df = pd.read_csv(INPUT_FILE)

required_columns = [
    "visit_id",
    "chief_complaint",
]

for column in required_columns:

    if column not in df.columns:

        raise ValueError(
            f"Missing required column: {column}"
        )


# --------------------------------------------------
# 5. Exclude previously reviewed records
# --------------------------------------------------

reviewed = pd.read_csv(REVIEWED_FILE)

reviewed_ids = set(
    reviewed["visit_id"].astype(str)
)

df["visit_id"] = df["visit_id"].astype(str)

remaining = df[
    ~df["visit_id"].isin(reviewed_ids)
].copy()

print("\nLETHARGY VOCABULARY DISCOVERY")
print("=" * 75)

print("Total source records:", len(df))

print("Previously reviewed records:", len(reviewed_ids))

print("Records remaining for discovery:", len(remaining))


# --------------------------------------------------
# 6. Search complaints for candidate expressions
# --------------------------------------------------

candidate_records = []

pattern_counts = {
    name: 0
    for name in DISCOVERY_PATTERNS
}

for _, row in remaining.iterrows():

    complaint = normalize_text(
        row["chief_complaint"]
    )

    matched_terms = []

    for name, pattern in DISCOVERY_PATTERNS.items():

        matches = re.findall(pattern, complaint)

        if matches:

            matched_terms.append(name)

            pattern_counts[name] += 1

    if matched_terms:

        candidate_records.append({

            "visit_id": row["visit_id"],

            "chief_complaint": row["chief_complaint"],

            "matched_terms": "; ".join(matched_terms),

            "candidate_count": len(matched_terms),

        })


# --------------------------------------------------
# 7. Create discovery report
# --------------------------------------------------

candidates = pd.DataFrame(candidate_records)

candidates.to_csv(
    OUTPUT_FILE,
    index=False
)


# --------------------------------------------------
# 8. Display summary
# --------------------------------------------------

print("\nDISCOVERY SUMMARY")
print("-" * 75)

print("Candidate records:", len(candidates))

print("Records without candidate matches:",
      len(remaining) - len(candidates))

print("\nMATCH COUNTS BY VOCABULARY")
print("-" * 75)

for name, count in pattern_counts.items():

    print(f"{name:25s}: {count}")


# --------------------------------------------------
# 9. Display first 20 candidate records
# --------------------------------------------------

print("\nFIRST 20 CANDIDATE RECORDS")
print("=" * 75)

for _, row in candidates.head(20).iterrows():

    print("\nVisit ID:", row["visit_id"])

    print("Matched terms:", row["matched_terms"])

    print("Complaint:", row["chief_complaint"])


print("\nFull discovery report saved to:")

print(OUTPUT_FILE)
