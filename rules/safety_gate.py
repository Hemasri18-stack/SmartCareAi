
import numpy as np
import pandas as pd


# Essential clinical measurements
CRITICAL_FEATURES = [
    "systolic_bp",
    "diastolic_bp",
    "heart_rate",
    "respiratory_rate",
    "temperature_c",
    "spo2",
    "gcs_total"
]


# Preliminary data-quality screening bounds.
# These are NOT clinically validated triage thresholds.
VALID_RANGES = {
    "systolic_bp": (1, 300),
    "diastolic_bp": (1, 200),
    "heart_rate": (1, 300),
    "respiratory_rate": (1, 100),
    "temperature_c": (25, 45),
    "spo2": (0, 100),
    "gcs_total": (3, 15)
}


def validate_patient_input(patient):

    missing_features = []
    invalid_features = []
    out_of_range_features = []
    inconsistent_features = []

    # ---------------------------------------
    # 1. Missing and invalid input validation
    # ---------------------------------------

    validated_values = {}

    for feature in CRITICAL_FEATURES:

        if feature not in patient.index:
            missing_features.append(feature)
            continue

        value = patient[feature]

        if pd.isna(value):
            missing_features.append(feature)
            continue

        try:
            numeric_value = float(value)

        except (ValueError, TypeError):
            invalid_features.append(feature)
            continue

        if not np.isfinite(numeric_value):
            invalid_features.append(feature)
            continue

        validated_values[feature] = numeric_value

        # ---------------------------------------
        # 2. Physiological plausibility screening
        # ---------------------------------------

        minimum, maximum = VALID_RANGES[feature]

        if not minimum <= numeric_value <= maximum:
            out_of_range_features.append(feature)

    # ---------------------------------------
    # 3. Cross-feature consistency validation
    # ---------------------------------------

    if (
        "systolic_bp" in validated_values
        and "diastolic_bp" in validated_values
        and "systolic_bp" not in out_of_range_features
        and "diastolic_bp" not in out_of_range_features
    ):

        systolic = validated_values["systolic_bp"]
        diastolic = validated_values["diastolic_bp"]

        if systolic <= diastolic:
            inconsistent_features.append(
                "systolic_bp <= diastolic_bp"
            )

    # ---------------------------------------
    # 4. Safety-gate decision
    # ---------------------------------------

    issues_detected = (
        missing_features
        or invalid_features
        or out_of_range_features
        or inconsistent_features
    )

    if issues_detected:
        status = "CLINICAL_REVIEW_REQUIRED"
    else:
        status = "MODEL_ASSESSMENT_ALLOWED"

    # ---------------------------------------
    # 5. Return structured validation result
    # ---------------------------------------

    return {
        "status": status,
        "missing_features": missing_features,
        "invalid_features": invalid_features,
        "out_of_range_features": out_of_range_features,
        "inconsistent_features": inconsistent_features,
        "model_prediction_allowed": not bool(issues_detected)
    }
