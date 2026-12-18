
import pandas as pd
import numpy as np
import joblib

from pathlib import Path

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder

from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    accuracy_score,
    f1_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    mean_absolute_error,
    cohen_kappa_score
)

# --------------------------------------------------
# 1. PATHS
# --------------------------------------------------

DATA_DIR = Path(r"E:\zenith\data\processed")
MODEL_DIR = Path(r"E:\zenith\models")

MODEL_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

train = pd.read_csv(DATA_DIR / "model_train.csv")
validation = pd.read_csv(DATA_DIR / "model_validation.csv")

for dataset in [train, validation]:
    dataset["pain_score"] = dataset["pain_score"].replace(-1, np.nan)

target = "triage_acuity"

y_train = train[target]
y_validation = validation[target]

# --------------------------------------------------
# 3. SELECT FEATURES
# --------------------------------------------------

numerical_features = [
    "age", "arrival_hour", "arrival_month",
    "systolic_bp", "diastolic_bp", "heart_rate",
    "respiratory_rate", "temperature_c", "spo2",
    "gcs_total", "pain_score", "weight_kg", "height_cm",
    "num_prior_ed_visits_12m", "num_prior_admissions_12m",
    "num_active_medications", "num_comorbidities"
]

categorical_features = [
    "sex", "language", "insurance_type", "arrival_mode",
    "arrival_day", "transport_origin", "pain_location",
    "mental_status_triage", "chief_complaint_system"
]

binary_features = [
    column for column in train.columns
    if column.startswith("hx_")
]

selected_features = (
    numerical_features
    + categorical_features
    + binary_features
)

X_train = train[selected_features].copy()
X_validation = validation[selected_features].copy()

# --------------------------------------------------
# 4. PREPROCESSING
# --------------------------------------------------

numerical_pipeline = Pipeline(steps=[
    ("imputer", SimpleImputer(
        strategy="median",
        add_indicator=True
    ))
])

categorical_pipeline = Pipeline(steps=[
    ("encoder", OneHotEncoder(
        handle_unknown="ignore"
    ))
])

preprocessor = ColumnTransformer(
    transformers=[
        ("num", numerical_pipeline, numerical_features),
        ("cat", categorical_pipeline, categorical_features),
        ("binary", "passthrough", binary_features)
    ]
)

# --------------------------------------------------
# 5. RANDOM FOREST
# --------------------------------------------------

random_forest = RandomForestClassifier(
    n_estimators=400,
    max_depth=None,
    min_samples_split=2,
    min_samples_leaf=1,
    class_weight=None,
    random_state=42,
    n_jobs=-1
)

model = Pipeline(steps=[
    ("preprocessor", preprocessor),
    ("classifier", random_forest)
])

# --------------------------------------------------
# 6. TRAIN
# --------------------------------------------------

print("\nTraining Random Forest...")

model.fit(X_train, y_train)

# --------------------------------------------------
# 7. PREDICTIONS
# --------------------------------------------------

predictions = model.predict(X_validation)

# --------------------------------------------------
# 8. EVALUATION
# --------------------------------------------------

print("\n========== RANDOM FOREST PERFORMANCE ==========")

print(
    "Accuracy:",
    round(accuracy_score(y_validation, predictions), 4)
)

print(
    "Macro F1:",
    round(f1_score(
        y_validation,
        predictions,
        average="macro"
    ), 4)
)

print(
    "Balanced Accuracy:",
    round(balanced_accuracy_score(
        y_validation,
        predictions
    ), 4)
)

print(
    "Mean Absolute Error:",
    round(mean_absolute_error(
        y_validation,
        predictions
    ), 4)
)

print(
    "Quadratic Weighted Kappa:",
    round(cohen_kappa_score(
        y_validation,
        predictions,
        weights="quadratic"
    ), 4)
)

print("\nCLASSIFICATION REPORT")

print(classification_report(
    y_validation,
    predictions,
    labels=[1, 2, 3, 4, 5],
    zero_division=0
))

print("\nCONFUSION MATRIX")

print(confusion_matrix(
    y_validation,
    predictions,
    labels=[1, 2, 3, 4, 5]
))

# --------------------------------------------------
# 9. SAVE MODEL
# --------------------------------------------------

joblib.dump(
    model,
    MODEL_DIR / "random_forest_baseline.joblib"
)

print("\nRandom Forest model saved successfully.")
print("EXPERIMENT COMPLETED")
