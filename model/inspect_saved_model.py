
import joblib
from pathlib import Path

MODEL_DIR = Path(r"E:\zenith\models")

model = joblib.load(
    MODEL_DIR / "final_calibrated_rf.joblib"
)

features = joblib.load(
    MODEL_DIR / "final_model_features.joblib"
)

print("\n===== MODEL TYPE =====")
print(type(model))

print("\n===== CALIBRATION CONFIGURATION =====")
print(model)

print("\n===== BASE ESTIMATOR PIPELINE =====")

pipeline = model.estimator

print(pipeline)

print("\n===== PIPELINE STEPS =====")

for name, step in pipeline.named_steps.items():

    print(f"\nStep: {name}")
    print(step)

print("\n===== SAVED FEATURE CONFIGURATION =====")

print(features)
