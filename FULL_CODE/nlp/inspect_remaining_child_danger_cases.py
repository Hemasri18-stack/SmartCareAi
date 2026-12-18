
import pandas as pd


INPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\altered_sensorium_unseen_audit.csv"
)


def main():

    df = pd.read_csv(INPUT_FILE)

    df["red_flags"] = (
        df["red_flags"].fillna("").astype(str).str.strip()
    )

    cluster = df[
        (df["red_flags"] ==
         "RF_CHILD_DANGER_SIGNS;RF_SEVERE_DEHYDRATION")
        & (df["triage_level"].astype(str) == "2")
        & (df["true_emergency"].astype(str) == "1")
    ].copy()

    terms = [
        "sust",
        "सुस्त",
        "sleepy",
        "dull",
    ]

    complaints = (
        cluster["chief_complaint"]
        .fillna("")
        .astype(str)
        .str.casefold()
    )

    candidate_mask = complaints.apply(
        lambda text: any(term in text for term in terms)
    )

    remaining = cluster[~candidate_mask]

    print("\nREMAINING HIGH-RISK COMPLAINT REVIEW")
    print("=" * 85)

    print("Total high-risk records:", len(cluster))
    print("Records containing candidate terms:", candidate_mask.sum())
    print("Remaining records:", len(remaining))

    print("\nALL REMAINING COMPLAINTS")
    print("-" * 85)

    for index, (_, row) in enumerate(
        remaining.iterrows(), start=1
    ):

        print(f"\nRecord {index}")
        print("Visit ID:", row["visit_id"])
        print("Complaint:", row["chief_complaint"])


if __name__ == "__main__":
    main()
