
import pandas as pd

from input_quality_assessment import assess_input_quality


# Complete patient
complete_patient = pd.Series({
    "systolic_bp": 120,
    "diastolic_bp": 80,
    "heart_rate": 85,
    "respiratory_rate": 18,
    "temperature_c": 37.0,
    "spo2": 98,
    "gcs_total": 15
})


# Patient with one missing measurement
missing_patient = complete_patient.copy()
missing_patient["respiratory_rate"] = float("nan")


# Patient with multiple missing measurements
multiple_missing_patient = complete_patient.copy()

multiple_missing_patient[
    ["respiratory_rate", "spo2", "gcs_total"]
] = float("nan")


# Patient with invalid input
invalid_patient = complete_patient.astype(object).copy()
invalid_patient["spo2"] = "unknown"


# Patient with out-of-range input
out_of_range_patient = complete_patient.copy()
out_of_range_patient["spo2"] = 150


# Patient with inconsistent blood pressure
inconsistent_patient = complete_patient.copy()
inconsistent_patient["systolic_bp"] = 80
inconsistent_patient["diastolic_bp"] = 120


test_cases = [
    ("Complete patient", complete_patient),
    ("One missing measurement", missing_patient),
    ("Multiple missing measurements", multiple_missing_patient),
    ("Invalid measurement", invalid_patient),
    ("Out-of-range measurement", out_of_range_patient),
    ("Inconsistent blood pressure", inconsistent_patient)
]


for name, patient in test_cases:

    result = assess_input_quality(patient)

    print("\n" + "=" * 55)
    print(name)
    print("=" * 55)

    print("Quality status:", result["quality_status"])
    print("Total issues:", result["total_issues"])

    print("Missing:", result["missing_count"])
    print("Invalid:", result["invalid_count"])
    print("Out of range:", result["out_of_range_count"])
    print("Inconsistent:", result["inconsistent_count"])

    print(
        "Input completeness:",
        result["completeness_percentage"], "%"
    )

    print("Detected issues:", result["detected_issues"])

    print("Recommendation:", result["recommendation"])

    print(
        "Prediction allowed:",
        result["model_prediction_allowed"]
    )
