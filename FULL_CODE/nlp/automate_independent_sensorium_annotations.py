
from pathlib import Path
import pandas as pd
import re
import unicodedata


# =====================================================
# 1. PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

INPUT_FILE = (
    REPORT_DIR /
    "independent_sensorium_review_candidates.csv"
)

OUTPUT_FILE = (
    REPORT_DIR /
    "independent_sensorium_automated_suggestions.csv"
)

SUMMARY_FILE = (
    REPORT_DIR /
    "independent_sensorium_automated_summary.csv"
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

    return re.sub(r"\s+", " ", text).strip()


# =====================================================
# 3. PROVISIONAL MULTILINGUAL RULES
# =====================================================

RULES = {

    "unresponsive": [
        "unresponsive",
        "unconscious",
        "not responding",
        "not responsive",
        "not opening eyes",
        "behosh",
        "hosh nahi hai",
        "gyan nei",
        "spruha ledu",
        "shuddh nahi",
        "होश नहीं है",
        "बेहोश",
        "होश में नहीं"
    ],

    "disorientation": [
        "not recognising family",
        "not recognizing family",
        "not recognising anyone",
        "not recognizing anyone",
        "kisi ko pehchaan nahi",
        "kisi ko pahchan nahi",
        "evarini gurthu pattatledu",
        "किसी को पहचान नहीं",
        "पहचान नहीं रहा"
    ],

    "confusion": [
        "confused",
        "confusion",
        "talking irrelevant",
        "irrelevant speech",
        "ulta seedha bol",
        "ajeeb baatein",
        "behki baatein",
        "behki behki baatein",
        "बहकी बातें",
        "बहकी बहकी बातें",
        "उल्टा सीधा बोल"
    ],

    "reduced_response": [
        "not fully awake",
        "not completely awake",
        "responds only when called",
        "answers when called",
        "slow to respond",
        "reduced response",
        "कम जवाब दे",
        "बुलाने पर जवाब"
    ],

    "drowsiness": [
        "drowsy",
        "very sleepy",
        "excessively sleepy",
        "difficult to keep awake",
        "drowsiness",
        "sust hai",
        "sust padi",
        "mattuga undi",
        "mayakkamaa irukku",
        "नींद में है",
        "बहुत सुस्त"
    ],

    "memory_disturbance": [
        "memory loss",
        "memory disturbance",
        "cannot remember",
        "cannot recall",
        "ab kuch yaad nahi",
        "kuch yaad nahi",
        "कुछ याद नहीं"
    ]
}


# =====================================================
# 4. DETECTION FUNCTION
# =====================================================

def find_matches(text):

    normalized = normalize_text(text)

    matches = []

    for concept, phrases in RULES.items():

        for phrase in phrases:

            phrase_normalized = normalize_text(phrase)

            pattern = (
                r"(?<!\w)"
                + re.escape(phrase_normalized)
                + r"(?!\w)"
            )

            match = re.search(pattern, normalized)

            if match:

                matches.append({
                    "concept": concept,
                    "phrase": phrase,
                    "position": match.start()
                })

                break

    return matches


# =====================================================
# 5. ASSIGN PROVISIONAL ANNOTATIONS
# =====================================================

def annotate_complaint(complaint):

    matches = find_matches(complaint)

    if not matches:

        return {
            "review_concept": "uncertain",
            "review_temporality": "uncertain",
            "evidence_phrase": "",
            "review_confidence": "low",
            "review_notes": (
                "No recognised expression found. "
                "Absence of a keyword does not establish "
                "absence of altered sensorium."
            ),
            "matched_concepts": "",
            "matched_phrases": "",
            "annotation_source": "automated_rule_suggestion",
            "review_status": "not_human_verified"
        }

    concepts = sorted({
        match["concept"] for match in matches
    })

    # Multiple concepts require review.
    if len(concepts) > 1:

        selected_concept = "uncertain"
        confidence = "low"

        notes = (
            "Multiple concept rules matched. "
            "Human adjudication is required."
        )

    else:

        selected_concept = concepts[0]

        # Confidence indicates rule specificity,
        # not clinical certainty.
        direct_terms = {
            "unresponsive",
            "unconscious",
            "not responding",
            "confused",
            "drowsy"
        }

        matched_phrases = {
            match["phrase"] for match in matches
        }

        if matched_phrases.intersection(direct_terms):
            confidence = "medium"
        else:
            confidence = "low"

        notes = (
            "Provisional keyword match. "
            "Clinical interpretation is not verified."
        )

    first_match = matches[0]

    return {
        "review_concept": selected_concept,
        "review_temporality": "uncertain",
        "evidence_phrase": first_match["phrase"],
        "review_confidence": confidence,
        "review_notes": notes,
        "matched_concepts": ";".join(concepts),
        "matched_phrases": ";".join(
            match["phrase"] for match in matches
        ),
        "annotation_source": "automated_rule_suggestion",
        "review_status": "not_human_verified"
    }


# =====================================================
# 6. LOAD CANDIDATE DATA
# =====================================================

print("Loading independent candidate dataset...")

data = pd.read_csv(
    INPUT_FILE,
    encoding="utf-8-sig"
)

print("Records:", len(data))

if data["visit_id"].duplicated().any():
    raise ValueError("Duplicate visit IDs found.")

if data["chief_complaint"].isna().any():
    print("Warning: Missing complaints detected.")



# =====================================================
# 7. GENERATE ANNOTATIONS
# =====================================================

print("\nGenerating provisional annotations...")

suggestions = data["chief_complaint"].fillna("").apply(
    annotate_complaint
)

suggestions_df = pd.DataFrame(
    suggestions.tolist(),
    index=data.index
)

# Start with original dataset.
result = data.copy()

# Overwrite existing review columns instead of
# creating duplicate column names.
for column in suggestions_df.columns:
    result[column] = suggestions_df[column]

# Verify column names are unique.
if not result.columns.is_unique:
    raise ValueError("Duplicate columns detected.")

print("Annotation generation completed.")



# =====================================================
# 8. GENERATE SUMMARY
# =====================================================

print("\n========== ANNOTATION SUMMARY ==========")

print("Total records:", len(result))

print("\nConcept distribution:")

print(
    result["review_concept"]
    .value_counts()
    .to_string()
)

print("\nConfidence distribution:")

print(
    result["review_confidence"]
    .value_counts()
    .to_string()
)

print("\nReview status:")

print(
    result["review_status"]
    .value_counts()
    .to_string()
)


# =====================================================
# 9. DETECTION COVERAGE AUDIT
# =====================================================

print("\n========== DETECTION COVERAGE AUDIT ==========")

matched = result["matched_phrases"].fillna("").ne("")

print("Total records:", len(result))
print("Matched records:", matched.sum())
print("Unmatched records:", (~matched).sum())
print(
    "Non-empty complaints:",
    result["chief_complaint"].fillna("").str.strip().ne("").sum()
)

print("\nSample complaints for vocabulary analysis:")

for _, row in result.loc[
    ~matched, ["visit_id", "chief_complaint"]
].head(25).iterrows():

    print("\nVisit:", row["visit_id"])
    print("Complaint:", row["chief_complaint"])


# =====================================================
# 10. SAVE RESULTS
# =====================================================

result.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

summary = (
    result["review_concept"]
    .value_counts(dropna=False)
    .rename_axis("review_concept")
    .reset_index(name="record_count")
)

summary.to_csv(
    SUMMARY_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("\n========== FILES SAVED ==========")

print(OUTPUT_FILE)
print(SUMMARY_FILE)

print(
    "\nIMPORTANT: These are machine-generated "
    "suggestions, not verified reference labels."
)
