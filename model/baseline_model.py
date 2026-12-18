
import pandas as pd
import numpy as np
import joblib

from pathlib import Path

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.linear_model import LogisticRegression

from sklearn.metrics import (
    accuracy_score,
    f1_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix
)

# --------------------------------------------------
# 1. LOAD DATA
# --------------------------------------------------

DATA_DIR = Path(r"E:\zenith\data\processed")
MODEL_DIR = Path(r"E:\zenith\models")

MODEL_DIR.mkdir(parents=True, exist_ok=True)

train = pd.read_csv(DATA_DIR / "model_train.csv")
validation = pd.read_csv(DATA_DIR / "model_validation.csv")

# Convert the pain-score sentinel into a real missing value.
for dataset in [train, validation]:
    dataset["pain_score"] = dataset["pain_score"].replace(-1, np.nan)

# --------------------------------------------------
# 2. DEFINE TARGET
# --------------------------------------------------

target = "triage_acuity"

y_train = train[target]
y_validation = validation[target]

# --------------------------------------------------
# 3. DEFINE FEATURE GROUPS
# --------------------------------------------------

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
    column for column in train.columns
    if column.startswith("hx_")
]

# --------------------------------------------------
# 4. SELECT PREDICTORS
# --------------------------------------------------

selected_features = (
    numerical_features
    + categorical_features
    + binary_features
)

X_train = train[selected_features].copy()
X_validation = validation[selected_features].copy()

# --------------------------------------------------
# 5. NUMERICAL PREPROCESSING
# --------------------------------------------------

numerical_pipeline = Pipeline(steps=[
    ("imputer", SimpleImputer(
        strategy="median",
        add_indicator=True
    )),
    ("scaler", StandardScaler())
])

# --------------------------------------------------
# 6. CATEGORICAL PREPROCESSING
# --------------------------------------------------

categorical_pipeline = Pipeline(steps=[
    ("encoder", OneHotEncoder(
        handle_unknown="ignore"
    ))
])

# --------------------------------------------------
# 7. COMBINE PREPROCESSING
# --------------------------------------------------

preprocessor = ColumnTransformer(
    transformers=[
        ("num", numerical_pipeline, numerical_features),
        ("cat", categorical_pipeline, categorical_features),
        ("binary", "passthrough", binary_features)
    ]
)

# --------------------------------------------------
# 8. BUILD COMPLETE MODEL PIPELINE
# --------------------------------------------------

model = Pipeline(steps=[
    ("preprocessor", preprocessor),
    ("classifier", LogisticRegression(
        max_iter=2000,
        solver="lbfgs"
    ))
])

# --------------------------------------------------
# 9. TRAIN MODEL
# --------------------------------------------------

print("\nTraining Logistic Regression...")

model.fit(X_train, y_train)

# --------------------------------------------------
# 10. PREDICT VALIDATION DATA
# --------------------------------------------------

predictions = model.predict(X_validation)

# --------------------------------------------------
# 11. EVALUATE MODEL
# --------------------------------------------------

print("\n========== MODEL PERFORMANCE ==========")

print("Accuracy:",
      round(accuracy_score(y_validation, predictions), 4))

print("Macro F1:",
      round(f1_score(
          y_validation,
          predictions,
          average="macro"
      ), 4))

print("Balanced Accuracy:",
      round(balanced_accuracy_score(
          y_validation,
          predictions
      ), 4))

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
# 12. SAVE MODEL
# --------------------------------------------------

joblib.dump(
    model,
    MODEL_DIR / "logistic_regression_baseline.joblib"
)

print("\nModel saved successfully.")
print("BASELINE EXPERIMENT COMPLETED")
