
import pandas as pd
import numpy as np
import joblib

from pathlib import Path
from sklearn.metrics import (
    mean_absolute_error,
    cohen_kappa_score
)

DATA_DIR = Path(r"E:\zenith\data\processed")
MODEL_PATH = Path(r"E:\zenith\models\logistic_regression_baseline.joblib")

# Load validation data and trained model
validation = pd.read_csv(DATA_DIR / "model_validation.csv")
model = joblib.load(MODEL_PATH)

# Restore missing-value representation
validation["pain_score"] = validation["pain_score"].replace(-1, np.nan)

# Separate features and actual labels
y_actual = validation["triage_acuity"]

# Use exactly the features used during training
X_validation = validation[model.feature_names_in_]

# Generate predictions
y_predicted = model.predict(X_validation)

# Calculate ordinal errors
errors = y_predicted - y_actual

undertriage = (errors > 0).sum()
overtriage = (errors < 0).sum()
correct = (errors == 0).sum()

print("\n===== ORDINAL EVALUATION =====")
print("Correct predictions:", correct)
print("Undertriage cases:", undertriage)
print("Overtriage cases:", overtriage)

print(
    "Undertriage percentage:",
    round(undertriage / len(y_actual) * 100, 2), "%"
)

print(
    "Overtriage percentage:",
    round(overtriage / len(y_actual) * 100, 2), "%"
)

print(
    "Mean Absolute Error:",
    round(mean_absolute_error(y_actual, y_predicted), 4)
)

print(
    "Quadratic Weighted Kappa:",
    round(cohen_kappa_score(
        y_actual,
        y_predicted,
        weights="quadratic"
    ), 4)
)

print("\n===== ERROR DISTRIBUTION =====")
print(pd.Series(errors).value_counts().sort_index())
