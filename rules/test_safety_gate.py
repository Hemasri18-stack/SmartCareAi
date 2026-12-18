
import pandas as pd

from safety_gate import validate_patient_input


# Case 1: Complete patient measurements
complete_patient = pd.Series({
    "systolic_bp": 120,
    "diastolic_bp": 80,
    "heart_rate": 85,
    "respiratory_rate": 18,
    "temperature_c": 37.0,
    "spo2": 98,
    "gcs_total": 15
})


# Case 2: Missing respiratory rate
missing_patient = complete_patient.copy()
missing_patient["respiratory_rate"] = float("nan")


# Case 3: Invalid SpO2 input
invalid_patient = complete_patient.astype(object).copy()
invalid_patient["spo2"] = "unknown"


# Case 4: Out-of-range SpO2
out_of_range_patient = complete_patient.copy()
out_of_range_patient["spo2"] = 150


# Case 5: Inconsistent blood pressure
inconsistent_patient = complete_patient.copy()
inconsistent_patient["systolic_bp"] = 80
inconsistent_patient["diastolic_bp"] = 120


# Collect all test cases
test_cases = [
    ("Complete patient", complete_patient),
    ("Missing measurement", missing_patient),
    ("Invalid measurement", invalid_patient),
    ("Out-of-range measurement", out_of_range_patient),
    ("Inconsistent blood pressure", inconsistent_patient)
]


# Execute tests
for name, patient in test_cases:

    result = validate_patient_input(patient)

    print(f"\n{'=' * 50}")
    print(name)
    print("=" * 50)

    print("Status:", result["status"])
    print("Missing:", result["missing_features"])
    print("Invalid:", result["invalid_features"])
    print("Out of range:", result["out_of_range_features"])
    print("Inconsistent:", result["inconsistent_features"])

    print(
        "Prediction allowed:",
        result["model_prediction_allowed"]
    )
