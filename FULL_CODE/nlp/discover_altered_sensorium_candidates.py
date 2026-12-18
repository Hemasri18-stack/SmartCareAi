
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
    "altered_sensorium_candidate_discovery.csv"
)

SUMMARY_FILE = (
    BASE_DIR / "reports" /
    "altered_sensorium_candidate_summary.csv"
)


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

    return re.sub(r"\s+", " ", text).strip()


# =====================================================
# 3. BROAD CANDIDATE INDICATORS
# =====================================================

CANDIDATE_PATTERNS = {

    "loss_of_consciousness": [

        r"\bbehosh\w*\b",
        r"\bhosh\b",
        r"\bfaint\w*\b",
        r"\bunconscious\w*\b",
        r"\bblackout\w*\b",
        r"\bpassed out\b",
        r"\blost consciousness\b",
        r"\bloss of consciousness\b",
        r"\bchakkar\w*\b",
        r"बेहोश",
        r"होश"

    ],

    "unresponsiveness": [

        r"\bunresponsive\w*\b",
        r"\bnot responding\b",
        r"\bno response\b",
        r"\bnot reacting\b",
        r"\bnot opening eyes\b",
        r"\bnot opening eye\b",
        r"\bnot waking\b",
        r"\bnot awake\b",
        r"\bjawab nahi\b",
        r"\bjawab nahin\b",
        r"\brespond nahi\b",
        r"\bresponse nahi\b",
        r"\bpratikriya nahi\b",
        r"जवाब नहीं",
        r"आँख नहीं खोल"

    ],

    "drowsiness_or_reduced_alertness": [

        r"\bdrowsy\b",
        r"\bdrowsiness\b",
        r"\bsleepy\b",
        r"\bsleepiness\b",
        r"\bsust\b",
        r"\bneend\b",
        r"\bnind\b",
        r"\bletharg\w*\b",
        r"\bvery sleepy\b",
        r"\bdifficult to wake\b",
        r"\bhard to wake\b",
        r"\bnot fully awake\b",
        r"\bnot alert\b",
        r"\bkam hosh\b",
        r"\bhosh mein nahi\b",
        r"नींद",
        r"सुस्त"

    ],

    "confusion_or_disorientation": [

        r"\bconfus\w*\b",
        r"\bdisorient\w*\b",
        r"\bdelir\w*\b",
        r"\bnot recognising\b",
        r"\bnot recognizing\b",
        r"\bnot recognise\b",
        r"\bnot recognize\b",
        r"\bnot remember\w*\b",
        r"\bdoes not remember\b",
        r"\bnot know\w* (?:family|people)\b",
        r"\bpehchaan\b",
        r"\bpehchan\b",
        r"\bgurthu\b",
        r"\bgurtu\b",
        r"\bulta seedha bol\w*\b",
        r"\bajeeb baatein\b",
        r"\bbehki baatein\b",
        r"\bbehki behki\b",
        r"भूल",
        r"पहचान",
        r"बहकी बातें"

    ],

    "altered_mental_state_general": [

        r"\bmental status change\b",
        r"\bchange in behaviour\b",
        r"\bchange in behavior\b",
        r"\bacting strange\b",
        r"\bacting weird\b",
        r"\bnot behaving normally\b",
        r"\bnot talking normally\b",
        r"\bspeaking abnormally\b",
        r"\bnot making sense\b",
        r"\babnormal behaviour\b",
        r"\babnormal behavior\b",
        r"\bnot in senses\b",
        r"\bnot in his senses\b",
        r"\bnot in her senses\b"

    ]

}


# =====================================================
# 4. COMPILE PATTERNS
# =====================================================

compiled_patterns = {

    category: [
        re.compile(pattern)
        for pattern in patterns
    ]

    for category, patterns in CANDIDATE_PATTERNS.items()

}


# =====================================================
# 5. LOAD DATA
# =====================================================

print("Loading intake dataset...")

intake = pd.read_csv(INTAKE_FILE)

annotations = pd.read_csv(
    ANNOTATION_FILE,
    encoding="utf-8-sig"
)

