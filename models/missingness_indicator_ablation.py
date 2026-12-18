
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
    mean_absolute_error,
    cohen_kappa_score,
    log_loss
)

# --------------------------------------------------
# 1. Paths
# --------------------------------------------------

DATA_DIR = Path(r"E:\zenith\data\final_experiment")
MODEL_DIR = Path(r"E:\zenith\models\ablation_experiment")

MODEL_DIR.mkdir(parents=True, exist_ok=True)

TRAIN_PATH = DATA_DIR / "final_train.csv"
DEV_PATH = DATA_DIR / "policy_development.csv"

FEATURE_PATH = Path(
    r"E:\zenith\models\final_model_features.joblib"
)

# --------------------------------------------------
# 2. Load data
# --------------------------------------------------

print("Loading datasets...")

train = pd.read_csv(TRAIN_PATH)
dev = pd.read_csv(DEV_PATH)

features = joblib.load(FEATURE_PATH)

X_train = train[features].copy()
y_train = train["triage_acuity"].copy()

X_dev = dev[features].copy()
y_dev = dev["triage_acuity"].copy()

print("Training shape:", X_train.shape)
print("Development shape:", X_dev.shape)

# --------------------------------------------------
# 3. Identify feature types
# --------------------------------------------------

numeric_features = X_train.select_dtypes(
    include=["int64", "float64"]
).columns.tolist()

categorical_features = X_train.select_dtypes(
    include=["object", "category"]
).columns.tolist()

# Binary history features are numeric, but should
# remain unscaled as in the original model.

binary_features = [
    col for col in numeric_features
    if col.startswith("hx_")
]

continuous_features = [
    col for col in numeric_features
    if col not in binary_features
]

print("\nContinuous features:", len(continuous_features))
print("Categorical features:", len(categorical_features))
print("Binary features:", len(binary_features))

# --------------------------------------------------
# 4. Build two preprocessing configurations
# --------------------------------------------------

def build_pipeline(add_indicators):

    numeric_pipeline = Pipeline([
        (
            "imputer",
            SimpleImputer(
                strategy="median",
                add_indicator=add_indicators
            )
        ),
        ("scaler", StandardScaler())
    ])

    categorical_pipeline = Pipeline([
        (
            "imputer",
            SimpleImputer(strategy="most_frequent")
        ),
        (
            "encoder",
            OneHotEncoder(handle_unknown="ignore")
        )
    ])

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_pipeline, continuous_features),
            ("cat", categorical_pipeline, categorical_features),
            ("binary", "passthrough", binary_features)
        ]
    )

    return Pipeline([
        ("preprocessor", preprocessor),
        (
            "classifier",
            RandomForestClassifier(
                n_estimators=400,
                random_state=42,
                n_jobs=-1
            )
        )
    ])

# --------------------------------------------------
# 5. Evaluate a model
# --------------------------------------------------

def evaluate_model(name, model, X, y):

    probabilities = model.predict_proba(X)

    predictions = model.predict(X)

    metrics = {
        "Model": name,
        "Accuracy": accuracy_score(y, predictions),
        "Macro_F1": f1_score(
            y, predictions, average="macro"
        ),
        "Balanced_Accuracy": balanced_accuracy_score(
            y, predictions
        ),
        "MAE": mean_absolute_error(y, predictions),
        "QWK": cohen_kappa_score(
            y, predictions, weights="quadratic"
        ),
        "Log_Loss": log_loss(
            y, probabilities, labels=[1, 2, 3, 4, 5]
        )
    }

    return metrics

# --------------------------------------------------
# 6. Train and evaluate both models
# --------------------------------------------------

results = []

configurations = [
    ("Indicators_Enabled", True),
    ("Indicators_Disabled", False)
]

for model_name, add_indicators in configurations:

    print("\n" + "=" * 60)
    print("Training:", model_name)
    print("=" * 60)

    base_pipeline = build_pipeline(add_indicators)

    calibrated_model = CalibratedClassifierCV(
        estimator=base_pipeline,
        method="sigmoid",
        cv=3,
        ensemble=False
    )

    calibrated_model.fit(X_train, y_train)

    metrics = evaluate_model(
        model_name,
        calibrated_model,
        X_dev,
        y_dev
    )

    results.append(metrics)

    print("\nDevelopment metrics:")
    for key, value in metrics.items():
        print(f"{key}: {value}")

    # Save each experimental model separately
    model_path = MODEL_DIR / f"{model_name}.joblib"

    joblib.dump(calibrated_model, model_path)

    print("Saved model:", model_path)

# --------------------------------------------------
# 7. Compare results
# --------------------------------------------------

results_df = pd.DataFrame(results)

print("\n===== ABLATION COMPARISON =====")
print(results_df.to_string(index=False))

results_df.to_csv(
    MODEL_DIR / "ablation_comparison.csv",
    index=False
)

print("\nExperiment completed successfully.")
print("Results saved to:", MODEL_DIR)
