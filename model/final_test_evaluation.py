
import joblib
import numpy as np
import pandas as pd

from pathlib import Path
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    cohen_kappa_score
)

# ============================================================
# 1. PATHS AND CONFIGURATION
# ============================================================

BASE_DIR = Path(r"E:\zenith")
DATA_DIR = BASE_DIR / "data" / "final_experiment"
MODEL_DIR = BASE_DIR / "models"

TEST_PATH = DATA_DIR / "final_test.csv"
MODEL_PATH = MODEL_DIR / "final_calibrated_rf.joblib"

OUTPUT_DIR = MODEL_DIR / "final_test_results"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CLASSES = np.array([1, 2, 3, 4, 5])

UNDERTRIAGE_PENALTY = 2
OVERTRIAGE_PENALTY = 1

# ============================================================
# 2. LOAD FINAL TEST DATA AND TRAINED MODEL
# ============================================================

print("Loading final test dataset...")

test_df = pd.read_csv(TEST_PATH)

print("Final test shape:", test_df.shape)

print("\nLoading previously trained calibrated model...")

model = joblib.load(MODEL_PATH)

print("Model loaded successfully.")

# ============================================================
# 3. DEFINE THE ORIGINAL MODEL FEATURES
# ============================================================

numerical_features = [
    "age",
    "arrival_hour",
    "arrival_month",
    "systolic_bp",
    "diastolic_bp",
    "heart_rate",
    "respiratory_rate",
    "temperature_c",
    "spo2",
    "gcs_total",
    "pain_score",
    "weight_kg",
    "height_cm",
    "num_prior_ed_visits_12m",
    "num_prior_admissions_12m",
    "num_active_medications",
    "num_comorbidities"
]

categorical_features = [
    "sex",
    "language",
    "insurance_type",
    "arrival_mode",
    "arrival_day",
    "transport_origin",
    "pain_location",
    "mental_status_triage",
    "chief_complaint_system"
]

binary_features = [
    column for column in test_df.columns
    if column.startswith("hx_")
]

feature_columns = (
    numerical_features
    + categorical_features
    + binary_features
)

# Check that all expected features are present.

missing_features = [
    column for column in feature_columns
    if column not in test_df.columns
]

if missing_features:
    raise ValueError(
        f"Missing expected model features: {missing_features}"
    )

if "triage_acuity" not in test_df.columns:
    raise ValueError("Final test target is missing.")

# ============================================================
# 4. PREPARE TEST FEATURES AND ACTUAL LABELS
# ============================================================

X_test = test_df[feature_columns].copy()

y_actual = test_df["triage_acuity"].astype(int).to_numpy()

# The value -1 represents an unrecorded pain score.
# Convert it to NaN, matching training-time preprocessing.

X_test["pain_score"] = X_test["pain_score"].replace(-1, np.nan)

print("\nTest features:", X_test.shape)
print("Test target distribution:")
print(pd.Series(y_actual).value_counts().sort_index())

# ============================================================
# 5. GENERATE CALIBRATED PROBABILITIES
# ============================================================

print("\nGenerating calibrated probabilities...")

probabilities = model.predict_proba(X_test)

model_classes = model.classes_

if not np.array_equal(model_classes, CLASSES):
    raise ValueError(
        f"Unexpected model classes: {model_classes}"
    )

print("Probability matrix shape:", probabilities.shape)

# ============================================================
# 6. ORDINARY ARGMAX PREDICTIONS
# ============================================================

ordinary_predictions = model_classes[
    np.argmax(probabilities, axis=1)
]

# ============================================================
# 7. CREATE DIRECTIONAL COST MATRIX
# ============================================================

def create_cost_matrix(
    undertriage_penalty,
    overtriage_penalty
):

    cost_matrix = np.zeros(
        (len(CLASSES), len(CLASSES))
    )

    for i, actual_class in enumerate(CLASSES):

        for j, predicted_class in enumerate(CLASSES):

            distance = abs(
                predicted_class - actual_class
            )

            if predicted_class > actual_class:

                # Less urgent prediction than actual acuity.
                cost_matrix[i, j] = (
                    undertriage_penalty * distance
                )

            elif predicted_class < actual_class:

                # More urgent prediction than actual acuity.
                cost_matrix[i, j] = (
                    overtriage_penalty * distance
                )

    return cost_matrix


