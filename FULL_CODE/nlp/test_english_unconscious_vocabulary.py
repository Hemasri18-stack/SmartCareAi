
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

    "patient became unconscious",

    "patient was unconscious",

    "patient fell unconscious",

    "patient is unconscious",

    "patient lost consciousness",

    "patient fainted",

    "patient was not unconscious",

]


print("\nENGLISH UNCONSCIOUSNESS VOCABULARY INVESTIGATION")
print("=" * 75)


for complaint in test_cases:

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

            matches.append(
                f"{phrase} [{row['clinical_concept']}]"
            )


    print("\nComplaint:", complaint)

    print(
        "Existing vocabulary matches:",
        matches if matches else "None"
    )


print("\nINVESTIGATION COMPLETED")
