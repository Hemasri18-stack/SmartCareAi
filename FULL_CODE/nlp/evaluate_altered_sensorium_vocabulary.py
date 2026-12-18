
from pathlib import Path
import re
import unicodedata
import pandas as pd


# --------------------------------------------------
# 1. PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent.parent

VOCAB_PATH = (
    BASE_DIR / "reports" /
    "altered_sensorium_vocabulary_v1.csv"
)

EXAMPLES_PATH = (
    BASE_DIR / "reports" /
    "altered_sensorium_manual_review.csv"
)

REPORT_DIR = BASE_DIR / "reports"

RECORD_REPORT = (
    REPORT_DIR /
    "altered_sensorium_vocabulary_detection.csv"
)

SUMMARY_REPORT = (
    REPORT_DIR /
    "altered_sensorium_vocabulary_detection_summary.csv"
)

MISSED_REPORT = (
    REPORT_DIR /
    "altered_sensorium_vocabulary_missed.csv"
)


# --------------------------------------------------
# 2. TEXT NORMALIZATION
# --------------------------------------------------

def normalize_text(text):

    if pd.isna(text):
        return ""

    text = unicodedata.normalize("NFKC", str(text))
    text = text.casefold()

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


# --------------------------------------------------
# 3. LOAD FILES
# --------------------------------------------------

print("Loading vocabulary...")
vocab = pd.read_csv(VOCAB_PATH, encoding="utf-8-sig")

print("Loading original examples...")
examples = pd.read_csv(
    EXAMPLES_PATH,
    encoding="utf-8-sig"
)

required_vocab = [
    "phrase",
    "clinical_concept"
]

required_examples = [
    "visit_id",
    "chief_complaint",
    "clinical_concept"
]

for column in required_vocab:
    if column not in vocab.columns:
        raise ValueError(
            f"Missing vocabulary column: {column}"
        )

for column in required_examples:
    if column not in examples.columns:
        raise ValueError(
            f"Missing example column: {column}"
        )


# --------------------------------------------------
# 4. NORMALIZE VOCABULARY
# --------------------------------------------------

vocab["normalized_phrase"] = (
    vocab["phrase"].apply(normalize_text)
)

vocab = vocab.drop_duplicates(
    subset=["normalized_phrase", "clinical_concept"]
)

print("Unique vocabulary expressions:", len(vocab))
print("Original examples:", len(examples))


# --------------------------------------------------
# 5. PREPARE VOCABULARY GROUPS
# --------------------------------------------------

vocabulary_entries = []

for _, row in vocab.iterrows():

    phrase = row["normalized_phrase"]
    concept = row["clinical_concept"]

    if phrase:
        vocabulary_entries.append((phrase, concept))


# --------------------------------------------------
# 6. DETECT EXPRESSIONS
# --------------------------------------------------

def detect_concepts(complaint):

    text = normalize_text(complaint)

    matched_phrases = []
    matched_concepts = set()

    padded_text = f" {text} "

    for phrase, concept in vocabulary_entries:

        padded_phrase = f" {phrase} "

        if padded_phrase in padded_text:

            matched_phrases.append(phrase)
            matched_concepts.add(concept)

    return (
        matched_phrases,
        sorted(matched_concepts)
    )


# --------------------------------------------------
# 7. EVALUATE EACH EXAMPLE
# --------------------------------------------------

results = []

for _, row in examples.iterrows():

    complaint = row["chief_complaint"]

    expected = str(
        row["clinical_concept"]
    ).strip()

    matched_phrases, matched_concepts = (
        detect_concepts(complaint)
    )

    detected = expected in matched_concepts

    results.append({

        "visit_id": row["visit_id"],

        "chief_complaint": complaint,

        "expected_concept": expected,

        "matched_phrases": "; ".join(
            matched_phrases
        ),

        "detected_concepts": "; ".join(
            matched_concepts
        ),

        "number_of_matched_phrases": len(
            matched_phrases
        ),

        "number_of_detected_concepts": len(
            matched_concepts
        ),

        "expected_concept_detected": detected,

        "any_vocabulary_match": (
            len(matched_phrases) > 0
        )
    })


results_df = pd.DataFrame(results)


# --------------------------------------------------
# 8. CONCEPT-WISE SUMMARY
# --------------------------------------------------

summary = (
    results_df.groupby("expected_concept")
    .agg(
        total_examples=("visit_id", "count"),

        detected_examples=(
            "expected_concept_detected",
            "sum"
        ),

        vocabulary_matches=(
            "any_vocabulary_match",
            "sum"
        )
    )
    .reset_index()
)

summary["missed_examples"] = (
    summary["total_examples"]
    - summary["detected_examples"]
)

summary["concept_detection_rate"] = (
    summary["detected_examples"]
    / summary["total_examples"]
)


# --------------------------------------------------
# 9. OVERALL SUMMARY
# --------------------------------------------------

total = len(results_df)

detected = int(
    results_df["expected_concept_detected"].sum()
)

matched = int(
    results_df["any_vocabulary_match"].sum()
)

multiple_concepts = int(
    (results_df["number_of_detected_concepts"] > 1).sum()
)

print("\n========== OVERALL RESULTS ==========")

print("Total examples:", total)
print("Expected concepts detected:", detected)
print("Expected concepts missed:", total - detected)

print(
    "Concept detection coverage:",
    round(detected / total * 100, 2),
    "%"
)

print("Examples with any vocabulary match:", matched)

print(
    "Examples with multiple detected concepts:",
    multiple_concepts
)


# --------------------------------------------------
# 10. SAVE REPORTS
# --------------------------------------------------

results_df.to_csv(
    RECORD_REPORT,
    index=False,
    encoding="utf-8-sig"
)

summary.to_csv(
    SUMMARY_REPORT,
    index=False,
    encoding="utf-8-sig"
)

missed = results_df[
    ~results_df["expected_concept_detected"]
].copy()

missed.to_csv(
    MISSED_REPORT,
    index=False,
    encoding="utf-8-sig"
)


# --------------------------------------------------
# 11. DISPLAY CONCEPT RESULTS
# --------------------------------------------------

print("\n========== CONCEPT-WISE RESULTS ==========")

print(
    summary.to_string(index=False)
)

print("\n========== MISSED EXAMPLES ==========")

print(
    missed[
        [
            "visit_id",
            "expected_concept",
            "chief_complaint"
        ]
    ].to_string(index=False)
)

print("\nReports saved:")
print(RECORD_REPORT)
print(SUMMARY_REPORT)
print(MISSED_REPORT)
