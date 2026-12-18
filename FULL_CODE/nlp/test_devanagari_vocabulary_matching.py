
import pandas as pd
import re
import unicodedata

VOCAB_PATH = (
    "FULL_CODE/nlp/reports/"
    "altered_sensorium_vocabulary_v2.csv"
)


def normalize_text(text):

    text = unicodedata.normalize("NFKC", str(text))
    text = text.lower()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


vocabulary = pd.read_csv(VOCAB_PATH)

vocabulary["normalized_phrase"] = (
    vocabulary["phrase"].map(normalize_text)
)


test_cases = [

    ("बेहोश हो गए थे", "loss_of_consciousness"),

    ("बेहोश हो गया था", "loss_of_consciousness"),

    ("बेहोश हो गई थी", "loss_of_consciousness"),

    ("patient behosh ho gaya tha", "loss_of_consciousness"),

    ("patient became unconscious", "loss_of_consciousness"),

]


print("\nDEVANAGARI VOCABULARY MATCHING TEST")
print("=" * 70)


for complaint, expected_concept in test_cases:

    normalized = normalize_text(complaint)

    matches = []

    for _, row in vocabulary.iterrows():

        phrase = row["normalized_phrase"]

        if not phrase:
            continue

        pattern = (
            r"(?<!\w)"
            + re.escape(phrase)
            + r"(?!\w)"
        )

        if re.search(pattern, normalized):

            matches.append({
                "phrase": phrase,
                "concept": row["clinical_concept"]
            })


    concepts = [
        match["concept"]
        for match in matches
    ]

    expected_found = expected_concept in concepts

    print("\nComplaint:", complaint)
    print("Expected concept:", expected_concept)
    print("Detected matches:", matches)
    print("Expected concept detected:", expected_found)


print("\nTEST COMPLETED")
