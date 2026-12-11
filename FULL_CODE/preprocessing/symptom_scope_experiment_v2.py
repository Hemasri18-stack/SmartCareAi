
import re
import unicodedata
import pandas as pd
from pathlib import Path


# ============================================================
# 1. CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

FULL_CODE_DIR = PROJECT_ROOT / "FULL_CODE"

INPUT_PATH = (
    FULL_CODE_DIR
    / "preprocessing"
    / "reports"
    / "repeated_character_experiment.csv"
)

OUTPUT_DIR = (
    FULL_CODE_DIR
    / "preprocessing"
    / "reports"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_PATH = (
    OUTPUT_DIR / "symptom_scope_experiment_v2.csv"
)


# ============================================================
# 2. DIAGNOSTIC SYMPTOM VOCABULARY
# ============================================================

SYMPTOMS = {

    "fever": [
        "fever", "bukhar", "hararat",
        "temperature", "feevr"
    ],

    "breathing_difficulty": [
        "breathing difficulty",
        "shortness of breath",
        "difficulty breathing",
        "saans phool",
        "saans lene mein taklif",
        "saans lene mein dikkat",
        "shash nite koshto"
    ],

    "chest_pain": [
        "chest pain",
        "chest tightness",
        "seene mein dard",
        "seene mein jalan",
        "buke betha"
    ],

    "vomiting": [
        "vomiting",
        "ulti",
        "vomit",
        "ultee"
    ],

    "urine_reduction": [
        "very little urine",
        "peshab bahut kam",
        "urine kam",
        "proshrab kom",
        "peshab kam aa raha",
        "urine output reduced"
    ],

    "urine_retention": [
        "peshab ruk gaya",
        "peshab nahi aa raha",
        "unable to urinate",
        "urine retention"
    ],

    "abdominal_pain": [
        "abdominal pain",
        "stomach pain",
        "pet dard",
        "pet mein dard",
        "tummy pain",
        "pet mein tez dard"
    ],

    "diarrhoea": [
        "diarrhoea",
        "diarrhea",
        "loose motions",
        "loose stools",
        "dast",
        "patl dast"
    ],

    "weakness": [
        "weakness",
        "kamzori",
        "body mein jaan nahi",
        "body mein jaan nahi hai"
    ]
}


NEGATION_CUES = [
    "no",
    "not",
    "denies",
    "without",
    "nahi",
    "nhi"
]


# ============================================================
# 3. SYMPTOM PHRASE DETECTION
# ============================================================

def find_symptoms(text):

    found = []

    for symptom, phrases in SYMPTOMS.items():

        for phrase in phrases:

            pattern = (
                r"\b" + re.escape(phrase) + r"\b"
            )

            match = re.search(pattern, text)

            if match:

                found.append({

                    "symptom": symptom,

                    "matched_phrase": phrase,

                    "position": match.start()

                })

                break

    return found


# ============================================================
# 4. IMPROVED LOCAL NEGATION ANALYSIS
# ============================================================

# Split text into local clauses.
# This prevents a negation cue in a different clause
# from automatically being assigned to the symptom.

CLAUSE_BOUNDARIES = re.compile(
    r"[,;.!?]|\b(?:and|aur|aar|or|but|lekin|magar)\b"
)


def find_local_negation(text, position, phrase):

    phrase_end = position + len(phrase)

    # Obtain nearby context.
    preceding_text = text[
        max(0, position - 50):position
    ]

    following_text = text[
        phrase_end:phrase_end + 35
    ]

    # Keep the nearest clause before the symptom.
    preceding_parts = CLAUSE_BOUNDARIES.split(
        preceding_text
    )

    preceding_clause = preceding_parts[-1]

    # Keep the nearest clause after the symptom.
    following_parts = CLAUSE_BOUNDARIES.split(
        following_text
    )

    following_clause = following_parts[0]

    # Examine only nearby words.
    preceding_words = preceding_clause.split()

    following_words = following_clause.split()

    preceding_context = " ".join(
        preceding_words[-4:]
    )

    following_context = " ".join(
        following_words[:3]
    )

    # Search for negation immediately before the symptom.
    for cue in NEGATION_CUES:

        pattern = (
            r"\b" + re.escape(cue) + r"\b"
        )

        if re.search(pattern, preceding_context):

            return cue

    # Search for negation immediately after the symptom.
    for cue in NEGATION_CUES:

        pattern = (
            r"\b" + re.escape(cue) + r"\b"
        )

        if re.search(pattern, following_context):

            return cue

    return None


# ============================================================
# 5. NORMALIZATION VERIFICATION
# ============================================================

def recreate_normalized_complaint(value):

    if pd.isna(value):

        text = ""

    else:

        text = str(value)

    text = unicodedata.normalize(
        "NFKC",
        text
    )

    text = text.lower()

    text = re.sub(
        r"\s+",
        " ",
        text
    ).strip()

    text = re.sub(
        r"(.)\1{2,}",
        r"\1\1",
        text
    )

    return text


# Load original dataset.
original_df = pd.read_csv(
    PROJECT_ROOT / "data" / "intake_train.csv"
)

# Load processed dataset.
df = pd.read_csv(INPUT_PATH)


print("\nROW ALIGNMENT VERIFICATION")
print("=" * 60)

if len(original_df) != len(df):

    raise ValueError(
        "Original and processed datasets have different row counts."
    )


expected_complaints = (
    original_df["chief_complaint"]
    .apply(recreate_normalized_complaint)
)

actual_complaints = (
    df["complaint_reduced_repeats"]
    .fillna("")
    .astype(str)
    .str.strip()
)

mismatch_count = (
    expected_complaints != actual_complaints
).sum()

print("Total records:", len(original_df))

print("Mismatched complaints:", mismatch_count)

if mismatch_count == 0:

    print(
        "SUCCESS: Original and processed row order is consistent."
    )

else:

    raise ValueError(
        "Row alignment verification failed. "
        "Do not continue with symptom extraction."
    )


# ============================================================
# 6. PROCESS SYMPTOMS
# ============================================================

results = []

for idx, row in df.iterrows():

    visit_id = original_df.iloc[idx]["visit_id"]

    complaint = str(
        row["complaint_reduced_repeats"]
    ).lower()

    symptoms = find_symptoms(complaint)

    for item in symptoms:

        negation = find_local_negation(

            complaint,

            item["position"],

            item["matched_phrase"]

        )

        results.append({

            "visit_id": visit_id,

            "complaint": complaint,

            "symptom": item["symptom"],

            "matched_phrase": item["matched_phrase"],

            "negation_candidate": negation,

            "candidate_status": (

                "POSSIBLY_NEGATED"

                if negation

                else "NO_LOCAL_NEGATION_FOUND"

            )

        })


# ============================================================
# 7. SAVE SYMPTOM RESULTS
# ============================================================

result_df = pd.DataFrame(results)

result_df.to_csv(
    OUTPUT_PATH,
    index=False
)


# ============================================================
# 8. SYMPTOM FREQUENCY ANALYSIS
# ============================================================

print("\nSYMPTOM-LEVEL SCOPE EXPERIMENT V2")
print("=" * 60)

print("Total complaints:", len(df))

print(
    "Detected symptom mentions:",
    len(result_df)
)

if not result_df.empty:

    print("\nSYMPTOM FREQUENCIES")

    print(
        result_df["symptom"]
        .value_counts()
        .to_string()
    )

    print("\nNEGATION CANDIDATE COUNTS")

    print(
        result_df["candidate_status"]
        .value_counts()
        .to_string()
    )


# ============================================================
# 9. SYMPTOM COVERAGE SUMMARY
# ============================================================

print("\nSYMPTOM COVERAGE SUMMARY")
print("=" * 60)

if not result_df.empty:

    summary = (

        result_df.groupby("symptom")

        .agg(

            detected_mentions=(
                "symptom",
                "size"
            ),

            unique_visits=(
                "visit_id",
                "nunique"
            ),

            possible_negations=(

                "candidate_status",

                lambda x: (
                    x == "POSSIBLY_NEGATED"
                ).sum()

            )

        )

        .reset_index()

        .sort_values(
            "detected_mentions",
            ascending=False
        )

    )

    print(
        summary.to_string(index=False)
    )

    summary.to_csv(

        OUTPUT_DIR
        / "symptom_coverage_summary_v2.csv",

        index=False

    )

    print(
        "\nTotal unique visits with detected symptoms:",
        result_df["visit_id"].nunique()
    )

    print(
        "Total symptom categories:",
        result_df["symptom"].nunique()
    )


# ============================================================
# 10. INSPECT URINE REDUCTION NEGATION CASES
# ============================================================

print("\nURINE REDUCTION NEGATION INSPECTION")
print("=" * 60)

if not result_df.empty:

    urine_cases = result_df[
        result_df["symptom"] == "urine_reduction"
    ]

    if not urine_cases.empty:

        print(

            urine_cases[

                [
                    "complaint",
                    "matched_phrase",
                    "negation_candidate",
                    "candidate_status"

                ]

            ].to_string(index=False)

        )

    else:

        print("No urine-reduction cases detected.")


# ============================================================
# 11. COMPLETION
# ============================================================

print("\nEXPERIMENT COMPLETED")
print("=" * 60)

print("Saved symptom results:")
print(OUTPUT_PATH)

print(
    "Saved coverage summary:",
    OUTPUT_DIR / "symptom_coverage_summary_v2.csv"
)
