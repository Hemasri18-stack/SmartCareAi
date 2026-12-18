
import pandas as pd


INPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\dehydration_annotation_candidates.csv"
)

OUTPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\lethargy_manual_annotation_template.csv"
)


def main():

    df = pd.read_csv(INPUT_FILE)

    df["LETHARGY_OR_REDUCED_ACTIVITY_manual"] = (
    "NOT_ASSESSED"
)
    df["lethargy_reviewer_notes"] = ""

    patterns = (
        r"bilkul\s+sust"
        r"|सुस्त"
        r"|very\s+dull\s+and\s+sleepy"
        r"|v\s+dull\s+and\s+sleepy"
    )

    normalized = (
        df["chief_complaint"]
        .fillna("")
        .astype(str)
        .str.casefold()
    )

    candidate_mask = normalized.str.contains(
        patterns,
        regex=True
    )

    df.loc[
        candidate_mask,
        "LETHARGY_OR_REDUCED_ACTIVITY_manual"
    ] = "EXPLICIT"

    df.loc[
        candidate_mask,
        "lethargy_reviewer_notes"
    ] = "Provisional keyword-based candidate; review manually."

    df.to_csv(OUTPUT_FILE, index=False)

    print("\nLETHARGY ANNOTATION TEMPLATE")
    print("=" * 75)

    print("Total records:", len(df))
    print("Candidate records:", int(candidate_mask.sum()))
    print(
        "Non-candidate records:",
        int((~candidate_mask).sum())
    )

    print("\nSaved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
