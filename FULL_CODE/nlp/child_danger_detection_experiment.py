
from pathlib import Path
import pandas as pd
import re
import unicodedata


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

INPUT_FILE = REPORT_DIR / "child_danger_examples.csv"

OUTPUT_FILE = REPORT_DIR / "child_danger_detection_results.csv"

SUMMARY_FILE = REPORT_DIR / "child_danger_detection_summary.csv"


# ============================================================
# 2. TEXT NORMALIZATION
# ============================================================

def normalize_text(text):

    if pd.isna(text):
        return ""

    text = unicodedata.normalize(
        "NFKC", str(text)
    ).casefold()

    characters = []

    for char in text:

        category = unicodedata.category(char)

        if (
            category.startswith("L")
            or category.startswith("N")
            or category.startswith("M")
            or char.isspace()
        ):
            characters.append(char)
        else:
            characters.append(" ")

    text = "".join(characters)

    return re.sub(r"\s+", " ", text).strip()


# ============================================================
# 3. DANGER-SIGN VOCABULARY
# ============================================================

VOCABULARY = {

    # WHO-style general danger sign
    "unable_to_drink_or_breastfeed": [

        "not able to drink",
        "not able to drink or breastfeed",
        "not able to breastfeed",
        "unable to drink",
        "unable to breastfeed",
        "not drinking anything",
        "not drinking water",
        "not taking feeds",
        "not taking feed",
        "not taking feeds",
        "not taking feeding",
        "not taking feeds",
        "not feeding",
        "not taking breastfeeds",
        "not drinking",
        "not taking milk",

# Additional Hindi, Bengali and spelling variants

"nott taking feeds",
"nott able to drink",
"not taking feed",
"not drinking milk",
"pan bhi nahi pee",
"pan bhi nahi pee rahhi",
"paani nahi pi raha",
"paani nahi pi rahi",
"paani nahi pee rahhi",
"dudh nahi pi",
"dudh nahi pee",
"doodh khachhe na",
"paal khachhe na",
"দুধ খাচ্ছে না",
"কিছুই খাচ্ছে না",
"कुछ भी नहीं पी रहा",
"कुछ भी नहीं पी रही",
"दूध नहीं पी रहा",
"दूध नहीं पी रही",
"पानी नहीं पी रहा",
"पानी नहीं पी रही",

        "kuch bhi nahi pee",
        "kuch nahi pee",
        "paani nahi pee",
        "pani nahi pee",
        "paani bhi nahi pee",
        "doodh nahi pee",
        "maa ka doodh nahi pee",
        "feed nahi le",
        "feed nhi le",
        "paani bhi nahi pi",
        "doodh nahi pi",
        "pani bhi nahi pi",
        "pee nahi raha",
        "pee nahi rahi",
        "nahi pee raha",
        "nahi pee rahi",

        "thanni kudikkala",
        "paal kudikkala",
        "paal kudikkavillai",

        "কিছু খাচ্ছে না",
        "দুধ খাচ্ছে না",
    ],

    # WHO-style general danger sign
    "lethargy_or_reduced_consciousness": [

        "very dull and sleepy",
        "dull and sleepy",
        "sleepy since the fit",
        "sleepy since fit",
        "drowsy after that",
        "drowsy after fits",
        "not fully awake after fits",
        "not fully awake after fit",
        "not fully awake",
        "very sleepy",
        "excessively sleepy",
        "lethargic",
        "lethargy",
        "unconscious",
        "unresponsive",

        "bilkul sust",
        "sust padi",
        "sust pada",
        "sust pad",
        "neend mein hai",
        "neend me hai",
        "tab se neend",
        "ghumiye achhe",
        "ghumiye achhe",
        "mayakkamaa irukku",
        "mattuga undi",
        "mayakkam",
        "neend min hai",
        "susti",
        "behosh",
        "hosh nahi hai",

        "খুমিয়ে আছে",
        "ঘুমিয়ে আছে",
        "সুস্থ নেই",
    ],

    # Convulsions: current or recent
    "convulsions": [

        "fits",
        "fit attack",
        "seizure",
        "seizure attack",
        "convulsion",
        "convulsing",
        "jerking of hands",
        "jerking of legs",
        "jerking of hands and legs",

        "khichuni",
        "jhatke",
        "daura",
        "daure",
        "mirgi ka daura",
        "mirgi ka",
        "fit aaye",
        "fits aaye",
        "fits aaya",
        "fits vastunnayi",
        "valippu",
        "jhatke chal",

        "খিচুনি",
        "খিঁচুনি",
    ],

    # Supporting respiratory danger indicators
    "chest_indrawing": [

        "chest sucking in",
        "lower chest sucking in",
        "chest going in",
        "chest goes in",
        "chest going inside",
        "chest indrawing",
        "ribs going in",
        "lower chest indrawing",

        "chhati andar dhans",
        "pasli andar dhans",
        "pasliyan andar",
        "pasli bahut chal",
        "pasliyan andar",
        "nenju ulla pogu",
        "nenju ulla pogudhu",
        "buk bhetore dhuke",
        "buk bhetore dhuke jachhe",
    ],

    # Supporting dehydration indicators
    "dehydration_indicators": [

        "eyes sunken",
        "sunken eyes",
        "eyes are sunken",
        "eyes dhans",
        "aankhen dhans",
        "ankhen dhans",
        "aankh dhans",
        "peshab bahut kam",
        "peshab nahi kiya",
        "very little urine",
        "passing very little urine",
        "skin goes back very slowly",
        "slow skin pinch",
        "skin pinch",
        "skin goes back very slowly",
    ],

    # Contextual indicator only; not equivalent to
    # the WHO danger sign "vomits everything".
    "vomiting_present": [

        "vomiting",
        "vomit",
        "vomitings",
        "ulti",
        "ulti ho",
        "ulṭi",
        "vomiting everything",
    ]
}


