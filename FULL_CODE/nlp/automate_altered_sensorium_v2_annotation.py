
from pathlib import Path
import pandas as pd


# =====================================================
# 1. PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

INPUT_FILE = (
    REPORT_DIR /
    "altered_sensorium_v2_annotation_dataset.csv"
)

OUTPUT_FILE = (
    REPORT_DIR /
    "altered_sensorium_v2_annotation_suggestions.csv"
)


# =====================================================
# 2. PROVISIONAL ANNOTATION RULES
# =====================================================

# Keys are exact candidate expressions.
# These suggestions are not clinical ground truth.

ANNOTATION_RULES = {

    "होश नहीं है": {
        "canonical": "होश नहीं है",
        "concept": "unresponsive",
        "language": "Hindi",
        "confidence": "HIGH",
        "reason": "Recognisable Hindi expression; context still requires review."
    },

    "बहकी बहकी बातें कर रही है": {
        "canonical": "बहकी बहकी बातें कर रही है",
        "concept": "confusion",
        "language": "Hindi",
        "confidence": "HIGH",
        "reason": "Recognisable expression describing incoherent speech."
    },

    "बहकी बातें कर रहा है": {
        "canonical": "बहकी बातें कर रहा है",
        "concept": "confusion",
        "language": "Hindi",
        "confidence": "HIGH",
        "reason": "Recognisable expression describing incoherent speech."
    },

    "nt fully awwake after fits": {
        "canonical": "not fully awake after fits",
        "concept": "reduced_response",
        "language": "English",
        "confidence": "HIGH",
        "reason": "Obvious spelling variation; original wording preserved."
    },

    "nt opening eys": {
        "canonical": "not opening eyes",
        "concept": "unresponsive",
        "language": "English",
        "confidence": "HIGH",
        "reason": "Obvious spelling variation; original wording preserved."
    },

    "not opning eyes": {
        "canonical": "not opening eyes",
        "concept": "unresponsive",
        "language": "English",
        "confidence": "HIGH",
        "reason": "Obvious spelling variation; original wording preserved."
    },

    "not fuully awake after fiits": {
        "canonical": "not fully awake after fits",
        "concept": "reduced_response",
        "language": "English",
        "confidence": "HIGH",
        "reason": "Obvious spelling variation; original wording preserved."
    },

    "unresponsive": {
        "canonical": "unresponsive",
        "concept": "unresponsive",
        "language": "English",
        "confidence": "HIGH",
        "reason": "Direct English clinical expression."
    }
}


# Regional-language expressions are intentionally
# excluded from automatic linguistic approval.

REGIONAL_EXPRESSIONS = {
    "gyan nei",
    "mattuga undi",
    "mayakkamaa irukku",
    "shuddh nahi",
    "spruha ledu"
}


# =====================================================
# 3. TEMPORALITY SUGGESTION
# =====================================================

def suggest_temporality(complaint, phrase):

    text = str(complaint).casefold()

    # Do not infer historical status simply because
    # a seizure or injury occurred earlier.

    current_cues = [
        "not fully awake",
        "not opening eyes",
        "unresponsive",
        "होश नहीं है",
        "बहकी",
        "mattuga undi",
        "mayakkamaa irukku",
        "shuddh nahi",
        "spruha ledu"
    ]

    if any(cue in text for cue in current_cues):
        return "CURRENT_SUGGESTED"

    return "UNCERTAIN"


# =====================================================
# 4. ANNOTATION SUGGESTION
# =====================================================

def annotate(row):

    phrase = str(row["candidate_phrase"]).strip()
    complaint = str(row["original_complaint"])

    result = ANNOTATION_RULES.get(phrase)

    if result:

        temporality = suggest_temporality(
            complaint,
            phrase
        )

        return pd.Series({

            "suggested_canonical_phrase":
                result["canonical"],

            "suggested_concept":
                result["concept"],

            "suggested_language":
                result["language"],

            "suggestion_confidence":
                result["confidence"],

            "suggestion_reason":
                result["reason"],

            "suggested_temporality":
                temporality,

            "clinical_meaning_verified":
                "PENDING",

            "concept_correct":
                "PENDING",

            "review_decision":
                "PENDING",

            "review_notes":
                ""

        })

    if phrase in REGIONAL_EXPRESSIONS:

        return pd.Series({

            "suggested_canonical_phrase": "",

            "suggested_concept":
                str(row["proposed_concept"]),

            "suggested_language":
                "REQUIRES_LINGUISTIC_VERIFICATION",

            "suggestion_confidence":
                "UNVERIFIED",

            "suggestion_reason":
                "Regional-language meaning must be verified.",

            "suggested_temporality":
                "UNCERTAIN",

            "clinical_meaning_verified":
                "PENDING",

            "concept_correct":
                "PENDING",

            "review_decision":
                "PENDING",

            "review_notes":
                "Do not approve without linguistic verification."

        })

    return pd.Series({

        "suggested_canonical_phrase": "",

        "suggested_concept":
            str(row["proposed_concept"]),

        "suggested_language":
            "REQUIRES_REVIEW",

        "suggestion_confidence":
            "UNVERIFIED",

        "suggestion_reason":
            "No automatic annotation rule available.",

        "suggested_temporality":
            "UNCERTAIN",

        "clinical_meaning_verified":
            "PENDING",

        "concept_correct":
            "PENDING",

        "review_decision":
            "PENDING",

        "review_notes":
            "Manual verification required."

    })


# =====================================================
# 5. LOAD DATASET
# =====================================================

print("Loading annotation dataset...")

df = pd.read_csv(
    INPUT_FILE,
    encoding="utf-8-sig"
)

print("Candidate records:", len(df))


# =====================================================
# 6. GENERATE SUGGESTIONS
# =====================================================

suggestions = df.apply(
    annotate,
    axis=1
)

# Remove original columns that will be replaced
# by the newly generated annotation suggestions.
df = df.drop(
    columns=[
        column
        for column in suggestions.columns
        if column in df.columns
    ]
)

result = pd.concat(
    [df, suggestions],
    axis=1
)


# =====================================================
# 7. SAVE SEPARATE OUTPUT
# =====================================================

result.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)


# =====================================================
# 8. SUMMARY
# =====================================================

print("\n========== ANNOTATION SUGGESTIONS ==========")

print(
    result["suggestion_confidence"]
    .value_counts()
    .to_string()
)

print("\nLanguage distribution:")

print(
    result["suggested_language"]
    .value_counts()
    .to_string()
)

print("\nSuggested concepts:")

print(
    result["suggested_concept"]
    .value_counts()
    .to_string()
)

print("\nReview decisions:")

print(
    result["review_decision"]
    .value_counts()
    .to_string()
)

print("\nSaved:")
print(OUTPUT_FILE)

print(
    "\nIMPORTANT: Suggestions are provisional. "
    "No candidate was automatically approved."
)
