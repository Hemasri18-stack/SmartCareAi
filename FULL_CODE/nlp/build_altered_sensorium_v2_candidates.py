
from pathlib import Path
import pandas as pd
import re
import unicodedata


# =====================================================
# 1. CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

MISSED_FILE = (
    REPORT_DIR / "altered_sensorium_vocabulary_missed.csv"
)

ANALYSIS_FILE = (
    REPORT_DIR / "altered_sensorium_missed_case_analysis.csv"
)

VOCAB_FILE = (
    REPORT_DIR / "altered_sensorium_vocabulary_v1.csv"
)

OUTPUT_FILE = (
    REPORT_DIR / "altered_sensorium_v2_candidates.csv"
)

REVIEW_FILE = (
    REPORT_DIR / "altered_sensorium_v2_review.csv"
)


# =====================================================
# 2. TEXT NORMALIZATION
# =====================================================

def normalize_text(text):

    text = unicodedata.normalize(
        "NFKC", str(text)
    ).casefold()

    cleaned = []

    for char in text:

        category = unicodedata.category(char)

        if (
            category.startswith("L")
            or category.startswith("N")
            or category.startswith("M")
            or char.isspace()
        ):
            cleaned.append(char)
        else:
            cleaned.append(" ")

    text = "".join(cleaned)

    text = re.sub(r"\s+", " ", text)

    return text.strip()


# =====================================================
# 3. LOAD FILES
# =====================================================

print("Loading missed cases...")
missed = pd.read_csv(MISSED_FILE, encoding="utf-8-sig")

print("Loading missed-case analysis...")
analysis = pd.read_csv(ANALYSIS_FILE, encoding="utf-8-sig")

print("Loading vocabulary v1...")
vocab = pd.read_csv(VOCAB_FILE, encoding="utf-8-sig")

print("Missed records:", len(missed))
print("Vocabulary v1 expressions:", len(vocab))


# =====================================================
# 4. VALIDATE INPUTS
# =====================================================

required_missed = {
    "visit_id",
    "expected_concept",
    "chief_complaint"
}

required_analysis = {
    "visit_id",
    "miss_reason"
}

required_vocab = {
    "phrase",
    "clinical_concept"
}

if not required_missed.issubset(missed.columns):
    raise ValueError("Missing required columns in missed-case file.")

if not required_analysis.issubset(analysis.columns):
    raise ValueError("Missing required columns in analysis file.")

if not required_vocab.issubset(vocab.columns):
    raise ValueError("Missing required columns in vocabulary file.")

if missed["visit_id"].duplicated().any():
    raise ValueError("Duplicate visit IDs found in missed cases.")

if analysis["visit_id"].duplicated().any():
    raise ValueError("Duplicate visit IDs found in analysis file.")


# =====================================================
# 5. MERGE ANALYSIS
# =====================================================

df = missed.merge(
    analysis[["visit_id", "miss_reason"]],
    on="visit_id",
    how="left",
    validate="one_to_one"
)

if df["miss_reason"].isna().any():
    raise ValueError("Some missed records have no analysis category.")


# =====================================================
# 6. PREPARE EXISTING VOCABULARY
# =====================================================

existing_pairs = set()

for _, row in vocab.iterrows():

    phrase = normalize_text(row["phrase"])
    concept = str(row["clinical_concept"]).strip()

    if phrase and concept:
        existing_pairs.add((phrase, concept))


# =====================================================
# 7. EXTRACT CANDIDATE EXPRESSIONS
# =====================================================

candidate_rows = []

for _, row in df.iterrows():

    complaint = normalize_text(row["chief_complaint"])
    concept = str(row["expected_concept"]).strip()
    reason = str(row["miss_reason"]).strip()

    # Do not create clinical vocabulary for records
    # without usable evidence or uncertain annotations.

    if concept in {"no_evidence", "uncertain"}:
        continue

    # Split the complaint into phrase segments.
    segments = re.split(
        r"[,;.!?]|\b(?:and|aur|aar|but|lekin|magar)\b",
        complaint
    )

    for segment in segments:

        segment = segment.strip()

        if not segment:
            continue

        # Avoid extracting very short fragments.
        if len(segment.split()) < 2:
            continue

        # Do not add an expression already in v1.
        if (segment, concept) in existing_pairs:
            continue

        candidate_rows.append({
            "candidate_phrase": segment,
            "clinical_concept": concept,
            "visit_id": row["visit_id"],
            "miss_reason": reason,
            "original_complaint": row["chief_complaint"],
            "review_decision": "PENDING",
            "approved_phrase": "",
            "approved_concept": "",
            "review_notes": ""
        })


# =====================================================
# 8. DEDUPLICATE CANDIDATES
# =====================================================

candidates = pd.DataFrame(candidate_rows)

if candidates.empty:

    candidates = pd.DataFrame(columns=[
        "candidate_phrase",
        "clinical_concept",
        "visit_id",
        "miss_reason",
        "original_complaint",
        "review_decision",
        "approved_phrase",
        "approved_concept",
        "review_notes"
    ])

else:

    candidates = (
        candidates
        .drop_duplicates(
            subset=[
                "candidate_phrase",
                "clinical_concept"
            ]
        )
        .reset_index(drop=True)
    )


# =====================================================
# 9. SAVE CANDIDATE FILE
# =====================================================

candidates.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

candidates.to_csv(
    REVIEW_FILE,
    index=False,
    encoding="utf-8-sig"
)


# =====================================================
# 10. SUMMARY
# =====================================================

print("\n========== VOCABULARY V2 CANDIDATES ==========")

print("Missed cases:", len(df))
print("Unique candidate expressions:", len(candidates))

if not candidates.empty:

    print("\nConcept-wise candidate counts:")

    print(
        candidates.groupby("clinical_concept")
        .size()
        .to_string()
    )

    print("\nCandidate expressions:")

    print(
        candidates[
            [
                "candidate_phrase",
                "clinical_concept",
                "miss_reason"
            ]
        ].to_string(index=False)
    )

print("\nExcluded no-evidence and uncertain cases.")

print("\nSaved candidate file:")
print(OUTPUT_FILE)

print("\nSaved review file:")
print(REVIEW_FILE)

print(
    "\nIMPORTANT: Candidate expressions are not "
    "clinically verified or approved."
)
