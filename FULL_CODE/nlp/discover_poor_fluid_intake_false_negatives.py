
import re
import unicodedata
import pandas as pd


INPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\dehydration_manual_annotation_template.csv"
)

SEARCH_PATTERNS = [
    r"\bdrink",
    r"\bdrinking",
    r"\bfluid",
    r"\bliquid",
    r"\bwater",
    r"\bpee",
    r"\bpaani",
    r"\bpani",
    r"\bthanni",
    r"\bkudikk",
    r"पानी",
    r"पी",
    r"दूध",
]


def normalize_text(text):

    text = unicodedata.normalize("NFKC", str(text))
    text = text.casefold()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def main():

    df = pd.read_csv(INPUT_FILE)

    df.columns = [
        str(column).replace("\u200b", "").strip()
        for column in df.columns
    ]

    df["normalized"] = (
        df["chief_complaint"]
        .fillna("")
        .map(normalize_text)
    )

    detected = (
        df["POOR_FLUID_INTAKE"]
        .fillna(False)
        .astype(bool)
    )

    candidates = df[~detected].copy()

    results = []

    for _, row in candidates.iterrows():

        matches = [
            pattern
            for pattern in SEARCH_PATTERNS
            if re.search(pattern, row["normalized"])
        ]

        if matches:

            results.append({
                "visit_id": row["visit_id"],
                "chief_complaint": row["chief_complaint"],
                "search_evidence": " | ".join(matches),
            })

    result_df = pd.DataFrame(results)

    print("\nPOOR FLUID INTAKE: FALSE-NEGATIVE DISCOVERY")
    print("=" * 85)

    print("Total high-risk records:", len(df))
    print("Already detected:", int(detected.sum()))
    print("Undetected:", len(candidates))
    print("Vocabulary candidates:", len(result_df))

    for index, row in result_df.iterrows():

        print(f"\nCANDIDATE {index + 1}")
        print("-" * 85)

        print("Visit ID:", row["visit_id"])
        print("Complaint:", row["chief_complaint"])
        print("Search evidence:", row["search_evidence"])

    output_file = (
        r"FULL_CODE\nlp\reports"
        r"\poor_fluid_intake_false_negative_candidates.csv"
    )

    result_df.to_csv(output_file, index=False)

    print("\nSaved to:", output_file)


if __name__ == "__main__":
    main()
