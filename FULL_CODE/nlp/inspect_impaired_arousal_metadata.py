
import pandas as pd


CANDIDATE_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\impaired_arousal_manual_review.csv"
)

SOURCE_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\altered_sensorium_unseen_audit.csv"
)


def main():

    candidates = pd.read_csv(CANDIDATE_FILE)
    source = pd.read_csv(SOURCE_FILE)

    metadata_columns = [
        "visit_id",
        "triage_level",
        "true_emergency",
        "red_flags",
        "original_detected_concepts",
        "detected_concepts",
    ]

    metadata = source[metadata_columns].copy()

    result = candidates.merge(
        metadata,
        on="visit_id",
        how="left",
        validate="one_to_one"
    )

    print("\nIMPAIRED AROUSAL CANDIDATE METADATA AUDIT")
    print("=" * 85)

    print("Candidate records:", len(candidates))
    print("Records after metadata merge:", len(result))

    print("\nINDIVIDUAL RECORDS")
    print("-" * 85)

    for _, row in result.iterrows():

        print("\nVisit ID:", row["visit_id"])
        print("Candidate group:", row["candidate_group"])
        print("Complaint:", row["chief_complaint"])
        print("Triage level:", row["triage_level"])
        print("True emergency:", row["true_emergency"])
        print("Red flags:", row["red_flags"])
        print(
            "Original concepts:",
            row["original_detected_concepts"]
        )
        print(
            "Corrected concepts:",
            row["detected_concepts"]
        )

    print("\nTRIAGE LEVEL DISTRIBUTION")
    print("-" * 85)

    print(result["triage_level"].value_counts(dropna=False).to_string())

    print("\nEMERGENCY LABEL DISTRIBUTION")
    print("-" * 85)

    print(result["true_emergency"].value_counts(dropna=False).to_string())

    print("\nRED-FLAG VALUE DISTRIBUTION")
    print("-" * 85)

    print(result["red_flags"].value_counts(dropna=False).to_string())


if __name__ == "__main__":
    main()
