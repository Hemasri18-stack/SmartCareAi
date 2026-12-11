
from pathlib import Path
import json

import numpy as np
import pandas as pd


# ============================================================
# 1. PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"

REPORT_DIR = (
    PROJECT_ROOT
    / "FULL_CODE"
    / "data_audit"
    / "reports"
)

REPORT_DIR.mkdir(parents=True, exist_ok=True)

TRAIN_PATH = DATA_DIR / "intake_train.csv"
LABEL_PATH = DATA_DIR / "train_labels.csv"
TEST_PATH = DATA_DIR / "intake_test.csv"
RED_FLAG_PATH = DATA_DIR / "red_flag_codes.csv"
DEPARTMENT_PATH = DATA_DIR / "departments.csv"


# ============================================================
# 2. LOAD DATA
# ============================================================

def load_datasets():

    print("\nLoading official H1 datasets...")

    required_files = [
        TRAIN_PATH,
        LABEL_PATH,
        TEST_PATH,
        RED_FLAG_PATH,
        DEPARTMENT_PATH,
    ]

    for path in required_files:
        if not path.exists():
            raise FileNotFoundError(
                f"Required file not found: {path}"
            )

    train = pd.read_csv(TRAIN_PATH)
    labels = pd.read_csv(LABEL_PATH)
    test = pd.read_csv(TEST_PATH)

    red_flags = pd.read_csv(RED_FLAG_PATH)
    departments = pd.read_csv(DEPARTMENT_PATH)

    print("All datasets loaded successfully.")

    return train, labels, test, red_flags, departments


# ============================================================
# 3. BASIC DATASET INFORMATION
# ============================================================

def inspect_dataset(name, df):

    print(f"\n{'=' * 65}")
    print(f"{name} DATASET INFORMATION")
    print(f"{'=' * 65}")

    print("Rows:", len(df))
    print("Columns:", len(df.columns))

    print("\nColumn names:")

    for column in df.columns:
        print(f"  {column}: {df[column].dtype}")

    print("\nFirst five records:")
    print(df.head().to_string(index=False))


# ============================================================
# 4. MISSING VALUE ANALYSIS
# ============================================================

def missing_value_analysis(name, df):

    missing_count = df.isnull().sum()

    missing_percentage = (
        missing_count / len(df) * 100
    )

    result = pd.DataFrame({
        "column": df.columns,
        "missing_count": missing_count.values,
        "missing_percentage": missing_percentage.values,
    })

    result = result.sort_values(
        "missing_percentage",
        ascending=False
    )

    result.to_csv(
        REPORT_DIR / f"{name.lower()}_missingness.csv",
        index=False
    )

    print(f"\n{name} MISSING VALUE ANALYSIS")

    print(
        result.to_string(index=False)
    )


# ============================================================
# 5. DUPLICATE AND IDENTIFIER CHECKS
# ============================================================

def identifier_analysis(train, labels, test):

    print("\nIDENTIFIER ANALYSIS")

    for name, df in [
        ("Training", train),
        ("Labels", labels),
        ("Test", test),
    ]:

        if "visit_id" not in df.columns:
            raise ValueError(
                f"{name} dataset has no visit_id column."
            )

        print(
            f"{name} duplicate visit IDs:",
            df["visit_id"].duplicated().sum()
        )

        print(
            f"{name} missing visit IDs:",
            df["visit_id"].isna().sum()
        )

    train_ids = set(train["visit_id"])
    label_ids = set(labels["visit_id"])
    test_ids = set(test["visit_id"])

    print("\nTrain-label ID matching:")
    print("Training IDs:", len(train_ids))
    print("Label IDs:", len(label_ids))
    print("Missing labels:", len(train_ids - label_ids))
    print("Unexpected label IDs:", len(label_ids - train_ids))

    print("\nTrain-test ID overlap:")
    print(len(train_ids.intersection(test_ids)))


# ============================================================
# 6. FEATURE COMPATIBILITY
# ============================================================

def feature_compatibility(train, test):

    train_features = set(train.columns) - {"visit_id", "arrival_ts"}
    test_features = set(test.columns) - {"visit_id", "arrival_ts"}

    train_only = sorted(train_features - test_features)
    test_only = sorted(test_features - train_features)

    print("\nFEATURE COMPATIBILITY")

    print("Training-only features:", train_only)
    print("Test-only features:", test_only)

    print(
        "Matching feature schemas:",
        train_features == test_features
    )


# ============================================================
# 7. LABEL DISTRIBUTION
# ============================================================

