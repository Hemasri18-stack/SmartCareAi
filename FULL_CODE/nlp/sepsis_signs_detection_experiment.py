
import re
import unicodedata
from pathlib import Path

import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(r"E:\smartcare\H1_OPD_Triage_Assistant")

INPUT_PATH = (
    ROOT / "FULL_CODE" / "nlp" / "reports"
    / "sepsis_signs_examples.csv"
)

REPORT_DIR = ROOT / "FULL_CODE" / "nlp" / "reports"

RESULTS_PATH = REPORT_DIR / "sepsis_detection_results.csv"
SUMMARY_PATH = REPORT_DIR / "sepsis_detection_summary.csv"
UNMATCHED_PATH = REPORT_DIR / "sepsis_unmatched_complaints.csv"


# ============================================================
# 2. CONCEPT VOCABULARY
# ============================================================

CONCEPTS = {

    "fever": [
        "bukhar",
        "bukhaar",
        "jor",
        "jor ache",
        "fever",
        "high temperature",
        "mild temperature",
        "temperature",
        "body hot",
        "bldy hot",
        "badan garam",
        "body garam",
        "body mein garmi",
        "बुखार",
        "ज्वर",
    ],

    "reduced_urine_output": [
        "peshab bahut kam",
        "peshab bhot kam",
        "peshab kam",
        "peshab nahi kiya",
        "peshab nahin kiya",
        "no urine",
        "no urine since morning",
        "very little urine",
        "passing very little urine",
        "reduced urine",
        "urine output low",
        "proshrab kom hochhe",
    ],

    "altered_mental_status": [
        "ajeeb baatein",
        "ajeeb batein",
        "bahki bahki baatein",
        "talking irrelevant",
        "irrelevant talking",
        "confused",
        "not recognising anyone",
        "kisi ko pehchaan nahi raha",
        "kisi ko pehchan nahi rahi",
        "drowsy",
        "neend mein hai",
        "bulane par halka jawab",
        "हल्का जवाब",
    ],

    "circulatory_or_peripheral_signs": [
        "hands and feet cold",
        "hand and feet cold",
        "haath pair thande",
        "haath pair thande pad gaye",
        "haath pair thannde",
        "cold extremities",
        "cold clammy skin",
        "body becoming cold",
        "badan thanda pad raha",
        "body thanda",
        "cold hands",
        "cold feet",
        "sweating",
        "sweat",
    ],

    "respiratory_difficulty": [
        "breathing problem",
        "breathing difficulty",
        "difficulty breathing",
        "saans lene mein taklif",
        "saans lene mein dikkat",
        "saans phool rahi hai",
        "breathlessness",
        "shortness of breath",
    ],

    "chemotherapy_associated_fever_context": [
        "on chemotherapy",
        "cheotherapy",
        "chemo",
        "chemotherapy for cancer",
        "cancer ki chemo chal rahi hai",
        "cancer ka ilaaj chal raha hai chemo",
        "cancer treatment",
    ],

    "generalised_weakness_or_fatigue": [
        "weakness",
        "weak",
        "kamzori",
        "thakan",
        "tiredness",
        "no energy",
        "body mein jaan nahi",
        "body meinnn jaan nahi",
        "body mein jaan nhi",
        "body mein jaan nahi hai",
        "durbol lagchhe",
    ],

    "vomiting": [
        "vomiting",
        "vomit",
        "ulti",
        "ultee",
        "ulti ho rahi",
        "ulti ho jaati hai",
        "baar baar ulti",
        "jo bhi khaye ulti",
        "vomiting again and again",
        "vomiting everything",
    ],
}


# ============================================================
# 3. TEXT NORMALISATION
# ============================================================

def normalize_text(text):

    if pd.isna(text):
        return ""

    text = unicodedata.normalize("NFKC", str(text))

    text = text.casefold()

    # Preserve Unicode letters, numbers and whitespace.
    # Replace punctuation and symbols with spaces.
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)

    text = re.sub(r"\s+", " ", text).strip()

    return text


