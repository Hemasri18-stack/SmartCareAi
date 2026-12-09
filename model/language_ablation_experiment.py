
import joblib
import numpy as np
import pandas as pd

from pathlib import Path

from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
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
    classification_report
)

# ============================================================
# 1. PATHS
# ============================================================

BASE_DIR = Path(r"E:\zenith")

DATA_DIR = BASE_DIR / "data" / "final_experiment"
MODEL_DIR = BASE_DIR / "models"

TRAIN_PATH = DATA_DIR / "final_train.csv"
TEST_PATH = DATA_DIR / "final_test.csv"

FEATURE_PATH = MODEL_DIR / "final_model_features.joblib"

OUTPUT_DIR = MODEL_DIR / "language_ablation_results"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CLASSES = np.array([1, 2, 3, 4, 5])

# ============================================================
# 2. LOAD DATA AND ORIGINAL FEATURE CONFIGURATION
# ============================================================

print("Loading training and test datasets...")

train_df = pd.read_csv(TRAIN_PATH)
test_df = pd.read_csv(TEST_PATH)

original_features = joblib.load(FEATURE_PATH)

print("Training shape:", train_df.shape)
print("Test shape:", test_df.shape)

# ============================================================
# 3. DEFINE FEATURE GROUPS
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
    feature for feature in original_features
    if feature.startswith("hx_")
]

# Confirm that our feature groups match the saved configuration.

expected_features = (
    numerical_features
    + categorical_features
    + binary_features
)

if set(expected_features) != set(original_features):
    raise ValueError(
        "Feature configuration does not match "
        "the saved original feature list."
    )

# ============================================================
# 4. PREPARE TRAINING AND TEST DATA
# ============================================================

X_train = train_df[original_features].copy()

X_test = test_df[original_features].copy()

y_train = train_df["triage_acuity"].astype(int).to_numpy()

y_test = test_df["triage_acuity"].astype(int).to_numpy()

# Apply the same pain-score handling as the original model.

X_train["pain_score"] = X_train["pain_score"].replace(
    -1, np.nan
)

X_test["pain_score"] = X_test["pain_score"].replace(
    -1, np.nan
)

# ============================================================
# 5. DEFINE MODEL TRAINING FUNCTION
# ============================================================

def train_model(X_train, y_train, use_language):

    current_numerical = numerical_features.copy()

    current_categorical = categorical_features.copy()

    current_binary = binary_features.copy()

    if not use_language:

        current_categorical.remove("language")

    numerical_pipeline = Pipeline([
        (
            "imputer",
            SimpleImputer(
                strategy="median",
                add_indicator=True
            )
        ),
        (
            "scaler",
            StandardScaler()
        )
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

    preprocessor = ColumnTransformer([
        (
            "num",
            numerical_pipeline,
            current_numerical
        ),
        (
            "cat",
            categorical_pipeline,
            current_categorical
        ),
        (
            "bin",
            "passthrough",
            current_binary
        )
    ])

    random_forest = RandomForestClassifier(
        n_estimators=400,
        max_depth=None,
        min_samples_split=2,
        min_samples_leaf=1,
        class_weight=None,
        random_state=42,
        n_jobs=-1
    )

    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", random_forest)
    ])

    calibrated_model = CalibratedClassifierCV(
        estimator=pipeline,
        method="sigmoid",
        cv=3,
        ensemble=False
    )

    calibrated_model.fit(
        X_train,
        y_train
    )

    return calibrated_model


# ============================================================
# 6. TRAIN BOTH MODELS
# ============================================================

print("\nTraining Model A: WITH language feature...")

model_with_language = train_model(
    X_train,
    y_train,
    use_language=True
)

print("Model A completed.")

print("\nTraining Model B: WITHOUT language feature...")

model_without_language = train_model(
    X_train,
    y_train,
    use_language=False
)

print("Model B completed.")

# ============================================================
# 7. DIRECTIONAL COST MATRIX
# ============================================================

