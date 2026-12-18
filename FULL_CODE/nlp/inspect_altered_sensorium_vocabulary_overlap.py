
import pandas as pd
import re

VOCAB_PATH = (
    "FULL_CODE/nlp/reports/"
    "altered_sensorium_vocabulary_v2.csv"
)

AUDIT_PATH = (
    "FULL_CODE/nlp/reports/"
    "altered_sensorium_vocabulary_coverage_audit.csv"
)

vocabulary = pd.read_csv(VOCAB_PATH)
audit = pd.read_csv(AUDIT_PATH)

patterns = [
    "sleep",
    "dull",
    "sust",
    "सुस्त",
    "बेहोश",
    "behosh",
    "hosh",
    "awake",
    "alert",
    "unresponsive",
    "response",
]

print("\nRELATED PRODUCTION VOCABULARY INSPECTION")
print("=" * 75)

for pattern in patterns:

    matches = vocabulary[
        vocabulary["phrase"]
        .astype(str)
        .str.contains(
            re.escape(pattern),
            case=False,
            regex=True
        )
    ]

    if not matches.empty:

        print(f"\nSearch expression: {pattern}")

        for _, row in matches.iterrows():

            print(
                f"  {row['phrase']} "
                f"-> {row['clinical_concept']}"
            )


print("\nUNMATCHED REVIEWED EVIDENCE")
print("=" * 75)

unmatched = audit[
    audit["spelling_match_count"] == 0
]

for _, row in unmatched.iterrows():

    print("\nVisit ID:", row["visit_id"])
    print("Concept:", row["reviewed_concept"])
    print("Evidence:", row["evidence_phrase"])


print("\nTotal vocabulary phrases:", len(vocabulary))
print("Unmatched reviewed records:", len(unmatched))
