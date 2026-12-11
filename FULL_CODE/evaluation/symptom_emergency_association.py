
import pandas as pd
from pathlib import Path


# ============================================================
# 1. CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SYMPTOM_PATH = (
    PROJECT_ROOT
    / "FULL_CODE"
    / "preprocessing"
    / "reports"
    / "symptom_scope_experiment.csv"
)

LABEL_PATH = PROJECT_ROOT / "data" / "train_labels.csv"

OUTPUT_DIR = (
    PROJECT_ROOT
    / "FULL_CODE"
    / "evaluation"
    / "symptom_association_reports"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 2. LOAD DATA
# ============================================================

print("\nLOADING DATA")
print("=" * 60)

symptoms_df = pd.read_csv(SYMPTOM_PATH)
labels_df = pd.read_csv(LABEL_PATH)

# Standardise visit IDs before merging.
symptoms_df["visit_id"] = (
    symptoms_df["visit_id"].astype(str).str.strip()
)

labels_df["visit_id"] = (
    labels_df["visit_id"].astype(str).str.strip()
)

print("Symptom detection records:", len(symptoms_df))
print("Label records:", len(labels_df))


# ============================================================
# 3. VALIDATE IDENTIFIERS
# ============================================================

if labels_df["visit_id"].duplicated().any():
    raise ValueError("Duplicate visit IDs found in labels.")

if symptoms_df["visit_id"].isna().any():
    raise ValueError("Missing visit IDs found in symptom data.")

if labels_df["visit_id"].isna().any():
    raise ValueError("Missing visit IDs found in labels.")

unknown_ids = set(symptoms_df["visit_id"]) - set(labels_df["visit_id"])

if unknown_ids:
    raise ValueError(
        f"{len(unknown_ids)} symptom visit IDs are missing from labels."
    )

print("\nIDENTIFIER VALIDATION PASSED")


# ============================================================
# 4. CONVERT SYMPTOM RECORDS INTO VISIT-LEVEL FEATURES
# ============================================================

# Each visit can contain multiple detected symptoms.
# Convert the long-format records into binary symptom columns.

symptom_matrix = (
    symptoms_df[
        ["visit_id", "symptom"]
    ]
    .drop_duplicates()
    .assign(present=1)
    .pivot(
        index="visit_id",
        columns="symptom",
        values="present"
    )
    .fillna(0)
    .astype(int)
    .reset_index()
)

symptom_columns = [
    column
    for column in symptom_matrix.columns
    if column != "visit_id"
]

# Use all labelled visits as the analysis population.
analysis_df = labels_df.merge(
    symptom_matrix,
    on="visit_id",
    how="left",
    validate="one_to_one"
)

analysis_df[symptom_columns] = (
    analysis_df[symptom_columns].fillna(0).astype(int)
)

print("Total labelled visits:", len(analysis_df))
print("Symptom features:", len(symptom_columns))


# ============================================================
# 5. SYMPTOM-EMERGENCY ASSOCIATION
# ============================================================

association_results = []

for symptom in symptom_columns:

    detected = analysis_df[symptom] == 1
    not_detected = ~detected

    detected_count = int(detected.sum())
    not_detected_count = int(not_detected.sum())

    detected_emergencies = int(
        analysis_df.loc[detected, "true_emergency"].sum()
    )

    not_detected_emergencies = int(
        analysis_df.loc[not_detected, "true_emergency"].sum()
    )

    detected_rate = (
        detected_emergencies / detected_count * 100
        if detected_count else 0
    )

    not_detected_rate = (
        not_detected_emergencies / not_detected_count * 100
        if not_detected_count else 0
    )

    association_results.append({

        "symptom": symptom,

        "detected_visits": detected_count,

        "emergency_visits_detected": detected_emergencies,

        "emergency_rate_detected_pct": round(
            detected_rate, 3
        ),

        "not_detected_visits": not_detected_count,

        "emergency_visits_not_detected": (
            not_detected_emergencies
        ),

        "emergency_rate_not_detected_pct": round(
            not_detected_rate, 3
        ),

        "rate_difference_percentage_points": round(
            detected_rate - not_detected_rate, 3
        )
    })


association_df = pd.DataFrame(association_results)

association_df = association_df.sort_values(
    "emergency_rate_detected_pct",
    ascending=False
)

association_path = (
    OUTPUT_DIR / "symptom_emergency_association.csv"
)

association_df.to_csv(
    association_path,
    index=False
)



# ============================================================
# 6. TRIAGE-LEVEL DISTRIBUTION
# ============================================================

triage_results = []

for symptom in symptom_columns:

    detected_df = analysis_df[
        analysis_df[symptom] == 1
    ]

    counts = (
        detected_df["triage_level"]
        .value_counts()
    )

    total = len(detected_df)

    for level in [1, 2, 3, 4, 5]:

        count = int(counts.get(level, 0))

        percentage = (
            count / total * 100
            if total else 0
        )

        triage_results.append({

            "symptom": symptom,

            "triage_level": f"L{level}",

            "visit_count": count,

            "percentage": round(percentage, 3)
        })


triage_df = pd.DataFrame(triage_results)

triage_path = (
    OUTPUT_DIR / "symptom_triage_distribution.csv"
)

triage_df.to_csv(
    triage_path,
    index=False
)

# ============================================================
# 7. REPORT POSSIBLE NEGATION COUNTS
# ============================================================

negation_summary = (
    symptoms_df.groupby("symptom")
    .agg(
        detected_mentions=("symptom", "size"),
        possible_negation_mentions=(
            "candidate_status",
            lambda x: (
                x == "POSSIBLY_NEGATED"
            ).sum()
        )
    )
    .reset_index()
)

negation_summary.to_csv(
    OUTPUT_DIR / "symptom_negation_summary.csv",
    index=False
)


# ============================================================
# 8. DISPLAY RESULTS
# ============================================================

print("\nSYMPTOM-EMERGENCY ASSOCIATION")
print("=" * 75)

print(association_df.to_string(index=False))

print("\nTRIAGE-LEVEL DISTRIBUTION")
print("=" * 75)

for symptom in symptom_columns:

    print(f"\n{symptom}")

    subset = triage_df[
        triage_df["symptom"] == symptom
    ]

    print(
        subset[
            ["triage_level", "visit_count", "percentage"]
        ].to_string(index=False)
    )


print("\nNEGATION SUMMARY")
print("=" * 75)

print(negation_summary.to_string(index=False))


# ============================================================
# 9. FINAL VALIDATION
# ============================================================

print("\nANALYSIS COMPLETED")
print("=" * 60)

print("Total labelled visits:", len(analysis_df))
print("Emergency visits:", int(analysis_df["true_emergency"].sum()))

print("\nSaved reports:")

print(association_path)
print(triage_path)
print(OUTPUT_DIR / "symptom_negation_summary.csv")
