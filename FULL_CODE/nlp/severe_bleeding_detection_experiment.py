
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
    / "severe_bleeding_examples.csv"
)

REPORT_DIR = ROOT / "FULL_CODE" / "nlp" / "reports"

RESULTS_PATH = REPORT_DIR / "severe_bleeding_detection_results.csv"
SUMMARY_PATH = REPORT_DIR / "severe_bleeding_detection_summary.csv"
UNMATCHED_PATH = REPORT_DIR / "severe_bleeding_unmatched_complaints.csv"


# ============================================================
# 2. CONCEPT VOCABULARY
# ============================================================

CONCEPTS = {

    "haematemesis": [
        "vomiting blood",

        "blood in vomit",
        "blood in vomiting",
        "vomit blood",
        "khoon ki ulti",
        "khoon ki vomti",
        "khoon ki ultee",
        "khoon ki uti",
        "raktam vaanthi",
        "raktam vanti",
        "rokto bomi",
        "rokto bomi hoyechhe",
        "रक्त की उल्टी",
        "खून की उल्टी",
        "खून की उलटी",
    ],

    "haemoptysis": [
        "blood coming with cough",
        "blood with cough",
        "khaansi ke saath bohot khoon aaya",
"khaansi ke saath bahut khoon aaya",
"coughing out lot of blood",
"coughing out a lot of blood",
        "coughing blood",
        "coughing out blood",
        "fresh blood coming with cough",
        "blood in cough",
        "khaansi ke saath khoon",
        "khansi ke sath khoon",
        "khansi mein bahut khoon",
        "khaansi ke saath bhot khoon",
        "munh se khoon aa raha",
        "irumalla nraya ratham",
        "காசலுடன் ரத்தம்",
        "खाँसी के साथ बहुत खून",
        "खांसी के साथ खून",
    ],

    "possible_melena": [
        "black stools",
        "black stool",
        "kaali tatti",
        "kali tatti",
        "latrine kaali aa rahi",
"latrine kali aa rahi",
"latrine kaali aa rahi hai",
        "kaali latrine",
        "kaali motion",
        "nalla motion",
        "nalla malam",
        "black motion",
        "black stool since last night",
    ],

    "uncontrolled_external_bleeding": [
        "bleeding a lot",
        "bleeding heavily",
        "bleeding not stopping",
        "bleeding is not stopping",
        "not stopping bleeding",
        "blood not stopping",
        "blood won't stop",
        "khoon ruk nahi raha",
        "khoon ruk nhi raha",
        "khoon ruk nahi rha",
        "khoon band nahi ho raha",
        "khoon band nhi ho raha",
        "bahut khoon beh raha hai",
        "bahut khoon beh raha",
        "khoon beh raha hai",
        "bahut bleeding",
        "रक्तस्राव नहीं रुक रहा",
        "खून रुक नहीं रहा",
    ],

    "dizziness_or_fainting": [
        "dizziness",
        "dizzy",
        "head spinning",
        "head is spinning",
        "chakkar aa raha hai",
        "chakkar aa rahe hain",
        "chakkar khake gir gaya",
        "chakkar aakar gir gaya",
        "kallu tirugutunnayi",
        "matha ghurchhe",
        "fainted",
        "fainting",
        "passed out",
        "collapsed",
        "gir gaya",
        "चक्कर आ रहे हैं",
        "चक्कर आ रहा है",
        "बेहोश",
    ],

    "generalised_weakness": [
        "no energy",
        "feeling weak",
        "feeling weakness",
        "weakness",
        "weak",
        "kamzori",
        "kamjori",
        "thakan",
        "tiredness",
        "no strength",
        "body mein jaan nahi",
        "शरीर में कमजोरी",
        "कमजोरी",
    ],
}


# ============================================================
# 3. NORMALISATION
# ============================================================

def normalize_text(text):

    if pd.isna(text):
        return ""

    text = unicodedata.normalize("NFKC", str(text))

    text = text.casefold()

    # Preserve Unicode letters and numbers.
    text = re.sub(
        r"[^\w\s]",
        " ",
        text,
        flags=re.UNICODE
    )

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

print("Loading severe-bleeding examples...")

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

print("\nDetecting bleeding-related concepts...")

for concept, phrases in CONCEPTS.items():

    match_column = f"{concept}_matches"

    df[match_column] = df[
        "chief_complaint"
    ].apply(
        lambda text: detect_concept(text, phrases)
    )

    df[concept] = df[
        match_column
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


# Count direct bleeding concepts separately.
direct_bleeding_concepts = [
    "haematemesis",
    "haemoptysis",
    "possible_melena",
    "uncontrolled_external_bleeding",
]

df["direct_bleeding_concept_count"] = df[
    direct_bleeding_concepts
].sum(axis=1)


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
# 9. MULTI-CONCEPT DISTRIBUTION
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

direct_detected = int(
    (df["direct_bleeding_concept_count"] > 0).sum()
)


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
    "Records with a direct bleeding concept:",
    direct_detected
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
    "\nNOTE: Matching percentages measure phrase coverage "
    "on selected positive-label examples. They do not "
    "establish clinical accuracy, precision, recall, "
    "or independent generalisation."
)
