
import re
import unicodedata
import pandas as pd


INPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\dehydration_manual_annotation_template.csv"
)


SEARCH_PATTERNS = [
    r"\baankh",
    r"\baankhen",
    r"\baankhon",
    r"\beyes?\b",
    r"\bkann",
    r"आँख",
    r"आंख",
    r"नेत्र",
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

    detected = df["SUNKEN_EYES"].fillna(False).astype(bool)

    candidates = df[~detected].copy()

    print("\nSUNKEN EYES FALSE-NEGATIVE DISCOVERY")
    print("=" * 85)

    print("Total high-risk records:", len(df))
    print("Already detected:", int(detected.sum()))
    print("Undetected records:", len(candidates))

    results = []

    for _, row in candidates.iterrows():

        matched_patterns = [
            pattern
            for pattern in SEARCH_PATTERNS
            if re.search(pattern, row["normalized"])
        ]

        if matched_patterns:

            results.append({
                "visit_id": row["visit_id"],
                "chief_complaint": row["chief_complaint"],
                "search_evidence": " | ".join(matched_patterns),
            })

    result_df = pd.DataFrame(results)

    print("\nRecords containing eye-related vocabulary:",
          len(result_df))

    for index, row in result_df.iterrows():

        print(f"\nCANDIDATE {index + 1}")
        print("-" * 85)

        print("Visit ID:", row["visit_id"])
        print("Complaint:", row["chief_complaint"])
        print("Search evidence:", row["search_evidence"])

    output_file = (
        r"FULL_CODE\nlp\reports"
        r"\sunken_eyes_false_negative_candidates.csv"
    )

    result_df.to_csv(output_file, index=False)

    print("\nSaved to:", output_file)


if __name__ == "__main__":
    main()
