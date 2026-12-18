
import pandas as pd
from pathlib import Path

DATA_DIR = Path(r"E:\zenith\data")

train = pd.read_csv(DATA_DIR / "train_merged.csv")

# 1. Identifiers: exclude from the primary predictive model.
identifiers = [
    "patient_id",
    "site_id",
    "triage_nurse_id"
]

# 2. Post-triage information: potential target leakage.
post_triage = [
    "disposition",
    "ed_los_hours"
]

# 3. Target variable.
target = [
    "triage_acuity"
]

# 4. Duplicate feature identified during the schema audit.
redundant_duplicates = [
    "chief_complaint_system_complaint"
]

# 5. Engineered features: evaluate separately through ablation.
engineered_features = [
    "mean_arterial_pressure",
    "pulse_pressure",
    "shock_index",
    "news2_score",
    "bmi"
]

# 6. Other derived or potentially redundant features.
derived_features = [
    "age_group",
    "shift",
    "arrival_season"
]

# 7. Dynamically identify medical history features.
history_features = [
    column for column in train.columns
    if column.startswith("hx_")
]

# 8. Define the primary intake-time feature groups.
demographic_features = [
    "age", "sex", "language", "insurance_type"
]

arrival_features = [
    "arrival_mode",
    "arrival_hour",
    "arrival_day",
    "arrival_month",
    "transport_origin"
]

clinical_features = [
    "systolic_bp",
    "diastolic_bp",
    "heart_rate",
    "respiratory_rate",
    "temperature_c",
    "spo2",
    "gcs_total",
    "pain_score",
    "weight_kg",
    "height_cm",
    "mental_status_triage",
    "pain_location"
]

history_context_features = [
    "num_prior_ed_visits_12m",
    "num_prior_admissions_12m",
    "num_active_medications",
    "num_comorbidities"
]

complaint_features = [
    "chief_complaint_raw",
    "chief_complaint_system"
]

groups = {
    "IDENTIFIERS": identifiers,
    "POST_TRIAGE_OUTCOMES": post_triage,
    "TARGET": target,
    "DUPLICATE_COLUMNS": redundant_duplicates,
    "ENGINEERED_FEATURES": engineered_features,
    "DERIVED_FEATURES": derived_features,
    "DEMOGRAPHICS": demographic_features,
    "ARRIVAL_CONTEXT": arrival_features,
    "CLINICAL_MEASUREMENTS": clinical_features,
    "MEDICAL_HISTORY_SUMMARIES": history_context_features,
    "MEDICAL_HISTORY_FLAGS": history_features,
    "CHIEF_COMPLAINT": complaint_features
}

# Print each group and identify missing columns.
print("\n========== FEATURE CLASSIFICATION ==========")

classified = set()

for group_name, columns in groups.items():

    available = [
        column for column in columns
        if column in train.columns
    ]

    missing = [
        column for column in columns
        if column not in train.columns
    ]

    print(f"\n--- {group_name} ---")
    print("Available:", available)

    if missing:
        print("Not found:", missing)

    classified.update(available)

# Detect columns that have not been classified.
unclassified = [
    column for column in train.columns
    if column not in classified
]

print("\n========== UNCLASSIFIED COLUMNS ==========")
print(unclassified)

# Check duplicate columns.
print("\n========== DUPLICATE COLUMN CHECK ==========")
print("Duplicate column names:", train.columns.duplicated().sum())

if (
    "chief_complaint_system" in train.columns
    and "chief_complaint_system_complaint" in train.columns
):
    identical = train["chief_complaint_system"].equals(
        train["chief_complaint_system_complaint"]
    )

    print("Complaint category columns identical:", identical)

print("\nFEATURE BOUNDARY AUDIT COMPLETED")
