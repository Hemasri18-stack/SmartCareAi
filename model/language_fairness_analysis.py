
import pandas as pd
import numpy as np

from pathlib import Path
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    recall_score
)

# ============================================================
# 1. PATHS
# ============================================================

BASE_DIR = Path(r"E:\zenith")

DATA_PATH = (
    BASE_DIR / "data" / "final_experiment"
    / "final_test.csv"
)

PREDICTION_PATH = (
    BASE_DIR / "models" / "final_test_results"
    / "final_test_predictions.csv"
)

OUTPUT_DIR = (
    BASE_DIR / "models" / "final_test_results"
)

CLASSES = [1, 2, 3, 4, 5]

MIN_GROUP_SIZE = 100

# ============================================================
# 2. LOAD DATA
# ============================================================

test_df = pd.read_csv(DATA_PATH)

predictions_df = pd.read_csv(PREDICTION_PATH)

if len(test_df) != len(predictions_df):
    raise ValueError("Test and prediction row counts differ.")

if not np.array_equal(
    test_df["triage_acuity"].to_numpy(),
    predictions_df["Actual_Acuity"].to_numpy()
):
    raise ValueError("Actual labels do not match.")

# ============================================================
# 3. COMBINE LANGUAGE AND PREDICTIONS
# ============================================================

analysis_df = pd.DataFrame({
    "language": test_df["language"],
    "actual": predictions_df["Actual_Acuity"],
    "predicted": predictions_df["Directional_Prediction"]
})

analysis_df["error"] = (
    analysis_df["predicted"] - analysis_df["actual"]
)

analysis_df["undertriage"] = (
    analysis_df["error"] > 0
)

analysis_df["overtriage"] = (
    analysis_df["error"] < 0
)

# ESI 1 or 2 are treated as high-acuity reference cases.
analysis_df["high_acuity_actual"] = (
    analysis_df["actual"] <= 2
)

analysis_df["high_acuity_predicted"] = (
    analysis_df["predicted"] <= 2
)

# ============================================================
# 4. CALCULATE LANGUAGE-WISE METRICS
# ============================================================

results = []

for language, group in analysis_df.groupby(
    "language",
    dropna=False
):

    support = len(group)

    if support < MIN_GROUP_SIZE:
        continue

    y_true = group["actual"]
    y_pred = group["predicted"]

    high_acuity_mask = y_true <= 2

    high_acuity_recall = np.nan

    if high_acuity_mask.sum() > 0:

        high_acuity_recall = np.mean(
            y_pred[high_acuity_mask] <= 2
        )

    results.append({

        "Language": str(language),

        "Support": support,

        "Accuracy": accuracy_score(
            y_true, y_pred
        ),

        "Macro_F1": f1_score(
            y_true,
            y_pred,
            labels=CLASSES,
            average="macro",
            zero_division=0
        ),

        "Undertriage_Count": int(
            group["undertriage"].sum()
        ),

        "Undertriage_Rate": (
            group["undertriage"].mean() * 100
        ),

        "Overtriage_Rate": (
            group["overtriage"].mean() * 100
        ),

        "High_Acuity_Recall": high_acuity_recall

    })

# ============================================================
# 5. DISPLAY RESULTS
# ============================================================

results_df = pd.DataFrame(results)

if results_df.empty:
    raise ValueError(
        "No language group has sufficient observations."
    )

results_df = results_df.sort_values(
    "Support",
    ascending=False
)

print("\n===== LANGUAGE-WISE SAFETY ANALYSIS =====")

print(
    results_df.round(4).to_string(index=False)
)

# ============================================================
# 6. SAVE RESULTS
# ============================================================

output_path = (
    OUTPUT_DIR / "language_fairness_results.csv"
)

results_df.to_csv(
    output_path,
    index=False
)

print("\nResults saved to:")
print(output_path)