unseen_annotations = pd.read_csv(
    UNSEEN_ANNOTATION_FILE,
    encoding="utf-8-sig"
)

print("Total intake records:", len(intake))


# =====================================================
# 6. VALIDATE DATA
# =====================================================

required_columns = {
    "visit_id",
    "chief_complaint"
}

if not required_columns.issubset(intake.columns):

    raise ValueError(
        "Required columns missing from intake dataset."
    )

if intake["visit_id"].duplicated().any():

    raise ValueError(
        "Duplicate visit IDs found."
    )

if "visit_id" not in annotations.columns:

    raise ValueError(
        "visit_id missing from original annotation file."
    )

if "visit_id" not in unseen_annotations.columns:

    raise ValueError(
        "visit_id missing from new annotation file."
    )


# =====================================================
# 7. EXCLUDE DEVELOPMENT RECORDS
# =====================================================

development_ids = (

    set(annotations["visit_id"].dropna())

    | set(unseen_annotations["visit_id"].dropna())

)

missing_ids = (
    development_ids - set(intake["visit_id"])
)

if missing_ids:

    raise ValueError(
        f"{len(missing_ids)} development IDs "
        "are missing from intake data."
    )

unseen = intake[
    ~intake["visit_id"].isin(development_ids)
].copy()

print("\n========== DATA EXCLUSION ==========")

print("Development IDs excluded:", len(development_ids))

print("Unseen records available:", len(unseen))


# =====================================================
# 8. CANDIDATE DISCOVERY
# =====================================================

results = []

print("\nSearching for candidate expressions...")

for _, row in unseen.iterrows():

    complaint = row["chief_complaint"]

    text = normalize_text(complaint)

    if not text:

        continue

    matched_categories = []

    matched_indicators = []

    for category, patterns in compiled_patterns.items():

        category_matched = False

        for pattern in patterns:

            match = pattern.search(text)

            if match:

                category_matched = True

                matched_indicators.append(
                    match.group(0)
                )

        if category_matched:

            matched_categories.append(category)

    if matched_categories:

        results.append({

            "visit_id": row["visit_id"],

            "chief_complaint": complaint,

            "candidate_categories": ";".join(
                matched_categories
            ),

            "matched_indicators": ";".join(
                sorted(set(matched_indicators))
            ),

            "manual_review_status": "PENDING"

        })


# =====================================================
# 9. CREATE CANDIDATE DATAFRAME
# =====================================================

candidates = pd.DataFrame(

    results,

    columns=[
        "visit_id",
        "chief_complaint",
        "candidate_categories",
        "matched_indicators",
        "manual_review_status"
    ]

)


# =====================================================
# 10. SUMMARY
# =====================================================

print("\n========== CANDIDATE DISCOVERY SUMMARY ==========")

print("Unseen records examined:", len(unseen))

print("Candidate complaints found:", len(candidates))

print(
    "Complaints without candidate indicators:",
    len(unseen) - len(candidates)
)

if len(candidates):

    print("\nCandidate category distribution:")

    category_counts = (

        candidates["candidate_categories"]

        .str.split(";")

        .explode()

        .value_counts()

    )

    print(category_counts.to_string())

else:

    category_counts = pd.Series(dtype="int64")

    print("\nNo candidates found.")


# =====================================================
# 11. SAVE RESULTS
# =====================================================

candidates.to_csv(

    OUTPUT_FILE,

    index=False,

    encoding="utf-8-sig"

)

category_counts.rename_axis(

    "candidate_category"

).reset_index(

    name="record_count"

).to_csv(

    SUMMARY_FILE,

    index=False,

    encoding="utf-8-sig"

)


# =====================================================
# 12. FINAL REPORT
# =====================================================

print("\n========== FILES SAVED ==========")

print(OUTPUT_FILE)

print(SUMMARY_FILE)

print("\nIMPORTANT:")

print(
    "These are broad keyword-based candidates, "
    "not confirmed altered-sensorium cases."
)

print(
    "Every candidate requires manual clinical-concept review."
)
