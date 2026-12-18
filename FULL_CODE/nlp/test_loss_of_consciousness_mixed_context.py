
import re
import unicodedata


def normalize_text(text):

    text = unicodedata.normalize("NFKC", str(text))
    text = text.lower()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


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


NEGATION_PATTERNS = [
    r"\bwas not unconscious\b",
    r"\bnever became unconscious\b",
    r"\bdid not lose consciousness\b",
    r"\bhas not fainted\b",
    r"\bdenies fainting\b",
]


def detect_loss_of_consciousness(text):

    text = normalize_text(text)

    for pattern in NEGATION_PATTERNS:
        if re.search(pattern, text):
            return False

    for pattern in POSITIVE_PATTERNS:
        if re.search(pattern, text):
            return True

    return False


test_cases = [

    (
        "patient was not unconscious yesterday "
        "but is unconscious now",
        True
    ),

    (
        "patient has not fainted before "
        "but fainted today",
        True
    ),

    (
        "patient denies previous unconsciousness "
        "but became unconscious today",
        True
    ),

    (
        "patient fainted yesterday "
        "but has not fainted today",
        True
    ),

    (
        "patient was unconscious yesterday "
        "but is not unconscious now",
        True
    ),

]


print("\nMIXED NEGATION AND TEMPORAL CONTEXT TEST")
print("=" * 75)

for index, (complaint, expected) in enumerate(
    test_cases, start=1
):

    actual = detect_loss_of_consciousness(complaint)

    print("\nTest:", index)
    print("Complaint:", complaint)
    print("Expected:", expected)
    print("Actual:", actual)
    print("Result:", "PASS" if actual == expected else "FAIL")


print("\nINVESTIGATION COMPLETED")
