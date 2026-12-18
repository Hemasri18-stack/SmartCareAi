
import sys
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# 1. Import the lethargy detector
# --------------------------------------------------

CURRENT_DIR = Path(__file__).resolve().parent

sys.path.insert(0, str(CURRENT_DIR))

from detect_lethargy import detect_lethargy


# --------------------------------------------------
# 2. Load the manually annotated dataset
# --------------------------------------------------

INPUT_FILE = (
    CURRENT_DIR
    / "reports"
    / "lethargy_manual_annotation_template.csv"
)

df = pd.read_csv(INPUT_FILE)


# --------------------------------------------------
# 3. Validate required columns
# --------------------------------------------------

required_columns = [
    "visit_id",
    "chief_complaint",
    "LETHARGY_OR_REDUCED_ACTIVITY_manual",
]

for column in required_columns:

    if column not in df.columns:
        raise ValueError(
            f"Required column missing: {column}"
        )


# --------------------------------------------------
# 4. Generate detector predictions
# --------------------------------------------------

predictions = []
evidence_list = []

for complaint in df["chief_complaint"].fillna(""):

    result = detect_lethargy(complaint)

    predictions.append(result["detected"])

    evidence_list.append(
        "; ".join(result["evidence"])
    )


df["predicted_lethargy"] = predictions
df["detector_evidence"] = evidence_list


# --------------------------------------------------
# 5. Convert manual annotations into binary labels
# --------------------------------------------------

df["manual_label"] = (
    df["LETHARGY_OR_REDUCED_ACTIVITY_manual"]
    .astype(str)
    .str.strip()
    .str.upper()
)

valid_labels = {"EXPLICIT", "NOT_PRESENT"}

unexpected_labels = (
    set(df["manual_label"].unique()) - valid_labels
)

if unexpected_labels:
    raise ValueError(
        f"Unexpected annotation values: {unexpected_labels}"
    )

y_true = df["manual_label"] == "EXPLICIT"
y_pred = df["predicted_lethargy"]


# --------------------------------------------------
# 6. Calculate confusion matrix values
# --------------------------------------------------

tp = int(((y_true == True) & (y_pred == True)).sum())

tn = int(((y_true == False) & (y_pred == False)).sum())

fp = int(((y_true == False) & (y_pred == True)).sum())

fn = int(((y_true == True) & (y_pred == False)).sum())

total = len(df)

accuracy = (tp + tn) / total if total else 0

precision = (
    tp / (tp + fp)
    if (tp + fp) > 0 else 0
)

recall = (
    tp / (tp + fn)
    if (tp + fn) > 0 else 0
)

f1 = (
    2 * precision * recall / (precision + recall)
    if (precision + recall) > 0 else 0
)


# --------------------------------------------------
# 7. Display validation results
# --------------------------------------------------

print("\nLETHARGY DETECTOR VALIDATION")
print("=" * 75)

print("Total records:", total)

print("\nCONFUSION MATRIX")
print("-" * 75)

print("True Positives :", tp)
print("True Negatives :", tn)
print("False Positives:", fp)
print("False Negatives:", fn)

print("\nPERFORMANCE METRICS")
print("-" * 75)

print(f"Accuracy : {accuracy:.4f}")
print(f"Precision: {precision:.4f}")
print(f"Recall   : {recall:.4f}")
print(f"F1-score : {f1:.4f}")


# --------------------------------------------------
# 8. Display individual mismatches
# --------------------------------------------------

mismatches = df[
    y_true != y_pred
]

print("\nMISMATCH ANALYSIS")
print("=" * 75)

print("Total mismatches:", len(mismatches))

if mismatches.empty:

    print("No mismatches found.")

else:

    for _, row in mismatches.iterrows():

        print("\nVisit ID:", row["visit_id"])

        print("Complaint:", row["chief_complaint"])

        print("Manual annotation:", row["manual_label"])

        print(
            "Detector prediction:",
            row["predicted_lethargy"]
        )

        print(
            "Matched evidence:",
            row["detector_evidence"]
        )


# --------------------------------------------------
# 9. Save validation results
# --------------------------------------------------

OUTPUT_FILE = (
    CURRENT_DIR
    / "reports"
    / "lethargy_detector_validation.csv"
)

df.to_csv(OUTPUT_FILE, index=False)

print("\nSaved validation results to:")
print(OUTPUT_FILE)
