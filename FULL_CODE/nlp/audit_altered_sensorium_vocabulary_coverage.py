
import pandas as pd
import re
import unicodedata

VOCAB_PATH = (
    "FULL_CODE/nlp/reports/"
    "altered_sensorium_vocabulary_v2.csv"
)

ANNOTATION_PATH = (
    "FULL_CODE/nlp/reports/"
    "altered_sensorium_focused_review_annotated.csv"
)

OUTPUT_PATH = (
    "FULL_CODE/nlp/reports/"
    "altered_sensorium_vocabulary_coverage_audit.csv"
)


# --------------------------------------------------
# 1. Text normalization
# --------------------------------------------------

def normalize_text(text):

    if pd.isna(text):
        return ""

    text = str(text)

    text = unicodedata.normalize("NFKC", text)
    text = text.lower()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# Controlled spelling normalization
spelling_variants = {
    "nhi": "nahi",
    "nahin": "nahi",
    "nehi": "nahi",
}


def normalize_spelling(text):

    text = normalize_text(text)

    for variant, replacement in spelling_variants.items():

        pattern = (
            r"(?<!\w)"
            + re.escape(variant)
            + r"(?!\w)"
        )

        text = re.sub(pattern, replacement, text)

    return text


# --------------------------------------------------
# 2. Load files
# --------------------------------------------------

vocabulary = pd.read_csv(VOCAB_PATH)
annotations = pd.read_csv(
    ANNOTATION_PATH,
    dtype=str
).fillna("")


required_vocab = {"phrase", "clinical_concept"}

required_annotations = {
    "visit_id",
    "chief_complaint",
    "review_decision",
    "clinical_concept",
    "evidence_phrase",
}

if not required_vocab.issubset(vocabulary.columns):
    raise ValueError("Vocabulary file is missing required columns.")

if not required_annotations.issubset(annotations.columns):
    raise ValueError("Annotation file is missing required columns.")


# --------------------------------------------------
# 3. Prepare normalized vocabulary
# --------------------------------------------------

vocabulary["normalized_phrase"] = (
    vocabulary["phrase"].map(normalize_text)
)

vocabulary["spelling_normalized_phrase"] = (
    vocabulary["phrase"].map(normalize_spelling)
)


# --------------------------------------------------
# 4. Audit every manually reviewed candidate
# --------------------------------------------------

results = []

for _, row in annotations.iterrows():

    complaint = row["chief_complaint"]

    normalized_complaint = normalize_text(complaint)
    spelling_normalized_complaint = normalize_spelling(
        complaint
    )

    exact_matches = []
    spelling_matches = []

    for _, vocab_row in vocabulary.iterrows():

        phrase = vocab_row["normalized_phrase"]
        spelling_phrase = vocab_row[
            "spelling_normalized_phrase"
        ]

        concept = vocab_row["clinical_concept"]

        if not phrase:
            continue

        exact_pattern = (
            r"(?<!\w)"
            + re.escape(phrase)
            + r"(?!\w)"
        )

        if re.search(exact_pattern, normalized_complaint):

            exact_matches.append(
                f"{phrase} [{concept}]"
            )

        spelling_pattern = (
            r"(?<!\w)"
            + re.escape(spelling_phrase)
            + r"(?!\w)"
        )

        if re.search(
            spelling_pattern,
            spelling_normalized_complaint
        ):

            spelling_matches.append(
                f"{spelling_phrase} [{concept}]"
            )

    results.append({

        "visit_id": row["visit_id"],

        "chief_complaint": complaint,

        "review_decision": row["review_decision"],

        "reviewed_concept": row["clinical_concept"],

        "evidence_phrase": row["evidence_phrase"],

        "exact_vocabulary_matches": "; ".join(
            sorted(set(exact_matches))
        ),

        "spelling_normalized_matches": "; ".join(
            sorted(set(spelling_matches))
        ),

        "exact_match_count": len(set(exact_matches)),

        "spelling_match_count": len(
            set(spelling_matches)
        ),

    })


# --------------------------------------------------
# 5. Save audit
# --------------------------------------------------

audit = pd.DataFrame(results)

audit.to_csv(
    OUTPUT_PATH,
    index=False,
    encoding="utf-8-sig"
)


# --------------------------------------------------
# 6. Summary
# --------------------------------------------------

print("\nALTERED-SENSORIUM VOCABULARY COVERAGE AUDIT")
print("=" * 75)

print("Production vocabulary phrases:", len(vocabulary))
print("Manually reviewed records:", len(annotations))

print(
    "Records with exact vocabulary matches:",
    (audit["exact_match_count"] > 0).sum()
)

print(
    "Records with spelling-normalized matches:",
    (audit["spelling_match_count"] > 0).sum()
)

print(
    "Records without spelling-normalized matches:",
    (audit["spelling_match_count"] == 0).sum()
)

print("\nINDIVIDUAL RECORD RESULTS")
print("=" * 75)

for _, row in audit.iterrows():

    print("\nVisit ID:", row["visit_id"])

    print("Reviewed concept:", row["reviewed_concept"])

    print("Evidence:", row["evidence_phrase"])

    print(
        "Exact matches:",
        row["exact_vocabulary_matches"] or "None"
    )

    print(
        "Spelling-normalized matches:",
        row["spelling_normalized_matches"] or "None"
    )


print("\nAudit saved to:", OUTPUT_PATH)
