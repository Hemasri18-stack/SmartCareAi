
import pandas as pd
import numpy as np
import joblib

from pathlib import Path

DATA_DIR = Path(r"E:\zenith\data\processed")
MODEL_PATH = Path(
    r"E:\zenith\models\random_forest_weighted.joblib"
)
validation = pd.read_csv(DATA_DIR / "model_validation.csv")
model = joblib.load(MODEL_PATH)

validation["pain_score"] = validation["pain_score"].replace(-1, np.nan)

y_actual = validation["triage_acuity"]
X_validation = validation[model.feature_names_in_]

y_predicted = model.predict(X_validation)

results = pd.DataFrame({
    "actual": y_actual,
    "predicted": y_predicted
})

results["error"] = results["predicted"] - results["actual"]

summary = []

for acuity in sorted(results["actual"].unique()):

    class_data = results[results["actual"] == acuity]

    total = len(class_data)

    undertriage = (class_data["error"] > 0).sum()
    overtriage = (class_data["error"] < 0).sum()
    correct = (class_data["error"] == 0).sum()

    summary.append({
        "Acuity": acuity,
        "Total": total,
        "Correct": correct,
        "Undertriage": undertriage,
        "Overtriage": overtriage,
        "Undertriage_%": round(undertriage / total * 100, 2),
        "Overtriage_%": round(overtriage / total * 100, 2)
    })

summary_df = pd.DataFrame(summary)

print("\n===== CLASS-WISE ERROR ANALYSIS =====")
print(summary_df.to_string(index=False))

print("\n===== UNDERTRIAGE DETAILS =====")

undertriage_cases = results[results["error"] > 0]

print(
    undertriage_cases.groupby(
        ["actual", "predicted"]
    ).size()
)
