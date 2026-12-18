
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FILE_PATH = (
    ROOT / "FULL_CODE" / "nlp" / "reports"
    / "altered_sensorium_manual_review.csv"
)

data = pd.read_csv(FILE_PATH).fillna("")

corrections = {
    "OPD-027TK3ZP":
        "confused h, ulta seedha bol raha hai",

    "OPD-HXDRSC9O":
        "neend mein hai bulane par halka jawab"
}

for visit_id, evidence in corrections.items():

    mask = data["visit_id"] == visit_id

    if mask.sum() != 1:
        raise ValueError(
            f"Expected exactly one record for {visit_id}"
        )

    data.loc[mask, "evidence_phrase"] = evidence

data.to_csv(FILE_PATH, index=False)

print("Evidence corrections saved.")

for visit_id in corrections:
    row = data[data["visit_id"] == visit_id].iloc[0]

    print("\nVisit ID:", visit_id)
    print("Evidence:", row["evidence_phrase"])
    print("Complaint:", row["chief_complaint"])
