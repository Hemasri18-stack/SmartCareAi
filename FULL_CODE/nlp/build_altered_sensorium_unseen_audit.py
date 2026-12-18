
from pathlib import Path
import pandas as pd
import unicodedata
import re


# =====================================================
# 1. PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parents[1]

INTAKE_FILE = PROJECT_DIR / "data" / "intake_train.csv"
LABEL_FILE = PROJECT_DIR / "data" / "train_labels.csv"

VOCAB_FILE = (
    BASE_DIR / "reports" /
    "altered_sensorium_vocabulary_v2.csv"
)

ANNOTATION_FILE = (
    BASE_DIR / "reports" /
    "altered_sensorium_manual_review.csv"
)

UNSEEN_ANNOTATION_FILE = (
    BASE_DIR / "reports" /
    "altered_sensorium_unseen_manual_review.csv"
)

OUTPUT_FILE = (
    BASE_DIR / "reports" /
    "altered_sensorium_unseen_audit.csv"
)

SUMMARY_FILE = (
    BASE_DIR / "reports" /
    "altered_sensorium_unseen_audit_summary.csv"
)


# =====================================================
# 2. NORMALIZATION
# =====================================================

def normalize_text(text):

    text = unicodedata.normalize(
        "NFKC",
        str(text)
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

    return re.sub(r"\s+", " ", text).strip()


# =====================================================
# 3. CONTROLLED SPELLING NORMALIZATION
# =====================================================

SPELLING_VARIANTS = {

    "nt fully awwake after fits":
        "not fully awake after fits",

    "not fuully awake after fiits":
        "not fully awake after fits",

    "nt opening eys":
        "not opening eyes",

    "not opning eyes":
        "not opening eyes"
}


def correct_known_variants(text):

    text = normalize_text(text)

    for incorrect, canonical in SPELLING_VARIANTS.items():

        pattern = (
            r"(?<!\w)"
            + re.escape(incorrect)
            + r"(?!\w)"
        )

        text = re.sub(
            pattern,
            canonical,
            text
        )

    return text


# =====================================================
# 4. NEGATION HANDLING
# =====================================================

def is_negated_loss_of_consciousness(text, phrase):

    negation_patterns = [

        r"\bhas not\s*$",
        r"\bhave not\s*$",
        r"\bhad not\s*$",

        r"\bhas never\s*$",
        r"\bhave never\s*$",
        r"\bhad never\s*$",

        r"\bnever\s*$",
        r"\bdid not\s*$",
        r"\bdoes not\s*$",
        r"\bdo not\s*$",

        r"\bno history of\s*$",
        r"\bdenies\s*$",
        r"\bdenied\s*$",
    ]

    match = re.search(
        r"(?<!\w)" + re.escape(phrase) + r"(?!\w)",
        text
    )

    if match is None:
        return False

    preceding_text = text[
        max(0, match.start() - 40):match.start()
    ]

    return any(
        re.search(pattern, preceding_text)
        for pattern in negation_patterns
    )


# =====================================================
# 5. VOCABULARY DETECTION
# =====================================================

def detect_concepts(text, vocabulary):

    padded_text = " " + text + " "

    detected = []

    for _, row in vocabulary.iterrows():

        phrase = normalize_text(row["phrase"])

        if not phrase:
            continue

        if (" " + phrase + " ") in padded_text:

            concept = row["clinical_concept"]

            # Apply negation handling specifically
            # to loss-of-consciousness detections.

            if concept == "loss_of_consciousness":

                if is_negated_loss_of_consciousness(
                    text,
                    phrase
                ):
                    continue

            detected.append({

                "phrase": phrase,

                "concept": concept

            })

    return detected


# =====================================================
# 6. LOAD DATA
# =====================================================

print("Loading intake data...")

intake = pd.read_csv(INTAKE_FILE)

labels = pd.read_csv(LABEL_FILE)

vocabulary = pd.read_csv(
    VOCAB_FILE,
    encoding="utf-8-sig"
)

annotations = pd.read_csv(
    ANNOTATION_FILE,
    encoding="utf-8-sig"
)

unseen_annotations = pd.read_csv(
    UNSEEN_ANNOTATION_FILE,
    encoding="utf-8-sig"
)

print("Intake records:", len(intake))
print("Label records:", len(labels))

print(
    "Previously reviewed records:",
    len(annotations)
)

print(
    "Newly reviewed records:",
    len(unseen_annotations)
)


# =====================================================
# 7. INPUT VALIDATION
# =====================================================

required_intake_columns = {

    "visit_id",
    "chief_complaint"

}

required_label_columns = {

    "visit_id",
    "triage_level",
    "true_emergency",
    "red_flags"

}

required_annotation_columns = {

    "visit_id"

}

if not required_intake_columns.issubset(intake.columns):

    raise ValueError(
        "Required columns missing from intake dataset."
    )

if not required_label_columns.issubset(labels.columns):

    raise ValueError(
        "Required columns missing from label dataset."
    )

if not required_annotation_columns.issubset(annotations.columns):

    raise ValueError(
        "visit_id missing from original annotation file."
    )

if not required_annotation_columns.issubset(unseen_annotations.columns):

    raise ValueError(
        "visit_id missing from unseen annotation file."
    )

if not {"phrase", "clinical_concept"}.issubset(vocabulary.columns):

    raise ValueError(
        "Vocabulary must contain phrase and clinical_concept."
    )


# =====================================================
# 8. VALIDATE AND MERGE
# =====================================================

if intake["visit_id"].duplicated().any():

    raise ValueError(
        "Duplicate intake visit IDs found."
    )

if labels["visit_id"].duplicated().any():

    raise ValueError(
        "Duplicate label visit IDs found."
    )

if set(intake["visit_id"]) != set(labels["visit_id"]):

    raise ValueError(
        "Intake and label visit IDs do not match."
    )

data = intake.merge(
    labels,
    on="visit_id",
    how="inner",
    validate="one_to_one"
)


# =====================================================
# 9. EXCLUDE DEVELOPMENT RECORDS
# =====================================================

development_ids = set(
    annotations["visit_id"].dropna()
)

new_development_ids = set(
    unseen_annotations["visit_id"].dropna()
)

# Combine both annotation groups.
# Set union prevents duplicate IDs from being counted twice.

all_development_ids = (
    development_ids | new_development_ids
)

# Verify that all reviewed IDs exist in the dataset.

missing_development_ids = (
    all_development_ids - set(data["visit_id"])
)

if missing_development_ids:

    raise ValueError(
        "Some manually reviewed IDs do not exist "
        "in the merged dataset: "
        f"{len(missing_development_ids)}"
    )

unseen = data[
    ~data["visit_id"].isin(all_development_ids)
].copy()

print("\n========== DEVELOPMENT EXCLUSION ==========")

print(
    "Original reviewed IDs:",
    len(development_ids)
)

print(
    "Newly reviewed IDs:",
    len(new_development_ids)
)

print(
    "Unique development IDs excluded:",
    len(all_development_ids)
)

print(
    "Remaining unseen records:",
    len(unseen)
)

print(
    "Verification: excluded records remaining:",
    unseen["visit_id"].isin(all_development_ids).sum()
)


# =====================================================
# 10. DETECT VOCABULARY MATCHES
# =====================================================

results = []

print("\nStarting unseen vocabulary audit...")

for _, row in unseen.iterrows():

    complaint = row["chief_complaint"]

    original_text = normalize_text(complaint)

    corrected_text = correct_known_variants(
        complaint
    )

    # Detection before spelling correction.

    original_matches = detect_concepts(
        original_text,
        vocabulary
    )

    # Detection after spelling correction.

    corrected_matches = detect_concepts(
        corrected_text,
        vocabulary
    )

    original_concepts = sorted({

        item["concept"]

        for item in original_matches

    })

    corrected_concepts = sorted({

        item["concept"]

        for item in corrected_matches

    })

    results.append({

        "visit_id": row["visit_id"],

        "chief_complaint": complaint,

        "triage_level": row["triage_level"],

        "true_emergency": row["true_emergency"],

        "red_flags": row["red_flags"],

        "original_matches": ";".join(
            item["phrase"]
            for item in original_matches
        ),

        "corrected_matches": ";".join(
            item["phrase"]
            for item in corrected_matches
        ),

        "original_detected_concepts": ";".join(
            original_concepts
        ),

        "detected_concepts": ";".join(
            corrected_concepts
        ),

        "match_status": (

            "MATCHED"

            if corrected_matches

            else "NO_VOCABULARY_MATCH"

        ),

        "original_match_count": len(original_matches),

        "corrected_match_count": len(corrected_matches)

    })


# =====================================================
# 11. AUDIT SUMMARY
# =====================================================

audit = pd.DataFrame(results)

print("\n========== UNSEEN VOCABULARY AUDIT ==========")

print(
    "Remaining records examined:",
    len(unseen)
)

print(
    "Records retained in audit:",
    len(audit)
)

matched_audit = audit[
    audit["corrected_match_count"].fillna(0).gt(0)
]

unmatched_audit = audit[
    audit["corrected_match_count"].fillna(0).eq(0)
]

print(
    "Records matching vocabulary:",
    len(matched_audit)
)

print(
    "Records with no vocabulary match:",
    len(unmatched_audit)
)


# =====================================================
# 12. CONCEPT DISTRIBUTION
# =====================================================

concept_counts = pd.Series(dtype="int64")

if len(matched_audit):

    print("\nDetected concept distribution:")

    concepts = (

        matched_audit["detected_concepts"]

        .fillna("")

        .str.split(";")

        .explode()

        .str.strip()

    )

    concepts = concepts[concepts != ""]

    concept_counts = concepts.value_counts()

    print(
        concept_counts.to_string()
    )

else:

    print("\nNo vocabulary matches found.")


# =====================================================
# 13. UNMATCHED COMPLAINT INSPECTION
# =====================================================

print("\nExamples with NO vocabulary match:")

if len(unmatched_audit):

    print(

        unmatched_audit[

            [
                "visit_id",
                "chief_complaint",
                "corrected_match_count"
            ]

        ].head(20).to_string(index=False)

    )

else:

    print("No unmatched complaints.")


# =====================================================
# 14. RED-FLAG DISTRIBUTION
# =====================================================

print(
    "\nExisting red-flag annotation distribution:"
)

print(

    audit["red_flags"]

    .fillna("NO_RECORDED_RED_FLAG")

    .value_counts()

    .head(15)

    .to_string()

)


# =====================================================
# 15. SAVE AUDIT RESULTS
# =====================================================

audit.to_csv(

    OUTPUT_FILE,

    index=False,

    encoding="utf-8-sig"

)

concept_counts.rename_axis(

    "clinical_concept"

).reset_index(

    name="match_count"

).to_csv(

    SUMMARY_FILE,

    index=False,

    encoding="utf-8-sig"

)


# =====================================================
# 16. FINAL REPORT
# =====================================================

print("\n========== FILES SAVED ==========")

print(OUTPUT_FILE)

print(SUMMARY_FILE)

print("\nIMPORTANT:")

print(
    "These are vocabulary matches, "
    "not confirmed altered-sensorium cases."
)

print(
    "The negation logic is heuristic and "
    "requires broader linguistic validation."
)

print(
    "This audit evaluates vocabulary coverage "
    "on records excluded from the supplied "
    "manual-review development sets."
)
