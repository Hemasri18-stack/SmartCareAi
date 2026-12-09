
import pandas as pd
from pathlib import Path


# ---------------------------------------
# 1. Define paths
# ---------------------------------------

DATA_PATH = Path(
    r"E:\zenith\data\final_experiment\final_test.csv"
)

OUTPUT_DIR = Path(
    r"E:\zenith\models\final_test_results\real_missingness"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------
# 2. Load dataset
# ---------------------------------------

print("Loading final test dataset...")

df = pd.read_csv(DATA_PATH)

print("Dataset shape:", df.shape)


# ---------------------------------------
# 3. Define critical measurements
# ---------------------------------------

CRITICAL_FEATURES = [
    "systolic_bp",
    "diastolic_bp",
    "heart_rate",
    "respiratory_rate",
    "temperature_c",
    "spo2",
    "gcs_total"
]

TARGET = "triage_acuity"


# Verify required columns
required_columns = CRITICAL_FEATURES + [TARGET]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Required columns missing: {missing_columns}"
    )


# ---------------------------------------
# 4. Identify naturally missing values
# ---------------------------------------

missing_matrix = df[CRITICAL_FEATURES].isna()

# Number of missing measurements per patient
df["missing_measurement_count"] = (
    missing_matrix.sum(axis=1)
)


# ---------------------------------------
# 5. Individual feature missingness
# ---------------------------------------

feature_results = []

for feature in CRITICAL_FEATURES:

    missing_count = int(missing_matrix[feature].sum())

    missing_percentage = (
        missing_count / len(df)
    ) * 100

    feature_results.append({
        "Feature": feature,
        "Missing_Count": missing_count,
        "Missing_Percentage": round(
            missing_percentage, 2
        )
    })


feature_summary = pd.DataFrame(feature_results)

print("\n===== FEATURE MISSINGNESS =====")
print(feature_summary.to_string(index=False))

feature_summary.to_csv(
    OUTPUT_DIR / "feature_missingness.csv",
    index=False
)


# ---------------------------------------
# 6. Missing measurements per patient
# ---------------------------------------

count_distribution = (
    df["missing_measurement_count"]
    .value_counts()
    .sort_index()
    .reset_index()
)

count_distribution.columns = [
    "Missing_Feature_Count",
    "Patient_Count"
]

count_distribution["Percentage"] = (
    count_distribution["Patient_Count"]
    / len(df)
) * 100

count_distribution["Percentage"] = (
    count_distribution["Percentage"].round(2)
)

print("\n===== MISSINGNESS COUNT DISTRIBUTION =====")
print(count_distribution.to_string(index=False))

count_distribution.to_csv(
    OUTPUT_DIR / "missingness_count_distribution.csv",
    index=False
)


# ---------------------------------------
# 7. Identify missingness combinations
# ---------------------------------------

def get_missing_pattern(row):

    missing_features = [
        feature
        for feature in CRITICAL_FEATURES
        if row[feature]
    ]

    if not missing_features:
        return "Complete"

    return " + ".join(missing_features)


df["missingness_pattern"] = missing_matrix.apply(
    get_missing_pattern,
    axis=1
)


pattern_summary = (
    df.groupby("missingness_pattern", dropna=False)
    .agg(
        Patient_Count=(TARGET, "size"),
        Mean_Acuity=(TARGET, "mean")
    )
    .reset_index()
)

pattern_summary["Percentage"] = (
    pattern_summary["Patient_Count"] / len(df)
) * 100

pattern_summary["Percentage"] = (
    pattern_summary["Percentage"].round(2)
)

pattern_summary["Mean_Acuity"] = (
    pattern_summary["Mean_Acuity"].round(3)
)

pattern_summary = pattern_summary.sort_values(
    "Patient_Count",
    ascending=False
)


print("\n===== TOP MISSINGNESS PATTERNS =====")
print(pattern_summary.head(20).to_string(index=False))

pattern_summary.to_csv(
    OUTPUT_DIR / "missingness_pattern_summary.csv",
    index=False
)


# ---------------------------------------
# 8. Missingness count vs acuity
# ---------------------------------------

acuity_summary = (
    df.groupby("missing_measurement_count")
    .agg(
        Patient_Count=(TARGET, "size"),
        Mean_Acuity=(TARGET, "mean")
    )
    .reset_index()
)

acuity_summary["Mean_Acuity"] = (
    acuity_summary["Mean_Acuity"].round(3)
)

print("\n===== MISSINGNESS VS ACUITY =====")
print(acuity_summary.to_string(index=False))

acuity_summary.to_csv(
    OUTPUT_DIR / "missingness_vs_acuity.csv",
    index=False
)


# ---------------------------------------
# 9. Save patient-level analysis
# ---------------------------------------

patient_analysis = df[
    [
        TARGET,
        "missing_measurement_count",
        "missingness_pattern"
    ]
].copy()

patient_analysis.to_csv(
    OUTPUT_DIR / "patient_missingness_analysis.csv",
    index=False
)


print("\nAnalysis completed successfully.")

print("Results saved to:")
print(OUTPUT_DIR)
