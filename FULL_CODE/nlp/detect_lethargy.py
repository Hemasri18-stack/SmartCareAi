
import re
import unicodedata


LETHARGY_PATTERNS = [

    # Roman Hindi
    r"\bbilkul\s+sust\b",

    # Devanagari Hindi
    r"बिल्कुल\s+सुस्त",

    # English
    r"\bvery\s+dull\s+and\s+sleepy\b",

    # Common abbreviated English expression
    r"\bv\s+dull\s+and\s+sleepy\b",
]


def normalize_text(text):
    """
    Normalize text before pattern matching.
    """

    text = unicodedata.normalize("NFKC", str(text))
    text = text.casefold()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def detect_lethargy(text):
    """
    Detect explicit textual evidence of lethargy
    or markedly reduced activity.

    Returns:
        detected: Boolean
        evidence: List of matched patterns
    """

    normalized = normalize_text(text)

    evidence = []

    for pattern in LETHARGY_PATTERNS:

        if re.search(pattern, normalized):

            evidence.append(pattern)

    return {
        "detected": bool(evidence),
        "evidence": evidence
    }


if __name__ == "__main__":

    examples = [

        "baby is bilkul sust padi hai",

        "बच्चा बिल्कुल सुस्त पड़ा है",

        "child is very dull and sleepy",

        "patient is v dull and sleepy",

        "child is sleeping peacefully",

        "patient feels tired after playing",

        "patient became unconscious",

    ]

    print("\nLETHARGY DETECTOR TEST")
    print("=" * 75)

    for complaint in examples:

        result = detect_lethargy(complaint)

        print("\nComplaint:", complaint)
        print("Detected:", result["detected"])
        print("Evidence:", result["evidence"])
