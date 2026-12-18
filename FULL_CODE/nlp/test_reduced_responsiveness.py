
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
# 2. REDUCED RESPONSIVENESS EVENT PATTERNS
# ============================================================

REDUCED_RESPONSIVENESS_PATTERNS = [

    r"\bbarely responding\b",
    r"\bresponds only to painful stimuli\b",
    r"\bresponds only to pain\b",
    r"\bresponds to verbal commands\b",
   r"\bbarely responds when called\b",
    r"\bnot responding to verbal commands\b",
    r"\bslow to respond\b",
    r"\bpoor response to verbal stimuli\b",
r"\bresponds only when shouted at\b",

]


# ============================================================
# 3. CURRENT NORMAL RESPONSIVENESS PATTERNS
# ============================================================

CURRENT_NORMAL_PATTERNS = [

    r"\bnormal now\b",
    r"\bresponding normally now\b",
    r"\bback to normal now\b",
    r"\bresponding normally\b",

]


# ============================================================
# 4. CURRENT REDUCED RESPONSIVENESS PATTERNS
# ============================================================

CURRENT_REDUCED_PATTERNS = [

    r"\bis barely responding\b",
    r"\bare barely responding\b",
    r"\bis slow to respond\b",
    r"\bare slow to respond\b",
    r"\bpoor response to verbal stimuli now\b",
    r"\bresponds only to painful stimuli now\b",
    r"\bresponds only to pain now\b",

    r"\bbarely responding now\b",
    r"\bslow to respond now\b",

]

# ============================================================
# 5. ORIGINAL REDUCED RESPONSIVENESS CANDIDATE DETECTOR
# ============================================================

def detect_reduced_responsiveness(text):

    text = normalize_text(text)

    matched_evidence = []

    for pattern in REDUCED_RESPONSIVENESS_PATTERNS:

        for match in re.finditer(pattern, text):

            preceding_text = text[:match.start()]

            context = preceding_text[-35:]

            negation_patterns = [

                r"\bnot\s*$",
                r"\bno longer\s*$",
                r"\bnever\s*$",
                r"\bnot been\s*$",

            ]

            is_negated = any(
                re.search(negation, context)
                for negation in negation_patterns
            )

            if not is_negated:

                matched_evidence.append(pattern)

    if matched_evidence:

        status = "CANDIDATE"

    else:

        status = "NO_CANDIDATE"

    return {

        "reduced_responsiveness": status,

        "evidence": matched_evidence

    }


# ============================================================
# 6. EVENT AND CURRENT-STATE DETECTOR
# ============================================================

def detect_reduced_responsiveness_context(text):

    text = normalize_text(text)

    # --------------------------------------------------------
    # A. Detect whether a relevant event was reported.
    # --------------------------------------------------------

    event_result = detect_reduced_responsiveness(text)

    event_reported = (
        event_result["reduced_responsiveness"] == "CANDIDATE"
    )

    # --------------------------------------------------------
    # B. Detect normal current responsiveness.
    # --------------------------------------------------------

    normal_evidence = [

        pattern
        for pattern in CURRENT_NORMAL_PATTERNS
        if re.search(pattern, text)

    ]

    # --------------------------------------------------------
    # C. Detect reduced current responsiveness.
    # --------------------------------------------------------

    reduced_evidence = [

        pattern
        for pattern in CURRENT_REDUCED_PATTERNS
        if re.search(pattern, text)

    ]

    # --------------------------------------------------------
    # D. Resolve current-state evidence.
    # --------------------------------------------------------

    if normal_evidence and reduced_evidence:

        current_status = "UNKNOWN"

    elif reduced_evidence:

        current_status = "TRUE"

    elif normal_evidence:

        current_status = "FALSE"

    else:

        current_status = "UNKNOWN"

    return {

        "reduced_responsiveness_event_reported": event_reported,

        "current_reduced_responsiveness": current_status,

        "event_evidence": event_result["evidence"],

        "current_normal_evidence": normal_evidence,

        "current_reduced_evidence": reduced_evidence

    }


# ============================================================
# 5. NEGATION AND RESOLUTION HELPERS
# ============================================================

def is_negated(text, match_start):

    preceding_text = text[max(0, match_start - 35):match_start]

    negation_patterns = [
        r"\bnot\s*$",
        r"\bnever\s*$",
        r"\bno\s*$",
    ]

    return any(
        re.search(pattern, preceding_text)
        for pattern in negation_patterns
    )


def is_resolution_context(text):

    resolution_patterns = [

        r"\bis not anymore\b",

        r"\bis no longer\s+barely responding\b",

        r"\bis no longer\s+slow to respond\b",

        r"\bis not\s+barely responding\s+now\b",

        r"\bis not\s+slow to respond\s+now\b",

    ]

    return [
        pattern
        for pattern in resolution_patterns
        if re.search(pattern, text)
    ]


# ============================================================
# 6. REDUCED RESPONSIVENESS EVENT DETECTOR
# ============================================================

def detect_reduced_responsiveness(text):

    text = normalize_text(text)

    matched_evidence = []

    for pattern in REDUCED_RESPONSIVENESS_PATTERNS:

        for match in re.finditer(pattern, text):

            negated = is_negated(text, match.start())

            # Special case:
            # "not slow to respond now but was yesterday"
            historical_ellipsis = bool(
                re.search(
                    r"\bbut\s+was\s+yesterday\b",
                    text[match.end():]
                )
            )

            # "No longer slow to respond" implies
            # a previously reported symptom.
            resolution_context = bool(
                re.search(
                    r"\bno longer\s*$",
                    text[max(0, match.start() - 35):match.start()]
                )
            )

            if not negated or historical_ellipsis or resolution_context:

                matched_evidence.append(pattern)

    status = (
        "CANDIDATE"
        if matched_evidence
        else "NO_CANDIDATE"
    )

    return {

        "reduced_responsiveness": status,

        "evidence": matched_evidence

    }


