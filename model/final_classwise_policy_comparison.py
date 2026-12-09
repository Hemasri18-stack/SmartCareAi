
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.metrics import classification_report, confusion_matrix

# --------------------------------------------------
# 1. PATH CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(r"E:\zenith\models\final_test_results")

INPUT_FILE = BASE_DIR / "final_test_predictions.csv"

OUTPUT_DIR = BASE_DIR / "classwise_policy_comparison"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# 2. LOAD FINAL TEST PREDICTIONS
# --------------------------------------------------

df = pd.read_csv(INPUT_FILE)

print("Dataset shape:", df.shape)
print("Available columns:", df.columns.tolist())

# --------------------------------------------------
# 3. COLUMN CONFIGURATION
# --------------------------------------------------

# Update these names if your CSV uses different names.
ACTUAL_COL = "Actual_Acuity"
ARGMAX_COL = "Argmax_Prediction"
POLICY_COL = "Directional_Prediction"

required_columns = [
    ACTUAL_COL,
    ARGMAX_COL,
    POLICY_COL
]

missing = [
    col for col in required_columns
    if col not in df.columns
]

if missing:
    raise ValueError(
        f"Missing columns: {missing}. "
        "Check the available columns printed above."
    )

y_true = df[ACTUAL_COL].astype(int)
y_argmax = df[ARGMAX_COL].astype(int)
y_policy = df[POLICY_COL].astype(int)

CLASSES = [1, 2, 3, 4, 5]

# --------------------------------------------------
# 4. CLASS-WISE ERROR ANALYSIS
# --------------------------------------------------

def calculate_classwise_errors(y_true, y_pred, model_name):

    results = []

    for acuity in CLASSES:

        mask = y_true == acuity

        total = int(mask.sum())

        correct = int(
            ((y_true == acuity) & (y_pred == acuity)).sum()
        )

        # Higher ESI number means lower urgency.
        undertriage = int(
            ((y_true == acuity) & (y_pred > acuity)).sum()
        )

        # Lower ESI number means higher urgency.
        overtriage = int(
            ((y_true == acuity) & (y_pred < acuity)).sum()
        )

        results.append({
            "Model": model_name,
            "Acuity": acuity,
            "Total": total,
            "Correct": correct,
            "Undertriage": undertriage,
            "Overtriage": overtriage,
            "Correct_Rate_%": round(correct / total * 100, 2),
            "Undertriage_Rate_%": round(
                undertriage / total * 100, 2
            ),
            "Overtriage_Rate_%": round(
                overtriage / total * 100, 2
            )
        })

    return pd.DataFrame(results)


argmax_errors = calculate_classwise_errors(
    y_true, y_argmax, "Ordinary Argmax"
)

policy_errors = calculate_classwise_errors(
    y_true, y_policy, "Directional 2:1"
)

comparison = pd.concat(
    [argmax_errors, policy_errors],
    ignore_index=True
)

print("\n===== CLASS-WISE ERROR COMPARISON =====")
print(comparison.to_string(index=False))

comparison.to_csv(
    OUTPUT_DIR / "classwise_error_comparison.csv",
    index=False
)

# --------------------------------------------------
# 5. CLASSIFICATION REPORT COMPARISON
# --------------------------------------------------

report_argmax = classification_report(
    y_true,
    y_argmax,
    labels=CLASSES,
    output_dict=True,
    zero_division=0
)

report_policy = classification_report(
    y_true,
    y_policy,
    labels=CLASSES,
    output_dict=True,
    zero_division=0
)

report_comparison = pd.concat(
    [
        pd.DataFrame(report_argmax).transpose().add_prefix(
            "Argmax_"
        ),
        pd.DataFrame(report_policy).transpose().add_prefix(
            "Directional_"
        )
    ],
    axis=1
)

print("\n===== CLASSIFICATION REPORT COMPARISON =====")
print(report_comparison.round(4).to_string())

report_comparison.to_csv(
    OUTPUT_DIR / "classification_report_comparison.csv"
)

# --------------------------------------------------
# 6. CONFUSION MATRICES
# --------------------------------------------------

cm_argmax = confusion_matrix(
    y_true, y_argmax, labels=CLASSES
)

cm_policy = confusion_matrix(
    y_true, y_policy, labels=CLASSES
)

cm_argmax_df = pd.DataFrame(
    cm_argmax,
    index=[f"Actual_{c}" for c in CLASSES],
    columns=[f"Predicted_{c}" for c in CLASSES]
)

cm_policy_df = pd.DataFrame(
    cm_policy,
    index=[f"Actual_{c}" for c in CLASSES],
    columns=[f"Predicted_{c}" for c in CLASSES]
)

cm_argmax_df.to_csv(
    OUTPUT_DIR / "argmax_confusion_matrix.csv"
)

cm_policy_df.to_csv(
    OUTPUT_DIR / "directional_confusion_matrix.csv"
)

print("\n===== ARGMAX CONFUSION MATRIX =====")
print(cm_argmax_df)

print("\n===== DIRECTIONAL CONFUSION MATRIX =====")
print(cm_policy_df)

# --------------------------------------------------
# 7. UNDERTRIAGE TRANSITION DETAILS
# --------------------------------------------------

transitions = []

for acuity in CLASSES:

    for predicted in CLASSES:

        if predicted <= acuity:
            continue

        argmax_count = int(
            ((y_true == acuity) & (y_argmax == predicted)).sum()
        )

        policy_count = int(
            ((y_true == acuity) & (y_policy == predicted)).sum()
        )

        transitions.append({
            "Actual_Acuity": acuity,
            "Predicted_Acuity": predicted,
            "Argmax_Count": argmax_count,
            "Directional_Count": policy_count
        })

transition_df = pd.DataFrame(transitions)

transition_df.to_csv(
    OUTPUT_DIR / "undertriage_transitions.csv",
    index=False
)

print("\n===== UNDERTRIAGE TRANSITIONS =====")
print(transition_df.to_string(index=False))

# --------------------------------------------------
# 8. SAVE COMPLETION SUMMARY
# --------------------------------------------------

print("\nAll outputs saved to:")
print(OUTPUT_DIR)

print("\nCLASS-WISE POLICY COMPARISON COMPLETED.")
