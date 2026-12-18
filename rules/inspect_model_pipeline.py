
import joblib
from pathlib import Path

MODEL_PATH = Path(
    r"E:\zenith\models\final_calibrated_rf.joblib"
)

FEATURE_PATH = Path(
    r"E:\zenith\models\final_model_features.joblib"
)

model = joblib.load(MODEL_PATH)
features = joblib.load(FEATURE_PATH)

print("\n===== FEATURE CONFIGURATION =====")
print(type(features))
print(features)

print("\n===== MODEL TYPE =====")
print(type(model))

print("\n===== MODEL PARAMETERS =====")
print(model)

print("\n===== ESTIMATOR DETAILS =====")

if hasattr(model, "estimator"):
    print(model.estimator)

if hasattr(model, "calibrated_classifiers_"):
    for i, calibrated in enumerate(
        model.calibrated_classifiers_
    ):
        print(f"\nCalibrated estimator {i}:")
        print(calibrated)

print("\nInspection completed.")