def create_cost_matrix(
    undertriage_penalty=2,
    overtriage_penalty=1
):

    matrix = np.zeros((5, 5))

    for i, actual in enumerate(CLASSES):

        for j, predicted in enumerate(CLASSES):

            distance = abs(predicted - actual)

            if predicted > actual:

                matrix[i, j] = (
                    undertriage_penalty * distance
                )

            elif predicted < actual:

                matrix[i, j] = (
                    overtriage_penalty * distance
                )

    return matrix


cost_matrix = create_cost_matrix(2, 1)

# ============================================================
# 8. EVALUATION FUNCTION
# ============================================================

def evaluate_model(name, model):

    probabilities = model.predict_proba(X_test)

    predictions = CLASSES[
        np.argmin(
            probabilities @ cost_matrix,
            axis=1
        )
    ]

    errors = predictions - y_test

    actual_indices = np.searchsorted(
        CLASSES, y_test
    )

    predicted_indices = np.searchsorted(
        CLASSES, predictions
    )

    actual_one_hot = np.eye(5)[actual_indices]

    brier = np.mean(
        np.sum(
            (probabilities - actual_one_hot) ** 2,
            axis=1
        )
    )

    reference_cost = cost_matrix[
        actual_indices,
        predicted_indices
    ]

    metrics = {

        "Model": name,

        "Accuracy": accuracy_score(
            y_test, predictions
        ),

        "Macro_F1": f1_score(
            y_test,
            predictions,
            average="macro"
        ),

        "Balanced_Accuracy": balanced_accuracy_score(
            y_test, predictions
        ),

        "MAE": mean_absolute_error(
            y_test, predictions
        ),

        "QWK": cohen_kappa_score(
            y_test,
            predictions,
            weights="quadratic"
        ),

        "Undertriage_Rate": np.mean(
            errors > 0
        ) * 100,

        "Overtriage_Rate": np.mean(
            errors < 0
        ) * 100,

        "Mean_Reference_Cost": np.mean(
            reference_cost
        ),

        "Multiclass_Brier": brier
    }

    return metrics, predictions


# ============================================================
# 9. EVALUATE BOTH MODELS
# ============================================================

print("\nEvaluating both models...")

metrics_a, predictions_a = evaluate_model(
    "With Language",
    model_with_language
)

metrics_b, predictions_b = evaluate_model(
    "Without Language",
    model_without_language
)

results_df = pd.DataFrame([
    metrics_a,
    metrics_b
])

print("\n===== LANGUAGE ABLATION COMPARISON =====")

print(results_df.round(4).to_string(index=False))

# ============================================================
# 10. LANGUAGE-WISE SAFETY COMPARISON
# ============================================================

subgroup_results = []

for language in sorted(test_df["language"].dropna().unique()):

    mask = (
        test_df["language"].to_numpy() == language
    )

    actual = y_test[mask]

    pred_a = predictions_a[mask]

    pred_b = predictions_b[mask]

    subgroup_results.append({

        "Language": language,

        "Support": int(mask.sum()),

        "Undertriage_With_Language": (
            np.mean(pred_a > actual) * 100
        ),

        "Undertriage_Without_Language": (
            np.mean(pred_b > actual) * 100
        ),

        "High_Acuity_Recall_With_Language": (
            np.mean(pred_a[actual <= 2] <= 2)
        ),

        "High_Acuity_Recall_Without_Language": (
            np.mean(pred_b[actual <= 2] <= 2)
        )

    })

subgroup_df = pd.DataFrame(subgroup_results)

print("\n===== SUBGROUP COMPARISON =====")

print(subgroup_df.round(4).to_string(index=False))

# ============================================================
# 11. SAVE RESULTS
# ============================================================

results_df.to_csv(
    OUTPUT_DIR / "ablation_model_comparison.csv",
    index=False
)

subgroup_df.to_csv(
    OUTPUT_DIR / "ablation_language_comparison.csv",
    index=False
)

pd.DataFrame({
    "Actual": y_test,
    "Prediction_With_Language": predictions_a,
    "Prediction_Without_Language": predictions_b
}).to_csv(
    OUTPUT_DIR / "ablation_predictions.csv",
    index=False
)

print("\nResults saved to:")
print(OUTPUT_DIR)

print("\nLANGUAGE ABLATION EXPERIMENT COMPLETED.")
