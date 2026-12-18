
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
# 2. EVENT DETECTION PATTERNS
# ============================================================

# Positive expressions indicating a reported LOC event

EVENT_PATTERNS = [
    r"\bbecame unconscious\b",
    r"\bwas unconscious\b",
    r"\bis unconscious\b",
    r"\blost consciousness\b",
    r"\bwent unconscious\b",
    r"\bfell unconscious\b",
    r"\bfainted\b",
    r"\bpassed out\b",
]


# Expressions indicating negation of an LOC event

NEGATION_PATTERNS = [
    r"\bwas not unconscious\b",
    r"\bis not unconscious\b",
    r"\bnever became unconscious\b",
    r"\bnever fainted\b",
    r"\bdid not lose consciousness\b",
    r"\bhas not fainted\b",
    r"\bdenies fainting\b",
    r"\bdenies previous unconsciousness\b",
]


# ============================================================
# 3. CURRENT CONSCIOUSNESS STATE PATTERNS
# ============================================================

# Explicit evidence of current unconsciousness

CURRENT_POSITIVE_PATTERNS = [
    r"\bis unconscious(?: now)?\b",
    r"\bunresponsive now\b",
    r"\bis not responding\b",
    r"\bis unresponsive\b",
]


# Explicit evidence suggesting current alertness

CURRENT_NEGATIVE_PATTERNS = [
    r"\bis not unconscious now\b",
    r"\bnot unconscious now\b",
    r"\bis alert now\b",
    r"\bnow alert\b",
    r"\bcurrently alert\b",
    r"\bawake now\b",
    r"\bcurrently awake\b",
]


# ============================================================
# 4. CLAUSE SEGMENTATION
# ============================================================

def split_into_clauses(text):

    return [
        clause.strip()
        for clause in re.split(
            r"\b(?:but|however|yet|and)\b",
            text
        )
        if clause.strip()
    ]


# ============================================================
# 5. CONSCIOUSNESS EVENT AND CONTEXT DETECTOR
# ============================================================

def detect_consciousness_context(text):

    text = normalize_text(text)

    clauses = split_into_clauses(text)

    event_reported = False
    evidence = []

    # --------------------------------------------------------
    # A. Detect historical or current LOC events
    # --------------------------------------------------------

    for clause in clauses:

        has_positive_event = any(
            re.search(pattern, clause)
            for pattern in EVENT_PATTERNS
        )

        has_negation = any(
            re.search(pattern, clause)
            for pattern in NEGATION_PATTERNS
        )

        if has_positive_event and not has_negation:

            event_reported = True
            evidence.append(clause)

    # --------------------------------------------------------
    # B. Identify current-state evidence
    # --------------------------------------------------------

    current_positive = any(
        re.search(pattern, text)
        for pattern in CURRENT_POSITIVE_PATTERNS
    )

    current_negative = any(
        re.search(pattern, text)
        for pattern in CURRENT_NEGATIVE_PATTERNS
    )

    # --------------------------------------------------------
    # C. Resolve current consciousness status
    # --------------------------------------------------------

    if current_positive and current_negative:

        current_status = "UNKNOWN"

    elif current_positive:

        current_status = "TRUE"

    elif current_negative:

        current_status = "FALSE"

    else:

        current_status = "UNKNOWN"

    # --------------------------------------------------------
    # D. Return structured detection results
    # --------------------------------------------------------

    return {
        "loss_of_consciousness_event_reported": event_reported,
        "current_unconsciousness": current_status,
        "evidence": evidence
    }


# ============================================================
# 6. CONTROLLED EXPERIMENTAL TEST CASES
# ============================================================

test_cases = [

    (
        "patient fainted yesterday, now alert",
        True,
        "FALSE"
    ),

    (
        "patient is unconscious now",
        True,
        "TRUE"
    ),

    (
        "patient fainted yesterday",
        True,
        "UNKNOWN"
    ),

    (
        "patient never fainted and is alert now",
        False,
        "FALSE"
    ),

    (
        "patient was not unconscious yesterday "
        "but is unconscious now",
        True,
        "TRUE"
    ),

    (
        "patient has not fainted before "
        "but fainted today",
        True,
        "UNKNOWN"
    ),

    (
        "patient denies previous unconsciousness "
        "but became unconscious today",
        True,
        "UNKNOWN"
    ),

    (
        "patient was unconscious yesterday "
        "but is not unconscious now",
        True,
        "FALSE"
    ),

    (
        "patient never fainted before and fainted today",
        True,
        "UNKNOWN"
    ),

    (
        "patient denies fainting but passed out today",
        True,
        "UNKNOWN"
    ),

    (
        "patient is unconscious now but is alert now",
        True,
        "UNKNOWN"
    ),

    (
        "patient is alert now but is unconscious now",
        True,
        "UNKNOWN"
    ),

    (
        "patient was not unconscious yesterday "
        "but fainted today",
        True,
        "UNKNOWN"
    ),

]


# ============================================================
# 7. TEST EXECUTION AND VALIDATION
# ============================================================

print("\nCONSCIOUSNESS EVENT CONTEXT VALIDATION")
print("=" * 75)

passed = 0

for index, (complaint, expected_event, expected_current) in enumerate(
    test_cases, start=1
):

    result = detect_consciousness_context(complaint)

    actual_event = result[
        "loss_of_consciousness_event_reported"
    ]

    actual_current = result[
        "current_unconsciousness"
    ]

    event_pass = actual_event == expected_event

    current_pass = actual_current == expected_current

    test_pass = event_pass and current_pass

    if test_pass:
        passed += 1

    print(f"\nTest {index}")
    print("Complaint:", complaint)

    print("Expected event:", expected_event)
    print("Actual event:", actual_event)

    print("Expected current:", expected_current)
    print("Actual current:", actual_current)

    print("Evidence:", result["evidence"])

    print("Result:", "PASS" if test_pass else "FAIL")


# ============================================================
# 8. VALIDATION SUMMARY
# ============================================================

print("\nVALIDATION SUMMARY")
print("=" * 75)

print("Total tests:", len(test_cases))
print("Passed:", passed)
print("Failed:", len(test_cases) - passed)
