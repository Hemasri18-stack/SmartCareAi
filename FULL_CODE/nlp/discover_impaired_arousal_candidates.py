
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


CANDIDATE_PATTERNS = [

    r"\bdifficult to arouse\b",
    r"\bhard to wake(?: up)?\b",
    r"\bdifficult to wake(?: up)?\b",
    r"\bcannot be awakened\b",
    r"\bcan't be awakened\b",
    r"\bdifficult to awaken\b",
    r"\bnot waking up properly\b",
    r"\bwakes? up only after repeated stimulation\b",
    r"\bnot opening eyes\b",
    r"\bnot opening eys\b",
    r"\bnot responding to voice\b",
    r"\bresponds only to voice\b",

]


def main():

    df = pd.read_csv(INPUT_FILE)

    df["normalized_complaint"] = (
        df["chief_complaint"]
        .fillna("")
        .map(normalize_text)
    )

    print("\nIMPAIRED AROUSAL CANDIDATE DISCOVERY")
    print("=" * 75)

    print("Total records:", len(df))

    matched_rows = []

    for _, row in df.iterrows():

        complaint = row["normalized_complaint"]

        matched_patterns = [
            pattern
            for pattern in CANDIDATE_PATTERNS
            if re.search(pattern, complaint)
        ]

        if matched_patterns:

            matched_rows.append({
                "visit_id": row["visit_id"],
                "chief_complaint": row["chief_complaint"],
                "matched_patterns": matched_patterns
            })

    results = pd.DataFrame(matched_rows)

    print("Candidate records:", len(results))

    if not results.empty:

        print("\nMATCH FREQUENCY")
        print("-" * 75)

        for pattern in CANDIDATE_PATTERNS:

            count = sum(
                pattern in patterns
                for patterns in results["matched_patterns"]
            )

            if count:
                print(f"{pattern}: {count}")

        output_file = (
            r"FULL_CODE\nlp\reports"
            r"\impaired_arousal_candidates.csv"
        )

        results.to_csv(output_file, index=False)

        print("\nSaved candidate records to:")
        print(output_file)

        print("\nFIRST 20 CANDIDATES")
        print("-" * 75)

        print(
            results.head(20).to_string(index=False)
        )

    else:

        print("\nNo candidates matched the current patterns.")


if __name__ == "__main__":
    main()
