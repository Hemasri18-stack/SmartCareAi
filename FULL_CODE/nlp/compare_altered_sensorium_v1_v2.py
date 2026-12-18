
from pathlib import Path
import pandas as pd
import unicodedata
import re


# =====================================================
# 1. PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

V1_FILE = REPORT_DIR / "altered_sensorium_vocabulary_v1.csv"
V2_FILE = REPORT_DIR / "altered_sensorium_vocabulary_v2.csv"

ANNOTATION_FILE = REPORT_DIR / "altered_sensorium_manual_review.csv"

OUTPUT_FILE = REPORT_DIR / "altered_sensorium_v1_v2_comparison.csv"
CONCEPT_FILE = REPORT_DIR / "altered_sensorium_v1_v2_concept_comparison.csv"
RECOVERED_FILE = REPORT_DIR / "altered_sensorium_v2_recovered_cases.csv"
MISSED_FILE = REPORT_DIR / "altered_sensorium_v2_remaining_misses.csv"


# =====================================================
# 2. TEXT NORMALIZATION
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

    text = re.sub(r"\s+", " ", text)

    return text.strip()


# =====================================================
# 3. VOCABULARY DETECTION
# =====================================================

def detect_concepts(complaint, vocabulary):

    text = " " + normalize_text(complaint) + " "

    detected = set()

    for _, row in vocabulary.iterrows():

        phrase = normalize_text(row["phrase"])

        if not phrase:
            continue

        padded_phrase = " " + phrase + " "

        if padded_phrase in text:

            detected.add(row["clinical_concept"])

    return sorted(detected)


# =====================================================
# 4. LOAD DATA
# =====================================================

print("Loading vocabularies and annotations...")

v1 = pd.read_csv(V1_FILE, encoding="utf-8-sig")
v2 = pd.read_csv(V2_FILE, encoding="utf-8-sig")
annotations = pd.read_csv(
    ANNOTATION_FILE,
    encoding="utf-8-sig"
)

print("V1 expressions:", len(v1))
print("V2 expressions:", len(v2))
print("Annotation records:", len(annotations))


# =====================================================
# 5. EXCLUDE NON-ASSESSABLE CONCEPTS
# =====================================================

evaluation = annotations[
    ~annotations["clinical_concept"].isin(
        ["no_evidence", "uncertain"]
    )
].copy()

print("\nAssessable examples:", len(evaluation))


# =====================================================
# 6. GENERATE PREDICTIONS
# =====================================================

results = []

for _, row in evaluation.iterrows():

    complaint = row["chief_complaint"]
    expected = row["clinical_concept"]

    detected_v1 = detect_concepts(
        complaint,
        v1
    )

    detected_v2 = detect_concepts(
        complaint,
        v2
    )

    results.append({

        "visit_id": row["visit_id"],

        "complaint": complaint,

        "expected_concept": expected,

        "v1_detected": ";".join(detected_v1),

        "v2_detected": ";".join(detected_v2),

        "v1_correct": expected in detected_v1,

        "v2_correct": expected in detected_v2,

        "v1_detection_count": len(detected_v1),

        "v2_detection_count": len(detected_v2)

    })


comparison = pd.DataFrame(results)


# =====================================================
# 7. OVERALL METRICS
# =====================================================

v1_correct = comparison["v1_correct"].sum()
v2_correct = comparison["v2_correct"].sum()

total = len(comparison)

v1_coverage = v1_correct / total * 100
v2_coverage = v2_correct / total * 100

print("\n========== OVERALL COMPARISON ==========")

print("Evaluation examples:", total)

print(
    f"V1 detected: {v1_correct}/{total} "
    f"({v1_coverage:.2f}%)"
)

print(
    f"V2 detected: {v2_correct}/{total} "
    f"({v2_coverage:.2f}%)"
)

print(
    f"Coverage improvement: "
    f"{v2_coverage - v1_coverage:+.2f} percentage points"
)


# =====================================================
# 8. CONCEPT-WISE COMPARISON
# =====================================================

concept_results = (
    comparison.groupby("expected_concept")
    .agg(
        examples=("visit_id", "count"),
        v1_detected=("v1_correct", "sum"),
        v2_detected=("v2_correct", "sum")
    )
    .reset_index()
)

concept_results["v1_coverage_pct"] = (
    concept_results["v1_detected"]
    / concept_results["examples"] * 100
)

concept_results["v2_coverage_pct"] = (
    concept_results["v2_detected"]
    / concept_results["examples"] * 100
)

concept_results["improvement_pp"] = (
    concept_results["v2_coverage_pct"]
    - concept_results["v1_coverage_pct"]
)

print("\n========== CONCEPT-WISE RESULTS ==========")

print(concept_results.to_string(index=False))


# =====================================================
# 9. RECOVERED CASES
# =====================================================

recovered = comparison[
    (~comparison["v1_correct"])
    &
    (comparison["v2_correct"])
].copy()

print("\n========== RECOVERED CASES ==========")

print("Cases recovered by V2:", len(recovered))

if len(recovered) > 0:

    print(
        recovered[
            [
                "visit_id",
                "expected_concept",
                "v1_detected",
                "v2_detected"
            ]
        ].to_string(index=False)
    )


# =====================================================
# 10. REMAINING MISSES
# =====================================================

remaining = comparison[
    ~comparison["v2_correct"]
].copy()

print("\n========== REMAINING MISSES ==========")

print("Remaining misses:", len(remaining))

if len(remaining) > 0:

    print(
        remaining[
            [
                "visit_id",
                "expected_concept",
                "complaint",
                "v2_detected"
            ]
        ].to_string(index=False)
    )


# =====================================================
# 11. SAVE REPORTS
# =====================================================

comparison.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

concept_results.to_csv(
    CONCEPT_FILE,
    index=False,
    encoding="utf-8-sig"
)

recovered.to_csv(
    RECOVERED_FILE,
    index=False,
    encoding="utf-8-sig"
)

remaining.to_csv(
    MISSED_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("\n========== FILES SAVED ==========")

print(OUTPUT_FILE)
print(CONCEPT_FILE)
print(RECOVERED_FILE)
print(MISSED_FILE)
