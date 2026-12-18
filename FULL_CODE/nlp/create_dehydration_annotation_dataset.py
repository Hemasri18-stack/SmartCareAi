
import re
import unicodedata
import pandas as pd


INPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\altered_sensorium_unseen_audit.csv"
)

OUTPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\dehydration_annotation_candidates.csv"
)


def normalize_text(text):

    text = unicodedata.normalize("NFKC", str(text))
    text = text.casefold()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


PATTERNS = {

    "SUNKEN_EYES": [
        r"\beyes sunken\b",
        r"\baankhen dhans",
        r"\baankh(?:en)? andar dhans",
        r"आँख.{0,15}धँस",
        r"kann.{0,20}vizhund",
    ],

    "POOR_FLUID_INTAKE": [
        r"\b(?:paani|pani|pan)(?:\s+bhi)?\s+(?:nahi|nhi)\s+pee",
        r"\bkuch bhi nahi pee",
        r"\bnot drinking (?:water|warer)\b",
        r"\bthanni kudikkala\b",
    ],

    "POOR_FEEDING": [
        r"\bdoodh\s+(?:nahi|nhi)\s+pee",
        r"\bmaa ka doodh\s+(?:nahi|nhi)\s+pee",
        r"\b(?:not taking|not accepting)\s+feeds?\b",
        r"\bfeed\s+(?:nahi|nhi)\s+le",
        r"दूध\s+नहीं\s+पी",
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

    results = []

    for _, row in target.iterrows():

        record = {
            "visit_id": row["visit_id"],
            "chief_complaint": row["chief_complaint"],
            "triage_level": row["triage_level"],
            "true_emergency": row["true_emergency"],
            "red_flags": row["red_flags"],
        }

        matched_concepts = []

        for concept, patterns in PATTERNS.items():

            evidence = [
                pattern
                for pattern in patterns
                if re.search(pattern, row["normalized"])
            ]

            record[concept] = bool(evidence)

            record[concept + "_evidence"] = " | ".join(evidence)

            if evidence:
                matched_concepts.append(concept)

        record["matched_concepts"] = "; ".join(
            matched_concepts
        )

        record["manual_annotation"] = ""
        record["review_notes"] = ""

        results.append(record)

    result_df = pd.DataFrame(results)

    result_df.to_csv(OUTPUT_FILE, index=False)

    print("\nDEHYDRATION ANNOTATION DATASET")
    print("=" * 80)

    print("Total records:", len(result_df))

    print("\nCONCEPT COUNTS")

    for concept in PATTERNS:
        print(
            concept,
            ":",
            int(result_df[concept].sum())
        )

    print("\nSaved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