# ============================================================
# 4. PHRASE MATCHING
# ============================================================

def detect_concept(text, phrases):

    normalized_text = normalize_text(text)

    matched_phrases = []

    for phrase in phrases:

        normalized_phrase = normalize_text(phrase)

        if not normalized_phrase:
            continue

        pattern = (
            r"(?<!\w)"
            + re.escape(normalized_phrase)
            + r"(?!\w)"
        )

        if re.search(pattern, normalized_text):

            matched_phrases.append(phrase)

    return matched_phrases


# ============================================================
# 5. LOAD DATA
# ============================================================

print("Loading sepsis examples...")

df = pd.read_csv(INPUT_PATH)

required_columns = [
    "visit_id",
    "chief_complaint",
    "red_flags",
    "triage_level",
]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

print("Records:", len(df))


# ============================================================
# 6. DETECT CONCEPTS
# ============================================================

print("\nDetecting sepsis-related concepts...")

for concept, phrases in CONCEPTS.items():

    df[f"{concept}_matches"] = df[
        "chief_complaint"
    ].apply(
        lambda text: detect_concept(text, phrases)
    )

    df[concept] = df[
        f"{concept}_matches"
    ].apply(
        lambda matches: int(len(matches) > 0)
    )


# ============================================================
# 7. MULTI-CONCEPT ANALYSIS
# ============================================================

concept_columns = list(CONCEPTS.keys())

df["detected_concept_count"] = df[
    concept_columns
].sum(axis=1)

df["any_concept_detected"] = (
    df["detected_concept_count"] > 0
).astype(int)


# ============================================================
# 8. CONCEPT SUMMARY
# ============================================================

summary_rows = []

for concept in concept_columns:

    count = int(df[concept].sum())

    percentage = (
        count / len(df) * 100
        if len(df) > 0 else 0
    )

    summary_rows.append({
        "concept": concept,
        "matched_records": count,
        "total_records": len(df),
        "coverage_percentage": round(
            percentage, 2
        ),
    })

summary = pd.DataFrame(summary_rows)


# ============================================================
# 9. MULTI-LABEL DISTRIBUTION
# ============================================================

distribution = (
    df["detected_concept_count"]
    .value_counts()
    .sort_index()
)

any_detected = int(
    df["any_concept_detected"].sum()
)

unmatched_count = len(df) - any_detected


# ============================================================
# 10. UNMATCHED COMPLAINTS
# ============================================================

unmatched = df[
    df["any_concept_detected"] == 0
][
    [
        "visit_id",
        "chief_complaint",
        "red_flags",
        "triage_level",
    ]
]


# ============================================================
# 11. SAVE REPORTS
# ============================================================

REPORT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

df.to_csv(
    RESULTS_PATH,
    index=False
)

summary.to_csv(
    SUMMARY_PATH,
    index=False
)

unmatched.to_csv(
    UNMATCHED_PATH,
    index=False
)


# ============================================================
# 12. DISPLAY RESULTS
# ============================================================

print("\n========== CONCEPT DETECTION SUMMARY ==========")

print(summary.to_string(index=False))

print("\n========== MULTI-CONCEPT DISTRIBUTION ==========")

print(distribution.to_string())

print(
    "\nRecords with at least one concept:",
    any_detected
)

print(
    "Records with no concept detected:",
    unmatched_count
)

print("\n========== UNMATCHED COMPLAINTS ==========")

for i, row in unmatched.reset_index(drop=True).iterrows():

    print(f"\n{i + 1}. {row['visit_id']}")

    print("Complaint:", row["chief_complaint"])

    print("Red flags:", row["red_flags"])


print("\n========== FILES SAVED ==========")

print(RESULTS_PATH)
print(SUMMARY_PATH)
print(UNMATCHED_PATH)

print(
    "\nNOTE: These percentages represent phrase-matching "
    "coverage on selected sepsis-labelled examples. "
    "They do not establish clinical accuracy, precision, "
    "recall, or independent generalisation."
)
