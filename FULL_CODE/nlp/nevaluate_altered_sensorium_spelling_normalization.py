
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

OUTPUT_FILE = REPORT_DIR / "altered_sensorium_spelling_normalization_comparison.csv"

RECOVERED_FILE = REPORT_DIR / "altered_sensorium_spelling_recovered.csv"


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
# 3. CONTROLLED SPELLING VARIANTS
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
# 4. VOCABULARY DETECTION
# =====================================================

def detect_concepts(text, vocabulary):

    padded_text = " " + text + " "

    detected = set()

    for _, row in vocabulary.iterrows():

        phrase = normalize_text(row["phrase"])

        if not phrase:
            continue

        if (" " + phrase + " ") in padded_text:

            detected.add(row["clinical_concept"])

    return sorted(detected)


# =====================================================
# 5. LOAD DATA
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
# 6. COMPARE DETECTION
# =====================================================

results = []

for _, row in evaluation.iterrows():

    complaint = row["chief_complaint"]

    expected = row["clinical_concept"]

    original_normalized = normalize_text(complaint)

    corrected_text = correct_known_variants(
        complaint
    )

    original_detected = detect_concepts(
        original_normalized,
        vocabulary
    )

    corrected_detected = detect_concepts(
        corrected_text,
        vocabulary
    )

    results.append({

        "visit_id": row["visit_id"],

        "complaint": complaint,

        "expected_concept": expected,

        "v2_original_detection": ";".join(
            original_detected
        ),

        "v2_corrected_detection": ";".join(
            corrected_detected
        ),

        "original_correct": (
            expected in original_detected
        ),

        "corrected_correct": (
            expected in corrected_detected
        )

    })


comparison = pd.DataFrame(results)


# =====================================================
# 7. OVERALL RESULTS
# =====================================================

total = len(comparison)

original_correct = comparison[
    "original_correct"
].sum()

corrected_correct = comparison[
    "corrected_correct"
].sum()

original_coverage = original_correct / total * 100

corrected_coverage = corrected_correct / total * 100

print("\n========== SPELLING NORMALIZATION RESULTS ==========")

print("Evaluation examples:", total)

print(
    f"V2 original coverage: "
    f"{original_correct}/{total} "
    f"({original_coverage:.2f}%)"
)

print(
    f"V2 corrected coverage: "
    f"{corrected_correct}/{total} "
    f"({corrected_coverage:.2f}%)"
)

print(
    "Improvement:",
    f"{corrected_coverage - original_coverage:+.2f} percentage points"
)


# =====================================================
# 8. RECOVERED CASES
# =====================================================

recovered = comparison[
    (~comparison["original_correct"])
    &
    (comparison["corrected_correct"])
].copy()

print("\n========== RECOVERED CASES ==========")

print("Newly recovered:", len(recovered))

if len(recovered):

    print(
        recovered[
            [
                "visit_id",
                "expected_concept",
                "v2_original_detection",
                "v2_corrected_detection"
            ]
        ].to_string(index=False)
    )


# =====================================================
# 9. SAVE REPORTS
# =====================================================

comparison.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

recovered.to_csv(
    RECOVERED_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("\nSaved:")
print(OUTPUT_FILE)
print(RECOVERED_FILE)

print(
    "\nNOTE: This is a controlled development experiment, "
    "not independent clinical validation."
)
