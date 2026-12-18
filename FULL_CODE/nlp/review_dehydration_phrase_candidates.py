
import re
import unicodedata
import pandas as pd


INPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\altered_sensorium_unseen_audit.csv"
)


def normalize_text(text):

    text = unicodedata.normalize("NFKC", str(text))
    text = text.casefold()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


PATTERNS = {

    "POOR_FLUID_INTAKE": [
        r"\b(?:paani|pani|pan)"
        r"(?:\s+bhi)?\s+(?:nahi|nhi)\s+pee",

        r"\bkuch bhi nahi pee",

        r"\bnot drinking (?:water|warer)\b",

        r"\bthanni kudikkala\b",
    ],

    "POOR_FEEDING": [
        r"\bdoodh\s+(?:nahi|nhi)\s+pee",

        r"\bmaa ka doodh\s+(?:nahi|nhi)\s+pee",

        r"\b(?:not taking|not accepting)\s+feeds?\b",

        r"\bfeed\s+(?:nahi|nhi)\s+le",
    ],

    "REDUCED_URINE_OUTPUT": [
        r"\bpeshab\s+(?:bahut|bhot)\s+kam\b",

        r"\bpehab\s+(?:bahut|bhot)\s+kam\b",

        r"\bvery little urine\b",

        r"\bpassing\s+(?:very|vry)\s+little urine\b",
    ],

    "DELAYED_SKIN_RECOIL": [
        r"\bskin.{0,35}slow\w*.{0,20}pinch\w*\b",

        r"\bslow\w*.{0,20}when pinched\b",
    ],
}


def main():

    df = pd.read_csv(INPUT_FILE)

    df["normalized"] = (
        df["chief_complaint"]
        .fillna("")
        .map(normalize_text)
    )

    target = df[
        (df["red_flags"].fillna("").astype(str)
         == "RF_CHILD_DANGER_SIGNS;RF_SEVERE_DEHYDRATION")
        & (df["triage_level"].astype(str) == "2")
        & (df["true_emergency"].astype(str) == "1")
    ].copy()

    print("\nDEHYDRATION PHRASE COVERAGE REVIEW")
    print("=" * 85)

    print("High-risk records:", len(target))

    for concept, patterns in PATTERNS.items():

        print(f"\n{concept}")
        print("-" * 85)

        count = 0

        for _, row in target.iterrows():

            complaint = row["normalized"]

            evidence = [
                pattern
                for pattern in patterns
                if re.search(pattern, complaint)
            ]

            if evidence:

                count += 1

                print("\nVisit ID:", row["visit_id"])
                print("Complaint:", row["chief_complaint"])
                print("Matched patterns:", evidence)

        print("\nUnique candidate records:", count)


if __name__ == "__main__":
    main()
