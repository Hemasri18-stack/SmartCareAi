
import pandas as pd


INPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\dehydration_manual_annotation_template.csv"
)


def main():

    df = pd.read_csv(INPUT_FILE)

    # Standardise column names.
    df.columns = [
        str(column).replace("\u200b", "").strip()
        for column in df.columns
    ]

    candidates = df[
        df["POOR_FLUID_INTAKE"].fillna(False).astype(bool)
    ]

    print("\nPOOR FLUID INTAKE: MANUAL REVIEW")
    print("=" * 85)

    print("Candidate records:", len(candidates))

    for index, (_, row) in enumerate(
        candidates.iterrows(), start=1
    ):

        print(f"\nRECORD {index}")
        print("-" * 85)

        print("Visit ID:", row["visit_id"])
        print("Complaint:", row["chief_complaint"])

        print(
            "Matched evidence:",
            row["POOR_FLUID_INTAKE_evidence"]
        )


if __name__ == "__main__":
    main()
