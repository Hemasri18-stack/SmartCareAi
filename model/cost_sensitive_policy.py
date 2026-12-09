
import pandas as pd
import numpy as np
import joblib

from pathlib import Path

from sklearn.metrics import (
    accuracy_score,
    f1_score,
    balanced_accuracy_score,
    mean_absolute_error,
    cohen_kappa_score,
    confusion_matrix
)

# --------------------------------------------------
# 1. LOAD DATA AND CALIBRATED MODEL
# --------------------------------------------------

DATA_DIR = Path(r"E:\zenith\data\processed")
MODEL_DIR = Path(r"E:\zenith\models")

validation = pd.read_csv(
    DATA_DIR / "model_validation.csv"
)

validation["pain_score"] = validation["pain_score"].replace(
    -1, np.nan
)

model = joblib.load(
    MODEL_DIR / "random_forest_calibrated.joblib"
)

y_actual = validation["triage_acuity"].to_numpy()

X_validation = validation[
    model.feature_names_in_
]

# --------------------------------------------------
# 2. OBTAIN CALIBRATED PROBABILITIES
# --------------------------------------------------

probabilities = model.predict_proba(X_validation)

classes = model.classes_

# --------------------------------------------------
# 3. ORDINARY CLASSIFICATION
# --------------------------------------------------

ordinary_predictions = classes[
    np.argmax(probabilities, axis=1)
]

# --------------------------------------------------
# 4. CREATE ORDINAL COST MATRIX
# --------------------------------------------------

cost_matrix = np.abs(
    classes[:, None] - classes[None, :]
)

print("\n===== ORDINAL COST MATRIX =====")
print(cost_matrix)

# --------------------------------------------------
# 5. CALCULATE EXPECTED COST
# --------------------------------------------------

expected_cost = probabilities @ cost_matrix

# Choose class with minimum expected cost
cost_sensitive_predictions = classes[
    np.argmin(expected_cost, axis=1)
]

# --------------------------------------------------
# 6. EVALUATION FUNCTION
# --------------------------------------------------

def evaluate_model(name, predictions):

    errors = predictions - y_actual

    undertriage = np.sum(errors > 0)
    overtriage = np.sum(errors < 0)

    print(f"\n===== {name} =====")

    print(
        "Accuracy:",
        round(accuracy_score(y_actual, predictions), 4)
    )

    print(
        "Macro F1:",
        round(f1_score(
            y_actual,
            predictions,
            average="macro"
        ), 4)
    )

    print(
        "Balanced Accuracy:",
        round(balanced_accuracy_score(
            y_actual,
            predictions
        ), 4)
    )

    print(
        "MAE:",
        round(mean_absolute_error(
            y_actual,
            predictions
        ), 4)
    )

    print(
        "Quadratic Weighted Kappa:",
        round(cohen_kappa_score(
            y_actual,
            predictions,
            weights="quadratic"
        ), 4)
    )

    print("Undertriage:", undertriage)
    print("Overtriage:", overtriage)

    print(
        "Undertriage rate:",
        round(undertriage / len(y_actual) * 100, 2),
        "%"
    )

    print(
        "Overtriage rate:",
        round(overtriage / len(y_actual) * 100, 2),
        "%"
    )

    print("\nConfusion Matrix:")

    print(
        confusion_matrix(
            y_actual,
            predictions,
            labels=classes
        )
    )


# --------------------------------------------------
# 7. COMPARE DECISION POLICIES
# --------------------------------------------------

evaluate_model(
    "CALIBRATED RF - ORDINARY DECISION",
    ordinary_predictions
)

evaluate_model(
    "CALIBRATED RF - ORDINAL COST DECISION",
    cost_sensitive_predictions
)

print("\nCOST-SENSITIVE POLICY EXPERIMENT COMPLETED")
