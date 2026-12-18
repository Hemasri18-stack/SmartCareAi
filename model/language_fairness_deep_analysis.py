
import pandas as pd
import numpy as np

from pathlib import Path

# ============================================================
# 1. PATHS
# ============================================================

BASE_DIR = Path(r"E:\zenith")

DATA_PATH = (
    BASE_DIR / "data" / "final_experiment"
    / "final_test.csv"
)

PREDICTION_PATH = (
    BASE_DIR / "models" / "final_test_results"
    / "final_test_predictions.csv"
)

OUTPUT_DIR = (
    BASE_DIR / "models" / "final_test_results"
)

# ============================================================
# 2. WILSON CONFIDENCE INTERVAL
# ============================================================

def wilson_interval(successes, total, z=1.96):

    if total == 0:
        return np.nan, np.nan

    p = successes / total

    denominator = 1 + (z ** 2 / total)

    centre = (
        p + z ** 2 / (2 * total)
    ) / denominator

    margin = (
        z * np.sqrt(
            (p * (1 - p) / total)
            + (z ** 2 / (4 * total ** 2))
        )
    ) / denominator

    return centre - margin, centre + margin


# ============================================================
# 3. LOAD DATA
# ============================================================

test_df = pd.read_csv(DATA_PATH)

prediction_df = pd.read_csv(PREDICTION_PATH)

if len(test_df) != len(prediction_df):
    raise ValueError("Row count mismatch.")

if not np.array_equal(
    test_df["triage_acuity"].to_numpy(),
    prediction_df["Actual_Acuity"].to_numpy()
):
    raise ValueError("Actual labels do not match.")

df = pd.DataFrame({

    "language": test_df["language"],

    "actual": prediction_df["Actual_Acuity"],

    "predicted": prediction_df["Directional_Prediction"]

})

# ============================================================
# 4. DEFINE SAFETY INDICATORS
# ============================================================

df["undertriage"] = (
    df["predicted"] > df["actual"]
)

df["high_acuity_actual"] = (
    df["actual"] <= 2
)

df["high_acuity_detected"] = (
    df["predicted"] <= 2
)

# ============================================================
# 5. LANGUAGE-WISE ANALYSIS
# ============================================================

results = []

for language, group in df.groupby("language"):

    total = len(group)

    under_count = int(
        group["undertriage"].sum()
    )

    under_rate = under_count / total

    under_low, under_high = wilson_interval(
        under_count,
        total
    )

    high_group = group[
        group["high_acuity_actual"]
    ]

    high_total = len(high_group)

    high_detected = int(
        high_group["high_acuity_detected"].sum()
    )

    high_recall = (
        high_detected / high_total
        if high_total > 0 else np.nan
    )

    high_low, high_upper = wilson_interval(
        high_detected,
        high_total
    )

    results.append({

        "Language": language,

        "Support": total,

        "Undertriage_Count": under_count,

        "Undertriage_Rate_%": under_rate * 100,

        "Undertriage_CI_Lower_%": under_low * 100,

        "Undertriage_CI_Upper_%": under_high * 100,

        "High_Acuity_Support": high_total,

        "High_Acuity_Detected": high_detected,

        "High_Acuity_Recall_%": high_recall * 100,

        "High_Recall_CI_Lower_%": high_low * 100,

        "High_Recall_CI_Upper_%": high_upper * 100

    })


results_df = pd.DataFrame(results)

results_df = results_df.sort_values(
    "Support",
    ascending=False
)

print("\n===== LANGUAGE-WISE UNCERTAINTY ANALYSIS =====")

print(
    results_df.round(3).to_string(index=False)
)

# ============================================================
# 6. ACUITY DISTRIBUTION BY LANGUAGE
# ============================================================

acuity_counts = pd.crosstab(
    df["language"],
    df["actual"]
)

acuity_percentages = pd.crosstab(
    df["language"],
    df["actual"],
    normalize="index"
) * 100

acuity_percentages.columns = [
    f"ESI_{column}_Percent"
    for column in acuity_percentages.columns
]

print("\n===== ACUITY COUNTS BY LANGUAGE =====")

print(acuity_counts)

print("\n===== ACUITY DISTRIBUTION (%) =====")

print(acuity_percentages.round(2))

# ============================================================
# 7. SAVE OUTPUTS
# ============================================================

results_df.to_csv(
    OUTPUT_DIR / "language_uncertainty_results.csv",
    index=False
)

acuity_counts.to_csv(
    OUTPUT_DIR / "language_acuity_counts.csv"
)

acuity_percentages.to_csv(
    OUTPUT_DIR / "language_acuity_distribution.csv"
)

print("\nAll subgroup analysis files saved.")

print("\nDEEP LANGUAGE ANALYSIS COMPLETED.")
