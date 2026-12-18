
import re
import unicodedata


def normalize_text(text):

    text = unicodedata.normalize("NFKC", str(text))
    text = text.lower()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# Positive expressions
POSITIVE_PATTERNS = [

    r"\bbecame unconscious\b",
    r"\bwas unconscious\b",
    r"\bis unconscious\b",
    r"\blost consciousness\b",
    r"\bwent unconscious\b",
    r"\bfell unconscious\b",
    r"\bfainted\b",
    r"\bpassed out\b",
]


# Negation expressions
NEGATION_PATTERNS = [

    r"\bwas not unconscious\b",
    r"\bnever became unconscious\b",
    r"\bdid not lose consciousness\b",
    r"\bhas not fainted\b",
    r"\bdenies fainting\b",
]


def detect_loss_of_consciousness(text):

    text = normalize_text(text)

    # Check negation first
    for pattern in NEGATION_PATTERNS:

        if re.search(pattern, text):
            return False

    # Check positive expressions
    for pattern in POSITIVE_PATTERNS:

        if re.search(pattern, text):
            return True

    return False


# Test inventory
test_cases = [

    ("patient became unconscious", True),
    ("patient was unconscious", True),
    ("patient is unconscious", True),
    ("patient lost consciousness", True),
    ("patient went unconscious", True),
    ("patient fell unconscious", True),
    ("patient fainted", True),
    ("patient passed out", True),

    ("patient was not unconscious", False),
    ("patient never became unconscious", False),
    ("patient did not lose consciousness", False),
    ("patient has not fainted", False),
    ("patient denies fainting", False),

    ("patient had an episode of unconsciousness yesterday", False),
    ("history of fainting last year", False),

]


print("\nLOSS OF CONSCIOUSNESS DETECTOR VALIDATION")
print("=" * 75)

passed = 0

for index, (complaint, expected) in enumerate(test_cases, start=1):

    actual = detect_loss_of_consciousness(complaint)

    result = actual == expected

    if result:
        passed += 1

    print(f"\nTest {index}")
    print("Complaint:", complaint)
    print("Expected:", expected)
    print("Actual:", actual)
    print("Result:", "PASS" if result else "FAIL")


print("\nVALIDATION SUMMARY")
print("=" * 75)

print("Total tests:", len(test_cases))
print("Passed:", passed)
print("Failed:", len(test_cases) - passed)

if passed == len(test_cases):
    print("All controlled test cases passed.")
else:
    print("Some test cases require investigation.")
