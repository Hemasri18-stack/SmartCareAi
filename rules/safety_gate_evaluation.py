
import pandas as pd
from pathlib import Path

from safety_gate import validate_patient_input

# --------------------------------------------------
# 1. PATHS
# --------------------------------------------------

BASE_DIR = Path(r"E:\zenith")

DATA_PATH = (
    BASE_DIR / "data" / "final_experiment"
    / "policy_development.csv"
)

OUTPUT_DIR = BASE_DIR / "rules" / "safety_gate_results"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

print("Loading policy-development dataset...")

df = pd.read_csv(DATA_PATH)

print("Dataset shape:", df.shape)

# --------------------------------------------------
# 3. APPLY SAFETY GATE
# --------------------------------------------------

print("\nEvaluating patient records...")

gate_results = []

for index, patient in df.iterrows():

    result = validate_patient_input(patient)

    gate_results.append({
        "row_index": index,
        "triage_acuity": patient["triage_acuity"],
        "status": result["status"],
        "model_prediction_allowed":
            result["model_prediction_allowed"],
        "missing_features":
            ";".join(result["missing_features"]),
        "invalid_features":
            ";".join(result["invalid_features"]),
        "out_of_range_features":
            ";".join(result["out_of_range_features"]),
        "inconsistent_features":
            ";".join(result["inconsistent_features"])
    })

results = pd.DataFrame(gate_results)

# --------------------------------------------------
# 4. GATE COVERAGE
# --------------------------------------------------

print("\n" + "=" * 60)
print("SAFETY GATE COVERAGE")
print("=" * 60)

status_counts = results["status"].value_counts()

for status, count in status_counts.items():

    percentage = count / len(results) * 100

    print(
        f"{status}: {count} "
        f"({percentage:.2f}%)"
    )

# --------------------------------------------------
# 5. REASON ANALYSIS
# --------------------------------------------------

print("\n" + "=" * 60)
print("VALIDATION ISSUE FREQUENCY")
print("=" * 60)

issue_columns = [
    "missing_features",
    "invalid_features",
    "out_of_range_features",
    "inconsistent_features"
]

for column in issue_columns:

    issue_count = (
        results[column]
        .ne("")
        .sum()
    )

    print(f"{column}: {issue_count}")

# Individual feature frequencies
print("\nIndividual missing-feature frequencies:")

missing_frequency = {}

for features in results["missing_features"]:

    if features:
        for feature in features.split(";"):
            missing_frequency[feature] = (
                missing_frequency.get(feature, 0) + 1
            )

for feature, count in sorted(
    missing_frequency.items(),
    key=lambda item: item[1],
    reverse=True
):
    print(f"{feature}: {count}")

# --------------------------------------------------
# 6. ACUITY DISTRIBUTION BY GATE STATUS
# --------------------------------------------------

print("\n" + "=" * 60)
print("ACUITY DISTRIBUTION BY GATE STATUS")
print("=" * 60)

acuity_distribution = pd.crosstab(
    results["status"],
    results["triage_acuity"]
)

print(acuity_distribution)

# --------------------------------------------------
# 7. SAVE RESULTS
# --------------------------------------------------

results.to_csv(
    OUTPUT_DIR / "safety_gate_patient_results.csv",
    index=False
)

acuity_distribution.to_csv(
    OUTPUT_DIR / "safety_gate_acuity_distribution.csv"
)

print("\nResults saved to:")
print(OUTPUT_DIR)

print("\nSafety gate evaluation completed.")
