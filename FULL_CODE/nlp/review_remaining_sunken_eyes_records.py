
import pandas as pd


INPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\dehydration_manual_annotation_template.csv"
)


def main():

    df = pd.read_csv(INPUT_FILE)

    df.columns = [
        str(column).replace("\u200b", "").strip()
        for column in df.columns
    ]

    detected = (
        df["SUNKEN_EYES"]
        .fillna(False)
        .astype(bool)
    )

    remaining = df[~detected]

    print("\nCOMPLETE REVIEW OF UNDETECTED RECORDS")
    print("=" * 85)

    print("Remaining records:", len(remaining))

    for index, (_, row) in enumerate(
        remaining.iterrows(), start=1
    ):

        print(f"\nRECORD {index}")
        print("-" * 85)

        print("Visit ID:", row["visit_id"])
        print("Complaint:", row["chief_complaint"])

        print("Red flags:", row["red_flags"])

        print("Triage level:", row["triage_level"])

        print("Emergency:", row["true_emergency"])


if __name__ == "__main__":
    main()
