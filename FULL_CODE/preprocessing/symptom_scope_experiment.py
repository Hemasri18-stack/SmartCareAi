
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

OUTPUT_PATH = OUTPUT_DIR / "symptom_scope_experiment.csv"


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
    "no", "not", "denies", "without",
    "nahi", "nhi"
]


# ============================================================
# 3. SYMPTOM PHRASE DETECTION
# ============================================================

def find_symptoms(text):

    found = []

    for symptom, phrases in SYMPTOMS.items():

        for phrase in phrases:

            pattern = r"\b" + re.escape(phrase) + r"\b"

            if re.search(pattern, text):

                found.append({
                    "symptom": symptom,
                    "matched_phrase": phrase,
                    "position": text.find(phrase)
                })

                break

    return found


# ============================================================
# 4. LOCAL NEGATION CUE DETECTION
# ============================================================

def find_local_negation(text, position):

    # Examine a limited window immediately before
    # the detected symptom phrase.

    preceding_text = text[max(0, position - 35):position]

    for cue in NEGATION_CUES:

        pattern = r"\b" + re.escape(cue) + r"\b"

        if re.search(pattern, preceding_text):

            return cue

    return None



# ============================================================
# 5. PROCESS DATASET
# ============================================================

# Load original training data to obtain visit identifiers.
original_df = pd.read_csv(
    PROJECT_ROOT / "data" / "intake_train.csv"
)
# Load normalized complaint data.
df = pd.read_csv(INPUT_PATH)

# Verify matching row counts.
if len(original_df) != len(df):
    raise ValueError(
        "Original and normalized datasets have different row counts."
    )
# Verify that the normalized complaints correspond
# to the original records in exactly the same order.

def recreate_normalized_complaint(value):

    if pd.isna(value):
        text = ""
    else:
        text = str(value)

    text = unicodedata.normalize("NFKC", text)
    text = text.lower()
    text = re.sub(r"\s+", " ", text).strip()

    text = re.sub(r"(.)\1{2,}", r"\1\1", text)

    return text


expected_complaints = original_df["chief_complaint"].apply(
    recreate_normalized_complaint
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

print("\nROW ALIGNMENT VERIFICATION")
print("=" * 55)
print("Total records:", len(original_df))
print("Mismatched complaints:", mismatch_count)

if mismatch_count == 0:
    print("SUCCESS: Original and processed row order is consistent.")
else:
    print("WARNING: Row alignment could not be verified.")

    mismatch_indices = (
        expected_complaints != actual_complaints
    )

    print("\nMismatch examples:")
    for idx in original_df.index[mismatch_indices][:10]:
        print("Row:", idx)
        print("Expected:", expected_complaints.iloc[idx])
        print("Actual:", actual_complaints.iloc[idx])

# Load normalized complaint data.
df = pd.read_csv(INPUT_PATH)

# Verify that both datasets have the same number of rows.
if len(original_df) != len(df):
    raise ValueError(
        "Original and normalized datasets have different row counts."
    )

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
            item["position"]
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
# 6. SAVE AND SUMMARISE
# ============================================================

result_df = pd.DataFrame(results)

result_df.to_csv(OUTPUT_PATH, index=False)

print("\nSYMPTOM-LEVEL SCOPE EXPERIMENT")
print("=" * 55)

print("Total complaints:", len(df))
print("Detected symptom mentions:", len(result_df))

if not result_df.empty:

    print("\nSymptom frequencies:")
    print(result_df["symptom"].value_counts())

    print("\nCandidate negation counts:")
    print(result_df["candidate_status"].value_counts())

    print("\nExample results:")
    print(
        result_df[
            [
                "complaint",
                "symptom",
                "negation_candidate",
                "candidate_status"
            ]
        ].head(20).to_string(index=False)
    )

# ============================================================
# 7. SYMPTOM COVERAGE SUMMARY
# ============================================================

print("\nSYMPTOM COVERAGE")
print("=" * 55)

if not result_df.empty:

    summary = (
        result_df.groupby("symptom")
        .agg(
            detected_mentions=("symptom", "size"),
            unique_visits=("visit_id", "nunique"),
            possible_negations=(
                "candidate_status",
                lambda x: (x == "POSSIBLY_NEGATED").sum()
            )
        )
        .reset_index()
        .sort_values(
            "detected_mentions",
            ascending=False
        )
    )

    print(summary.to_string(index=False))

    summary.to_csv(
        OUTPUT_DIR / "symptom_coverage_summary.csv",
        index=False
    )

    print("Total unique visits with detected symptoms:",
      result_df["visit_id"].nunique())

    print("Total symptom categories:",
          result_df["symptom"].nunique())

print("\nSaved:", OUTPUT_PATH)
