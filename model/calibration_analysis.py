
import pandas as pd
import numpy as np
import joblib
import matplotlib.pyplot as plt

from pathlib import Path

from sklearn.metrics import brier_score_loss
from sklearn.preprocessing import label_binarize

# --------------------------------------------------
# 1. PATHS
# --------------------------------------------------

DATA_DIR = Path(r"E:\zenith\data\processed")
MODEL_DIR = Path(r"E:\zenith\models")

# --------------------------------------------------
# 2. LOAD VALIDATION DATA
# --------------------------------------------------

validation = pd.read_csv(
    DATA_DIR / "model_validation.csv"
)

validation["pain_score"] = validation["pain_score"].replace(
    -1, np.nan
)

y_actual = validation["triage_acuity"].to_numpy()

classes = np.array([1, 2, 3, 4, 5])

# --------------------------------------------------
# 3. DEFINE ECE FUNCTION
# --------------------------------------------------

def calculate_ece(y_true, probabilities, class_label, bins=10):

    actual_binary = (y_true == class_label).astype(int)

    predicted_prob = probabilities[:, class_label - 1]

    bin_edges = np.linspace(0, 1, bins + 1)

    ece = 0.0

    for i in range(bins):

        lower = bin_edges[i]
        upper = bin_edges[i + 1]

        if i == bins - 1:
            mask = (
                (predicted_prob >= lower)
                & (predicted_prob <= upper)
            )
        else:
            mask = (
                (predicted_prob >= lower)
                & (predicted_prob < upper)
            )

        if mask.sum() == 0:
            continue

        confidence = predicted_prob[mask].mean()

        observed_frequency = actual_binary[mask].mean()

        bin_error = abs(confidence - observed_frequency)

        ece += (mask.sum() / len(y_true)) * bin_error

    return ece


# --------------------------------------------------
# 4. LOAD AND EVALUATE MODELS
# --------------------------------------------------

model_files = {
    "Random Forest": "random_forest_baseline.joblib",
    "Weighted Random Forest": "random_forest_weighted.joblib"
}

results = []

for model_name, filename in model_files.items():

    print(f"\nEvaluating {model_name}...")

    model = joblib.load(MODEL_DIR / filename)

    X_validation = validation[model.feature_names_in_]

    probabilities = model.predict_proba(X_validation)

    # Multiclass Brier score
    y_binary = label_binarize(
        y_actual,
        classes=classes
    )

    brier = np.mean(
        np.sum((probabilities - y_binary) ** 2, axis=1)
    )

    print("Multiclass Brier Score:", round(brier, 5))

    # Class-wise ECE
    for class_label in classes:

        ece = calculate_ece(
            y_actual,
            probabilities,
            class_label
        )

        results.append({
            "Model": model_name,
            "Class": class_label,
            "ECE": ece
        })

        print(
            f"Class {class_label} ECE:",
            round(ece, 5)
        )

    # --------------------------------------------------
    # 5. CLASS-WISE RELIABILITY DIAGRAMS
    # --------------------------------------------------

    fig, axes = plt.subplots(1, 5, figsize=(19, 4))

    for index, class_label in enumerate(classes):

        actual_binary = (
            y_actual == class_label
        ).astype(int)

        class_prob = probabilities[:, index]

        fraction_positive = []
        mean_probability = []

        bin_edges = np.linspace(0, 1, 11)

        for i in range(10):

            mask = (
                (class_prob >= bin_edges[i])
                & (class_prob < bin_edges[i + 1])
            )

            if mask.sum() > 0:

                fraction_positive.append(
                    actual_binary[mask].mean()
                )

                mean_probability.append(
                    class_prob[mask].mean()
                )

        axes[index].plot(
            [0, 1], [0, 1],
            linestyle="--",
            label="Perfect calibration"
        )

        axes[index].plot(
            mean_probability,
            fraction_positive,
            marker="o",
            label="Model"
        )

        axes[index].set_title(
            f"Class {class_label}"
        )

        axes[index].set_xlabel(
            "Mean predicted probability"
        )

        axes[index].set_ylabel(
            "Observed frequency"
        )

        axes[index].set_xlim(0, 1)
        axes[index].set_ylim(0, 1)

        axes[index].legend(fontsize=7)

    plt.suptitle(
        f"Reliability Diagrams - {model_name}"
    )

    plt.tight_layout()

    plot_path = (
        MODEL_DIR /
        f"{model_name.lower().replace(' ', '_')}_calibration.png"
    )

    plt.savefig(plot_path, dpi=300)
    plt.close()

    print("Calibration plot saved:", plot_path)


# --------------------------------------------------
# 6. FINAL COMPARISON
# --------------------------------------------------

results_df = pd.DataFrame(results)

print("\n===== CLASS-WISE CALIBRATION COMPARISON =====")

print(
    results_df.pivot(
        index="Class",
        columns="Model",
        values="ECE"
    ).round(5)
)

print("\nCALIBRATION ANALYSIS COMPLETED")
