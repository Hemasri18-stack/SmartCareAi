
from pathlib import Path
import pandas as pd
import unicodedata
import re


BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

MISSED_FILE = (
    REPORT_DIR / "altered_sensorium_vocabulary_missed.csv"
)

VOCAB_FILE = (
    REPORT_DIR / "altered_sensorium_vocabulary_v1.csv"
)

OUTPUT_FILE = (
    REPORT_DIR / "altered_sensorium_existing_match_audit.csv"
)


def normalize(text):

    text = unicodedata.normalize(
        "NFKC", str(text)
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
    text = re.sub(r"\s+", " ", text)

    return text.strip()


print("Loading missed cases...")
missed = pd.read_csv(MISSED_FILE, encoding="utf-8-sig")

print("Loading vocabulary...")
vocab = pd.read_csv(VOCAB_FILE, encoding="utf-8-sig")

vocab["normalized_phrase"] = vocab["phrase"].apply(normalize)

results = []

for _, row in missed.iterrows():

    complaint = normalize(row["chief_complaint"])
    expected = str(row["expected_concept"]).strip()

    all_matches = []
    correct_matches = []
    wrong_matches = []

    padded_complaint = f" {complaint} "

    for _, vrow in vocab.iterrows():

        phrase = vrow["normalized_phrase"]
        concept = str(vrow["clinical_concept"]).strip()

        if not phrase:
            continue

        if f" {phrase} " in padded_complaint:

            all_matches.append(
                f"{phrase} [{concept}]"
            )

            if concept == expected:
                correct_matches.append(phrase)
            else:
                wrong_matches.append(
                    f"{phrase} [{concept}]"
                )

    if correct_matches:
        status = "EXISTING_CORRECT_CONCEPT_MATCH"
    elif wrong_matches:
        status = "EXISTING_WRONG_CONCEPT_MATCH"
    else:
        status = "NO_EXISTING_VOCABULARY_MATCH"

    results.append({
        "visit_id": row["visit_id"],
        "expected_concept": expected,
        "chief_complaint": row["chief_complaint"],
        "existing_match_status": status,
        "all_matches": "; ".join(all_matches),
        "correct_concept_matches": "; ".join(correct_matches),
        "wrong_concept_matches": "; ".join(wrong_matches)
    })


audit = pd.DataFrame(results)

audit.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("\n========== EXISTING VOCABULARY AUDIT ==========")

print(
    audit["existing_match_status"]
    .value_counts()
    .to_string()
)

print("\nDetailed results:")

print(
    audit[
        [
            "visit_id",
            "expected_concept",
            "existing_match_status",
            "all_matches"
        ]
    ].to_string(index=False)
)

print("\nSaved:")
print(OUTPUT_FILE)
