
import joblib
import numpy as np
import pandas as pd

from pathlib import Path
from sklearn.metrics import accuracy_score, mean_absolute_error

# --------------------------------------------------
# 1. PATH CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(r"E:\zenith")

DATA_PATH = (
    BASE_DIR / "data" / "final_experiment"
    / "policy_development.csv"
)

MODEL_PATH = (
    BASE_DIR / "models" / "ablation_experiment"
    / "Indicators_Enabled.joblib"
)

OUTPUT_DIR = (
    BASE_DIR / "models" / "ablation_experiment"
    / "high_acuity_stress_test"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CRITICAL_FEATURES = [
    "systolic_bp",
    "diastolic_bp",
    "heart_rate",
    "respiratory_rate",
    "temperature_c",
    "spo2",
    "gcs_total"
]

SCENARIOS = {
    "Baseline": [],
    "Missing_Respiratory_Rate": [
        "respiratory_rate"
    ],
    "Missing_Blood_Pressure": [
        "systolic_bp",
        "diastolic_bp"
    ],
    "Missing_All_Critical_Features": CRITICAL_FEATURES
}

# --------------------------------------------------
# 2. LOAD DATA AND MODEL
# --------------------------------------------------

print("Loading policy-development dataset...")

df = pd.read_csv(DATA_PATH)

model = joblib.load(MODEL_PATH)

feature_config = joblib.load(
    BASE_DIR / "models" / "final_model_features.joblib"
)

FEATURES = (
    feature_config
    if isinstance(feature_config, list)
    else feature_config["features"]
)

print("Dataset shape:", df.shape)
print("Model loaded successfully.")

# --------------------------------------------------
# 3. SELECT COMPLETE PATIENT RECORDS
# --------------------------------------------------

complete_mask = df[CRITICAL_FEATURES].notna().all(axis=1)

complete_df = df.loc[complete_mask].copy()

print("\nComplete patient records:", len(complete_df))

X = complete_df[FEATURES].copy()
y = complete_df["triage_acuity"].astype(int)

# --------------------------------------------------
# 4. EVALUATION FUNCTION
# --------------------------------------------------

def calculate_metrics(y_true, predictions):

    y_true = np.asarray(y_true)
    predictions = np.asarray(predictions)

    undertriage = predictions > y_true
    overtriage = predictions < y_true

    high_acuity_mask = np.isin(y_true, [1, 2])

    if high_acuity_mask.sum() > 0:
        high_acuity_recall = np.mean(
            predictions[high_acuity_mask] <= 2
        )
    else:
        high_acuity_recall = np.nan

    return {
        "Patient_Count": len(y_true),
        "Accuracy": accuracy_score(y_true, predictions),
        "MAE": mean_absolute_error(y_true, predictions),
        "Undertriage_Rate": undertriage.mean(),
        "Overtriage_Rate": overtriage.mean(),
        "High_Acuity_Recall": high_acuity_recall
    }


# --------------------------------------------------
# 5. RUN MISSINGNESS SCENARIOS
# --------------------------------------------------

overall_results = []
acuity_results = []

for scenario_name, missing_features in SCENARIOS.items():

    print("\n" + "=" * 65)
    print("SCENARIO:", scenario_name)
    print("=" * 65)

    X_scenario = X.copy()

    # Artificially remove selected measurements.
    if missing_features:

    # Convert selected columns to float so they can store NaN.
        X_scenario = X_scenario.astype({
           feature: "float64"
           for feature in missing_features
    })

    # Introduce missing values.
        X_scenario.loc[:, missing_features] = np.nan

    predictions = model.predict(X_scenario).astype(int)

    # Overall performance.
    metrics = calculate_metrics(y, predictions)

    metrics["Scenario"] = scenario_name

    overall_results.append(metrics)

    print("\nOverall metrics:")

    for metric, value in metrics.items():
        print(f"{metric}: {value}")

    # Performance by actual ESI class.
    for acuity in [1, 2, 3, 4, 5]:

        mask = y.to_numpy() == acuity

        if mask.sum() == 0:
            continue

        class_metrics = calculate_metrics(
            y.to_numpy()[mask],
            predictions[mask]
        )

        class_metrics["Scenario"] = scenario_name
        class_metrics["Actual_Acuity"] = acuity

        acuity_results.append(class_metrics)

# --------------------------------------------------
# 6. SAVE RESULTS
# --------------------------------------------------

overall_df = pd.DataFrame(overall_results)

acuity_df = pd.DataFrame(acuity_results)

overall_df.to_csv(
    OUTPUT_DIR / "overall_stress_test.csv",
    index=False
)

acuity_df.to_csv(
    OUTPUT_DIR / "acuity_stress_test.csv",
    index=False
)

print("\n" + "=" * 65)
print("FINAL OVERALL COMPARISON")
print("=" * 65)

print(overall_df.to_string(index=False))

print("\n" + "=" * 65)
print("PER-ACUITY COMPARISON")
print("=" * 65)

print(acuity_df.to_string(index=False))

print("\nResults saved to:")
print(OUTPUT_DIR)

print("\nStress test completed successfully.")