# ============================================================
# 4. MATCHING FUNCTION
# ============================================================

def detect_concepts(complaint):

    text = normalize_text(complaint)

    output = {}

    for concept, phrases in VOCABULARY.items():

        matched_phrases = []

        for phrase in phrases:

            normalized_phrase = normalize_text(phrase)

            if normalized_phrase in text:

                if normalized_phrase not in matched_phrases:
                    matched_phrases.append(normalized_phrase)

        output[concept] = bool(matched_phrases)

        output[concept + "_evidence"] = "; ".join(
            matched_phrases
        )

    return output


# ============================================================
# 5. CONVULSION TEMPORALITY
# ============================================================

def classify_convulsion_temporality(complaint):

    text = normalize_text(complaint)

    active_indicators = [

        "fits going on",
        "convulsing now",
        "not stopping",
        "jhatke chal rahe",
        "jhatke chal rahe hain",
        "fits vastunnayi",
        "ippudu kuda fits",
        "ippudu fits",
    ]

    if any(
        normalize_text(phrase) in text
        for phrase in active_indicators
    ):
        return "possible_current"

    if detect_concepts(complaint)["convulsions"]:

        return "reported_recent_or_unspecified"

    return "not_detected"


# ============================================================
# 6. LOAD DATA
# ============================================================

print("Loading child danger-sign examples...")

data = pd.read_csv(
    INPUT_FILE,
    encoding="utf-8-sig"
)

print("Records:", len(data))

if data["visit_id"].duplicated().any():
    raise ValueError("Duplicate visit IDs detected.")


# ============================================================
# 7. DETECT CONCEPTS
# ============================================================

print("\nDetecting child danger-sign concepts...")

detected = data["chief_complaint"].apply(
    detect_concepts
)

detected_df = pd.DataFrame(
    detected.tolist(),
    index=data.index
)

result = data.copy()

for column in detected_df.columns:
    result[column] = detected_df[column]

result["convulsion_temporality"] = (
    result["chief_complaint"]
    .apply(classify_convulsion_temporality)
)

# Restrict the intended population check to age < 5.
result["age_under_5"] = (
    pd.to_numeric(result["age_years"], errors="coerce") < 5
)


# ============================================================
# 8. SUMMARY
# ============================================================

print("\n========== CONCEPT DETECTION SUMMARY ==========")

summary_rows = []

for concept in VOCABULARY:

    count = int(result[concept].sum())

    summary_rows.append({

        "concept": concept,
        "matched_records": count,
        "unmatched_records": len(result) - count,
        "coverage_percent": round(
            count / len(result) * 100, 2
        )
    })

    print(
        f"{concept}: {count}/{len(result)} "
        f"({count / len(result) * 100:.2f}%)"
    )

summary = pd.DataFrame(summary_rows)


# ============================================================
# 9. MULTI-LABEL ANALYSIS
# ============================================================

primary_concepts = [
    "unable_to_drink_or_breastfeed",
    "lethargy_or_reduced_consciousness",
    "convulsions",
]

result["detected_primary_concept_count"] = (
    result[primary_concepts].sum(axis=1)
)

print("\n========== MULTI-LABEL ANALYSIS ==========")

print(
    result["detected_primary_concept_count"]
    .value_counts()
    .sort_index()
    .to_string()
)

print(
    "\nRecords with at least one primary concept:",
    int(
        (result["detected_primary_concept_count"] > 0).sum()
    )
)

print(
    "Records with no primary concept detected:",
    int(
        (result["detected_primary_concept_count"] == 0).sum()
    )
)


# ============================================================
# 10. CONVULSION TEMPORALITY SUMMARY
# ============================================================

print("\n========== CONVULSION TEMPORALITY ==========")

print(
    result["convulsion_temporality"]
    .value_counts()
    .to_string()
)


# ============================================================
# 10A. UNMATCHED COMPLAINT ANALYSIS
# ============================================================

print("\n========== UNMATCHED COMPLAINTS ==========")

unmatched_mask = (
    result["detected_primary_concept_count"] == 0
)

unmatched = result.loc[
    unmatched_mask,
    [
        "visit_id",
        "age_years",
        "chief_complaint"
    ]
].copy()

print("Unmatched records:", len(unmatched))

for index, row in enumerate(
    unmatched.itertuples(index=False),
    start=1
):

    print(f"\n{index}. {row.visit_id}")
    print("Age:", row.age_years)
    print("Complaint:", row.chief_complaint)

UNMATCHED_FILE = (
    REPORT_DIR / "child_danger_unmatched_complaints.csv"
)

unmatched.to_csv(
    UNMATCHED_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("\nUnmatched records saved:", UNMATCHED_FILE)

# ============================================================
# 11. SAVE OUTPUTS
# ============================================================

result.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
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
    "\nNOTE: These are rule-based candidate detections. "
    "Coverage is not clinical accuracy or recall."
)
