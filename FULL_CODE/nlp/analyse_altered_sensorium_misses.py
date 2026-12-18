
from pathlib import Path
import pandas as pd
import re


# --------------------------------------------------
# 1. PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

INPUT_FILE = (
    REPORT_DIR /
    "altered_sensorium_vocabulary_missed.csv"
)

OUTPUT_FILE = (
    REPORT_DIR /
    "altered_sensorium_missed_case_analysis.csv"
)


# --------------------------------------------------
# 2. PROVISIONAL ANALYSIS RULES
# --------------------------------------------------

def classify_missed_case(row):

    complaint = str(row["chief_complaint"]).lower()
    concept = str(row["expected_concept"]).strip()

    if concept == "no_evidence":
        return (
            "NO_CLINICAL_EVIDENCE",
            "No usable symptom expression in complaint."
        )

    if concept == "uncertain":
        return (
            "UNCERTAIN_INTERPRETATION",
            "Original annotation requires human review."
        )

    if re.search(
        r"gyan|spruha|shuddh|mattuga|mayakkamaa|"
        r"ghumiye|valippu|oobsh|vadnhuchu",
        complaint
    ):
        return (
            "REGIONAL_LANGUAGE_REVIEW",
            "Regional-language expression needs linguistic verification."
        )

    if re.search(
        r"nt fully|awwaake|opning|eys|neend min|"
        r"hadns|fiits|bahki|bahkee",
        complaint
    ):
        return (
            "SPELLING_OR_VARIANT",
            "Possible spelling, transliteration or phrase variation."
        )

    if concept == "unresponsive":
        return (
            "MISSING_VOCABULARY",
            "Potential unresponsive expression missing from vocabulary."
        )

    if concept == "confusion":
        return (
            "MISSING_VOCABULARY",
            "Potential confusion expression missing from vocabulary."
        )

    if concept == "drowsiness":
        return (
            "MISSING_VOCABULARY",
            "Potential drowsiness expression missing from vocabulary."
        )

    if concept == "reduced_response":
        return (
            "SPELLING_OR_VARIANT",
            "Potential reduced-response expression variation."
        )

    return (
        "REQUIRES_MANUAL_REVIEW",
        "Cause of detection failure is not established."
    )


# --------------------------------------------------
# 3. LOAD MISSED CASES
# --------------------------------------------------

print("Loading missed cases...")

df = pd.read_csv(
    INPUT_FILE,
    encoding="utf-8-sig"
)

print("Missed records:", len(df))


# --------------------------------------------------
# 4. CLASSIFY EACH CASE
# --------------------------------------------------

categories = df.apply(
    classify_missed_case,
    axis=1
)

df["miss_reason"] = [
    item[0] for item in categories
]

df["analysis_note"] = [
    item[1] for item in categories
]


# --------------------------------------------------
# 5. GENERATE SUMMARY
# --------------------------------------------------

summary = (
    df.groupby(
        ["expected_concept", "miss_reason"]
    )
    .size()
    .reset_index(name="case_count")
)


# --------------------------------------------------
# 6. SAVE RESULTS
# --------------------------------------------------

df.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("\n========== MISSED CASE ANALYSIS ==========")

print(
    summary.to_string(index=False)
)

print("\nDetailed records:")

print(
    df[
        [
            "visit_id",
            "expected_concept",
            "chief_complaint",
            "miss_reason"
        ]
    ].to_string(index=False)
)

print("\nSaved report:")
print(OUTPUT_FILE)

print(
    "\nNote: These categories are heuristic suggestions, "
    "not verified linguistic annotations."
)
