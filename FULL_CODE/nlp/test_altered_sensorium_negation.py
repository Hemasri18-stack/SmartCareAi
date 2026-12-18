
import pandas as pd

from pathlib import Path
import unicodedata
import re


# =====================================================
# 1. PATHS
# =====================================================

VOCAB_FILE = (
    Path(__file__).resolve().parent
    / "reports"
    / "altered_sensorium_vocabulary_v2.csv"
)


# =====================================================
# 2. TEXT NORMALIZATION
# =====================================================

def normalize_text(text):

    text = unicodedata.normalize(
        "NFKC",
        str(text)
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
# 3. LOSS-OF-CONSCIOUSNESS NEGATION DETECTION
# =====================================================

def is_negated_loss_of_consciousness(text, phrase):

    negation_patterns = [

        r"\bhas not\s*$",
        r"\bhave not\s*$",
        r"\bhad not\s*$",

        r"\bhas never\s*$",
        r"\bhave never\s*$",
        r"\bhad never\s*$",

        r"\bnever\s*$",
        r"\bdid not\s*$",
        r"\bdoes not\s*$",
        r"\bdo not\s*$",

        r"\bno history of\s*$",
        r"\bdenies\s*$",
        r"\bdenied\s*$",
    ]

    # Locate the vocabulary phrase.
    match = re.search(
        r"(?<!\w)" + re.escape(phrase) + r"(?!\w)",
        text
    )

    if match is None:
        return False

    # Extract the preceding context.
    preceding_text = text[
        max(0, match.start() - 40):match.start()
    ]

    # Check whether a negation construction
    # immediately precedes the matched phrase.
    return any(
        re.search(pattern, preceding_text)
        for pattern in negation_patterns
    )


# =====================================================
# 4. VOCABULARY DETECTION
# =====================================================

def detect_concepts(text, vocabulary):

    padded_text = " " + text + " "

    detected = []

    for _, row in vocabulary.iterrows():

        phrase = normalize_text(row["phrase"])

        if not phrase:
            continue

        # Exact normalized phrase matching.
        if (" " + phrase + " ") in padded_text:

            concept = row["clinical_concept"]

            # Apply negation handling only to LOC.
            if concept == "loss_of_consciousness":

                if is_negated_loss_of_consciousness(
                    text,
                    phrase
                ):
                    continue

            detected.append({

                "phrase": phrase,

                "concept": concept

            })

    return detected


# =====================================================
# 5. TEST CASES
# =====================================================

test_cases = [

    # -------------------------------------------------
    # Positive loss-of-consciousness expressions
    # -------------------------------------------------

    (
        "Patient fainted yesterday",
        ["loss_of_consciousness"]
    ),

    (
        "Patient fell unconscious",
        ["loss_of_consciousness"]
    ),

    (
        "Kuch der hosh nahi tha",
        ["loss_of_consciousness"]
    ),

    (
        "Patient behosh ho gaya tha",
        ["loss_of_consciousness"]
    ),

    # Negation elsewhere must not suppress
    # an unrelated positive fainting event.

    (
        "Patient was not feeling well yesterday and fainted",
        ["loss_of_consciousness"]
    ),

    # -------------------------------------------------
    # Negated loss-of-consciousness expressions
    # -------------------------------------------------

    (
        "Patient has not fainted",
        []
    ),

    (
        "Patient never fainted",
        []
    ),

    (
        "Patient did not faint",
        []
    ),

    (
        "Patient denies fainting",
        []
    ),

    (
        "Patient has no history of fainting",
        []
    ),

    (
        "Patient did not lose consciousness",
        []
    ),

    # -------------------------------------------------
    # Existing altered-responsiveness concepts
    # -------------------------------------------------

    (
        "Patient is not responding",
        ["unresponsive"]
    ),

    (
        "Patient is not opening eyes",
        ["unresponsive"]
    ),

    (
        "Patient is not fully awake after fits",
        ["reduced_response"]
    ),

    (
        "Patient is not recognising family members",
        ["disorientation"]
    ),

]


# =====================================================
# 6. LOAD VOCABULARY
# =====================================================

vocabulary = pd.read_csv(
    VOCAB_FILE,
    encoding="utf-8-sig"
)


# =====================================================
# 7. EXECUTE TESTS
# =====================================================

print("\nCURRENT DETECTOR: NEGATION VALIDATION")
print("=" * 65)

passed = 0
failed = 0

for index, (complaint, expected) in enumerate(
    test_cases,
    start=1
):

    normalized_complaint = normalize_text(
        complaint
    )

    actual_matches = detect_concepts(
        normalized_complaint,
        vocabulary
    )

    actual = sorted({
        item["concept"]
        for item in actual_matches
    })

    expected = sorted(expected)

    is_passed = actual == expected

    if is_passed:
        passed += 1
    else:
        failed += 1

    print(f"\nTest {index}")
    print("Complaint:", complaint)
    print("Expected:", expected)
    print("Actual:", actual)
    print("Result:", "PASS" if is_passed else "FAIL")


# =====================================================
# 8. FINAL TEST SUMMARY
# =====================================================

total = len(test_cases)

accuracy = (
    (passed / total) * 100
    if total > 0
    else 0
)

print("\n" + "=" * 65)
print("NEGATION VALIDATION SUMMARY")
print("=" * 65)

print("Total test cases:", total)
print("Passed:", passed)
print("Failed:", failed)
print(f"Test pass rate: {accuracy:.2f}%")

if failed == 0:

    print("\nAll controlled test cases passed.")

else:

    print("\nSome test cases failed.")
    print("Inspect the failures before changing the detector.")

print("\nNote: This is a manually constructed")
print("functional test, not a clinical performance evaluation.")
