
import pandas as pd


INPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\altered_sensorium_unseen_audit.csv"
)

TARGET_FLAGS = (
    "RF_CHILD_DANGER_SIGNS;RF_SEVERE_DEHYDRATION"
)


def main():

    df = pd.read_csv(INPUT_FILE)

    df["red_flags"] = (
        df["red_flags"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    cluster = df[
        (df["red_flags"] == TARGET_FLAGS)
        & (df["triage_level"].astype(str) == "2")
        & (df["true_emergency"].astype(str) == "1")
    ].copy()

    print("\nCHILD DANGER AND SEVERE DEHYDRATION CLUSTER AUDIT")
    print("=" * 80)

    print("Total unseen records:", len(df))
    print("Matching high-risk records:", len(cluster))

    if len(df) > 0:
        print(
            "Percentage of unseen records:",
            round(len(cluster) / len(df) * 100, 2),
            "%"
        )

    print("\nMOST FREQUENT COMPLAINTS")
    print("-" * 80)

    for complaint, count in (
        cluster["chief_complaint"]
        .fillna("")
        .value_counts()
        .head(20)
        .items()
    ):
        print(f"\nFrequency: {count}")
        print("Complaint:", complaint)

    print("\nCANDIDATE VOCABULARY FREQUENCIES")
    print("-" * 80)

    terms = [
        "sust",
        "सुस्त",
        "sleepy",
        "dull",
        "lethargic",
        "weak",
        "tired",
    ]

    complaints = (
        cluster["chief_complaint"]
        .fillna("")
        .astype(str)
        .str.casefold()
    )

    for term in terms:

        count = complaints.str.contains(
            term,
            regex=False
        ).sum()

        print(f"{term}: {count}")


if __name__ == "__main__":
    main()
