
import pandas as pd
import numpy as np
import joblib

from pathlib import Path
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    balanced_accuracy_score,
    mean_absolute_error,
    cohen_kappa_score
)

# --------------------------------------------------
# 1. PATH CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path(r"E:\zenith\data\final_experiment")

MODEL_PATH = Path(
    r"E:\zenith\models\final_calibrated_rf.joblib"
)

OUTPUT_DIR = Path(
    r"E:\zenith\models\final_test_results\missing_feature_robustness"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TEST_FILE = DATA_DIR / "final_test.csv"

# --------------------------------------------------
# 2. LOAD MODEL AND TEST DATA
# --------------------------------------------------

print("Loading model and test dataset...")

model = joblib.load(MODEL_PATH)
test = pd.read_csv(TEST_FILE)

TARGET = "triage_acuity"

FEATURES = list(model.feature_names_in_)

X_test = test[FEATURES].copy()
y_true = test[TARGET].astype(int)

# Convert missing pain sentinel to NaN.
X_test["pain_score"] = X_test["pain_score"].replace(
    -1, np.nan
)

CLASSES = [1, 2, 3, 4, 5]

print("Test shape:", X_test.shape)
print("Number of features:", len(FEATURES))

# --------------------------------------------------
# 3. DEFINE FEATURE GROUPS
# --------------------------------------------------

# Individual clinical measurements.
individual_features = [
    "systolic_bp",
    "diastolic_bp",
    "heart_rate",
    "respiratory_rate",
    "temperature_c",
    "spo2",
    "gcs_total"
]

# Blood pressure measurements together.
blood_pressure = [
    "systolic_bp",
    "diastolic_bp"
]

# Major vital signs together.
all_vital_signs = [
    "systolic_bp",
    "diastolic_bp",
    "heart_rate",
    "respiratory_rate",
    "temperature_c",
    "spo2"
]

# All listed measurements, including consciousness score.
all_clinical_measurements = all_vital_signs + [
    "gcs_total"
]

# Verify that the features exist.
all_requested = set(
    individual_features +
    all_vital_signs +
    all_clinical_measurements
)

missing_features = all_requested - set(FEATURES)

if missing_features:
    raise ValueError(
        f"Features not found in model: {missing_features}"
    )

# --------------------------------------------------
# 4. DEFINE MISSINGNESS SCENARIOS
# --------------------------------------------------

scenarios = {
    "Baseline": [],
    "Missing_Systolic_BP": ["systolic_bp"],
    "Missing_Diastolic_BP": ["diastolic_bp"],
    "Missing_Heart_Rate": ["heart_rate"],
    "Missing_Respiratory_Rate": ["respiratory_rate"],
    "Missing_Temperature": ["temperature_c"],
    "Missing_SpO2": ["spo2"],
    "Missing_GCS": ["gcs_total"],
    "Missing_Blood_Pressure": blood_pressure,
    "Missing_All_Vital_Signs": all_vital_signs,
    "Missing_All_Clinical_Measurements":
        all_clinical_measurements
}

# --------------------------------------------------
# 5. DEFINE DIRECTIONAL COST MATRIX
# --------------------------------------------------

# Actual acuity is represented by rows.
# Predicted acuity is represented by columns.
#
# Undertriage: predicted class > actual class.
# Overtriage: predicted class < actual class.
#
# Experimental cost ratio:
# Undertriage = 2
# Overtriage = 1

cost_matrix = np.zeros((5, 5))

for actual in CLASSES:

    for predicted in CLASSES:

        if predicted > actual:
            cost_matrix[actual - 1, predicted - 1] = (
                2 * (predicted - actual)
            )

        elif predicted < actual:
            cost_matrix[actual - 1, predicted - 1] = (
                1 * (actual - predicted)
            )

# --------------------------------------------------
# 6. EVALUATION FUNCTION
# --------------------------------------------------

def evaluate_predictions(
    y_true,
    predictions,
    probabilities,
    scenario
):

    errors = predictions - y_true

    undertriage = int((errors > 0).sum())
    overtriage = int((errors < 0).sum())

    # High acuity means ESI 1 or ESI 2.
    high_acuity_mask = y_true.isin([1, 2])

    high_acuity_recall = (
        (predictions[high_acuity_mask] <= 2).sum()
        / high_acuity_mask.sum()
    )

    # Expected reference cost.
    # Each row represents one patient's predicted probabilities.
    
    realised_costs = cost_matrix[
    y_true.to_numpy() - 1,
    predictions.to_numpy() - 1
]

    # Multiclass Brier score:
    # Mean sum of squared differences across all classes.
    actual_one_hot = np.column_stack([
        (y_true.to_numpy() == acuity).astype(int)
        for acuity in CLASSES
    ])

    multiclass_brier = np.mean(
        np.sum(
            (probabilities - actual_one_hot) ** 2,
            axis=1
        )
    )

    return {
        "Scenario": scenario,
        "Accuracy": accuracy_score(y_true, predictions),
        "Macro_F1": f1_score(
            y_true, predictions,
            labels=CLASSES,
            average="macro",
            zero_division=0
        ),
        "Balanced_Accuracy": balanced_accuracy_score(
            y_true, predictions
        ),
        "MAE": mean_absolute_error(y_true, predictions),
        "QWK": cohen_kappa_score(
            y_true, predictions,
            weights="quadratic"
        ),
        "Undertriage_Count": undertriage,
        "Undertriage_Rate": undertriage / len(y_true),
        "Overtriage_Count": overtriage,
        "Overtriage_Rate": overtriage / len(y_true),
        "High_Acuity_Recall": high_acuity_recall,
        "Mean_Reference_Cost": realised_costs.mean(),
        "Multiclass_Brier": multiclass_brier
    }

# --------------------------------------------------
# 7. RUN ROBUSTNESS EXPERIMENTS
# --------------------------------------------------

results = []

for scenario_name, masked_features in scenarios.items():

    print(f"\nEvaluating scenario: {scenario_name}")

    X_scenario = X_test.copy()

    # Artificially remove selected measurements.
    if masked_features:
        X_scenario[masked_features] = np.nan

    # Generate calibrated class probabilities.
    probabilities = model.predict_proba(X_scenario)

    # Ordinary Argmax policy.
    argmax_predictions = pd.Series(
        model.classes_[np.argmax(probabilities, axis=1)],
        index=y_true.index
    ).astype(int)

    # Directional 2:1 policy.
    expected_costs = probabilities @ cost_matrix

    directional_predictions = pd.Series(
        model.classes_[np.argmin(expected_costs, axis=1)],
        index=y_true.index
    ).astype(int)

    # Evaluate both policies.
    argmax_result = evaluate_predictions(
        y_true,
        argmax_predictions,
        probabilities,
        scenario_name + "_Argmax"
    )

    directional_result = evaluate_predictions(
        y_true,
        directional_predictions,
        probabilities,
        scenario_name + "_Directional"
    )

    results.append(argmax_result)
    results.append(directional_result)

# --------------------------------------------------
# 8. SAVE RESULTS
# --------------------------------------------------

results_df = pd.DataFrame(results)

results_df.to_csv(
    OUTPUT_DIR / "missing_feature_robustness_results.csv",
    index=False
)

print("\n===== MISSING-FEATURE ROBUSTNESS RESULTS =====")

print(
    results_df.round(4).to_string(index=False)
)

# --------------------------------------------------
# 9. CALCULATE PERFORMANCE DEGRADATION
# --------------------------------------------------

baseline = results_df[
    results_df["Scenario"] == "Baseline_Argmax"
].iloc[0]

argmax_results = results_df[
    results_df["Scenario"].str.endswith("_Argmax")
].copy()

argmax_results["Accuracy_Drop"] = (
    baseline["Accuracy"] - argmax_results["Accuracy"]
)

argmax_results["Macro_F1_Drop"] = (
    baseline["Macro_F1"] - argmax_results["Macro_F1"]
)

argmax_results.to_csv(
    OUTPUT_DIR / "argmax_performance_degradation.csv",
    index=False
)

print("\n===== ARGMAX PERFORMANCE DEGRADATION =====")

print(
    argmax_results[
        [
            "Scenario",
            "Accuracy_Drop",
            "Macro_F1_Drop"
        ]
    ].round(4).to_string(index=False)
)

print("\nResults saved to:")
print(OUTPUT_DIR)

print("\nMISSING-FEATURE ROBUSTNESS ANALYSIS COMPLETED.")
