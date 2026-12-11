
from pathlib import Path
import json

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_fscore_support, confusion_matrix


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

INTAKE_PATH = ROOT / "data" / "intake_train.csv"
LABEL_PATH = ROOT / "data" / "train_labels.csv"

PREDICTION_PATH = (
    ROOT / "FULL_CODE" / "evaluation"
    / "baseline_train_predictions.csv"
)

OUTPUT_DIR = ROOT / "FULL_CODE" / "evaluation" / "baseline_error_reports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 2. LOAD DATA
# ============================================================

print("\nLoading official training data...")

intake = pd.read_csv(INTAKE_PATH)
labels = pd.read_csv(LABEL_PATH)
predictions = pd.read_csv(PREDICTION_PATH)

required_prediction_columns = {
    "visit_id", "triage_level", "department",
    "red_flags", "confidence"
}

if not required_prediction_columns.issubset(predictions.columns):
    raise ValueError("Prediction file has missing required columns.")

if intake["visit_id"].duplicated().any():
    raise ValueError("Duplicate IDs in intake data.")

if labels["visit_id"].duplicated().any():
    raise ValueError("Duplicate IDs in labels.")

if predictions["visit_id"].duplicated().any():
    raise ValueError("Duplicate IDs in predictions.")

df = (
    intake
    .merge(labels, on="visit_id", validate="one_to_one")
    .merge(
        predictions,
        on="visit_id",
        suffixes=("_true", "_pred"),
        validate="one_to_one"
    )
)

print("Merged records:", len(df))


# ============================================================
# 3. NORMALISE PREDICTION VALUES
# ============================================================

df["triage_level_pred"] = (
    df["triage_level_pred"].astype(str).str.strip().str.upper()
)

df["is_abstain"] = df["triage_level_pred"].eq("ABSTAIN")

df["predicted_numeric_level"] = pd.to_numeric(
    df["triage_level_pred"].where(~df["is_abstain"]),
    errors="coerce"
)

df["missed_emergency"] = (
    (df["true_emergency"] == 1)
    & (~df["is_abstain"])
    & (~df["predicted_numeric_level"].isin([1, 2]))
)

df["caught_emergency"] = (
    (df["true_emergency"] == 1)
    & (
        df["is_abstain"]
        | df["predicted_numeric_level"].isin([1, 2])
    )
)

df["incorrect_department"] = (
    df["assessable"].eq(1)
    & (~df["is_abstain"])
    & (
        df["department_true"].str.strip().str.lower()
        != df["department_pred"].str.strip().str.lower()
    )
)


# ============================================================
# 4. EMERGENCY ERROR ANALYSIS
# ============================================================

print("\n" + "=" * 65)
print("EMERGENCY ERROR ANALYSIS")
print("=" * 65)

emergencies = df[df["true_emergency"] == 1]

missed = emergencies[emergencies["missed_emergency"]]
caught = emergencies[emergencies["caught_emergency"]]

print("True emergencies:", len(emergencies))
print("Caught emergencies:", len(caught))
print("Missed emergencies:", len(missed))

print("\nTrue level vs predicted level — missed emergencies:")

print(
    missed.groupby(
        ["triage_level_true", "triage_level_pred"]
    ).size().unstack(fill_value=0)
)

missed.to_csv(
    OUTPUT_DIR / "missed_emergencies.csv",
    index=False
)


# ============================================================
# 5. RED-FLAG ANALYSIS
# ============================================================

def parse_flags(value):
    if pd.isna(value):
        return set()

    return {
        item.strip()
        for item in str(value).split(";")
        if item.strip()
    }


true_flag_sets = df["red_flags_true"].apply(parse_flags)
pred_flag_sets = df["red_flags_pred"].apply(parse_flags)

all_codes = sorted(
    set().union(*true_flag_sets.tolist())
    | set().union(*pred_flag_sets.tolist())
)

flag_results = []

for code in all_codes:
    tp = sum(
        code in true_flags and code in pred_flags
        for true_flags, pred_flags
        in zip(true_flag_sets, pred_flag_sets)
    )

    fp = sum(
        code not in true_flags and code in pred_flags
        for true_flags, pred_flags
        in zip(true_flag_sets, pred_flag_sets)
    )

    fn = sum(
        code in true_flags and code not in pred_flags
        for true_flags, pred_flags
        in zip(true_flag_sets, pred_flag_sets)
    )

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    flag_results.append({
        "red_flag": code,
        "true_positive": tp,
        "false_positive": fp,
        "false_negative": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1
    })

flag_df = pd.DataFrame(flag_results)

if not flag_df.empty:
    flag_df = flag_df.sort_values(
        "false_negative", ascending=False
    )

flag_df.to_csv(
    OUTPUT_DIR / "red_flag_error_analysis.csv",
    index=False
)

# ============================================================
# 5A. CASE-LEVEL RED-FLAG ERROR ANALYSIS
# ============================================================

missed_flag_cases = []

