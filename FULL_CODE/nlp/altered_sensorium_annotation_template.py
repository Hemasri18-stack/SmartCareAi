
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = (
    ROOT / "FULL_CODE" / "nlp" / "reports"
    / "altered_sensorium_all_examples.csv"
)

OUTPUT_PATH = (
    ROOT / "FULL_CODE" / "nlp" / "reports"
    / "altered_sensorium_manual_review.csv"
)

data = pd.read_csv(INPUT_PATH)

# Columns for manual linguistic annotation.
data["evidence_phrase"] = ""
data["clinical_concept"] = ""
data["temporality"] = ""
data["review_notes"] = ""

data.to_csv(OUTPUT_PATH, index=False)

print("Manual annotation template created.")
print("Total records:", len(data))

print("\nColumns to complete:")
print("1. evidence_phrase")
print("2. clinical_concept")
print("3. temporality")
print("4. review_notes")

print("\nOutput:")
print(OUTPUT_PATH)
