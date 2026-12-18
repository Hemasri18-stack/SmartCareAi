
from pathlib import Path
import pandas as pd
import unicodedata
import re


# =====================================================
# 1. PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

VOCAB_FILE = REPORT_DIR / "altered_sensorium_vocabulary_v2.csv"

ANNOTATION_FILE = REPORT_DIR / "altered_sensorium_manual_review.csv"

AUDIT_FILE = REPORT_DIR / "altered_sensorium_v2_concept_confusion_audit.csv"

MULTI_FILE = REPORT_DIR / "altered_sensorium_v2_multiple_concepts.csv"

SUMMARY_FILE = REPORT_DIR / "altered_sensorium_v2_concept_confusion_summary.csv"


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
# 3. DETECT CONCEPTS
# =====================================================

def detect_concepts(complaint, vocabulary):

    text = " " + normalize_text(complaint) + " "

    detected = set()

    for _, row in vocabulary.iterrows():

        phrase = normalize_text(row["phrase"])

        if not phrase:
            continue

        if (" " + phrase + " ") in text:

            detected.add(row["clinical_concept"])

    return sorted(detected)


# =====================================================
# 4. LOAD DATA
# =====================================================

print("Loading vocabulary v2...")

vocabulary = pd.read_csv(
    VOCAB_FILE,
    encoding="utf-8-sig"
)

print("Vocabulary expressions:", len(vocabulary))

print("\nLoading annotations...")

annotations = pd.read_csv(
    ANNOTATION_FILE,
    encoding="utf-8-sig"
)

evaluation = annotations[
    ~annotations["clinical_concept"].isin(
        ["no_evidence", "uncertain"]
    )
].copy()

print("Assessable examples:", len(evaluation))


# =====================================================
# 5. RUN CONCEPT AUDIT
# =====================================================

results = []

for _, row in evaluation.iterrows():

    expected = row["clinical_concept"]

    detected = detect_concepts(
        row["chief_complaint"],
        vocabulary
    )

    additional = [
        concept
        for concept in detected
        if concept != expected
    ]

    results.append({

        "visit_id": row["visit_id"],

        "complaint": row["chief_complaint"],

        "expected_concept": expected,

        "detected_concepts": ";".join(detected),

        "expected_detected": expected in detected,

        "additional_concepts": ";".join(additional),

        "additional_concept_count": len(additional),

        "multiple_concepts_detected": len(detected) > 1

    })


audit = pd.DataFrame(results)


# =====================================================
# 6. OVERALL SUMMARY
# =====================================================

total = len(audit)

expected_detected = audit["expected_detected"].sum()

missed = total - expected_detected

multiple = audit["multiple_concepts_detected"].sum()

with_additional = (
    audit["additional_concept_count"] > 0
).sum()

print("\n========== CONCEPT CONFUSION AUDIT ==========")

print("Total assessable examples:", total)

print("Expected concept detected:", expected_detected)

print("Expected concept missed:", missed)

print("Examples with multiple concepts:", multiple)

print("Examples with additional concepts:", with_additional)


# =====================================================
# 7. DISPLAY MULTIPLE-CONCEPT CASES
# =====================================================

multiple_cases = audit[
    audit["multiple_concepts_detected"]
].copy()

print("\n========== MULTIPLE-CONCEPT CASES ==========")

if len(multiple_cases):

    print(
        multiple_cases[
            [
                "visit_id",
                "expected_concept",
                "detected_concepts",
                "complaint"
            ]
        ].to_string(index=False)
    )

else:

    print("No multiple-concept detections.")


# =====================================================
# 8. CONCEPT-WISE SUMMARY
# =====================================================

summary = (
    audit.groupby("expected_concept")
    .agg(
        examples=("visit_id", "count"),
        expected_detected=("expected_detected", "sum"),
        additional_concept_cases=(
            "additional_concept_count",
            lambda x: (x > 0).sum()
        )
    )
    .reset_index()
)

summary["expected_detection_pct"] = (
    summary["expected_detected"]
    / summary["examples"] * 100
)

print("\n========== CONCEPT-WISE AUDIT ==========")

print(summary.to_string(index=False))


# =====================================================
# 9. SAVE REPORTS
# =====================================================

audit.to_csv(
    AUDIT_FILE,
    index=False,
    encoding="utf-8-sig"
)

multiple_cases.to_csv(
    MULTI_FILE,
    index=False,
    encoding="utf-8-sig"
)

summary.to_csv(
    SUMMARY_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("\n========== REPORTS SAVED ==========")

print(AUDIT_FILE)
print(MULTI_FILE)
print(SUMMARY_FILE)

print(
    "\nNOTE: Additional concept matches are candidates "
    "for human review, not automatically confirmed false positives."
)