def label_analysis(labels):

    print("\nTRIAGE LEVEL DISTRIBUTION")

    triage_counts = (
        labels["triage_level"]
        .value_counts(dropna=False)
        .sort_index()
    )

    triage_percentages = (
        labels["triage_level"]
        .value_counts(normalize=True, dropna=False)
        .sort_index() * 100
    )

    triage_report = pd.DataFrame({
        "count": triage_counts,
        "percentage": triage_percentages
    })

    print(triage_report)

    triage_report.to_csv(
        REPORT_DIR / "triage_distribution.csv"
    )

    print("\nEMERGENCY DISTRIBUTION")

    emergency_report = (
        labels["true_emergency"]
        .value_counts(dropna=False)
        .to_frame("count")
    )

    emergency_report["percentage"] = (
        labels["true_emergency"]
        .value_counts(normalize=True, dropna=False)
        * 100
    )

    print(emergency_report)

    print("\nASSESSABILITY DISTRIBUTION")

    print(
        labels["assessable"]
        .value_counts(dropna=False)
    )

    print("\nDEPARTMENT DISTRIBUTION")

    print(
        labels["department"]
        .value_counts(dropna=False)
    )

    print("\nEMERGENCY LABEL CONSISTENCY")

    expected_emergency = (
        labels["triage_level"].isin([1, 2]).astype(int)
    )

    inconsistent = (
        expected_emergency != labels["true_emergency"]
    )

    print(
        "Inconsistent emergency labels:",
        inconsistent.sum()
    )


# ============================================================
# 8. RED-FLAG ANALYSIS
# ============================================================

def red_flag_analysis(labels):

    print("\nRED-FLAG ANALYSIS")

    flag_counts = {}

    for value in labels["red_flags"].fillna(""):

        for flag in str(value).split(";"):

            flag = flag.strip()

            if flag:
                flag_counts[flag] = (
                    flag_counts.get(flag, 0) + 1
                )

    flag_report = pd.DataFrame(
        list(flag_counts.items()),
        columns=["red_flag", "count"]
    )

    if not flag_report.empty:

        flag_report = flag_report.sort_values(
            "count",
            ascending=False
        )

    print(flag_report.to_string(index=False))

    flag_report.to_csv(
        REPORT_DIR / "red_flag_distribution.csv",
        index=False
    )


# ============================================================
# 9. TEMPORAL ANALYSIS
# ============================================================

def temporal_analysis(train, test):

    print("\nTEMPORAL ANALYSIS")

    for name, df in [
        ("Training", train),
        ("Test", test)
    ]:

        timestamps = pd.to_datetime(
            df["arrival_ts"],
            errors="coerce"
        )

        print(f"\n{name} period")

        print("Start:", timestamps.min())
        print("End:", timestamps.max())

        print(
            "Invalid timestamps:",
            timestamps.isna().sum()
        )


# ============================================================
# 10. SAVE SUMMARY
# ============================================================

def save_summary(train, labels, test):

    summary = {
        "training_records": int(len(train)),
        "test_records": int(len(test)),
        "label_records": int(len(labels)),
        "training_features": int(len(train.columns)),
        "test_features": int(len(test.columns)),
        "emergency_records": int(
            labels["true_emergency"].sum()
        ),
        "emergency_percentage": float(
            labels["true_emergency"].mean() * 100
        ),
        "assessable_records": int(
            labels["assessable"].sum()
        ),
        "unassessable_records": int(
            (labels["assessable"] == 0).sum()
        ),
    }

    with open(
        REPORT_DIR / "dataset_summary.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4
        )

    print("\nSUMMARY")
    print(json.dumps(summary, indent=4))


# ============================================================
# 11. MAIN EXECUTION
# ============================================================

def main():

    print("\nSMARTCARE AI — OFFICIAL H1 DATA AUDIT")

    train, labels, test, red_flags, departments = (
        load_datasets()
    )

    inspect_dataset("TRAINING", train)
    inspect_dataset("LABELS", labels)
    inspect_dataset("TEST", test)

    missing_value_analysis("Training", train)
    missing_value_analysis("Labels", labels)
    missing_value_analysis("Test", test)

    identifier_analysis(train, labels, test)

    feature_compatibility(train, test)

    label_analysis(labels)

    red_flag_analysis(labels)

    temporal_analysis(train, test)

    save_summary(train, labels, test)

    print("\n" + "=" * 65)
    print("DATASET AUDIT COMPLETED")
    print("Reports saved to:", REPORT_DIR)
    print("=" * 65)


if __name__ == "__main__":
    main()