reference_cost_matrix = create_cost_matrix(
    UNDERTRIAGE_PENALTY,
    OVERTRIAGE_PENALTY
)

# ============================================================
# 8. APPLY THE FROZEN DIRECTIONAL DECISION POLICY
# ============================================================

expected_cost = probabilities @ reference_cost_matrix

policy_predictions = CLASSES[
    np.argmin(expected_cost, axis=1)
]

# ============================================================
# 9. EVALUATION FUNCTION
# ============================================================

def evaluate_predictions(name, predictions):

    errors = predictions - y_actual

    undertriage_count = np.sum(errors > 0)
    overtriage_count = np.sum(errors < 0)

    actual_indices = np.searchsorted(
        CLASSES, y_actual
    )

    predicted_indices = np.searchsorted(
        CLASSES, predictions
    )

    realised_costs = reference_cost_matrix[
        actual_indices,
        predicted_indices
    ]

    # Convert labels into one-hot vectors for multiclass Brier score.

    actual_one_hot = np.eye(len(CLASSES))[
        actual_indices
    ]

    brier_score = np.mean(
        np.sum(
            (probabilities - actual_one_hot) ** 2,
            axis=1
        )
    )

    return {
        "Policy": name,
        "Accuracy": accuracy_score(
            y_actual, predictions
        ),
        "Macro_F1": f1_score(
            y_actual,
            predictions,
            average="macro"
        ),
        "Balanced_Accuracy": balanced_accuracy_score(
            y_actual, predictions
        ),
        "MAE": mean_absolute_error(
            y_actual, predictions
        ),
        "QWK": cohen_kappa_score(
            y_actual,
            predictions,
            weights="quadratic"
        ),
        "Undertriage_Count": undertriage_count,
        "Undertriage_Rate": (
            undertriage_count / len(y_actual) * 100
        ),
        "Overtriage_Count": overtriage_count,
        "Overtriage_Rate": (
            overtriage_count / len(y_actual) * 100
        ),
        "Mean_Reference_Cost": np.mean(
            realised_costs
        ),
        "Multiclass_Brier": brier_score
    }


# ============================================================
# 10. COMPARE THE TWO FROZEN DECISION POLICIES
# ============================================================

results = []

results.append(
    evaluate_predictions(
        "Ordinary Argmax",
        ordinary_predictions
    )
)

results.append(
    evaluate_predictions(
        "Directional Cost (2:1)",
        policy_predictions
    )
)

results_df = pd.DataFrame(results)

print("\n===== FINAL TEST POLICY COMPARISON =====")

print(
    results_df.round(4).to_string(index=False)
)

# ============================================================
# 11. CLASS-WISE PERFORMANCE
# ============================================================

print("\n===== CLASSIFICATION REPORT =====")

report = classification_report(
    y_actual,
    policy_predictions,
    labels=CLASSES,
    output_dict=True,
    zero_division=0
)

report_df = pd.DataFrame(report).transpose()

print(report_df.round(4))

# ============================================================
# 12. CONFUSION MATRIX
# ============================================================

cm = confusion_matrix(
    y_actual,
    policy_predictions,
    labels=CLASSES
)

cm_df = pd.DataFrame(
    cm,
    index=[f"Actual_{c}" for c in CLASSES],
    columns=[f"Predicted_{c}" for c in CLASSES]
)

print("\n===== CONFUSION MATRIX =====")

print(cm_df)

# ============================================================
# 13. SAVE FINAL RESULTS
# ============================================================

results_df.to_csv(
    OUTPUT_DIR / "final_policy_comparison.csv",
    index=False
)

report_df.to_csv(
    OUTPUT_DIR / "final_classification_report.csv"
)

cm_df.to_csv(
    OUTPUT_DIR / "final_confusion_matrix.csv"
)

prediction_df = pd.DataFrame({
    "Actual_Acuity": y_actual,
    "Argmax_Prediction": ordinary_predictions,
    "Directional_Prediction": policy_predictions
})

prediction_df.to_csv(
    OUTPUT_DIR / "final_test_predictions.csv",
    index=False
)

print("\nAll final test results saved to:")
print(OUTPUT_DIR)

print("\nFINAL TEST EVALUATION COMPLETED.")
