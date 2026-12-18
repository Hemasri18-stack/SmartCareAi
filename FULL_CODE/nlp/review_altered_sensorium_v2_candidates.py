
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
    REPORT_DIR / "altered_sensorium_v2_candidates.csv"
)

OUTPUT_FILE = (
    REPORT_DIR / "altered_sensorium_v2_review_results.csv"
)


# =====================================================
# 2. NORMALIZATION
# =====================================================

def normalize_text(text):

    text = unicodedata.normalize(
        "NFKC", str(text)
    ).casefold()

    text = re.sub(r"\s+", " ", text)

    return text.strip()


# =====================================================
# 3. CONCEPT-SPECIFIC EVIDENCE PATTERNS
# =====================================================

PATTERNS = {

    "unresponsive": [
        r"\bgyan nei\b",
        r"\bshuddh nahi\b",
        r"\bspruha ledu\b",
        r"\bunresponsive\b",
        r"\bnot responding\b",
        r"\bnot opening eyes\b",
        r"\bnot opning eyes\b",
        r"\bnot opning eys\b",
        r"होश नहीं है",
        r"होश नही है",
        r"बेहोश",
    ],

    "confusion": [
        r"\bajeeb baatein\b",
        r"\bbehki behki baatein\b",
        r"\bbahki bahki baatein\b",
        r"\bconfused\b",
        r"\btalking irrelevant\b",
        r"बहकी बहकी बातें",
        r"बहकी बातें",
        r"उल्टा सीधा बोल",
    ],

    "drowsiness": [
        r"\bmattuga undi\b",
        r"\bmayakkamaa irukku\b",
        r"\bneend\b",
        r"\bsust\b",
        r"\bdrowsy\b",
        r"\bsleepy\b",
    ],

    "reduced_response": [
        r"\bnot fully awake\b",
        r"\bnt fully awake\b",
        r"\bnot fuully awake\b",
        r"\bnot fully awwake\b",
        r"\bnot fuully awwake\b",
        r"\banswers when called\b",
    ],

    "disorientation": [
        r"\bkisi ko pehchaan nahi\b",
        r"\bnot recognising family\b",
        r"\bevarini gurthu pattatledu\b",
    ],

    "memory_disturbance": [
        r"\bab kuch yaad nahi\b",
    ],
}


# =====================================================
# 4. EVIDENCE MATCHING
# =====================================================

def find_evidence(text, concept):

    patterns = PATTERNS.get(concept, [])

    matches = []

    for pattern in patterns:

        if re.search(pattern, text, flags=re.IGNORECASE):
            matches.append(pattern)

    return matches


# =====================================================
# 5. CLASSIFICATION
# =====================================================

def review_candidate(row):

    phrase = normalize_text(row["candidate_phrase"])
    concept = str(row["clinical_concept"]).strip()

    matches = find_evidence(phrase, concept)

    if matches:

        return (
            "CONCEPT_MATCH_CANDIDATE",
            "; ".join(matches),
            "Potential evidence found. Requires human verification."
        )

    # Check whether the phrase contains evidence for
    # a different altered-sensorium concept.

    other_concepts = []

    for other_concept in PATTERNS:

        if other_concept == concept:
            continue

        if find_evidence(phrase, other_concept):
            other_concepts.append(other_concept)

    if other_concepts:

        return (
            "POSSIBLE_CONCEPT_MISMATCH",
            "; ".join(other_concepts),
            "Evidence may belong to another concept."
        )

    context_terms = [
        "fever", "bukhar", "jvaram",
        "fits", "seizure", "jerking",
        "insecticide", "poison",
        "vomiting", "ulti"
    ]

    if any(term in phrase for term in context_terms):

        return (
            "CONTEXT_ONLY_OR_UNCERTAIN",
            "",
            "Context alone does not establish altered sensorium."
        )

    return (
        "LINGUISTIC_REVIEW_REQUIRED",
        "",
        "No recognised concept-specific expression found."
    )


# =====================================================
# 6. LOAD AND VALIDATE
# =====================================================

print("Loading vocabulary candidates...")

df = pd.read_csv(
    INPUT_FILE,
    encoding="utf-8-sig"
)

required_columns = {
    "candidate_phrase",
    "clinical_concept",
    "visit_id",
    "original_complaint"
}

if not required_columns.issubset(df.columns):
    raise ValueError(
        "Candidate file is missing required columns."
    )

print("Candidate records:", len(df))


# =====================================================
# 7. REVIEW
# =====================================================

results = df.apply(review_candidate, axis=1)

df["review_status"] = [
    result[0] for result in results
]

df["matched_evidence"] = [
    result[1] for result in results
]

df["review_note"] = [
    result[2] for result in results
]

df["human_decision"] = "PENDING"


# =====================================================
# 8. SAVE
# =====================================================

df.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)


# =====================================================
# 9. SUMMARY
# =====================================================

print("\n========== UNICODE-AWARE REVIEW ==========")

print(
    df["review_status"]
    .value_counts()
    .to_string()
)

print("\nDetailed results:")

print(
    df[
        [
            "candidate_phrase",
            "clinical_concept",
            "review_status",
            "matched_evidence"
        ]
    ].to_string(index=False)
)

print("\nSaved review file:")
print(OUTPUT_FILE)

print(
    "\nNo candidate has been automatically approved."
)
