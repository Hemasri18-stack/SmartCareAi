
from pathlib import Path
import pandas as pd
import unicodedata
import re


# =====================================================
# 1. PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

MISSED_FILE = (
    REPORT_DIR / "altered_sensorium_vocabulary_missed.csv"
)

OUTPUT_FILE = (
    REPORT_DIR / "altered_sensorium_v2_annotation_dataset.csv"
)


# =====================================================
# 2. MANUALLY IDENTIFIED CANDIDATES
# =====================================================

CANDIDATES = [

    {
        "visit_id": "OPD-12JSLXCW",
        "phrase": "gyan nei",
        "concept": "unresponsive",
        "language_status": "Regional language verification",
        "candidate_type": "Transliterated expression"
    },

    {
        "visit_id": "OPD-1XJ7PJSX",
        "phrase": "होश नहीं है",
        "concept": "unresponsive",
        "language_status": "Hindi - verify",
        "candidate_type": "Devanagari expression"
    },

    {
        "visit_id": "OPD-5GHREUKW",
        "phrase": "nt fully awwake after fits",
        "concept": "reduced_response",
        "language_status": "English",
        "candidate_type": "Spelling variation"
    },

    {
        "visit_id": "OPD-6ZKP9NN8",
        "phrase": "बहकी बहकी बातें कर रही है",
        "concept": "confusion",
        "language_status": "Hindi",
        "candidate_type": "Devanagari expression"
    },

    {
        "visit_id": "OPD-A9BOAHUF",
        "phrase": "बहकी बहकी बातें कर रही है",
        "concept": "confusion",
        "language_status": "Hindi",
        "candidate_type": "Devanagari expression"
    },

    {
        "visit_id": "OPD-CD5ANDAO",
        "phrase": "बहकी बातें कर रहा है",
        "concept": "confusion",
        "language_status": "Hindi",
        "candidate_type": "Devanagari expression"
    },

    {
        "visit_id": "OPD-CM1GV3E9",
        "phrase": "mattuga undi",
        "concept": "drowsiness",
        "language_status": "Telugu - verify",
        "candidate_type": "Transliterated expression"
    },

    {
        "visit_id": "OPD-G021PG0H",
        "phrase": "mayakkamaa irukku",
        "concept": "drowsiness",
        "language_status": "Tamil - verify",
        "candidate_type": "Transliterated expression"
    },

    {
        "visit_id": "OPD-G9I3F2S5",
        "phrase": "shuddh nahi",
        "concept": "unresponsive",
        "language_status": "Marathi - verify",
        "candidate_type": "Transliterated expression"
    },

    {
        "visit_id": "OPD-NY81T8CC",
        "phrase": "unresponsive",
        "concept": "unresponsive",
        "language_status": "English",
        "candidate_type": "Clinical expression"
    },

    {
        "visit_id": "OPD-NY81T8CC",
        "phrase": "nt opening eys",
        "concept": "unresponsive",
        "language_status": "English",
        "candidate_type": "Spelling variation"
    },

    {
        "visit_id": "OPD-OPMXLJJQ",
        "phrase": "spruha ledu",
        "concept": "unresponsive",
        "language_status": "Telugu - verify",
        "candidate_type": "Transliterated expression"
    },

    {
        "visit_id": "OPD-QOTFHYPJ",
        "phrase": "unresponsive",
        "concept": "unresponsive",
        "language_status": "English",
        "candidate_type": "Clinical expression"
    },

    {
        "visit_id": "OPD-QOTFHYPJ",
        "phrase": "not opning eyes",
        "concept": "unresponsive",
        "language_status": "English",
        "candidate_type": "Spelling variation"
    },

    {
        "visit_id": "OPD-RGV5W3P6",
        "phrase": "neend min hai",
        "concept": "drowsiness",
        "language_status": "Hindi transliteration - verify",
        "candidate_type": "Spelling variation"
    },

    {
        "visit_id": "OPD-YTGQPFJT",
        "phrase": "not fuully awake after fiits",
        "concept": "reduced_response",
        "language_status": "English",
        "candidate_type": "Spelling variation"
    }
]


# =====================================================
# 3. NORMALIZATION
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
# 4. LOAD ORIGINAL MISSED CASES
# =====================================================

print("Loading missed cases...")

missed = pd.read_csv(
    MISSED_FILE,
    encoding="utf-8-sig"
)

if missed["visit_id"].duplicated().any():
    raise ValueError("Duplicate visit IDs in source file.")

source = missed.set_index("visit_id")


# =====================================================
# 5. BUILD ANNOTATION DATASET
# =====================================================

rows = []

for item in CANDIDATES:

    visit_id = item["visit_id"]

    if visit_id not in source.index:
        raise ValueError(
            f"Visit ID not found: {visit_id}"
        )

    original = source.loc[visit_id]

    expected_concept = str(
        original["expected_concept"]
    ).strip()

    if expected_concept != item["concept"]:
        raise ValueError(
            f"Concept mismatch for {visit_id}: "
            f"{expected_concept} vs {item['concept']}"
        )

    complaint = str(original["chief_complaint"])

    normalized_complaint = normalize_text(complaint)
    normalized_phrase = normalize_text(item["phrase"])

    phrase_found = (
        f" {normalized_phrase} "
        in f" {normalized_complaint} "
    )

    if not phrase_found:
        raise ValueError(
            f"Candidate phrase not found in complaint: "
            f"{visit_id} - {item['phrase']}"
        )

    rows.append({

        "visit_id": visit_id,

        "original_complaint": complaint,

        "candidate_phrase": item["phrase"],

        "proposed_concept": item["concept"],

        "language_status": item["language_status"],

        "candidate_type": item["candidate_type"],

        "temporality": "PENDING",

        "clinical_meaning_verified": "PENDING",

        "concept_correct": "PENDING",

        "review_decision": "PENDING",

        "approved_phrase": "",

        "approved_concept": "",

        "review_notes": ""

    })


# =====================================================
# 6. SAVE
# =====================================================

result = pd.DataFrame(rows)

result.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)


# =====================================================
# 7. SUMMARY
# =====================================================

print("\n========== ANNOTATION DATASET ==========")

print("Source missed cases:", len(missed))
print("Candidate phrase records:", len(result))

print("\nConcept distribution:")

print(
    result["proposed_concept"]
    .value_counts()
    .to_string()
)

print("\nCandidate type distribution:")

print(
    result["candidate_type"]
    .value_counts()
    .to_string()
)

print("\nPhrase verification:")

print("All candidate phrases found in source complaints.")

print("\nSaved:")
print(OUTPUT_FILE)

print(
    "\nAll annotations remain PENDING. "
    "No expression has been automatically approved."
)