for idx, row in df.iterrows():

    actual_flags = true_flag_sets.loc[idx]
    predicted_flags = pred_flag_sets.loc[idx]

    missing_flags = actual_flags - predicted_flags

    for flag in missing_flags:

        missed_flag_cases.append({
            "visit_id": row["visit_id"],
            "missed_red_flag": flag,
            "true_triage_level": row["triage_level_true"],
            "predicted_triage_level": row["triage_level_pred"],
            "chief_complaint": row["chief_complaint"],
            "age_years": row["age_years"],
            "age_months": row["age_months"],
            "bp_systolic": row["bp_systolic"],
            "bp_diastolic": row["bp_diastolic"],
            "pulse_bpm": row["pulse_bpm"],
            "temp_c": row["temp_c"],
            "spo2_pct": row["spo2_pct"],
            "known_conditions": row["known_conditions"],
            "current_medications": row["current_medications"]
        })

missed_flag_cases_df = pd.DataFrame(missed_flag_cases)

missed_flag_cases_df.to_csv(
    OUTPUT_DIR / "missed_red_flag_cases.csv",
    index=False
)

print("\nCASE-LEVEL RED-FLAG ANALYSIS")
print("Missed red-flag instances:", len(missed_flag_cases_df))

if not missed_flag_cases_df.empty:
    print(
        missed_flag_cases_df[
            [
                "missed_red_flag",
                "chief_complaint",
                "true_triage_level",
                "predicted_triage_level"
            ]
        ].head(20).to_string(index=False)
    )

print("\nRED-FLAG CODES WITH MOST MISSED CASES")

if not flag_df.empty:
    print(flag_df.head(15).to_string(index=False))


# ============================================================
# 6. VITAL-SIGN COMPARISON
# ============================================================

vital_columns = [
    "bp_systolic",
    "bp_diastolic",
    "pulse_bpm",
    "temp_c",
    "spo2_pct"
]

print("\n" + "=" * 65)
print("VITAL SIGN COMPARISON")
print("=" * 65)

vital_summary = []

for column in vital_columns:

    missed_values = pd.to_numeric(
        missed[column], errors="coerce"
    )

    caught_values = pd.to_numeric(
        caught[column], errors="coerce"
    )

    vital_summary.append({
        "vital": column,
        "missed_emergency_count": missed_values.notna().sum(),
        "missed_emergency_median": missed_values.median(),
        "caught_emergency_count": caught_values.notna().sum(),
        "caught_emergency_median": caught_values.median()
    })

vital_df = pd.DataFrame(vital_summary)

print(vital_df.to_string(index=False))

vital_df.to_csv(
    OUTPUT_DIR / "emergency_vital_comparison.csv",
    index=False
)


# ============================================================
# 7. ABSTENTION ANALYSIS
# ============================================================

print("\n" + "=" * 65)
print("ABSTENTION ANALYSIS")
print("=" * 65)

print(pd.crosstab(
    df["assessable"],
    df["is_abstain"],
    rownames=["Actual assessability"],
    colnames=["Predicted abstention"]
))

unassessable_not_abstained = df[
    (df["assessable"] == 0)
    & (~df["is_abstain"])
]

print(
    "\nUnassessable cases not abstained:",
    len(unassessable_not_abstained)
)

unassessable_not_abstained.to_csv(
    OUTPUT_DIR / "unassessable_not_abstained.csv",
    index=False
)


# ============================================================
# 8. DEPARTMENT ERROR ANALYSIS
# ============================================================

print("\n" + "=" * 65)
print("DEPARTMENT ERROR ANALYSIS")
print("=" * 65)

department_errors = (
    df[df["incorrect_department"]]
    .groupby(
        ["department_true", "department_pred"]
    )
    .size()
    .reset_index(name="error_count")
    .sort_values("error_count", ascending=False)
)

print(department_errors.head(20).to_string(index=False))

department_errors.to_csv(
    OUTPUT_DIR / "department_errors.csv",
    index=False
)


# ============================================================
# 9. SAVE SUMMARY
# ============================================================

summary = {
    "records_analysed": int(len(df)),
    "true_emergencies": int(len(emergencies)),
    "caught_emergencies": int(len(caught)),
    "missed_emergencies": int(len(missed)),
    "emergency_recall": (
        float(len(caught) / len(emergencies))
        if len(emergencies) else None
    ),
    "unassessable_cases": int((df["assessable"] == 0).sum()),
    "abstained_cases": int(df["is_abstain"].sum()),
    "unassessable_not_abstained": int(
        len(unassessable_not_abstained)
    ),
    "incorrect_department_cases": int(
        df["incorrect_department"].sum()
    )
}

with open(
    OUTPUT_DIR / "analysis_summary.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(summary, file, indent=4)

print("\n" + "=" * 65)
print("BASELINE ERROR ANALYSIS COMPLETED")
print("=" * 65)

print(json.dumps(summary, indent=4))

print("\nReports saved to:")
print(OUTPUT_DIR)
