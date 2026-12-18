
import pandas as pd
import numpy as np
import joblib

from pathlib import Path

from sklearn.metrics import (
    accuracy_score,
    mean_absolute_error,
    cohen_kappa_score,
    log_loss,
    confusion_matrix
)

# --------------------------------------------------
# 1. Paths
# --------------------------------------------------

DATA_PATH = Path(
    r"E:\zenith\data\final_experiment\policy_development.csv"
)

MODEL_DIR = Path(
    r"E:\zenith\models\ablation_experiment"
)

FEATURE_PATH = Path(
    r"E:\zenith\models\final_model_features.joblib"
)

OUTPUT_DIR = Path(
    r"E:\zenith\models\ablation_experiment\subgroup_results"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# 2. Load dataset and models
# --------------------------------------------------

print("Loading policy-development dataset...")

df = pd.read_csv(DATA_PATH)

features = joblib.load(FEATURE_PATH)

model_enabled = joblib.load(
    MODEL_DIR / "Indicators_Enabled.joblib"
)

model_disabled = joblib.load(
    MODEL_DIR / "Indicators_Disabled.joblib"
)

X = df[features].copy()
y = df["triage_acuity"].copy()

# --------------------------------------------------
# 3. Identify missingness groups
# --------------------------------------------------

critical_features = [
    "systolic_bp",
    "diastolic_bp",
    "heart_rate",
    "respiratory_rate",
    "temperature_c",
    "spo2",
    "gcs_total"
]

missing_count = X[critical_features].isna().sum(axis=1)

groups = {
    "Complete": missing_count == 0,
    "Incomplete": missing_count > 0
}

# --------------------------------------------------
# 4. Generate predictions
# --------------------------------------------------

print("\nGenerating predictions...")

prob_enabled = model_enabled.predict_proba(X)
prob_disabled = model_disabled.predict_proba(X)

pred_enabled = model_enabled.predict(X)
pred_disabled = model_disabled.predict(X)

# --------------------------------------------------
# 5. Evaluation function
# --------------------------------------------------

def evaluate_subset(name, mask, y_true, predictions,
                    probabilities):

    actual = y_true.loc[mask]
    predicted = predictions[mask]
    probability = probabilities[mask.to_numpy()]

    if len(actual) == 0:
        return None

    return {
        "Group": name,
        "Patient_Count": len(actual),
        "Accuracy": accuracy_score(actual, predicted),
        "MAE": mean_absolute_error(actual, predicted),
        "QWK": cohen_kappa_score(
            actual,
            predicted,
            weights="quadratic"
        ),
        "Log_Loss": log_loss(
            actual,
            probability,
            labels=[1, 2, 3, 4, 5]
        )
    }

# --------------------------------------------------
# 6. Evaluate both models by subgroup
# --------------------------------------------------

results = []

predictions_by_model = {
    "Indicators_Enabled": (pred_enabled, prob_enabled),
    "Indicators_Disabled": (pred_disabled, prob_disabled)
}

for model_name, (predictions, probabilities) in (
    predictions_by_model.items()
):

    print("\n" + "=" * 65)
    print("MODEL:", model_name)
    print("=" * 65)

    for group_name, mask in groups.items():

        metrics = evaluate_subset(
            group_name,
            mask,
            y,
            predictions,
            probabilities
        )

        if metrics is not None:
            metrics["Model"] = model_name
            results.append(metrics)

            print("\nGroup:", group_name)

            for key, value in metrics.items():
                print(f"{key}: {value}")

            # Save confusion matrix
            matrix = confusion_matrix(
                y.loc[mask],
                predictions[mask],
                labels=[1, 2, 3, 4, 5]
            )

            matrix_df = pd.DataFrame(
                matrix,
                index=[1, 2, 3, 4, 5],
                columns=[1, 2, 3, 4, 5]
            )

            matrix_path = OUTPUT_DIR / (
                f"{model_name}_{group_name}_confusion.csv"
            )

            matrix_df.to_csv(matrix_path)

# --------------------------------------------------
# 7. Save comparison
# --------------------------------------------------

results_df = pd.DataFrame(results)

print("\n===== SUBGROUP COMPARISON =====")
print(results_df.to_string(index=False))

results_df.to_csv(
    OUTPUT_DIR / "subgroup_comparison.csv",
    index=False
)

print("\nEvaluation completed successfully.")
print("Results saved to:", OUTPUT_DIR)
