
from safety_gate import validate_patient_input


def assess_input_quality(patient):

    # Run the existing safety validation
    validation = validate_patient_input(patient)

    # Count each category of detected issue
    missing_count = len(validation["missing_features"])

    invalid_count = len(validation["invalid_features"])

    out_of_range_count = len(
        validation["out_of_range_features"]
    )

    inconsistent_count = len(
        validation["inconsistent_features"]
    )

    # Calculate total detected issues
    total_issues = (
        missing_count
        + invalid_count
        + out_of_range_count
        + inconsistent_count
    )

    # Determine input completeness
    total_features = 7

    available_features = (
        total_features - missing_count
    )

    completeness_percentage = (
        available_features / total_features
    ) * 100

    # Generate an explanatory report
    if total_issues == 0:

        quality_status = "INPUT_CHECKS_PASSED"

        recommendation = (
            "No configured input-quality issues detected. "
            "This does not establish clinical safety."
        )

    else:

        quality_status = "INPUT_REVIEW_REQUIRED"

        recommendation = (
            "Review the detected input-quality issues "
            "and obtain or verify measurements as appropriate."
        )

    return {
        "quality_status": quality_status,
        "total_issues": total_issues,
        "missing_count": missing_count,
        "invalid_count": invalid_count,
        "out_of_range_count": out_of_range_count,
        "inconsistent_count": inconsistent_count,
        "available_features": available_features,
        "total_features": total_features,
        "completeness_percentage": round(
            completeness_percentage, 2
        ),
        "detected_issues": {
            "missing": validation["missing_features"],
            "invalid": validation["invalid_features"],
            "out_of_range": validation["out_of_range_features"],
            "inconsistent": validation["inconsistent_features"]
        },
        "recommendation": recommendation,
        "model_prediction_allowed": (
            validation["model_prediction_allowed"]
        )
    }
