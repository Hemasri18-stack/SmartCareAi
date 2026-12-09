
import pandas as pd
import numpy as np
import joblib
import matplotlib.pyplot as plt

from pathlib import Path
from sklearn.metrics import brier_score_loss

# --------------------------------------------------
# 1. PATH CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path(r"E:\zenith\data\final_experiment")

MODEL_PATH = Path(
    r"E:\zenith\models\final_calibrated_rf.joblib"
)

OUTPUT_DIR = Path(
    r"E:\zenith\models\final_test_results\calibration_analysis"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TEST_FILE = DATA_DIR / "final_test.csv"

# --------------------------------------------------
# 2. LOAD MODEL AND TEST DATA
# --------------------------------------------------

print("Loading calibrated model and final test data...")

model = joblib.load(MODEL_PATH)
test = pd.read_csv(TEST_FILE)

print("Test shape:", test.shape)

# --------------------------------------------------
# 3. PREPARE FEATURES
# --------------------------------------------------

TARGET_COL = "triage_acuity"

if TARGET_COL not in test.columns:
    raise ValueError(
        f"Target column '{TARGET_COL}' not found."
    )

if not hasattr(model, "feature_names_in_"):
    raise ValueError(
        "Saved model does not expose feature_names_in_. "
        "We need to load the saved feature configuration."
    )

feature_columns = list(model.feature_names_in_)

missing = [
    col for col in feature_columns
    if col not in test.columns
]

if missing:
    raise ValueError(
        f"Missing model features in test data: {missing}"
    )

X_test = test[feature_columns].copy()

# Missing pain scores are represented by -1.
X_test["pain_score"] = X_test["pain_score"].replace(
    -1, np.nan
)

y_true = test[TARGET_COL].astype(int)

# --------------------------------------------------
# 4. GENERATE CLASS PROBABILITIES
# --------------------------------------------------

print("Generating predicted probabilities...")

probabilities = model.predict_proba(X_test)

classes = list(model.classes_)

print("Model classes:", classes)
print("Probability matrix shape:", probabilities.shape)

if classes != [1, 2, 3, 4, 5]:
    raise ValueError(
        f"Unexpected model class order: {classes}"
    )

# --------------------------------------------------
# 5. EXPECTED CALIBRATION ERROR FUNCTION
# --------------------------------------------------

def calculate_ece(y_binary, predicted_probabilities, bins=10):

    bin_edges = np.linspace(0, 1, bins + 1)

    ece = 0.0
    bin_results = []

    for i in range(bins):

        lower = bin_edges[i]
        upper = bin_edges[i + 1]

        if i == bins - 1:
            mask = (
                (predicted_probabilities >= lower) &
                (predicted_probabilities <= upper)
            )
        else:
            mask = (
                (predicted_probabilities >= lower) &
                (predicted_probabilities < upper)
            )

        count = int(mask.sum())

        if count == 0:
            continue

        mean_confidence = float(
            predicted_probabilities[mask].mean()
        )

        observed_frequency = float(
            y_binary[mask].mean()
        )

        calibration_gap = abs(
            observed_frequency - mean_confidence
        )

        ece += (count / len(y_binary)) * calibration_gap

        bin_results.append({
            "Bin": i + 1,
            "Lower_Bound": lower,
            "Upper_Bound": upper,
            "Count": count,
            "Mean_Confidence": mean_confidence,
            "Observed_Frequency": observed_frequency,
            "Calibration_Gap": calibration_gap
        })

    return ece, pd.DataFrame(bin_results)


# --------------------------------------------------
# 6. CLASS-WISE CALIBRATION ANALYSIS
# --------------------------------------------------

summary = []

for index, acuity in enumerate(classes):

    print(f"\nAnalyzing ESI {acuity}...")

    # One-vs-rest binary target.
    y_binary = (y_true == acuity).astype(int)

    # Probability assigned to this acuity class.
    class_probabilities = probabilities[:, index]

    # Brier score.
    brier = brier_score_loss(
        y_binary,
        class_probabilities
    )

    # Expected Calibration Error.
    ece, bin_data = calculate_ece(
        y_binary.to_numpy(),
        class_probabilities,
        bins=10
    )

    summary.append({
        "Acuity": acuity,
        "Support": int(y_binary.sum()),
        "Brier_Score": brier,
        "ECE": ece
    })

    # Save individual class bin statistics.
    bin_data.to_csv(
        OUTPUT_DIR / f"esi_{acuity}_calibration_bins.csv",
        index=False
    )

    # --------------------------------------------------
    # 7. RELIABILITY DIAGRAM
    # --------------------------------------------------

    plt.figure(figsize=(7, 6))

    plt.plot(
        [0, 1],
        [0, 1],
        linestyle="--",
        label="Perfect Calibration"
    )

    plt.plot(
        bin_data["Mean_Confidence"],
        bin_data["Observed_Frequency"],
        marker="o",
        label=f"ESI {acuity}"
    )

    plt.xlabel("Mean Predicted Probability")
    plt.ylabel("Observed Frequency")

    plt.title(
        f"Reliability Diagram - ESI {acuity}"
    )

    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / f"esi_{acuity}_reliability.png",
        dpi=300
    )

    plt.close()

# --------------------------------------------------
# 8. SAVE SUMMARY
# --------------------------------------------------

summary_df = pd.DataFrame(summary)

summary_df.to_csv(
    OUTPUT_DIR / "classwise_calibration_summary.csv",
    index=False
)

print("\n===== CLASS-WISE CALIBRATION RESULTS =====")

print(
    summary_df.round(5).to_string(index=False)
)

print("\nResults saved to:")
print(OUTPUT_DIR)

print("\nCLASS-WISE CALIBRATION ANALYSIS COMPLETED.")
