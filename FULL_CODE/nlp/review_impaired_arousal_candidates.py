
import re
import unicodedata
import pandas as pd


INPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\altered_sensorium_unseen_audit.csv"
)

OUTPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\impaired_arousal_manual_review.csv"
)


def normalize_text(text):

    text = unicodedata.normalize("NFKC", str(text))
    text = text.casefold()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


CANDIDATE_GROUPS = {
    "SLEEPY_OR_DULL": [
        r"\bsleepy\b",
        r"\bdull\b",
    ],
    "SUST_LETHARGY": [
        r"\bsust\b",
        r"सुस्त",
    ],
}


def main():

    df = pd.read_csv(INPUT_FILE)

    df["normalized"] = (
        df["chief_complaint"]
        .fillna("")
        .map(normalize_text)
    )

    results = []

    for _, row in df.iterrows():

        complaint = row["normalized"]

        matched_groups = []

        for group, patterns in CANDIDATE_GROUPS.items():

            if any(
                re.search(pattern, complaint)
                for pattern in patterns
            ):
                matched_groups.append(group)

        if matched_groups:

            results.append({
                "visit_id": row["visit_id"],
                "chief_complaint": row["chief_complaint"],
                "candidate_group": "; ".join(matched_groups),
            })

    result_df = pd.DataFrame(results)

    print("\nIMPAIRED AROUSAL MANUAL REVIEW")
    print("=" * 75)

    print("Unique candidate records:", len(result_df))

    if not result_df.empty:

        print("\nCANDIDATE GROUP COUNTS")
        print("-" * 75)

        print(
            result_df["candidate_group"]
            .value_counts()
            .to_string()
        )

        print("\nALL CANDIDATE COMPLAINTS")
        print("-" * 75)

        for _, row in result_df.iterrows():

            print("\nVisit ID:", row["visit_id"])
            print("Group:", row["candidate_group"])
            print("Complaint:", row["chief_complaint"])

        result_df.to_csv(OUTPUT_FILE, index=False)

        print("\nSaved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
