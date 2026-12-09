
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
# 1. PATHS
# --------------------------------------------------

DATA_DIR = Path(r"E:\zenith\data\final_experiment")
MODEL_DIR = Path(r"E:\zenith\models")

# --------------------------------------------------
# 2. LOAD POLICY DEVELOPMENT DATA
# --------------------------------------------------

development = pd.read_csv(
    DATA_DIR / "policy_development.csv"
)

development["pain_score"] = development["pain_score"].replace(
    -1, np.nan
)

y_actual = development["triage_acuity"].to_numpy()

# --------------------------------------------------
# 3. LOAD CALIBRATED MODEL
# --------------------------------------------------

model = joblib.load(
    MODEL_DIR / "final_calibrated_rf.joblib"
)

features = joblib.load(
    MODEL_DIR / "final_model_features.joblib"
)

X_development = development[features]

probabilities = model.predict_proba(X_development)

classes = model.classes_

# --------------------------------------------------
# 4. ORDINARY PREDICTIONS
# --------------------------------------------------

ordinary_predictions = classes[
    np.argmax(probabilities, axis=1)
]

# --------------------------------------------------
# 5. COST MATRIX GENERATOR
# --------------------------------------------------

def create_cost_matrix(
    undertriage_penalty,
    overtriage_penalty
):

    number_of_classes = len(classes)

    cost_matrix = np.zeros(
        (number_of_classes, number_of_classes)
    )

    for actual_index in range(number_of_classes):

        for predicted_index in range(number_of_classes):

            distance = abs(
                actual_index - predicted_index
            )

            if predicted_index > actual_index:

                # Predicted a less urgent category
                cost_matrix[
                    actual_index, predicted_index
                ] = undertriage_penalty * distance

            elif predicted_index < actual_index:

                # Predicted a more urgent category
                cost_matrix[
                    actual_index, predicted_index
                ] = overtriage_penalty * distance

    return cost_matrix


# --------------------------------------------------
# 6. EVALUATION FUNCTION
# --------------------------------------------------

def evaluate_policy(name, predictions, cost_matrix):

    errors = predictions - y_actual

    undertriage = np.sum(errors > 0)
    overtriage = np.sum(errors < 0)

    # Convert actual and predicted labels to indices
    actual_indices = np.searchsorted(
        classes, y_actual
    )

    predicted_indices = np.searchsorted(
        classes, predictions
    )

    # Calculate realised cost using actual labels
    realised_costs = cost_matrix[
        actual_indices,
        predicted_indices
    ]

    mean_cost = np.mean(realised_costs)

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
            y_actual,
            predictions
        ),
        "MAE": mean_absolute_error(
            y_actual, predictions
        ),
        "QWK": cohen_kappa_score(
            y_actual,
            predictions,
            weights="quadratic"
        ),
        "Undertriage_Count": undertriage,
        "Undertriage_Rate": (
            undertriage / len(y_actual) * 100
        ),
        "Overtriage_Count": overtriage,
        "Overtriage_Rate": (
            overtriage / len(y_actual) * 100
        ),
        "Mean_Realised_Cost": mean_cost
    }


# --------------------------------------------------
# 7. FIXED REFERENCE COST MATRIX
# --------------------------------------------------

# Same evaluation costs for every policy:
# Undertriage penalty = 2
# Overtriage penalty = 1

reference_cost_matrix = create_cost_matrix(
    undertriage_penalty=2,
    overtriage_penalty=1
)

# --------------------------------------------------
# 8. EVALUATION FUNCTION
# --------------------------------------------------

def evaluate_policy(name, predictions):

    errors = predictions - y_actual

    undertriage = np.sum(errors > 0)
    overtriage = np.sum(errors < 0)

    actual_indices = np.searchsorted(
        classes, y_actual
    )

    predicted_indices = np.searchsorted(
        classes, predictions
    )

    # Every policy uses the SAME reference matrix
    realised_costs = reference_cost_matrix[
        actual_indices,
        predicted_indices
    ]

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
        "MAE": mean_absolute_error(
            y_actual, predictions
        ),
        "Undertriage": undertriage,
        "Undertriage_Rate": (
            undertriage / len(y_actual) * 100
        ),
        "Overtriage": overtriage,
        "Overtriage_Rate": (
            overtriage / len(y_actual) * 100
        ),
        "Mean_Reference_Cost": np.mean(
            realised_costs
        )
    }


# --------------------------------------------------
# 9. EVALUATE ALL POLICIES
# --------------------------------------------------

results = []

results.append(
    evaluate_policy(
        "Ordinary Argmax",
        ordinary_predictions
    )
)

for under_penalty in [1, 2, 3, 5]:

    policy_cost_matrix = create_cost_matrix(
        under_penalty,
        1
    )

    expected_cost = (
        probabilities @ policy_cost_matrix
    )

    predictions = classes[
        np.argmin(expected_cost, axis=1)
    ]

    results.append(
        evaluate_policy(
            f"Under={under_penalty}, Over=1",
            predictions
        )
    )


# --------------------------------------------------
# 10. DISPLAY AND SAVE
# --------------------------------------------------

results_df = pd.DataFrame(results)

print("\n===== FAIR POLICY COMPARISON =====")

print(
    results_df.round(4).to_string(index=False)
)

results_df.to_csv(
    MODEL_DIR / "directional_cost_results_corrected.csv",
    index=False
)

print("\nCorrected results saved.")
print("\nEXPERIMENT COMPLETED")
