
import re
import unicodedata


# ============================================================
# 1. TEXT NORMALIZATION
# ============================================================

def normalize_text(text):

    text = unicodedata.normalize("NFKC", str(text))
    text = text.casefold()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ============================================================
# 2. CURRENT UNRESPONSIVENESS PATTERNS
# ============================================================
CURRENT_UNRESPONSIVE_PATTERNS = [

    r"\bis unresponsive now\b",
    r"(?<!no longer )\bunresponsive now\b",

    r"\bis not responding now\b",
    r"\bnot responding now\b",

    r"\bis not responding anymore\b",

    r"\bstopped responding just now\b",

]# ============================================================
# 3. CURRENT RESPONSIVENESS PATTERNS
# ============================================================

CURRENT_RESPONSIVE_PATTERNS = [

    r"\bis not unresponsive now\b",
    r"\bis no longer unresponsive now\b",
    r"\bis responding normally now\b",
    r"\bis responding now\b",
    r"\bresponding normally now\b",
    r"\bis alert now\b",
    r"\balert now\b",
    r"\bawake now\b",

]

# ============================================================
# 4. CURRENT UNRESPONSIVENESS DETECTOR
# ============================================================

def detect_current_unresponsiveness(text):

    text = normalize_text(text)

    # Detect explicit negation of unresponsiveness

    negated_unresponsive = re.search(
        r"\bis not unresponsive now\b",
        text
    ) is not None

    # Detect current unresponsiveness

    has_unresponsive_evidence = (
        any(
            re.search(pattern, text)
            for pattern in CURRENT_UNRESPONSIVE_PATTERNS
        )
        and not negated_unresponsive
    )

    # Detect current responsiveness

    has_responsive_evidence = any(
        re.search(pattern, text)
        for pattern in CURRENT_RESPONSIVE_PATTERNS
    )

    # Resolve conflicting evidence

    if has_unresponsive_evidence and has_responsive_evidence:

        status = "UNKNOWN"

    elif has_unresponsive_evidence:

        status = "TRUE"

    elif has_responsive_evidence:

        status = "FALSE"

    else:

        status = "UNKNOWN"

    return {
        "current_unresponsiveness": status,
        "unresponsive_evidence": has_unresponsive_evidence,
        "responsive_evidence": has_responsive_evidence
    }


# ============================================================
# 5. EXPERIMENTAL TEST CASES
# ============================================================

test_cases = [

    (
        "patient is responding normally now",
        "FALSE"
    ),

    (
        "patient responds when called",
        "UNKNOWN"
    ),

    (
        "patient responds only to painful stimuli",
        "UNKNOWN"
    ),

    (
        "patient is barely responding",
        "UNKNOWN"
    ),

    (
        "patient is not responding to verbal commands",
        "UNKNOWN"
    ),

    (
        "patient is unresponsive now",
        "TRUE"
    ),

    (
        "patient is drowsy but responds when called",
        "UNKNOWN"
    ),

]# ============================================================
# 6. TEST EXECUTION
# ============================================================

print("\nCURRENT UNRESPONSIVENESS DETECTOR VALIDATION")
print("=" * 75)

passed = 0

for index, (complaint, expected) in enumerate(
    test_cases, start=1
):

    result = detect_current_unresponsiveness(complaint)

    actual = result["current_unresponsiveness"]

    test_pass = actual == expected

    if test_pass:
        passed += 1

    print(f"\nTest {index}")
    print("Complaint:", complaint)

    print("Expected:", expected)
    print("Actual:", actual)

    print(
        "Unresponsive evidence:",
        result["unresponsive_evidence"]
    )

    print(
        "Responsive evidence:",
        result["responsive_evidence"]
    )

    print("Result:", "PASS" if test_pass else "FAIL")


# ============================================================
# 7. VALIDATION SUMMARY
# ============================================================

print("\nVALIDATION SUMMARY")
print("=" * 75)

print("Total tests:", len(test_cases))
print("Passed:", passed)
print("Failed:", len(test_cases) - passed)
