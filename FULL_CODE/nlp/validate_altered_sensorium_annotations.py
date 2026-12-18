
import pandas as pd
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = (
    ROOT / "FULL_CODE" / "nlp" / "reports"
    / "altered_sensorium_manual_review.csv"
)

OUTPUT_PATH = (
    ROOT / "FULL_CODE" / "nlp" / "reports"
    / "altered_sensorium_evidence_audit.csv"
)

data = pd.read_csv(INPUT_PATH).fillna("")

def normalize(text):
    text = str(text).lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()

results = []

for _, row in data.iterrows():

    complaint = normalize(row["chief_complaint"])
    evidence = normalize(row["evidence_phrase"])
    concept = row["clinical_concept"]

    if not evidence:
        status = (
            "EXPECTED_EMPTY"
            if concept == "no_evidence"
            else "REVIEW_REQUIRED"
        )

    elif evidence in complaint:
        status = "MATCH"

    else:
        status = "PHRASE_NOT_FOUND"

    results.append({
        "visit_id": row["visit_id"],
        "clinical_concept": concept,
        "evidence_phrase": row["evidence_phrase"],
        "chief_complaint": row["chief_complaint"],
        "evidence_status": status
    })

audit = pd.DataFrame(results)

audit.to_csv(OUTPUT_PATH, index=False)

print("\n========== EVIDENCE AUDIT ==========")

print("Total records:", len(audit))

print("\nEvidence status distribution:")
print(audit["evidence_status"].value_counts().to_string())

print("\nRecords requiring review:")

issues = audit[
    audit["evidence_status"].isin([
        "PHRASE_NOT_FOUND",
        "REVIEW_REQUIRED"
    ])
]

if issues.empty:
    print("No phrase-matching issues detected.")
else:
    print(
        issues[
            ["visit_id", "clinical_concept",
             "evidence_phrase", "chief_complaint"]
        ].to_string(index=False)
    )

print("\nSaved audit:")
print(OUTPUT_PATH)