# ============================================================
# 7. EVENT AND CURRENT-STATE DETECTOR
# ============================================================

def detect_reduced_responsiveness_context(text):

    text = normalize_text(text)

    # A. Detect reported events.

    event_result = detect_reduced_responsiveness(text)

    event_reported = (
        event_result["reduced_responsiveness"] == "CANDIDATE"
    )

    # B. Detect current normal responsiveness.

    normal_evidence = [

        pattern
        for pattern in CURRENT_NORMAL_PATTERNS
        if re.search(pattern, text)

    ]

    # C. Detect current reduced responsiveness.
    # Negated and resolved phrases must not count
    # as positive current-state evidence.

    reduced_evidence = []

    for pattern in CURRENT_REDUCED_PATTERNS:

        for match in re.finditer(pattern, text):

            negated = is_negated(text, match.start())

            no_longer_context = bool(
                re.search(
                    r"\bno longer\s*$",
                    text[max(0, match.start() - 35):match.start()]
                )
            )

            if not negated and not no_longer_context:

                reduced_evidence.append(pattern)

                break

    # D. Detect explicit resolution or current negation.

    resolution_evidence = is_resolution_context(text)

    # E. Resolve current state.

    if normal_evidence and reduced_evidence:

        current_status = "UNKNOWN"

    elif reduced_evidence:

        current_status = "TRUE"

    elif event_reported and resolution_evidence:

        current_status = "FALSE"

    elif normal_evidence:

        current_status = "FALSE"

    else:

        current_status = "UNKNOWN"

    return {

        "reduced_responsiveness_event_reported": event_reported,

        "current_reduced_responsiveness": current_status,

        "event_evidence": event_result["evidence"],

        "current_normal_evidence": normal_evidence,

        "current_reduced_evidence": reduced_evidence,

        "resolution_evidence": resolution_evidence

    }

# ============================================================
# 7. EVENT AND CURRENT-STATE VALIDATION CASES
# ============================================================

test_cases = [

    (
        "patient is barely responding",
        True,
        "TRUE"
    ),

    (
        "patient was barely responding yesterday",
        True,
        "UNKNOWN"
    ),

    (
        "patient was barely responding yesterday but is normal now",
        True,
        "FALSE"
    ),

    (
        "patient is not barely responding",
        False,
        "UNKNOWN"
    ),

    (
        "patient is slow to respond now",
        True,
        "TRUE"
    ),

    (
        "patient was slow to respond yesterday but is slow to respond now",
        True,
        "TRUE"
    ),

    (
        "patient is responding normally now",
        False,
        "FALSE"
    ),

    (
        "patient is unresponsive now",
        False,
        "UNKNOWN"
    ),
    (
        "patient is barely responding but is responding normally now",
        True,
        "UNKNOWN"
    ),

    (
        "patient was slow to respond yesterday but is responding normally now",
        True,
        "FALSE"
    ),

    (
        "patient is responding normally now but is barely responding now",
        True,
        "UNKNOWN"
    ),

    (
        "patient was barely responding yesterday and is barely responding now",
        True,
        "TRUE"
    ),
    (
        "patient is not barely responding now",
        False,
        "UNKNOWN"
    ),

    (
        "patient was barely responding but is not anymore",
        True,
        "FALSE"
    ),

    (
        "patient is no longer slow to respond",
        True,
        "FALSE"
    ),

    (
        "patient is not slow to respond now but was yesterday",
        True,
        "FALSE"
    ),

]


# ============================================================
# 8. TEST EXECUTION
# ============================================================

print("\nREDUCED RESPONSIVENESS EVENT AND CURRENT-STATE VALIDATION")
print("=" * 75)

passed = 0

for index, (complaint, expected_event, expected_current) in enumerate(
    test_cases, start=1
):

    result = detect_reduced_responsiveness_context(complaint)

    actual_event = result[
        "reduced_responsiveness_event_reported"
    ]

    actual_current = result[
        "current_reduced_responsiveness"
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

    print("Event evidence:", result["event_evidence"])

    print(
        "Current normal evidence:",
        result["current_normal_evidence"]
    )

    print(
        "Current reduced evidence:",
        result["current_reduced_evidence"]
    )

    print("Result:", "PASS" if test_pass else "FAIL")

# ============================================================
# 9. REDUCED RESPONSIVENESS VOCABULARY DISCOVERY
# ============================================================

discovery_phrases = [

    "patient barely responds when called",

    "patient responds only when shouted at",

    "patient is difficult to arouse",

    "patient was drowsy but is alert now",

    "patient is still not responding properly",

    "patient is responding better than before",
"patient responds when called",

"patient barely responds when called",

]

print("\nREDUCED RESPONSIVENESS VOCABULARY DISCOVERY")
print("=" * 75)

for index, complaint in enumerate(discovery_phrases, start=1):

    result = detect_reduced_responsiveness_context(complaint)

    print(f"\nDiscovery {index}")
    print("Complaint:", complaint)

    print(
        "Event reported:",
        result["reduced_responsiveness_event_reported"]
    )

    print(
        "Current status:",
        result["current_reduced_responsiveness"]
    )

    print("Event evidence:", result["event_evidence"])

    print(
        "Current reduced evidence:",
        result["current_reduced_evidence"]
    )

    print(
        "Resolution evidence:",
        result["resolution_evidence"]
    )


# ============================================================
# 9. VALIDATION SUMMARY
# ============================================================

print("\nVALIDATION SUMMARY")
print("=" * 75)

print("Total tests:", len(test_cases))
print("Passed:", passed)
print("Failed:", len(test_cases) - passed)
