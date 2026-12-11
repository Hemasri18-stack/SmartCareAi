
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = (
    ROOT / "FULL_CODE" / "nlp" / "reports"
    / "red_flag_complaint_examples.csv"
)

OUTPUT_PATH = (
    ROOT / "FULL_CODE" / "nlp" / "reports"
    / "altered_sensorium_all_examples.csv"
)

data = pd.read_csv(INPUT_PATH)

filtered = data[
    data["red_flag_code"] == "RF_ALTERED_SENSORIUM"
].copy()

filtered.to_csv(OUTPUT_PATH, index=False)

print("Altered sensorium examples:", len(filtered))
print("\nAll complaint examples:\n")

for i, row in enumerate(
    filtered["chief_complaint"].fillna("[Missing complaint]"),
    start=1
):
    print(f"{i}. {row}")

print("\nSaved to:")
print(OUTPUT_PATH)
