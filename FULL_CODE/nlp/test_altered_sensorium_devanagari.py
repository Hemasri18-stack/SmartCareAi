
import re
import unicodedata

def normalize_text(text):

    text = unicodedata.normalize("NFKC", str(text))
    text = text.lower()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


test_cases = [

    ("बेहोश हो गए थे", "बेहोश हो गए थे"),

    ("बेहोश हो गया था", "बेहोश हो गया था"),

    ("बेहोश हो गई थी", "बेहोश हो गई थी"),

    ("patient behosh ho gaya tha", "behosh"),

    ("patient became unconscious", "unconscious"),

    ("बिल्कुल बेहोश है", "बेहोश"),

    ("होश में नहीं है", "होश"),

]


print("\nDEVANAGARI AND LATIN SCRIPT INVESTIGATION")
print("=" * 70)

for complaint, expected_phrase in test_cases:

    normalized = normalize_text(complaint)

    expected = normalize_text(expected_phrase)

    found = expected in normalized

    print("\nComplaint:", complaint)
    print("Expected expression:", expected_phrase)
    print("Normalized text:", normalized)
    print("Expression found:", found)


print("\nINVESTIGATION COMPLETED")
