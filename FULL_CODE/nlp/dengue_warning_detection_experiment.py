
import re
import unicodedata
import pandas as pd
from pathlib import Path

# ============================================================
# 1. CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(r"E:\smartcare\H1_OPD_Triage_Assistant")

INPUT_PATH = (
    PROJECT_ROOT
    / "FULL_CODE"
    / "nlp"
    / "reports"
    / "dengue_warning_examples.csv"
)

REPORT_DIR = PROJECT_ROOT / "FULL_CODE" / "nlp" / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

RESULTS_PATH = REPORT_DIR / "dengue_detection_results.csv"
SUMMARY_PATH = REPORT_DIR / "dengue_detection_summary.csv"
UNMATCHED_PATH = REPORT_DIR / "dengue_unmatched_complaints.csv"


# ============================================================
# 2. INITIAL CONCEPT VOCABULARY
# ============================================================

VOCABULARY = {

    "fever": [
        "fever",
        "बुखार",
"ज्वर",
"बदन गरम",
        "bukhar",
        "jor",
        "jvaram",
        "taap",
        "temperature",
        "badan garam",
        "body hot",
        "high temperature",
        "gaa gorom",
    ],

    "gum_or_nose_bleeding": [
        "gums bleeding",
        "gums bleeding",
        "gum bleeding",
        "gums se bleeding",
        "gums se khoon",
        "masoodon se khoon",
        "masoodon se bleeding",
        "mawoodon se khoon",
        "masoodon se khoon aata",
        "naak se khoon",
        "nose bleeding",
        "nose bleeding",
        "nose se bleeding",
        "nose se khoon",
        "naaku nunchi raktam",
        "chigulla nunchi raktam",
        "maari theke rokto",
    ],

    "possible_gastrointestinal_bleeding": [
        "black stool",
        "black stools",
        "black motion",
        "nalla motion",
        "kaali tatti",
        "latrine kaali",
        "kaali latrine",
    ],

    "repeated_or_persistent_vomiting": [
        "baar baar ulti",
        "bar bar ulti",
        "baar baar vomiting",
        "बार बार उल्टी",
"बार बार उल्टी हो रही है",
"बार बार उल्टी हो जाती है",
"बार बार उल्टी हो रही",
        "repeated vomiting",
        "vomiting again and again",
        "vomiting everything",
        "vomitign everything",
        "jo bhi khaye ulti",
        "jo bhi khaye sab ulti",
        "jo bhi khaye ulti ho jaati",
        "kuch nahi tik raha",
        "sob bomi",
        "sob bomi hoye jachhe",
        "baar baar ulti ho rahi",
    ],

    "abdominal_pain": [
        "pet dard",
        "pet mein dard",
        "pet dukh raha",
        "stomach pain",
        "belly pain",
        "abdominal pain",
        "vayiru vali",
    ],

    "skin_rash": [
        "rashes",
        "rash",
        "red spots",
        "skin pe laal chakatte",
        "laal chakatte",
        "laal daane",
        "laal dag",
        "gaye lal dag",
        "skin pe laal daane",
    ],

    "circulatory_or_perfusion_concerns": [
        "haath pair thande",
        "haath pair thande pad gaye",
        "hands and feet cold",
        "hands and feet cold sweating",
        "cold clammy skin",
        "badan thanda pad raha",
        "body thanda pad raha",
        "peshab bahut kam",
        "urine very little",
    ],

    "generalised_body_pain_or_weakness": [
        "body pain",
        "body paining",
        "पूरे शरीर में दर्द",
"शरीर में दर्द",
"शरीर में कमजोरी",
"कमजोरी",
        "whole body paining",
        "badan dard",
        "shareer mein dard",
        "gaye byatha",
        "kamzori",
        "weakness",
        "no energy",
        "shareer mein jaan nahi",
        "body mein jaan nahi",
        "durbol lagchhe",
    ],
}


# ============================================================
# 3. TEXT NORMALIZATION
# ============================================================

def normalize_text(value):

    if pd.isna(value):
        return ""

    text = unicodedata.normalize("NFKC", str(value))
    text = text.casefold()

    # Replace punctuation with spaces.
    text = "".join(
        char if (
            unicodedata.category(char)[0] in ("L", "N", "M")
            or char.isspace()
        ) else " "
        for char in text
    )

    text = re.sub(r"\s+", " ", text).strip()

    return text


# ============================================================
# 4. PREPARE PHRASE MATCHERS
# ============================================================

