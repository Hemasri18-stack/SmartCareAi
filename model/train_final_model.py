
import pandas as pd
import numpy as np
import joblib

from pathlib import Path

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder

from sklearn.ensemble import RandomForestClassifier
from sklearn.calibration import CalibratedClassifierCV

from sklearn.metrics import (
    accuracy_score,
    f1_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    brier_score_loss
)

from sklearn.preprocessing import label_binarize

# --------------------------------------------------
# 1. PATHS
# --------------------------------------------------

DATA_DIR = Path(r"E:\zenith\data\final_experiment")
MODEL_DIR = Path(r"E:\zenith\models")

MODEL_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# 2. LOAD TRAINING AND POLICY DEVELOPMENT DATA
# --------------------------------------------------

train = pd.read_csv(DATA_DIR / "final_train.csv")

development = pd.read_csv(
    DATA_DIR / "policy_development.csv"
)

for dataset in [train, development]:
    dataset["pain_score"] = dataset["pain_score"].replace(
        -1, np.nan
    )

target = "triage_acuity"

y_train = train[target]
y_development = development[target]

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

X_development = development[selected_features].copy()

# --------------------------------------------------
# 4. PREPROCESSING
# --------------------------------------------------

numerical_pipeline = Pipeline(steps=[
    ("imputer", SimpleImputer(
        strategy="median",
        add_indicator=True
    )),
    ("scaler", StandardScaler())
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
# 5. BASE RANDOM FOREST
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

base_pipeline = Pipeline(steps=[
    ("preprocessor", preprocessor),
    ("classifier", random_forest)
])

# --------------------------------------------------
# 6. CALIBRATION
# --------------------------------------------------

calibrated_model = CalibratedClassifierCV(
    estimator=base_pipeline,
    method="sigmoid",
    cv=3,
    ensemble=False
)

# --------------------------------------------------
# 7. TRAIN
# --------------------------------------------------

print("\nTraining final calibrated Random Forest...")

calibrated_model.fit(X_train, y_train)

# --------------------------------------------------
# 8. POLICY DEVELOPMENT PREDICTIONS
# --------------------------------------------------

probabilities = calibrated_model.predict_proba(
    X_development
)

predictions = calibrated_model.predict(
    X_development
)

# --------------------------------------------------
# 9. EVALUATION
# --------------------------------------------------

print("\n===== POLICY DEVELOPMENT PERFORMANCE =====")

print(
    "Accuracy:",
    round(accuracy_score(y_development, predictions), 4)
)

print(
    "Macro F1:",
    round(f1_score(
        y_development,
        predictions,
        average="macro"
    ), 4)
)

print(
    "Balanced Accuracy:",
    round(balanced_accuracy_score(
        y_development,
        predictions
    ), 4)
)

# Multiclass Brier score
classes = np.array([1, 2, 3, 4, 5])

y_binary = label_binarize(
    y_development,
    classes=classes
)

brier = np.mean(
    np.sum(
        (probabilities - y_binary) ** 2,
        axis=1
    )
)

print(
    "Multiclass Brier Score:",
    round(brier, 5)
)

print("\nCLASSIFICATION REPORT")

print(
    classification_report(
        y_development,
        predictions,
        labels=classes,
        zero_division=0
    )
)

print("\nCONFUSION MATRIX")

print(
    confusion_matrix(
        y_development,
        predictions,
        labels=classes
    )
)

# --------------------------------------------------
# 10. SAVE MODEL AND FEATURE NAMES
# --------------------------------------------------

joblib.dump(
    calibrated_model,
    MODEL_DIR / "final_calibrated_rf.joblib"
)

joblib.dump(
    selected_features,
    MODEL_DIR / "final_model_features.joblib"
)

print("\nFinal calibrated model saved successfully.")
print("Feature list saved successfully.")

print("\nFINAL MODEL TRAINING COMPLETED")
