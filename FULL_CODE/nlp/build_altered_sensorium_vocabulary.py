
import re
import unicodedata
import pandas as pd
from pathlib import Path


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = (
    ROOT / "FULL_CODE" / "nlp" / "reports"
    / "altered_sensorium_manual_review.csv"
)

OUTPUT_DIR = (
    ROOT / "FULL_CODE" / "nlp" / "reports"
)

CANDIDATE_PATH = (
    OUTPUT_DIR / "altered_sensorium_vocabulary_candidates.csv"
)

REVIEW_PATH = (
    OUTPUT_DIR / "altered_sensorium_vocabulary_review.csv"
)


# ============================================================
# 2. LOAD ANNOTATED DATA
# ============================================================

print("Loading altered-sensorium annotations...")

data = pd.read_csv(INPUT_PATH).fillna("")

print("Records loaded:", len(data))

required_columns = [
    "visit_id",
    "chief_complaint",
    "evidence_phrase",
    "clinical_concept",
    "temporality",
    "review_notes"
]

missing_columns = [
    col for col in required_columns
    if col not in data.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )


# ============================================================
# 3. UNICODE-AWARE NORMALIZATION
# ============================================================

def normalize_phrase(text):

    text = unicodedata.normalize("NFKC", str(text))

    text = text.casefold()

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


# ============================================================
# 4. IDENTIFY WRITING SCRIPT
# ============================================================

def identify_script(text):

    text = str(text)

    if re.search(r"[\u0900-\u097F]", text):
        return "Devanagari"

    if re.search(r"[\u0980-\u09FF]", text):
        return "Bengali"

    if re.search(r"[\u0B80-\u0BFF]", text):
        return "Tamil"

    if re.search(r"[\u0C00-\u0C7F]", text):
        return "Telugu"

    if re.search(r"[\u0C80-\u0CFF]", text):
        return "Kannada"

    if re.search(r"[\u0D00-\u0D7F]", text):
        return "Malayalam"

    if re.search(r"[A-Za-z]", text):
        return "Latin script"

    return "Other / Unknown"


# ============================================================
# 5. FILTER USABLE EVIDENCE
# ============================================================

data["evidence_phrase"] = (
    data["evidence_phrase"].astype(str).str.strip()
)

data["clinical_concept"] = (
    data["clinical_concept"].astype(str).str.strip()
)

usable = data[
    (data["evidence_phrase"] != "")
    &
    (~data["clinical_concept"].isin([
        "no_evidence",
        ""
    ]))
].copy()

print("\nRecords with usable evidence:", len(usable))


# ============================================================
# 6. NORMALIZE AND GROUP EXPRESSIONS
# ============================================================

usable["normalized_phrase"] = (
    usable["evidence_phrase"].apply(normalize_phrase)
)

usable["writing_script"] = (
    usable["evidence_phrase"].apply(identify_script)
)

grouped = (
    usable.groupby(
        ["normalized_phrase", "clinical_concept"],
        dropna=False
    )
    .agg(
        occurrence_count=("visit_id", "nunique"),

        original_variants=(
            "evidence_phrase",
            lambda x: " || ".join(
                sorted(set(str(v) for v in x))
            )
        ),

        example_visit_ids=(
            "visit_id",
            lambda x: " || ".join(
                sorted(set(str(v) for v in x))
            )
        ),

        writing_scripts=(
            "writing_script",
            lambda x: " || ".join(
                sorted(set(x))
            )
        ),

        temporality_values=(
            "temporality",
            lambda x: " || ".join(
                sorted(set(str(v) for v in x))
            )
        )
    )
    .reset_index()
)


# ============================================================
# 7. IDENTIFY AMBIGUOUS EXPRESSIONS
# ============================================================

concept_counts = (
    grouped.groupby("normalized_phrase")[
        "clinical_concept"
    ].nunique()
)

ambiguous_phrases = set(
    concept_counts[concept_counts > 1].index
)

grouped["multiple_concept_mapping"] = (
    grouped["normalized_phrase"].isin(
        ambiguous_phrases
    )
)

uncertain_phrases = set(
    usable.loc[
        usable["clinical_concept"] == "uncertain",
        "normalized_phrase"
    ]
)

grouped["requires_extra_review"] = (
    grouped["multiple_concept_mapping"]
    |
    grouped["normalized_phrase"].isin(
        uncertain_phrases
    )
)


# ============================================================
# 8. SAVE VOCABULARY CANDIDATES
# ============================================================

grouped = grouped.sort_values(
    by=[
        "clinical_concept",
        "occurrence_count",
        "normalized_phrase"
    ],
    ascending=[True, False, True]
)

grouped.to_csv(CANDIDATE_PATH, index=False)


# ============================================================
# 9. CREATE MANUAL REVIEW TEMPLATE
# ============================================================

review = grouped.copy()

review["approved_phrase"] = ""
review["approved_concept"] = ""
review["review_decision"] = "PENDING"
review["review_notes"] = ""

review.to_csv(REVIEW_PATH, index=False)


# ============================================================
# 10. SUMMARY
# ============================================================

print("\n========== VOCABULARY SUMMARY ==========")

print("Original annotation records:", len(data))

print("Records with usable evidence:", len(usable))

print(
    "Unique normalized expressions:",
    grouped["normalized_phrase"].nunique()
)

print("Expression-concept mappings:", len(grouped))

print(
    "Expressions mapped to multiple concepts:",
    len(ambiguous_phrases)
)

print("\nClinical concept distribution:")

print(
    grouped.groupby("clinical_concept")[
        "normalized_phrase"
    ].nunique().sort_values(
        ascending=False
    ).to_string()
)

print("\nWriting-script distribution:")

print(
    usable["writing_script"].value_counts().to_string()
)

print("\nExpressions requiring extra review:")

print(
    grouped["requires_extra_review"].sum()
)

print("\nSaved vocabulary candidates:")
print(CANDIDATE_PATH)

print("\nSaved manual review template:")
print(REVIEW_PATH)

print("\nVocabulary extraction completed.")