def prepare_matchers(vocabulary):

    matchers = {}

    for concept, phrases in vocabulary.items():

        unique_phrases = sorted(
            set(normalize_text(p) for p in phrases),
            key=len,
            reverse=True
        )

        patterns = []

        for phrase in unique_phrases:

            if not phrase:
                continue

            pattern = re.compile(
                r"(?<!\w)" + re.escape(phrase) + r"(?!\w)"
            )

            patterns.append((phrase, pattern))

        matchers[concept] = patterns

    return matchers


MATCHERS = prepare_matchers(VOCABULARY)


# ============================================================
# 5. DETECT CONCEPTS
# ============================================================

def detect_concepts(complaint):

    text = normalize_text(complaint)

    detected = {}
    matched_phrases = {}

    for concept, patterns in MATCHERS.items():

        matches = []

        for phrase, pattern in patterns:

            if pattern.search(text):
                matches.append(phrase)

        detected[concept] = int(bool(matches))
        matched_phrases[concept] = "; ".join(matches)

    return detected, matched_phrases


# ============================================================
# 6. LOAD DATA
# ============================================================

print("Loading dengue-warning examples...")

df = pd.read_csv(INPUT_PATH)

print("Records:", len(df))

required_columns = [
    "visit_id",
    "chief_complaint",
    "red_flags"
]

for column in required_columns:
    if column not in df.columns:
        raise ValueError(
            f"Required column missing: {column}"
        )


# ============================================================
# 7. RUN DETECTION
# ============================================================

print("\nDetecting dengue-related concepts...")

concept_results = []
matched_results = []

for complaint in df["chief_complaint"]:

    detected, matched = detect_concepts(complaint)

    concept_results.append(detected)
    matched_results.append(matched)

concept_df = pd.DataFrame(concept_results)
matched_df = pd.DataFrame(matched_results)

results = pd.concat(
    [
        df.reset_index(drop=True),
        concept_df,
        matched_df.add_suffix("_matched_phrases")
    ],
    axis=1
)

concept_columns = list(VOCABULARY.keys())

results["detected_concept_count"] = (
    results[concept_columns].sum(axis=1)
)

results["any_concept_detected"] = (
    results["detected_concept_count"] > 0
).astype(int)


# ============================================================
# 8. CONCEPT SUMMARY
# ============================================================

summary_rows = []

print("\n========== CONCEPT DETECTION SUMMARY ==========")

for concept in concept_columns:

    count = int(results[concept].sum())
    percentage = count / len(results) * 100

    print(
        f"{concept}: {count}/{len(results)} "
        f"({percentage:.2f}%)"
    )

    summary_rows.append({
        "concept": concept,
        "detected_records": count,
        "total_records": len(results),
        "matching_percentage": round(percentage, 2)
    })


# ============================================================
# 9. MULTI-LABEL ANALYSIS
# ============================================================

print("\n========== MULTI-LABEL ANALYSIS ==========")

distribution = (
    results["detected_concept_count"]
    .value_counts()
    .sort_index()
)

print(distribution.to_string())

matched_count = int(
    results["any_concept_detected"].sum()
)

unmatched_count = len(results) - matched_count

print("\nRecords with at least one concept:", matched_count)
print("Records with no concept detected:", unmatched_count)


# ============================================================
# 10. UNMATCHED COMPLAINTS
# ============================================================

unmatched = results[
    results["any_concept_detected"] == 0
].copy()

print("\n========== UNMATCHED COMPLAINTS ==========")

for index, row in enumerate(
    unmatched.itertuples(index=False),
    start=1
):
    print(f"\n{index}. {row.visit_id}")
    print("Complaint:", row.chief_complaint)
    print("Red flags:", row.red_flags)


# ============================================================
# 11. SAVE REPORTS
# ============================================================

summary_df = pd.DataFrame(summary_rows)

summary_df.to_csv(SUMMARY_PATH, index=False)
results.to_csv(RESULTS_PATH, index=False, encoding="utf-8-sig")
unmatched.to_csv(UNMATCHED_PATH, index=False, encoding="utf-8-sig")

print("\n========== FILES SAVED ==========")
print(RESULTS_PATH)
print(SUMMARY_PATH)
print(UNMATCHED_PATH)

print(
    "\nNOTE: Matching percentages describe phrase coverage "
    "on these selected positive-label examples. "
    "They are not clinical accuracy, precision, or recall."
)
