
import re
import unicodedata
import pandas as pd


# ============================================================
# 1. PATH CONFIGURATION
# ============================================================

VOCAB_PATH = (
    "FULL_CODE/nlp/reports/"
    "altered_sensorium_vocabulary_v2.csv"
)

ANNOTATION_PATH = (
    "FULL_CODE/nlp/reports/"
    "altered_sensorium_focused_review_annotated.csv"
)


# ============================================================
# 2. BASIC TEXT NORMALIZATION
# ============================================================

def normalize_text(text):

    if pd.isna(text):
        return ""

    text = str(text)

    text = unicodedata.normalize("NFKC", text)

    text = text.lower()

    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ============================================================
# 3. CONTROLLED SPELLING VARIANTS
# ============================================================

spelling_variants = {
    "nhi": "nahi",
    "nahin": "nahi",
    "nehi": "nahi",
}


# ============================================================
# 4. SPELLING NORMALIZATION
# ============================================================

def normalize_spelling(text):

    text = normalize_text(text)

    for variant, replacement in spelling_variants.items():

        pattern = (
            r"(?<!\w)"
            + re.escape(variant)
            + r"(?!\w)"
        )

        text = re.sub(
            pattern,
            replacement,
            text
        )

    return text


# ============================================================
# 5. SPELLING NORMALIZATION TESTS
# ============================================================

test_cases = [
    (
        "kuch der hosh nhi tha",
        "kuch der hosh nahi tha"
    ),
    (
        "kuch der hosh nahi tha",
        "kuch der hosh nahi tha"
    ),
    (
        "patient nehi bol raha",
        "patient nahi bol raha"
    ),
    (
        "patient nahin bol raha",
        "patient nahi bol raha"
    ),
]


print("\nSPELLING NORMALIZATION TEST")
print("=" * 65)

passed = 0

for original, expected in test_cases:

    actual = normalize_spelling(original)

    result = "PASS" if actual == expected else "FAIL"

    if result == "PASS":
        passed += 1

    print("\nOriginal:", original)
    print("Expected:", expected)
    print("Actual:", actual)
    print("Result:", result)


print("\nTest summary:", passed, "/", len(test_cases), "passed")


# ============================================================
# 6. LOAD EXISTING VOCABULARY AND ANNOTATIONS
# ============================================================

print("\n\nLOADING VOCABULARY AND ANNOTATIONS")
print("=" * 65)

vocabulary = pd.read_csv(VOCAB_PATH)

annotations = pd.read_csv(ANNOTATION_PATH)

print("Vocabulary records:", len(vocabulary))
print("Annotation records:", len(annotations))


# ============================================================
# 7. VALIDATE REQUIRED COLUMNS
# ============================================================

required_vocab_columns = [
    "phrase",
    "clinical_concept"
]

required_annotation_columns = [
    "visit_id",
    "chief_complaint",
    "review_decision",
    "clinical_concept",
    "evidence_phrase"
]

if not set(required_vocab_columns).issubset(vocabulary.columns):
    raise ValueError("Required vocabulary columns are missing.")

if not set(required_annotation_columns).issubset(annotations.columns):
    raise ValueError("Required annotation columns are missing.")


# ============================================================
# 8. NORMALIZE VOCABULARY PHRASES
# ============================================================

vocabulary["normalized_phrase"] = (
    vocabulary["phrase"]
    .fillna("")
    .apply(normalize_spelling)
)


# ============================================================
# 9. SELECT RELEVANT CANDIDATES
# ============================================================

candidates = annotations[
    annotations["review_decision"] == "Relevant candidate"
].copy()

candidates["normalized_complaint"] = (
    candidates["chief_complaint"]
    .fillna("")
    .apply(normalize_spelling)
)


# ============================================================
# 10. VOCABULARY MATCHING FUNCTION
# ============================================================

def find_matches(text):

    matches = []

    for phrase in vocabulary["normalized_phrase"]:

        if not phrase:
            continue

        pattern = (
            r"(?<!\w)"
            + re.escape(phrase)
            + r"(?!\w)"
        )

        if re.search(pattern, text):

            matches.append(phrase)

    return matches


# ============================================================
# 11. APPLY VOCABULARY MATCHING
# ============================================================

candidates["spelling_matches"] = (
    candidates["normalized_complaint"]
    .apply(find_matches)
)


# ============================================================
# 12. DISPLAY MATCHING RESULTS
# ============================================================

print("\nSPELLING-NORMALIZED VOCABULARY AUDIT")
print("=" * 75)

print(
    candidates[
        [
            "visit_id",
            "clinical_concept",
            "evidence_phrase",
            "spelling_matches"
        ]
    ].to_string(index=False)
)


# ============================================================
# 13. COVERAGE SUMMARY
# ============================================================

matched = candidates["spelling_matches"].apply(bool)

total = len(candidates)

matched_count = int(matched.sum())

unmatched_count = int((~matched).sum())

coverage = (
    (matched_count / total) * 100
    if total > 0
    else 0
)


print("\nVOCABULARY COVERAGE SUMMARY")
print("=" * 65)

print("Total relevant candidates:", total)

print("Records with vocabulary matches:", matched_count)

print("Records without vocabulary matches:", unmatched_count)

print("Vocabulary matching coverage:", round(coverage, 2), "%")


# ============================================================
# 14. FINAL INTERPRETATION
# ============================================================

print("\nEXPERIMENT INTERPRETATION")
print("=" * 65)

print("Original baseline matches: 0 / 6")

print(
    "Spelling-normalized matches:",
    matched_count,
    "/",
    total
)

print("\nIMPORTANT:")
print("This is a controlled vocabulary-matching experiment.")
print("A phrase match does not establish clinical correctness.")
print("No production vocabulary or preprocessing files were modified.")
