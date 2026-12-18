
import pandas as pd
import numpy as np
from pathlib import Path
from scipy.stats import chi2_contingency

# --------------------------------------------------
# 1. File configuration
# --------------------------------------------------

DATA_PATH = Path(
    r"E:\zenith\data\final_experiment\final_test.csv"
)

OUTPUT_DIR = Path(
    r"E:\zenith\models\final_test_results\missingness_statistics"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# 2. Load dataset
# --------------------------------------------------

print("Loading final test dataset...")

df = pd.read_csv(DATA_PATH)

print("Dataset shape:", df.shape)

# --------------------------------------------------
# 3. Define critical measurements
# --------------------------------------------------

critical_features = [
    "systolic_bp",
    "diastolic_bp",
    "heart_rate",
    "respiratory_rate",
    "temperature_c",
    "spo2",
    "gcs_total"
]

target = "triage_acuity"

required_columns = critical_features + [target]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

# --------------------------------------------------
# 4. Identify patient-level missingness
# --------------------------------------------------

df["missing_measurement_count"] = (
    df[critical_features].isna().sum(axis=1)
)

df["missingness_status"] = np.where(
    df["missing_measurement_count"] == 0,
    "Complete",
    "Incomplete"
)

print("\n===== MISSINGNESS STATUS =====")

print(
    df["missingness_status"].value_counts()
)

# --------------------------------------------------
# 5. Construct contingency table
# --------------------------------------------------

contingency_table = pd.crosstab(
    df["missingness_status"],
    df[target]
).reindex(
    index=["Complete", "Incomplete"],
    columns=[1, 2, 3, 4, 5],
    fill_value=0
)

print("\n===== CONTINGENCY TABLE =====")
print(contingency_table)

# --------------------------------------------------
# 6. Chi-square test
# --------------------------------------------------

chi2, p_value, degrees_freedom, expected = (
    chi2_contingency(contingency_table)
)

sample_size = contingency_table.to_numpy().sum()

# --------------------------------------------------
# 7. Calculate Cramer's V
# --------------------------------------------------

rows, columns = contingency_table.shape

minimum_dimension = min(rows - 1, columns - 1)

cramers_v = np.sqrt(
    chi2 / (sample_size * minimum_dimension)
)

print("\n===== CHI-SQUARE TEST RESULTS =====")

print(f"Chi-square statistic: {chi2:.6f}")
print(f"Degrees of freedom: {degrees_freedom}")
print(f"P-value: {p_value:.10f}")
print(f"Sample size: {sample_size}")

print("\n===== EFFECT SIZE =====")

print(f"Cramer's V: {cramers_v:.6f}")

# --------------------------------------------------
# 8. Expected frequency validation
# --------------------------------------------------

expected_df = pd.DataFrame(
    expected,
    index=contingency_table.index,
    columns=contingency_table.columns
)

print("\n===== EXPECTED FREQUENCIES =====")
print(expected_df.round(2))

print(
    "\nMinimum expected frequency:",
    round(expected.min(), 4)
)

# --------------------------------------------------
# 9. Acuity distribution within each group
# --------------------------------------------------

row_percentages = contingency_table.div(
    contingency_table.sum(axis=1),
    axis=0
) * 100

print("\n===== ESI DISTRIBUTION WITHIN GROUP =====")
print(row_percentages.round(2))

# --------------------------------------------------
# 10. Save results
# --------------------------------------------------

contingency_table.to_csv(
    OUTPUT_DIR / "contingency_table.csv"
)

expected_df.to_csv(
    OUTPUT_DIR / "expected_frequencies.csv"
)

row_percentages.to_csv(
    OUTPUT_DIR / "acuity_distribution_percentages.csv"
)

summary = pd.DataFrame({
    "Metric": [
        "Chi-square statistic",
        "Degrees of freedom",
        "P-value",
        "Cramers V",
        "Sample size",
        "Minimum expected frequency"
    ],
    "Value": [
        chi2,
        degrees_freedom,
        p_value,
        cramers_v,
        sample_size,
        expected.min()
    ]
})

summary.to_csv(
    OUTPUT_DIR / "statistical_test_summary.csv",
    index=False
)

print("\nAnalysis completed successfully.")

print("Results saved to:")
print(OUTPUT_DIR)
